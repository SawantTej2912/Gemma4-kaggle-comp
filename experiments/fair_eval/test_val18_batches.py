#!/usr/bin/env python3
"""Local tests for deterministic val18 batching and strict offline aggregation."""

from __future__ import annotations

import hashlib
import importlib.util
import inspect
import io
import json
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVALUATOR = ROOT / "experiments" / "fair_eval" / "fair_eval_batched_v1.py"
AGGREGATOR = ROOT / "experiments" / "fair_eval" / "aggregate_val18_batches.py"
SPEC = ROOT / "experiments" / "fair_eval" / "val18_batches_v1.json"
FROZEN = ROOT / "experiments" / "fair_eval" / "fair_eval.py"
OBSERVABLE = ROOT / "experiments" / "fair_eval" / "fair_eval_observable_v1.py"
FROZEN_SHA256 = "d8d3b40b8b207d16adc725abc8ce60a5ea4ace335cdceb93d75810435f6ee7f9"
OBSERVABLE_SHA256 = "9a1f62b23182eabb6bfad8838cda5af82b1878ac490b3bfcbc1ce3d43100a926"
PACKAGE_HASHES = {
    "phase2_fast_v3": {
        "agent.yaml": "c99e5076132fbb985fb05bbb2ec664ebc8356884ec68b61e9aa74bc2c09980a8",
        "eval_config.yaml": "ecb9824bfd11b29db6806227ccf425d6d8f4b453febf822ad42f77c139f3df9c",
        "configs/sampling.yaml": "61014f0fddb6e3977d56163f8df107be93f4274085c01137d63aac85718c01a7",
        "prompts/system.md": "e6727a2fed677ae8725355debb12ffa2a6ed22fc08507621fef8a5f1c49dcb98",
    },
    "phase2_revert_retry_v2": {
        "agent.yaml": "e2954b8c22de0f97689fcffe53b796c7c87c59e3c27b1d4ca557d94d65b2dae4",
        "eval_config.yaml": "0850f8e3eaeae6f6eb396f5b972426dd977f95eaaf0ec68b5118b88b5986314e",
        "configs/sampling.yaml": "46bf60ad4f972b3bc95f0655d024ed80aab7b3d7f2f659fd02099c2fe679ac38",
        "prompts/system.md": "16685f01a2479950b9ef39dfaaefc481ebd22a3fc7dd3022a93706090c6d444f",
    },
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path: Path, name: str):
    module_spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(module_spec)
    assert module_spec.loader is not None
    module_spec.loader.exec_module(module)
    return module


fair = load(EVALUATOR, "fair_eval_batched_tests")
aggregate = load(AGGREGATOR, "aggregate_val18_batches_tests")
observable = load(OBSERVABLE, "fair_eval_observable_batch_parity_tests")
fair.select_candidate("phase2_revert_retry_v2")


def synthetic_row(record: dict, arm: str, position: int) -> dict:
    index = record["global_valid_index"]
    # Deliberately asymmetric deterministic outcomes for score-parity tests.
    resolved = (index % 3 == 0) if arm == fair.REFERENCE else (index % 4 == 0)
    return {
        "task_identifier": record["task_identifier"], "architecture": arm,
        "task_index": index, "global_valid_index": index,
        "canonical_val18_index": record["canonical_val18_index"],
        "batch_id": None, "order_position": position,
        "status": "resolved" if resolved else "failed", "resolved": resolved,
        "test_exit_code": 0 if resolved else 1, "tool_call_count": 3,
        "hit_tool_call_cap": False, "harness_duration_seconds": 1.0,
        "wall_seconds": 1.1, "timed_out": False, "patch_bytes": 12,
        "empty_patch": False, "changed_files": ["fastapi/a.py"],
        "scratch_like_files": [], "files_outside_library": [],
        "test_files_touched": [], "tool_records_found": 1,
        "self_check_observed": True, "submit_patch_observed": True,
        "suspicious_access_markers": [], "infrastructure_error": False,
        "error": None, "retry_triggered_observed": False,
        "retry_snapshot_observed": False, "retry_edit1_success_observed": False,
        "retry_eligible_observed": False, "retry_protocol_valid": True,
        "malformed_edit_calls": 0, "repeated_identical_tool_calls": 0,
        "submit_patch_count": 1, "test_failed_text_with_zero_exit": 0,
        "pytest_xfailed_reported": 0, "pytest_xpassed_reported": 0,
    }


class SyntheticEvidence:
    def __init__(self, root: Path):
        self.root = root
        self.spec = fair.load_batch_spec()
        self.controls = {
            "task_set": "val18", "run_id": "verified-controls-run",
            "task_ids": fair.val18_ids(),
            "valid_task_ids": self.spec["expected_valid_task_ids"],
            "rows": [
                {"task_identifier": task, "status": "valid"}
                for task in self.spec["expected_valid_task_ids"]
            ] + [{"task_identifier": "fastapi_15785", "status": "env_invalid_gold_failed"}],
        }

    def make(self, batch: dict) -> Path:
        build = self.root / (batch["batch_id"] + "_build")
        run = build / "run"
        run.mkdir(parents=True)
        rows = []
        expected = []
        for record in batch["tasks"]:
            first = record["first_arm"]
            second = fair.CANDIDATE if first == fair.REFERENCE else fair.REFERENCE
            for position, arm in enumerate((first, second)):
                row = synthetic_row(record, arm, position)
                row["batch_id"] = batch["batch_id"]
                rows.append(row)
                expected.append((record["task_identifier"], arm))
                arm_dir = run / arm
                arm_dir.mkdir(exist_ok=True)
                stem = arm_dir / record["task_identifier"]
                artifacts = []
                for suffix, payload in (("raw.patch", b"synthetic patch\n"),
                    ("test.log", b"synthetic tests\n"),
                    ("result.json", b"{}\n"),
                    ("tool_records.json", b"[]\n"),
                ):
                    path = Path(str(stem) + "." + suffix)
                    path.write_bytes(payload)
                    artifacts.append(fair.file_record(path, run))
                fair.write_json(Path(str(stem) + ".artifact_manifest.json"), {
                    "schema_version": 1, "task_identifier": record["task_identifier"],
                    "architecture": arm, "status": row["status"],
                    "resolved": row["resolved"], "artifacts": artifacts,
                })

        fair.write_json(run / "batch_rows.json", rows)
        fair.write_csv(run / "results_incremental.csv", rows)
        fair.write_incremental_manifest(run, rows)
        fair.write_json(run / "batch_completion.json", {
            "schema_version": 1, "evaluation_kind": aggregate.EVALUATION_KIND,
            "batch_id": batch["batch_id"], "expected_order": expected,
            "observed_order": expected, "expected_sessions": len(rows),
            "observed_sessions": len(rows), "infrastructure_error_sessions": 0,
            "complete": True,
        })
        events = []
        for task_id, arm in expected:
            events.extend(({"event": "task_arm_started", "task_identifier": task_id, "architecture": arm},
                {"event": "task_arm_completed", "task_identifier": task_id, "architecture": arm},
            ))
        (run / "progress.jsonl").write_text("".join(json.dumps(event) + "\n" for event in events), encoding="utf-8")
        fair.write_json(run / "run_state.json", {
            "state": "complete", "completed": [
                {"task_identifier": task, "architecture": arm} for task, arm in expected
            ],
        })
        fair.write_json(run / "manifest.json", {
            "run_id": "synthetic_" + batch["batch_id"], "task_set": "val18",
            "task_ids": fair.val18_ids(),
            "scored_task_ids": [r["task_identifier"] for r in batch["tasks"]],
            "expected_full_valid_task_ids": self.spec["expected_valid_task_ids"],
            "evaluation_kind": aggregate.EVALUATION_KIND, "batch_id": batch["batch_id"],
            "batch_records": batch["tasks"], "controls_sha256": "controls-hash",
            "batch_spec_sha256": "spec-hash", "fair_eval_sha256": "evaluator-hash",
            "gpus": 4, "python": "3.13 synthetic",
            "test_deps": {
                "wheels_merged": f"/kaggle/working/{batch['batch_id']}/shared/wheels_merged",
                "testdeps_site": f"/kaggle/working/{batch['batch_id']}/shared/site-packages-testdeps",
                "selected_wheels": {"helper.whl": "wheel-hash"},
                "pip_returncode": 0,
                "site_entries": ["helper", "helper.dist-info"],
            },
        })
        with redirect_stdout(io.StringIO()):
            fair.summarize(run, rows, self.controls,
                           [record["task_identifier"] for record in batch["tasks"]])
        summary = json.loads((run / "summary.json").read_text())
        summary.update({
            "evaluation_kind": aggregate.EVALUATION_KIND,
            "result_scope": "single_deterministic_batch_not_complete_val18",
            "batch_id": batch["batch_id"], "batch_records": batch["tasks"],
            "expected_full_valid_tasks": 17, "expected_full_sessions": 34,
        })
        fair.write_json(run / "summary.json", summary)

        control_path = build / "controls.json"
        smoke_path = build / "smoke.json"
        environment_path = build / "environment.json"
        control_environment_path = build / "control_environment.json"
        fair.write_json(control_path, self.controls)
        fair.write_json(smoke_path, {"synthetic": "preserved smoke prerequisite"})
        fair.write_json(environment_path, {"gpus": 4, "python": "3.13 synthetic"})
        fair.write_json(control_environment_path, {"verified": "control environment"})
        sources = {"run/" + str(path.relative_to(run)): path
                   for path in run.rglob("*") if path.is_file()}
        sources.update({"controls/controls.json": control_path,
                        "prerequisite/smoke5_summary.json": smoke_path,
                        "environment/comparison_env_report.json": environment_path,
                        "environment/control_env_report.json": control_environment_path})
        manifest = json.loads((run / "manifest.json").read_text())
        compatibility = {
            "evaluation_kind": aggregate.EVALUATION_KIND,
            "evaluator_sha256": "evaluator-hash", "batch_spec_sha256": "spec-hash",
            "controls_sha256": sha256(control_path), "smoke_summary_sha256": sha256(smoke_path),
            "dependency_manifest_sha256": "dependency-hash",
            "candidate": fair.CANDIDATE, "reference": fair.REFERENCE,
            "model": fair.DECLARED_MODEL,
            "eval_limits": {"max_time_minutes": 6.0, "max_turns": 40},
            "package_hashes": PACKAGE_HASHES,
            "gpus": 4, "python": "3.13 synthetic",
            "test_deps": manifest["test_deps"],
            "environment_report_sha256": sha256(environment_path),
            "control_environment_sha256": sha256(control_environment_path),
            "controls_run_id": "verified-controls-run",
            "excluded_task_ids": ["fastapi_15785"],
        }
        # Match the synthetic manifest to the integrity record.
        manifest["controls_sha256"] = compatibility["controls_sha256"]
        fair.write_json(run / "manifest.json", manifest)
        sources["run/manifest.json"] = run / "manifest.json"
        integrity = {
            "schema_version": 1, "batch_id": batch["batch_id"],
            "run_id": manifest["run_id"], **compatibility,
            "controls_archive_path": "controls/controls.json",
            "smoke_summary_path": "prerequisite/smoke5_summary.json",
            "environment_report_path": "environment/comparison_env_report.json",
            "control_environment_path": "environment/control_env_report.json",
            "artifacts": [
                {"path": name, "bytes": path.stat().st_size, "sha256": sha256(path)}
                for name, path in sorted(sources.items())
            ],
        }
        zip_path = self.root / (batch["batch_id"] + ".zip")
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for name, path in sources.items():
                archive.write(path, name)
            archive.writestr("batch_integrity.json", json.dumps(integrity))
        return zip_path

    def all(self) -> list[Path]:
        return [self.make(batch) for batch in self.spec["batches"]]


def rewrite_zip(path: Path, mutate) -> None:
    with zipfile.ZipFile(path) as source:
        members = {name: source.read(name) for name in source.namelist()}
    mutate(members)
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as target:
        for name, data in members.items():
            target.writestr(name, data)


class BatchFrameworkTests(unittest.TestCase):
    def test_partition_and_global_order_are_canonical(self):
        spec = fair.load_batch_spec()
        self.assertEqual([len(batch["tasks"]) for batch in spec["batches"]], [3, 3, 3, 3, 3, 2])
        records = [record for batch in spec["batches"] for record in batch["tasks"]]
        self.assertEqual([r["global_valid_index"] for r in records], list(range(17)))
        self.assertEqual([r["task_identifier"] for r in records], spec["expected_valid_task_ids"])
        canonical = fair.val18_ids()
        self.assertEqual([canonical[r["canonical_val18_index"]] for r in records],
                         spec["expected_valid_task_ids"])
        for record in records:
            expected = fair.REFERENCE if record["global_valid_index"] % 2 == 0 else fair.CANDIDATE
            self.assertEqual(record["first_arm"], expected)

    def test_resolve_batch_rejects_changed_controls_denominator(self):
        with self.assertRaises(fair.EvalError):
            fair.resolve_batch("batch_01", fair.val18_ids(), fair.load_batch_spec()["expected_valid_task_ids"][:-1])

    def test_frozen_sources_and_architecture_packages_are_unchanged(self):
        self.assertEqual(sha256(FROZEN), FROZEN_SHA256)
        self.assertEqual(sha256(OBSERVABLE), OBSERVABLE_SHA256)
        for package, files in PACKAGE_HASHES.items():
            for relative, expected in files.items():
                self.assertEqual(sha256(ROOT / "kaggle_submissions" / package / relative), expected)

    def test_no_watchdog_timeout_retry_or_process_isolation_added(self):
        source = EVALUATOR.read_text(encoding="utf-8")
        self.assertNotIn("asyncio.wait_for", source)
        self.assertNotIn("multiprocessing.Process", source)
        self.assertNotIn("process-level watchdog", source)

    def test_scoring_function_is_identical_to_observable_base(self):
        self.assertEqual(inspect.getsource(fair.summarize), inspect.getsource(observable.summarize))

    def test_model_sandbox_artifact_and_environment_functions_match_observable_base(self):
        for name in ("stage_env", "prepare_test_deps", "install_dependency_hook", "check_packages",
            "run_one", "detect_retry_behavior", "persist_completed_row",
        ):
            self.assertEqual(inspect.getsource(getattr(fair, name)),
                             inspect.getsource(getattr(observable, name)), name)
        self.assertEqual(fair.DECLARED_MODEL, observable.DECLARED_MODEL)
        self.assertEqual(fair.ENV_VARS, observable.ENV_VARS)
        self.assertEqual(fair.SHIPPED_FILES, observable.SHIPPED_FILES)

    def test_six_batch_cli_contract_is_pinned_without_notebooks(self):
        spec = fair.load_batch_spec()
        self.assertEqual([batch["batch_id"] for batch in spec["batches"]],
                         [f"batch_{index:02d}" for index in range(1, 7)])
        source = EVALUATOR.read_text(encoding="utf-8")
        self.assertIn('compare.add_argument("--batch-id", choices=[f"batch_{index:02d}" '
            'for index in range(1, 7)], required=True)',
            source,
        )
        self.assertIn('batch_spec, batch_records = resolve_batch(args.batch_id, task_ids, full_valid_ids)', source)
        self.assertIn('"batch_spec_sha256": sha256_file(BATCH_SPEC_FILE)', source)
        self.assertIn('"batch_id": args.batch_id, "batch_records": batch_records', source)

    def test_complete_six_archive_aggregation_and_score_parity(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = SyntheticEvidence(Path(tmp))
            archives = fixture.all()
            output = Path(tmp) / "aggregate"
            with redirect_stdout(io.StringIO()):
                aggregate.aggregate_archives(archives, output)
            summary = json.loads((output / "summary.json").read_text())
            self.assertEqual(summary["result_scope"],
                             "complete_17_task_deterministic_batched_research_evaluation")
            self.assertFalse(summary["is_uninterrupted_official_val18_run"])
            self.assertEqual(summary["expected_task_pairs"], 17)
            self.assertEqual(summary["expected_arm_task_sessions"], 34)
            by_arm = {row["architecture"]: row for row in summary["per_architecture"]}
            self.assertEqual(by_arm[fair.REFERENCE]["resolved"], len([i for i in range(17) if i % 3 == 0]))
            self.assertEqual(by_arm[fair.CANDIDATE]["resolved"], len([i for i in range(17) if i % 4 == 0]))
            integrity = json.loads((output / "aggregate_integrity.json").read_text())
            self.assertTrue(integrity["complete"])
            self.assertEqual((integrity["task_pairs"], integrity["arm_task_sessions"]), (17, 34))

    def test_batch_specific_dependency_locations_are_accepted(self):
        with tempfile.TemporaryDirectory() as tmp:
            archives = SyntheticEvidence(Path(tmp)).all()
            validated = aggregate.validate_archives(archives)
            self.assertEqual(len(validated["batches"]), 6)
            self.assertEqual(len(validated["rows"]), 34)
            self.assertNotIn("testdeps_site", validated["compatibility"]["test_deps"])
            self.assertNotIn("wheels_merged", validated["compatibility"]["test_deps"])
            self.assertEqual(validated["compatibility"]["test_deps"]["selected_wheels"],
                {"helper.whl": "wheel-hash"},
            )

    def test_actual_dependency_difference_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            archives = SyntheticEvidence(Path(tmp)).all()

            def change_dependency(members):
                manifest = json.loads(members["run/manifest.json"])
                manifest["test_deps"]["selected_wheels"]["helper.whl"] = "different-hash"
                manifest_payload = (json.dumps(manifest, indent=2) + "\n").encode()
                members["run/manifest.json"] = manifest_payload

                integrity = json.loads(members["batch_integrity.json"])
                integrity["test_deps"] = manifest["test_deps"]
                record = next(item for item in integrity["artifacts"]
                    if item["path"] == "run/manifest.json"
                )
                record.update(bytes=len(manifest_payload),
                    sha256=hashlib.sha256(manifest_payload).hexdigest(),
                )
                members["batch_integrity.json"] = json.dumps(integrity).encode()

            rewrite_zip(archives[-1], change_dependency)
            with self.assertRaises(aggregate.AggregationError):
                aggregate.validate_archives(archives)

    def test_incomplete_archive_set_is_rejected_without_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = SyntheticEvidence(Path(tmp))
            archives = fixture.all()[:-1]
            output = Path(tmp) / "aggregate"
            with self.assertRaises(aggregate.AggregationError):
                aggregate.aggregate_archives(archives, output)
            self.assertFalse(output.exists())

    def test_duplicate_batch_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            archives = SyntheticEvidence(Path(tmp)).all()
            archives[-1] = archives[0]
            with self.assertRaises(aggregate.AggregationError):
                aggregate.validate_archives(archives)

    def test_corrupted_outer_manifest_hash_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            archives = SyntheticEvidence(Path(tmp)).all()
            rewrite_zip(archives[0], lambda members: members.__setitem__("run/manifest.json", members["run/manifest.json"] + b" "))
            with self.assertRaises(aggregate.AggregationError):
                aggregate.validate_archives(archives)

    def test_missing_raw_evidence_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            archives = SyntheticEvidence(Path(tmp)).all()
            def remove_raw(members):
                name = next(name for name in members if name.endswith(".raw.patch"))
                members.pop(name)
                integrity = json.loads(members["batch_integrity.json"])
                integrity["artifacts"] = [r for r in integrity["artifacts"] if r["path"] != name]
                members["batch_integrity.json"] = json.dumps(integrity).encode()
            rewrite_zip(archives[0], remove_raw)
            with self.assertRaises(aggregate.AggregationError):
                aggregate.validate_archives(archives)

    def test_reordered_session_rows_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            archives = SyntheticEvidence(Path(tmp)).all()
            def reorder(members):
                rows = json.loads(members["run/batch_rows.json"])
                rows[0], rows[1] = rows[1], rows[0]
                payload = (json.dumps(rows) + "\n").encode()
                members["run/batch_rows.json"] = payload
                integrity = json.loads(members["batch_integrity.json"])
                item = next(r for r in integrity["artifacts"] if r["path"] == "run/batch_rows.json")
                item.update(bytes=len(payload), sha256=hashlib.sha256(payload).hexdigest())
                members["batch_integrity.json"] = json.dumps(integrity).encode()
            rewrite_zip(archives[0], reorder)
            with self.assertRaises(aggregate.AggregationError):
                aggregate.validate_archives(archives)

    def test_duplicate_task_arm_session_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            archives = SyntheticEvidence(Path(tmp)).all()

            def duplicate_session(members):
                rows = json.loads(members["run/batch_rows.json"])
                rows[1] = rows[0]
                payload = (json.dumps(rows) + "\n").encode()
                members["run/batch_rows.json"] = payload
                integrity = json.loads(members["batch_integrity.json"])
                item = next(r for r in integrity["artifacts"] if r["path"] == "run/batch_rows.json")
                item.update(bytes=len(payload), sha256=hashlib.sha256(payload).hexdigest())
                members["batch_integrity.json"] = json.dumps(integrity).encode()

            rewrite_zip(archives[0], duplicate_session)
            with self.assertRaises(aggregate.AggregationError):
                aggregate.validate_archives(archives)

    def test_missing_task_arm_session_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            archives = SyntheticEvidence(Path(tmp)).all()

            def remove_session(members):
                rows = json.loads(members["run/batch_rows.json"])
                rows.pop()
                payload = (json.dumps(rows) + "\n").encode()
                members["run/batch_rows.json"] = payload
                integrity = json.loads(members["batch_integrity.json"])
                item = next(r for r in integrity["artifacts"] if r["path"] == "run/batch_rows.json")
                item.update(bytes=len(payload), sha256=hashlib.sha256(payload).hexdigest())
                members["batch_integrity.json"] = json.dumps(integrity).encode()

            rewrite_zip(archives[0], remove_session)
            with self.assertRaises(aggregate.AggregationError):
                aggregate.validate_archives(archives)

    def test_scoring_artifact_inconsistent_with_raw_rows_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            archives = SyntheticEvidence(Path(tmp)).all()
            def alter_paired(members):
                payload = members["run/paired.csv"].replace(b"both_pass", b"neither__")
                members["run/paired.csv"] = payload
                integrity = json.loads(members["batch_integrity.json"])
                item = next(r for r in integrity["artifacts"] if r["path"] == "run/paired.csv")
                item.update(bytes=len(payload), sha256=hashlib.sha256(payload).hexdigest())
                members["batch_integrity.json"] = json.dumps(integrity).encode()
            rewrite_zip(archives[0], alter_paired)
            with self.assertRaises(aggregate.AggregationError):
                aggregate.validate_archives(archives)

    def test_incompatible_batch_fingerprint_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            archives = SyntheticEvidence(Path(tmp)).all()
            def incompatible(members):
                integrity = json.loads(members["batch_integrity.json"])
                integrity["model"] = "different-model"
                members["batch_integrity.json"] = json.dumps(integrity).encode()
            rewrite_zip(archives[-1], incompatible)
            with self.assertRaises(aggregate.AggregationError):
                aggregate.validate_archives(archives)

    def test_infrastructure_incomplete_session_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            archives = SyntheticEvidence(Path(tmp)).all()
            def mark_infra(members):
                rows = json.loads(members["run/batch_rows.json"])
                rows[0]["infrastructure_error"] = True
                rows[0]["status"] = "infrastructure_error"
                payload = (json.dumps(rows) + "\n").encode()
                members["run/batch_rows.json"] = payload
                integrity = json.loads(members["batch_integrity.json"])
                item = next(r for r in integrity["artifacts"] if r["path"] == "run/batch_rows.json")
                item.update(bytes=len(payload), sha256=hashlib.sha256(payload).hexdigest())
                members["batch_integrity.json"] = json.dumps(integrity).encode()
            rewrite_zip(archives[0], mark_infra)
            with self.assertRaises(aggregate.AggregationError):
                aggregate.validate_archives(archives)


if __name__ == "__main__":
    unittest.main()
