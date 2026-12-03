#!/usr/bin/env python3
"""Strict offline aggregation for the deterministic six-batch val18 evaluation.

This program consumes six downloaded evidence ZIPs. It validates every byte and
all 34 expected arm-task sessions before writing any aggregate output. Its
result is explicitly a deterministic batched research evaluation, not one
uninterrupted official val18 run.
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import hashlib
import io
import json
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fair_eval_batched_v1 as fair # noqa: E402


EVALUATION_KIND = "deterministic_batched_research_evaluation"
REQUIRED_RUN_FILES = {
    "manifest.json",
    "batch_rows.json",
    "batch_completion.json",
    "progress.jsonl",
    "run_state.json",
    "results_incremental.csv",
    "incremental_manifest.json",
    "comparison.csv",
    "paired.csv",
    "summary.csv",
    "summary.json",
}
CANONICAL_SUFFIXES = (".raw.patch",
    ".test.log",
    ".result.json",
    ".tool_records.json",
    ".artifact_manifest.json",
)
COMPATIBILITY_FIELDS = ("evaluation_kind",
    "evaluator_sha256",
    "batch_spec_sha256",
    "controls_sha256",
    "smoke_summary_sha256",
    "dependency_manifest_sha256",
    "candidate",
    "reference",
    "model",
    "eval_limits",
    "package_hashes",
    "gpus",
    "python",
    "test_deps",
    "environment_report_sha256",
    "control_environment_sha256",
    "controls_run_id",
    "excluded_task_ids",
)
LOCATION_DEPENDENT_TEST_DEPS_FIELDS = frozenset({"testdeps_site", "wheels_merged"})


class AggregationError(RuntimeError):
    """Fail-closed evidence or compatibility error."""


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _json(data: bytes, label: str):
    try:
        return json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise AggregationError(f"Invalid JSON in {label}: {exc}") from exc


def _safe_members(archive: zipfile.ZipFile) -> list[str]:
    names = [info.filename for info in archive.infolist() if not info.is_dir()]
    if len(names) != len(set(names)):
        raise AggregationError("ZIP contains duplicate member names")
    for name in names:
        path = PurePosixPath(name)
        if path.is_absolute() or ".." in path.parts or not path.parts:
            raise AggregationError(f"Unsafe ZIP member path: {name!r}")
    bad = archive.testzip()
    if bad is not None:
        raise AggregationError(f"ZIP CRC failure: {bad}")
    return names


def _expected_sessions(batch: dict) -> list[tuple[str, str]]:
    sessions = []
    for record in batch["tasks"]:
        first = record["first_arm"]
        second = fair.CANDIDATE if first == fair.REFERENCE else fair.REFERENCE
        sessions.extend(((record["task_identifier"], first),
                         (record["task_identifier"], second)))
    return sessions


def _read_progress(data: bytes, label: str) -> list[dict]:
    records = []
    for number, line in enumerate(data.decode("utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise AggregationError(f"Invalid JSONL in {label} line {number}: {exc}") from exc
    return records


def _cross_batch_compatibility(integrity: dict) -> dict:
    """Return the strict compatibility fingerprint, excluding only runtime locations.

    ``testdeps_site`` and ``wheels_merged`` are absolute directories rooted in each
    batch's distinct Kaggle working directory. They identify locations, not
    dependency content. All other dependency metadata remains part of the
    cross-batch fingerprint, while the unmodified per-archive value is still
    compared exactly between the run manifest and integrity record.
    """
    compatibility = {field: integrity.get(field) for field in COMPATIBILITY_FIELDS}
    test_deps = compatibility.get("test_deps")
    if isinstance(test_deps, dict):
        compatibility["test_deps"] = {
            key: value for key, value in test_deps.items()
            if key not in LOCATION_DEPENDENT_TEST_DEPS_FIELDS
        }
    return compatibility


def _verify_artifact_manifest(read, task_id: str, arm: str) -> None:
    prefix = f"run/{arm}/{task_id}"
    manifest_name = prefix + ".artifact_manifest.json"
    manifest = _json(read(manifest_name), manifest_name)
    if manifest.get("task_identifier") != task_id or manifest.get("architecture") != arm:
        raise AggregationError(f"Artifact manifest identity mismatch: {manifest_name}")
    if manifest.get("status") == "infrastructure_error":
        raise AggregationError(f"Infrastructure-incomplete session: {arm}/{task_id}")
    artifacts = manifest.get("artifacts")
    if not isinstance(artifacts, list) or not artifacts:
        raise AggregationError(f"Empty artifact manifest: {manifest_name}")
    listed = set()
    for record in artifacts:
        relative = record.get("path")
        if not isinstance(relative, str) or relative in listed:
            raise AggregationError(f"Invalid/duplicate artifact path in {manifest_name}")
        listed.add(relative)
        try:
            payload = read("run/" + relative)
        except KeyError as exc:
            raise AggregationError(f"Missing artifact listed by {manifest_name}: {relative}") from exc
        if len(payload) != record.get("bytes") or sha256_bytes(payload) != record.get("sha256"):
            raise AggregationError(f"Artifact hash/size mismatch: {relative}")
    for suffix in CANONICAL_SUFFIXES[:-1]:
        required = f"{arm}/{task_id}{suffix}"
        if required not in listed:
            raise AggregationError(f"Missing raw task artifact: {required}")


def validate_archive(path: Path, spec: dict) -> dict:
    """Validate one batch ZIP without extracting it or writing output."""
    path = Path(path)
    try:
        archive = zipfile.ZipFile(path)
    except (OSError, zipfile.BadZipFile) as exc:
        raise AggregationError(f"Unreadable evidence ZIP {path}: {exc}") from exc
    with archive:
        names = _safe_members(archive)
        if "batch_integrity.json" not in names:
            raise AggregationError(f"{path}: missing batch_integrity.json")
        read = archive.read
        integrity = _json(read("batch_integrity.json"), f"{path}:batch_integrity.json")
        batch_id = integrity.get("batch_id")
        matches = [batch for batch in spec["batches"] if batch["batch_id"] == batch_id]
        if len(matches) != 1:
            raise AggregationError(f"{path}: unknown batch_id {batch_id!r}")
        batch = matches[0]

        artifact_records = integrity.get("artifacts")
        if not isinstance(artifact_records, list):
            raise AggregationError(f"{path}: integrity artifacts must be a list")
        indexed = {}
        for record in artifact_records:
            name = record.get("path")
            if not isinstance(name, str) or name in indexed:
                raise AggregationError(f"{path}: duplicate/invalid integrity path")
            indexed[name] = record
        expected_members = set(names) - {"batch_integrity.json"}
        if set(indexed) != expected_members:
            missing = sorted(expected_members - set(indexed))
            extra = sorted(set(indexed) - expected_members)
            raise AggregationError(f"{path}: integrity member mismatch missing={missing} extra={extra}")
        for name, record in indexed.items():
            payload = read(name)
            if len(payload) != record.get("bytes") or sha256_bytes(payload) != record.get("sha256"):
                raise AggregationError(f"{path}: archive artifact hash/size mismatch: {name}")

        run_names = {name[4:] for name in names if name.startswith("run/")}
        missing_run = REQUIRED_RUN_FILES - run_names
        if missing_run:
            raise AggregationError(f"{path}: missing required run files: {sorted(missing_run)}")
        controls_name = integrity.get("controls_archive_path")
        smoke_name = integrity.get("smoke_summary_path")
        if controls_name not in names or smoke_name not in names:
            raise AggregationError(f"{path}: controls or smoke prerequisite missing")
        if sha256_bytes(read(controls_name)) != integrity.get("controls_sha256"):
            raise AggregationError(f"{path}: controls SHA-256 mismatch")
        if sha256_bytes(read(smoke_name)) != integrity.get("smoke_summary_sha256"):
            raise AggregationError(f"{path}: smoke prerequisite SHA-256 mismatch")

        manifest = _json(read("run/manifest.json"), f"{path}:manifest.json")
        completion = _json(read("run/batch_completion.json"), f"{path}:batch_completion.json")
        rows = _json(read("run/batch_rows.json"), f"{path}:batch_rows.json")
        summary = _json(read("run/summary.json"), f"{path}:summary.json")
        incremental = _json(read("run/incremental_manifest.json"), f"{path}:incremental_manifest.json")
        run_state = _json(read("run/run_state.json"), f"{path}:run_state.json")
        controls = _json(read(controls_name), f"{path}:{controls_name}")

        expected = _expected_sessions(batch)
        observed = [(row.get("task_identifier"), row.get("architecture")) for row in rows]
        if observed != expected:
            raise AggregationError(f"{path}: missing, duplicate, or reordered sessions")
        if len(rows) != 2 * len(batch["tasks"]):
            raise AggregationError(f"{path}: wrong session count")
        by_task = {record["task_identifier"]: record for record in batch["tasks"]}
        for row in rows:
            record = by_task[row["task_identifier"]]
            if (row.get("batch_id") != batch_id
                    or row.get("global_valid_index") != record["global_valid_index"]
                    or row.get("task_index") != record["global_valid_index"]
                    or row.get("canonical_val18_index") != record["canonical_val18_index"]):
                raise AggregationError(f"{path}: row index/batch mismatch for {row['task_identifier']}")
            if row.get("infrastructure_error") or row.get("status") == "infrastructure_error":
                raise AggregationError(f"{path}: infrastructure-incomplete row")
            _verify_artifact_manifest(read, row["task_identifier"], row["architecture"])

        if not completion.get("complete") or completion.get("observed_sessions") != len(expected):
            raise AggregationError(f"{path}: batch completion is false/inconsistent")
        if [tuple(item) for item in completion.get("observed_order", [])] != expected:
            raise AggregationError(f"{path}: completion order mismatch")
        if incremental.get("completed_count") != len(expected):
            raise AggregationError(f"{path}: incremental evidence count mismatch")
        incremental_csv = incremental.get("results_incremental", {})
        if incremental_csv.get("path") != "results_incremental.csv":
            raise AggregationError(f"{path}: incremental CSV path mismatch")
        payload = read("run/results_incremental.csv")
        if len(payload) != incremental_csv.get("bytes") or sha256_bytes(payload) != incremental_csv.get("sha256"):
            raise AggregationError(f"{path}: incremental CSV hash mismatch")
        manifest_records = incremental.get("task_artifact_manifests", [])
        if len(manifest_records) != len(expected):
            raise AggregationError(f"{path}: incremental task manifest count mismatch")
        expected_manifest_paths = {
            f"{arm}/{task_id}.artifact_manifest.json" for task_id, arm in expected
        }
        if {record.get("path") for record in manifest_records} != expected_manifest_paths:
            raise AggregationError(f"{path}: incremental task manifest paths mismatch")
        for record in manifest_records:
            payload = read("run/" + record["path"])
            if len(payload) != record.get("bytes") or sha256_bytes(payload) != record.get("sha256"):
                raise AggregationError(f"{path}: incremental task manifest hash mismatch")

        events = _read_progress(read("run/progress.jsonl"), f"{path}:progress.jsonl")
        starts = [(event.get("task_identifier"), event.get("architecture"))
                  for event in events if event.get("event") == "task_arm_started"]
        finishes = [(event.get("task_identifier"), event.get("architecture"))
                    for event in events if event.get("event") == "task_arm_completed"]
        if starts != expected or finishes != expected:
            raise AggregationError(f"{path}: progress start/completion sequence mismatch")
        if run_state.get("state") != "complete" or len(run_state.get("completed", [])) != len(expected):
            raise AggregationError(f"{path}: run_state is not complete")

        expected_ids = spec["expected_valid_task_ids"]
        if (manifest.get("batch_id") != batch_id
                or manifest.get("batch_records") != batch["tasks"]
                or manifest.get("expected_full_valid_task_ids") != expected_ids
                or manifest.get("scored_task_ids") != [r["task_identifier"] for r in batch["tasks"]]
                or manifest.get("evaluation_kind") != EVALUATION_KIND):
            raise AggregationError(f"{path}: run manifest is incompatible with batch specification")
        if (summary.get("result_scope") != "single_deterministic_batch_not_complete_val18"
                or summary.get("batch_id") != batch_id):
            raise AggregationError(f"{path}: batch summary scope/identity mismatch")
        if manifest.get("fair_eval_sha256") != integrity.get("evaluator_sha256"):
            raise AggregationError(f"{path}: evaluator hash mismatch between records")
        if manifest.get("batch_spec_sha256") != integrity.get("batch_spec_sha256"):
            raise AggregationError(f"{path}: batch spec hash mismatch between records")
        if manifest.get("controls_sha256") != integrity.get("controls_sha256"):
            raise AggregationError(f"{path}: controls hash mismatch between records")
        if controls.get("valid_task_ids") != spec["expected_valid_task_ids"]:
            raise AggregationError(f"{path}: controls denominator mismatch")
        if controls.get("task_ids") != fair.val18_ids():
            raise AggregationError(f"{path}: controls canonical task list mismatch")
        if integrity.get("evaluation_kind") != EVALUATION_KIND:
            raise AggregationError(f"{path}: wrong evaluation kind")
        if (manifest.get("gpus") != integrity.get("gpus")
                or manifest.get("python") != integrity.get("python")
                or manifest.get("test_deps") != integrity.get("test_deps")):
            raise AggregationError(f"{path}: runtime/dependency fingerprint mismatch")
        environment_name = integrity.get("environment_report_path")
        control_environment_name = integrity.get("control_environment_path")
        if environment_name not in names or control_environment_name not in names:
            raise AggregationError(f"{path}: environment reports missing")
        if sha256_bytes(read(environment_name)) != integrity.get("environment_report_sha256"):
            raise AggregationError(f"{path}: comparison environment report hash mismatch")
        if sha256_bytes(read(control_environment_name)) != integrity.get("control_environment_sha256"):
            raise AggregationError(f"{path}: control environment report hash mismatch")
        if controls.get("run_id") != integrity.get("controls_run_id"):
            raise AggregationError(f"{path}: controls run ID mismatch")
        excluded = [row["task_identifier"] for row in controls["rows"] if row["status"] != "valid"]
        if excluded != integrity.get("excluded_task_ids"):
            raise AggregationError(f"{path}: control exclusions mismatch")

        # Recompute canonical scoring artifacts from typed rows and verified controls.
        # Any inconsistent CSV/JSON is rejected even when its outer ZIP hash was updated.
        with tempfile.TemporaryDirectory() as directory:
            regenerated = Path(directory)
            with contextlib.redirect_stdout(io.StringIO()):
                fair.summarize(regenerated, rows, controls,
                               [record["task_identifier"] for record in batch["tasks"]])
            expected_summary_path = regenerated / "summary.json"
            expected_summary = _json(expected_summary_path.read_bytes(), "regenerated summary")
            expected_summary.update({
                "evaluation_kind": EVALUATION_KIND,
                "result_scope": "single_deterministic_batch_not_complete_val18",
                "batch_id": batch_id,
                "batch_records": batch["tasks"],
                "expected_full_valid_tasks": 17,
                "expected_full_sessions": 34,
            })
            fair.write_json(expected_summary_path, expected_summary)
            for artifact in ("comparison.csv", "paired.csv", "summary.csv", "summary.json"):
                if read("run/" + artifact) != (regenerated / artifact).read_bytes():
                    raise AggregationError(f"{path}: scoring artifact inconsistent with typed rows: {artifact}")
        return {
            "path": str(path), "zip_sha256": sha256_file(path), "batch_id": batch_id,
            "run_id": manifest.get("run_id"), "rows": rows, "controls": controls,
            "compatibility": _cross_batch_compatibility(integrity),
        }


def validate_archives(paths: list[Path]) -> dict:
    """Validate the complete six-ZIP set in memory; write nothing."""
    fair.select_candidate("phase2_revert_retry_v2")
    spec = fair.load_batch_spec()
    if len(paths) != 6:
        raise AggregationError(f"Exactly six batch ZIPs are required; received {len(paths)}")
    batches = [validate_archive(path, spec) for path in paths]
    ids = [batch["batch_id"] for batch in batches]
    expected_ids = [batch["batch_id"] for batch in spec["batches"]]
    if len(set(ids)) != 6 or set(ids) != set(expected_ids):
        raise AggregationError(f"Batch IDs must be exactly {expected_ids}; received {ids}")
    batches.sort(key=lambda item: expected_ids.index(item["batch_id"]))
    baseline = batches[0]["compatibility"]
    for batch in batches[1:]:
        if batch["compatibility"] != baseline:
            raise AggregationError(f"Incompatible batch metadata: {batch['batch_id']}")
    rows = [row for batch in batches for row in batch["rows"]]
    expected_sessions = [session for batch in spec["batches"] for session in _expected_sessions(batch)]
    observed = [(row["task_identifier"], row["architecture"]) for row in rows]
    if len(rows) != 34 or observed != expected_sessions or len(set(observed)) != 34:
        raise AggregationError("Aggregate is not the exact ordered set of 17 pairs / 34 sessions")
    if any(row.get("infrastructure_error") for row in rows):
        raise AggregationError("Aggregate contains infrastructure-incomplete sessions")
    return {"spec": spec, "batches": batches, "rows": rows,
            "controls": batches[0]["controls"], "compatibility": baseline}


def aggregate_archives(paths: list[Path], output_dir: Path) -> Path:
    """Validate completely, then atomically publish aggregate machine-readable results."""
    validated = validate_archives(paths)
    output_dir = Path(output_dir)
    if output_dir.exists():
        raise AggregationError(f"Refusing to overwrite existing output: {output_dir}")
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=output_dir.name + ".tmp-", dir=output_dir.parent))
    try:
        fair.summarize(staging, validated["rows"], validated["controls"],
                       validated["spec"]["expected_valid_task_ids"])
        summary_path = staging / "summary.json"
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        summary.update({
            "evaluation_kind": EVALUATION_KIND,
            "result_scope": "complete_17_task_deterministic_batched_research_evaluation",
            "is_uninterrupted_official_val18_run": False,
            "expected_task_pairs": 17,
            "expected_arm_task_sessions": 34,
            "batches": [{key: batch[key] for key in ("batch_id", "run_id", "path", "zip_sha256")}
                        for batch in validated["batches"]],
        })
        fair.write_json(summary_path, summary)
        files = sorted(path for path in staging.rglob("*") if path.is_file())
        fair.write_json(staging / "aggregate_integrity.json", {
            "schema_version": 1,
            "evaluation_kind": EVALUATION_KIND,
            "complete": True,
            "task_pairs": 17,
            "arm_task_sessions": 34,
            "compatibility": validated["compatibility"],
            "source_batches": summary["batches"],
            "artifacts": [fair.file_record(path, staging) for path in files],
        })
        staging.replace(output_dir)
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    return output_dir


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("archives", nargs=6, type=Path)
    args = parser.parse_args(argv)
    output = aggregate_archives(args.archives, args.output)
    print(f"Validated and wrote deterministic batched research result: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
