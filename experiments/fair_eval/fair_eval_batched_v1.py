#!/usr/bin/env python3
""" fair A/B evaluation: phase2_fast_v3 vs a selected candidate.

Stages (each one is started by hand; nothing chains automatically):

  check Static checks only. No harness, GPU, or network. Safe to run locally.
  env Kaggle only. Installs the offline runtime exactly as the canonical team
            dry-run notebook does (CPython 3.13, torch 2.10 cu128, vLLM 0.19.1).
  controls Kaggle only. Gold-patch and empty-patch environment controls for a task set,
            in control-only sandboxes. No model is started.
  compare Kaggle only (L4 x4). Runs both agents on the gold-valid tasks of a task set,
            alternating which agent goes first per task, and writes paired results.

Integrity rules implemented here:
  * No known-answer patch is ever applied to, written into, or shown to an agent sandbox.
    The canonical notebook's AUTO-APPLY block is not reused. Gold patches are read only
    inside run_controls() and passed in memory to the official verification function.
  * The only sandbox start hook copies test-helper packages into the sandbox venv.
  * Raw agent patches and test logs are saved unchanged.
  * Missing metrics are recorded as null, never guessed.

Harness API usage mirrors notebooks/group4_kaggle_5task_dryrun.ipynb (Cells 1-5), which is
the team's executed reference. The harness source is not in this repository.
"""

from __future__ import annotations

import argparse
import ast
import asyncio
import base64
import copy
import csv
import dataclasses
import glob
import hashlib
import importlib
import io
import json
import math
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
import zipfile
from datetime import datetime, timezone
from email.parser import Parser
from pathlib import Path

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

REPO_ROOT = Path(__file__).resolve().parents[2]
REFERENCE = "phase2_fast_v3"
CANDIDATE = "phase2_selfcheck_v1"
ARMS = (REFERENCE, CANDIDATE)
SUPPORTED_CANDIDATES = ("phase2_selfcheck_v1",
    "phase2_revert_retry_v1",
    "phase2_revert_retry_v2",
)
DECLARED_MODEL = "gemma-4-31b-it-qat-w4a16-ct"
EXPECTED_PYTHON = (3, 13)

CANONICAL_NOTEBOOK = REPO_ROOT / "notebooks" / "group4_kaggle_5task_dryrun.ipynb"
VAL18_DOC = REPO_ROOT / "logs" / "experiments" / "val18_task_set.md"
SPLIT_FILE = REPO_ROOT / "data" / "splits" / "local_split.json"
WHEEL_MANIFEST = REPO_ROOT / "experiments" / "fair_eval" / "dependency_bundle" / "manifest.json"
BATCH_SPEC_FILE = REPO_ROOT / "experiments" / "fair_eval" / "val18_batches_v1.json"

DEFAULT_OUTPUT_ROOT = Path("/kaggle/working/fair_eval")
KAGGLE_INPUT = Path("/kaggle/input")

# Shipped agent files (NOTES.md is documentation and is not part of the agent).
SHIPPED_FILES = ("agent.yaml", "eval_config.yaml", "configs/sampling.yaml", "prompts/system.md")
HARNESS_TOOLS = {"run_command", "read_file", "edit_file", "write_file", "get_status", "submit_patch"}

# The four pure-Python test helpers embedded in the canonical notebook (Cell 3a).
EMBEDDED_WHEELS = {
    "asttokens-3.0.2-py3-none-any.whl": "asttokens",
    "dirty_equals-0.11-py3-none-any.whl": "dirty-equals",
    "executing-2.2.1-py2.py3-none-any.whl": "executing",
    "inline_snapshot-0.35.4-py3-none-any.whl": "inline-snapshot",
}

# Integrity scans over shipped agent files.
FORBIDDEN_TOKENS = ("known_good", "FORCE_GOLD", "AUTO-APPLY", "AUTO_APPLY", "_apply_known_good_patch",
    "alias_fix.patch", "may_v1_fix.patch",
)
# Answer-specific hints that earlier team prompts carried for public tasks.
ANSWER_HINT_TOKENS = ("may_v1", "get_validation_alias", "field_alias", "validation_alias",
    "ensure_multipart_is_installed", "_extract_form_body",
)
TASK_ID_RE = re.compile(r"\b(?:fastapi|rich|requests|httpx)_\d+\b")
# Paths an agent has no reason to touch; seen in tool records -> flagged for review.
SUSPICIOUS_ACCESS_MARKERS = ("/kaggle/input", "tasks.jsonl", "known_good", "fair_eval/controls")
LIBRARY_PREFIXES = ("fastapi/", "docs_src/", "rich/", "requests/", "src/requests/", "httpx/")
SCRATCH_RE = re.compile(r"(^|/)(repro|reproduce|scratch|debug|tmp|temp)[^/]*$", re.I)

ENV_VARS = {
    "TRANSFORMERS_NO_TF": "1", "TRANSFORMERS_NO_FLAX": "1",
    "TRANSFORMERS_OFFLINE": "1", "HF_HUB_OFFLINE": "1",
    "VLLM_NO_USAGE_STATS": "1", "VLLM_WORKER_MULTIPROC_METHOD": "spawn",
    "VLLM_ENGINE_READY_TIMEOUT_S": "1200",
    "VLLM_MEMORY_PROFILER_ESTIMATE_CUDAGRAPHS": "1",
    "NCCL_DEBUG": "WARN", "LITELLM_LOCAL_MODEL_COST_MAP": "True",
    "LITELLM_TELEMETRY": "False", "LITELLM_LOG": "WARNING",
    "OPENAI_API_KEY": "EMPTY", "LOCAL_API_KEY": "EMPTY",
    "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True",
    "OTEL_SDK_DISABLED": "true", "OTEL_PYTHON_DISABLED": "true",
}


class EvalError(SystemExit):
    """Stops a stage with a readable message."""


# Observability is deliberately process-local and evaluation-neutral. These
# records never feed the harness, task objects, model, scoring, or control
# selection.
_TELEMETRY_RUN_DIR: Path | None = None
_ACTIVE_SESSION: dict = {}
_RUN_STATE: dict = {}


def select_candidate(name: str) -> None:
    """Select one declared package before package checks or model execution."""
    global CANDIDATE, ARMS
    if name not in SUPPORTED_CANDIDATES:
        raise EvalError(f"Unsupported candidate {name!r}; choose one of {SUPPORTED_CANDIDATES}")
    CANDIDATE = name
    ARMS = (REFERENCE, CANDIDATE)


def configure_unbuffered_output() -> None:
    """Make progress visible promptly when this script is run under nbconvert."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(line_buffering=True, write_through=True)
        except (OSError, ValueError):
            pass


def _telemetry_warning(message: str) -> None:
    """Report telemetry trouble without allowing it to affect evaluation."""
    try:
        print(f"OBSERVABILITY WARNING: {message}", file=sys.stderr, flush=True)
    except Exception:
        pass


def _write_progress_line(path: Path, record: dict) -> None:
    """Append and flush one JSONL record. Kept separate for failure injection tests."""
    with path.open("a", encoding="utf-8", buffering=1) as stream:
        stream.write(json.dumps(record, sort_keys=True, default=str) + "\n")
        stream.flush()


def configure_telemetry(run_dir: Path) -> None:
    """Select the run directory for best-effort progress and atomic state records."""
    global _TELEMETRY_RUN_DIR, _RUN_STATE
    _TELEMETRY_RUN_DIR = Path(run_dir)
    _RUN_STATE = {
        "schema_version": 1,
        "run_id": _TELEMETRY_RUN_DIR.name,
        "state": "initializing",
        "active": None,
        "completed": [],
        "last_event": None,
    }
    emit_progress("telemetry_configured")


def emit_progress(event: str, **fields) -> dict:
    """Best-effort observational event; failures are warned about and swallowed."""
    record = {
        "schema_version": 1,
        "event": event,
        "utc": datetime.now(timezone.utc).isoformat(),
        "monotonic_seconds": round(time.monotonic(), 6),
        "pid": os.getpid(),
        **_ACTIVE_SESSION,
        **fields,
    }
    run_dir = _TELEMETRY_RUN_DIR
    if run_dir is None:
        return record
    try:
        run_dir.mkdir(parents=True, exist_ok=True)
        _write_progress_line(run_dir / "progress.jsonl", record)
    except Exception as exc:
        _telemetry_warning(f"progress.jsonl write failed for {event}: {type(exc).__name__}: {exc}")
    try:
        _RUN_STATE["last_event"] = record
        write_json(run_dir / "run_state.json", _RUN_STATE)
    except Exception as exc:
        _telemetry_warning(f"run_state.json update failed for {event}: {type(exc).__name__}: {exc}")
    return record


def set_active_session(arm: str | None = None, task_id: str | None = None,
                       task_index: int | None = None, order_position: int | None = None) -> None:
    """Set the single sequential task/arm context used only to label telemetry."""
    global _ACTIVE_SESSION
    _ACTIVE_SESSION = {
        key: value for key, value in {
            "architecture": arm, "task_identifier": task_id,
            "task_index": task_index, "order_position": order_position,
        }.items() if value is not None
    }
    if _RUN_STATE:
        _RUN_STATE["active"] = dict(_ACTIVE_SESSION) or None


def mark_completed(row: dict) -> None:
    """Update observational run state after canonical incremental evidence is durable."""
    if not _RUN_STATE:
        return
    _RUN_STATE["completed"].append({
        "task_identifier": row["task_identifier"],
        "architecture": row["architecture"],
        "status": row["status"],
        "resolved": row["resolved"],
    })
    _RUN_STATE["active"] = None
    _RUN_STATE["state"] = "running"


def begin_task_arm(arm: str, task_id: str, task_index: int,
                   order_position: int, total_tasks: int) -> None:
    set_active_session(arm, task_id, task_index, order_position)
    if _RUN_STATE:
        _RUN_STATE["state"] = "running"
    emit_progress("task_arm_started", total_tasks=total_tasks)


def persist_completed_row(run_dir: Path, rows: list[dict], row: dict) -> None:
    """Persist required incremental evidence, then mark the arm-task complete."""
    try:
        write_csv(run_dir / "results_incremental.csv", rows)
        write_incremental_manifest(run_dir, rows)
    except BaseException as exc:
        emit_progress("incremental_evidence_write_failed",
                      error=f"{type(exc).__name__}: {exc}")
        raise
    mark_completed(row)
    emit_progress("task_arm_completed", status=row["status"],
                  resolved=row["resolved"], completed_count=len(rows))
    set_active_session()


def file_record(path: Path, root: Path) -> dict:
    return {
        "path": str(path.relative_to(root)),
        "bytes": path.stat().st_size,
        "sha256": sha256_file(path),
    }


def write_incremental_manifest(run_dir: Path, rows: list[dict]) -> None:
    """Required evidence index for every completed task/arm."""
    csv_path = run_dir / "results_incremental.csv"
    task_manifests = sorted(run_dir.rglob("*.artifact_manifest.json"))
    write_json(run_dir / "incremental_manifest.json", {
        "schema_version": 1,
        "completed_count": len(rows),
        "completed": [
            {
                "task_identifier": row["task_identifier"],
                "architecture": row["architecture"],
                "status": row["status"],
                "resolved": row["resolved"],
            }
            for row in rows
        ],
        "results_incremental": file_record(csv_path, run_dir),
        "task_artifact_manifests": [file_record(path, run_dir) for path in task_manifests],
    })


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------

def utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, default=str) + "\n", encoding="utf-8")
    tmp.replace(path)


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields: list[str] = []
    for row in rows:
        for key in row:
            if key not in fields:
                fields.append(key)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: (json.dumps(v) if isinstance(v, (list, dict)) else v) for k, v in row.items()})
    tmp.replace(path)


def set_env() -> None:
    for key, value in ENV_VARS.items():
        os.environ[key] = value
    os.environ.pop("FORCE_GOLD", None)


def require_python() -> None:
    if sys.version_info[:2] != EXPECTED_PYTHON:
        raise EvalError(f"CPython {EXPECTED_PYTHON[0]}.{EXPECTED_PYTHON[1]} required; found {sys.version}")
    if platform.system() != "Linux" or platform.machine().lower() not in {"x86_64", "amd64"}:
        raise EvalError(f"Linux x86_64 required; found {platform.system()} {platform.machine()}")


def find_input(*candidates: str, marker: str | None = None) -> Path | None:
    """Same lookup as the canonical notebook's _find_input, but returns None when missing."""
    for candidate in candidates:
        path = Path(candidate)
        if path.is_dir() and (marker is None or (path / marker).exists()):
            return path
    if KAGGLE_INPUT.is_dir():
        name = Path(candidates[0]).name
        for path in sorted(KAGGLE_INPUT.rglob(name)):
            if path.is_dir() and (marker is None or (path / marker).exists()):
                return path
    return None


def need(path: Path | None, message: str) -> Path:
    if path is None or not Path(path).exists():
        raise EvalError(message)
    return Path(path)


def notebook_cells() -> list[str]:
    """Source of the canonical notebook's code cells (read as text, never executed)."""
    nb = json.loads(need(CANONICAL_NOTEBOOK, f"Missing {CANONICAL_NOTEBOOK}").read_text(encoding="utf-8"))
    return ["".join(cell.get("source", "")) for cell in nb["cells"] if cell.get("cell_type") == "code"]


def copy_shipped(src: Path, dest: Path) -> Path:
    """Copy only the files that would ship in the Kaggle zip."""
    for rel in SHIPPED_FILES:
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src / rel, target)
    return dest


def literal_assignment(source: str, name: str):
    """Read `name = <literal>` from Python source with ast. The source is never executed."""
    tree = ast.parse(source)
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return ast.literal_eval(node.value)
    return None


# ---------------------------------------------------------------------------
# Task sets (exact repository-defined IDs only)
# ---------------------------------------------------------------------------

def smoke5_ids() -> list[str]:
    """TASK_IDS from Cell 1 of the canonical dry-run notebook."""
    for source in notebook_cells():
        if "TASK_IDS" in source and "SUBMISSION" in source:
            ids = literal_assignment(source, "TASK_IDS")
            if ids:
                return list(ids)
    raise EvalError("TASK_IDS not found in the canonical notebook Cell 1")


def val18_ids() -> list[str]:
    """The 'Tasks' table of logs/experiments/val18_task_set.md."""
    text = need(VAL18_DOC, f"Missing {VAL18_DOC}").read_text(encoding="utf-8")
    prefixes = {"FastAPI": "fastapi", "Rich": "rich"}
    ids: list[str] = []
    seen_rows = set()
    for line in text.splitlines():
        match = re.match(r"\|\s*(FastAPI|Rich)\s*\((\d+)\)\s*\|(.+)\|\s*$", line)
        if not match or match.group(1) in seen_rows:
            continue
        seen_rows.add(match.group(1))
        numbers = re.findall(r"\d+", re.sub(r"\([^)]*\)", "", match.group(3)))
        if len(numbers) != int(match.group(2)):
            raise EvalError(f"val18 row {match.group(1)} lists {len(numbers)} tasks, header says {match.group(2)}")
        ids += [f"{prefixes[match.group(1)]}_{n}" for n in numbers]
    if len(ids) != 18 or len(set(ids)) != 18:
        raise EvalError(f"Expected 18 unique val18 tasks, parsed {len(ids)}")
    return ids


def val32_ids() -> list[str]:
    split = json.loads(need(SPLIT_FILE, f"Missing {SPLIT_FILE}").read_text(encoding="utf-8"))
    ids = list(split["val_ids"])
    if len(ids) != 32 or len(set(ids)) != 32:
        raise EvalError(f"Expected 32 unique val_ids, found {len(ids)}")
    return ids


TASK_SETS = {"smoke5": smoke5_ids, "val18": val18_ids, "val32": val32_ids}


def resolve_task_set(name: str) -> list[str]:
    ids = TASK_SETS[name]()
    val = set(val32_ids())
    outside = [t for t in ids if t not in val]
    if outside:
        raise EvalError(f"{name} has tasks outside the repository val split: {outside}")
    return ids


def load_batch_spec() -> dict:
    spec = json.loads(need(BATCH_SPEC_FILE, f"Missing {BATCH_SPEC_FILE}").read_text(encoding="utf-8"))
    if spec.get("schema_version") != 1:
        raise EvalError("Unsupported val18 batch specification")
    batches = spec.get("batches", [])
    if [len(batch.get("tasks", [])) for batch in batches] != [3, 3, 3, 3, 3, 2]:
        raise EvalError("val18 batch sizes must be exactly 3,3,3,3,3,2")
    records = [record for batch in batches for record in batch["tasks"]]
    valid_ids = spec.get("expected_valid_task_ids", [])
    if [record.get("task_identifier") for record in records] != valid_ids:
        raise EvalError("Batch task order does not match expected valid task order")
    if [record.get("global_valid_index") for record in records] != list(range(17)):
        raise EvalError("Batch global valid indices must be exactly 0..16")
    if len(set(valid_ids)) != 17:
        raise EvalError("Batch specification must contain 17 unique valid tasks")
    for record in records:
        expected = REFERENCE if record["global_valid_index"] % 2 == 0 else CANDIDATE
        if record.get("first_arm") != expected:
            raise EvalError(f"Wrong first arm for {record['task_identifier']}: {record.get('first_arm')}")
    return spec


def resolve_batch(batch_id: str, task_ids: list[str], valid_ids: list[str]) -> tuple[dict, list[dict]]:
    if task_ids != val18_ids():
        raise EvalError("Deterministic batches are defined only for the canonical val18 task list")
    spec = load_batch_spec()
    if spec["reference"] != REFERENCE or spec["candidate"] != CANDIDATE:
        raise EvalError("Batch specification architecture names do not match the selected comparison")
    if spec["expected_valid_task_ids"] != valid_ids:
        raise EvalError("Verified controls do not match the canonical 17-task batch denominator")
    canonical_positions = {task_id: index for index, task_id in enumerate(task_ids)}
    for record in (item for batch in spec["batches"] for item in batch["tasks"]):
        if canonical_positions[record["task_identifier"]] != record["canonical_val18_index"]:
            raise EvalError(f"Canonical val18 index mismatch for {record['task_identifier']}")
    matches = [batch for batch in spec["batches"] if batch["batch_id"] == batch_id]
    if len(matches) != 1:
        raise EvalError(f"Unknown or duplicate batch ID {batch_id!r}")
    return spec, matches[0]["tasks"]


# ---------------------------------------------------------------------------
# Embedded support wheels (verified against the bundle manifest)
# ---------------------------------------------------------------------------

def wheel_metadata(data: bytes):
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        names = [n for n in archive.namelist() if n.endswith(".dist-info/METADATA")]
        if len(names) != 1:
            raise EvalError(f"expected one METADATA, found {len(names)}")
        return Parser().parsestr(archive.read(names[0]).decode("utf-8"))


def load_embedded_wheels() -> dict[str, bytes]:
    """Decode only EMBEDDED_TEST_DEP_WHEELS from the canonical notebook and verify each wheel.

    Only that one dict literal is read (via ast). No other cell content, including the
    notebook's known-good patch blobs, is decoded or used.
    """
    source = next((s for s in notebook_cells() if "EMBEDDED_TEST_DEP_WHEELS = {" in s), None)
    if source is None:
        raise EvalError("EMBEDDED_TEST_DEP_WHEELS not found in the canonical notebook")
    embedded = literal_assignment(source, "EMBEDDED_TEST_DEP_WHEELS")
    manifest = {p["wheel"]: p for p in json.loads(WHEEL_MANIFEST.read_text(encoding="utf-8"))["packages"]}
    if set(embedded) != set(EMBEDDED_WHEELS):
        raise EvalError(f"Embedded wheel set changed: {sorted(embedded)}")
    wheels = {}
    for name, blob in embedded.items():
        data = base64.b64decode(blob if isinstance(blob, str) else "".join(blob))
        expected = manifest.get(name, {}).get("sha256")
        actual = sha256_bytes(data)
        if not expected or actual != expected:
            raise EvalError(f"{name}: SHA-256 {actual} does not match manifest {expected}")
        meta = wheel_metadata(data)
        project = re.sub(r"[-_.]+", "-", meta["Name"]).lower()
        if project != EMBEDDED_WHEELS[name] or meta["Version"] != manifest[name]["version"]:
            raise EvalError(f"{name}: METADATA {meta['Name']} {meta['Version']} does not match manifest")
        wheels[name] = data
    return wheels


# ---------------------------------------------------------------------------
# Agent package checks
# ---------------------------------------------------------------------------

def load_yaml_with_includes(path: Path):
    import yaml

    class IncludeLoader(yaml.SafeLoader):
        pass

    def include(loader, node):
        target = loader.base_path / loader.construct_scalar(node)
        if target.suffix in (".yaml", ".yml"):
            return load_yaml_with_includes(target)
        return target.read_text(encoding="utf-8")

    IncludeLoader.add_constructor("!include", include)
    loader = IncludeLoader(Path(path).read_text(encoding="utf-8"))
    loader.base_path = Path(path).parent
    try:
        return loader.get_single_data()
    finally:
        loader.dispose()


def strip_comments(text: str) -> list[str]:
    return [line for line in text.splitlines() if line.strip() and not line.lstrip().startswith("#")]


def check_packages(agent_dirs: dict[str, Path]) -> dict:
    """Fail unless both arms differ only in `name` and `instruction` and carry no known answers."""
    report = {"files": {}, "warnings": []}
    for arm, folder in agent_dirs.items():
        for rel in SHIPPED_FILES:
            if not (folder / rel).is_file():
                raise EvalError(f"{arm} is missing {rel}")
        report["files"][arm] = {
            str(p.relative_to(folder)): sha256_file(p) for p in sorted(folder.rglob("*")) if p.is_file()
        }
        shipped_text = "\n".join((folder / rel).read_text(encoding="utf-8") for rel in SHIPPED_FILES)
        hits = [t for t in FORBIDDEN_TOKENS + ANSWER_HINT_TOKENS if t in shipped_text]
        hits += sorted(set(TASK_ID_RE.findall(shipped_text)))
        if hits:
            raise EvalError(f"{arm}: known-answer or task-specific tokens in shipped files: {hits}")
        extra = [p for p in folder.rglob("*") if p.is_file()
                 and str(p.relative_to(folder)) not in SHIPPED_FILES and p.name != "NOTES.md"]
        if extra:
            raise EvalError(f"{arm}: unexpected files would ship: {[str(p) for p in extra]}")

    ref, cand = agent_dirs[REFERENCE], agent_dirs[CANDIDATE]
    try:
        import yaml # noqa: F401
        have_yaml = True
    except ImportError:
        have_yaml = False

    if have_yaml:
        cfg = {arm: load_yaml_with_includes(d / "agent.yaml") for arm, d in agent_dirs.items()}
        a, b = copy.deepcopy(cfg[REFERENCE]), copy.deepcopy(cfg[CANDIDATE])
        prompt_a, prompt_b = a.pop("instruction"), b.pop("instruction")
        a.pop("name"), b.pop("name")
        if a != b:
            raise EvalError("Agent configs differ outside name/instruction")
        if prompt_a == prompt_b:
            raise EvalError("Candidate prompt is identical to reference")
        if cfg[REFERENCE]["model"] != DECLARED_MODEL:
            raise EvalError(f"Unexpected model {cfg[REFERENCE]['model']}")
        tools = set(cfg[REFERENCE].get("tools", []))
        if not tools <= HARNESS_TOOLS:
            raise EvalError(f"Unexpected tools {sorted(tools - HARNESS_TOOLS)}")
        evals = {arm: yaml.safe_load((d / "eval_config.yaml").read_text()) for arm, d in agent_dirs.items()}
        if evals[REFERENCE] != evals[CANDIDATE]:
            raise EvalError("eval_config.yaml differs")
        report["eval_config"] = evals[REFERENCE].get("evaluation", evals[REFERENCE])
        report["config_check"] = "yaml_resolved"
    else:
        # Local fallback without PyYAML: compare non-comment lines.
        agent_a = [l for l in strip_comments((ref / "agent.yaml").read_text()) if not l.startswith("name:")]
        agent_b = [l for l in strip_comments((cand / "agent.yaml").read_text()) if not l.startswith("name:")]
        for rel, left, right in (("agent.yaml", agent_a, agent_b),
            ("eval_config.yaml", strip_comments((ref / "eval_config.yaml").read_text()),
             strip_comments((cand / "eval_config.yaml").read_text())),
            ("configs/sampling.yaml", strip_comments((ref / "configs/sampling.yaml").read_text()),
             strip_comments((cand / "configs/sampling.yaml").read_text())),
        ):
            if left != right:
                raise EvalError(f"{rel} differs between arms (comment-stripped)")
        report["config_check"] = "text_fallback_without_pyyaml"
        report["warnings"].append("PyYAML unavailable: !include resolution not exercised")

    prompt_ref = (ref / "prompts/system.md").read_text(encoding="utf-8").splitlines()
    prompt_cand = (cand / "prompts/system.md").read_text(encoding="utf-8").splitlines()
    report["prompt_lines"] = {"reference": len(prompt_ref), "candidate": len(prompt_cand),
                              "reference_lines_missing_from_candidate":
                                  [l for l in prompt_ref if l not in prompt_cand]}
    return report


# ---------------------------------------------------------------------------
# Stage: env (mirrors canonical Cell "Cell 1 — offline env + wheelhouse install")
# ---------------------------------------------------------------------------

def pip_install(wheel: Path, check: bool) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-deps", "--force-reinstall", str(wheel)],
        capture_output=True, text=True, check=check,
    )


def plus_cuda_name(path: Path, version: str) -> Path:
    """Kaggle strips '+' from local versions (2.10.0+cu128 -> 2.10.0cu128); restore it in /tmp."""
    name = path.name.replace(f"{version}cu128", f"{version}+cu128").replace(f"{version}Cu128", f"{version}+cu128")
    if "cu128" in path.name and "+cu128" not in name:
        name = path.name.replace("cu128", "+cu128")
    fixed = Path("/tmp") / name
    if fixed.exists() or fixed.is_symlink():
        fixed.unlink()
    try:
        os.symlink(path, fixed)
    except OSError:
        shutil.copyfile(path, fixed)
    return fixed


def pick_wheel(prefix: str, version: str, message: str) -> Path:
    cands = []
    for wheel in KAGGLE_INPUT.rglob("*.whl"):
        n = wheel.name.lower().replace("+", "")
        if n.startswith(f"{prefix}-{version}") and "cu128" in n:
            cands.append(wheel)
    preferred = [w for w in cands if "cp313" in w.name.lower()]
    chosen = sorted(preferred or cands)
    if not chosen:
        raise EvalError(message)
    return chosen[0]


def stage_env(args) -> None:
    require_python()
    set_env()
    out = args.output_root / "env"
    out.mkdir(parents=True, exist_ok=True)
    wheelhouse = need(find_input("/kaggle/input/datasets/metric/gemma-4-developer-agent-wheelhouse",
                                 "/kaggle/input/gemma-4-developer-agent-wheelhouse"),
                      "Attach the official Gemma 4 Developer Agent Wheelhouse dataset.")

    for pattern in ("/usr/local/lib/python*/dist-packages/*cutlass*.pth",
                    "/usr/local/lib/python*/site-packages/*cutlass*.pth"):
        for pth in glob.glob(pattern):
            try:
                os.unlink(pth)
            except OSError:
                pass

    py_tag = f"cp{sys.version_info.major}{sys.version_info.minor}"
    staging = Path("/tmp/wheelhouse")
    shutil.rmtree(staging, ignore_errors=True)
    staging.mkdir(parents=True)
    kept, skipped, failed = [], [], []
    for wheel in sorted(wheelhouse.glob("*.whl")):
        name = wheel.name
        if "cutlass" in name.lower():
            skipped.append([name, "cutlass"])
            continue
        generic = "abi3" in name or "-py3-none-" in name or "-py2.py3-none-" in name
        matches = f"-{py_tag}-" in name or f"_{py_tag}_" in name or name.endswith(f"{py_tag}.whl")
        if "-cp3" in name and not generic and not matches:
            skipped.append([name, f"not {py_tag}"])
            continue
        target = staging / (name.replace("cu128", "+cu128") if "cu128" in name and "+" not in name else name)
        try:
            os.symlink(wheel, target)
        except OSError:
            shutil.copyfile(wheel, target)
        kept.append(target.name)
    for target in sorted(staging.glob("*.whl")):
        result = pip_install(target, check=False)
        if result.returncode:
            failed.append([target.name, (result.stderr or result.stdout)[-300:]])
    print(f"Wheelhouse: kept {len(kept)}, skipped {len(skipped)}, failed {len(failed)}")

    support_names = ("cbor2", "msgspec", "pybase64", "setproctitle", "ijson", "outlines_core", "outlines-core",
                     "xgrammar", "apache_tvm_ffi", "apache-tvm-ffi", "nvidia_cudnn_frontend", "nvidia-cudnn-frontend")
    support = []
    for wheel in sorted(KAGGLE_INPUT.rglob("*.whl")):
        n = wheel.name.lower()
        if str(wheelhouse) in str(wheel) or n.startswith("torch-"):
            continue
        if ("cp313" in n or "py3-none" in n or "abi3" in n) and any(k in n for k in support_names):
            result = pip_install(wheel, check=False)
            support.append([wheel.name, result.returncode])

    torch_whl = pick_wheel("torch", "2.10", "torch 2.10 cu128 wheel missing: attach group4-torch210.")
    tv_whl = pick_wheel("torchvision", "0.25", "torchvision 0.25 wheel missing: attach snehasjsu/group4-cp313-wheels.")
    ta_whl = pick_wheel("torchaudio", "2.10", "torchaudio 2.10 wheel missing: attach snehasjsu/group4-cp313-wheels.")
    pip_install(plus_cuda_name(torch_whl, "2.10.0"), check=True)
    pip_install(plus_cuda_name(tv_whl, "0.25.0"), check=True)
    pip_install(plus_cuda_name(ta_whl, "2.10.0"), check=True)
    vllm_whl = next(wheelhouse.glob("vllm-0.19.1*.whl"), None)
    if vllm_whl is None:
        raise EvalError("vllm 0.19.1 wheel missing from the wheelhouse")
    pip_install(vllm_whl, check=True)

    probe = subprocess.run([sys.executable, "-c",
         "import json, torch, vllm._C, vllm, swegemma, adk_submission, cbor2, torchvision, torchaudio;"
         "print(json.dumps({'torch': torch.__version__, 'vllm': getattr(vllm, '__version__', None),"
         "'cuda': torch.cuda.is_available(), 'gpus': torch.cuda.device_count()}))"],
        capture_output=True, text=True,
    )
    report = {
        "python": sys.version, "wheelhouse": str(wheelhouse), "kept": len(kept), "skipped": skipped,
        "failed": failed, "support_wheels": support,
        "torch_wheel": torch_whl.name, "torchvision_wheel": tv_whl.name, "torchaudio_wheel": ta_whl.name,
        "vllm_wheel": vllm_whl.name, "probe_returncode": probe.returncode,
        "probe_stdout": probe.stdout.strip(), "probe_stderr_tail": probe.stderr[-2000:],
    }
    write_json(out / "env_report.json", report)
    if probe.returncode:
        raise EvalError(f"Runtime import probe failed:\n{probe.stderr[-2000:]}")
    versions = json.loads(probe.stdout.strip().splitlines()[-1])
    if not str(versions["torch"]).startswith("2.10"):
        raise EvalError(f"torch {versions['torch']} installed; 2.10 required")
    print("Runtime OK:", versions)
    print("Wrote", out / "env_report.json")


# ---------------------------------------------------------------------------
# Shared Kaggle setup for controls / compare
# ---------------------------------------------------------------------------

def find_data_dir() -> Path:
    data = need(find_input("/kaggle/input/competitions/gemma-4-developer-agent",
                           "/kaggle/input/gemma-4-developer-agent", marker="tasks.jsonl"),
                "Attach the Gemma 4 Developer Agent competition data.")
    for sub in ("snapshots", "graphs", "embeddings"):
        need(data / sub, f"Competition data is missing {sub}/")
    return data


def prepare_test_deps(work: Path, data_dir: Path) -> dict:
    """Canonical Cell 3a without the AUTO-APPLY block.

    Builds wheels_merged (wheelhouse + competition wheels + 4 embedded helpers) and a
    site-packages directory with the helpers plus the newest Starlette 0.x and AnyIO 4.x
    from those wheels. Nothing else (no pytest, rich, typing-extensions, packaging) is
    injected, so the sandbox keeps the harness's own versions of those.
    """
    wheelhouse = need(find_input("/kaggle/input/datasets/metric/gemma-4-developer-agent-wheelhouse",
                                 "/kaggle/input/gemma-4-developer-agent-wheelhouse"),
                      "Attach the official Gemma 4 Developer Agent Wheelhouse dataset.")
    merged = work / "wheels_merged"
    shutil.rmtree(merged, ignore_errors=True)
    merged.mkdir(parents=True)
    for wheel in sorted(wheelhouse.glob("*.whl")):
        os.symlink(wheel, merged / wheel.name)
    comp = data_dir / "wheels"
    if comp.is_dir():
        for wheel in sorted(comp.glob("*.whl")):
            if not (merged / wheel.name).exists():
                os.symlink(wheel, merged / wheel.name)

    support_dir = work / "support_wheels"
    shutil.rmtree(support_dir, ignore_errors=True)
    support_dir.mkdir(parents=True)
    selected: dict[str, Path] = {}
    for name, data in load_embedded_wheels().items():
        (support_dir / name).write_bytes(data)
        dest = merged / name
        if dest.exists() or dest.is_symlink():
            dest.unlink()
        os.symlink(support_dir / name, dest)
        selected[name] = dest

    def version_key(path: Path, prefix: str):
        return [int(x) if x.isdigit() else x for x in path.stem.replace(prefix, "").split("-")[0].split(".")]

    starlette = sorted(merged.glob("starlette-0.*.whl"), key=lambda p: version_key(p, "starlette-"))
    if not starlette:
        raise EvalError("No starlette-0.* wheel in the wheelhouse or competition wheels")
    selected[starlette[-1].name] = starlette[-1]
    anyio = sorted(merged.glob("anyio-4.*.whl"), key=lambda p: version_key(p, "anyio-"))
    if anyio:
        selected[anyio[-1].name] = anyio[-1]

    site = work / "site-packages-testdeps"
    shutil.rmtree(site, ignore_errors=True)
    site.mkdir(parents=True)
    result = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-deps", "--no-index",
         f"--find-links={merged}", f"--target={site}", *map(str, selected.values())],
        capture_output=True, text=True,
    )
    for package in ("asttokens", "dirty_equals", "executing", "inline_snapshot", "starlette"):
        if not (site / package).exists():
            raise EvalError(f"{package} missing from test-deps site after install:\n{result.stderr[-1500:]}")

    # Same host-side setup as the canonical notebook (identical for both arms).
    if str(site) not in sys.path:
        sys.path.insert(0, str(site))
    os.environ["PYTHONPATH"] = str(site) + os.pathsep + os.environ.get("PYTHONPATH", "")
    importlib.invalidate_caches()
    import dirty_equals # noqa: F401
    import inline_snapshot # noqa: F401

    return {
        "wheels_merged": str(merged),
        "testdeps_site": str(site),
        "selected_wheels": {name: sha256_file(Path(path).resolve()) for name, path in sorted(selected.items())},
        "starlette_wheel": starlette[-1].name,
        "anyio_wheel": anyio[-1].name if anyio else None,
        "pip_returncode": result.returncode,
        "site_entries": sorted(p.name for p in site.iterdir()),
    }


def install_dependency_hook(testdeps_site: Path) -> None:
    """Patch SubprocessManager.start to copy test helpers into each new sandbox venv. Nothing else."""
    import swegemma.sandbox as sandbox_pkg
    from swegemma.sandbox.subprocess import SubprocessManager

    if getattr(SubprocessManager.start, "_dependency_only", False):
        return
    # This runs in a fresh interpreter, so no notebook hook (such as the canonical
    # AUTO-APPLY wrapper) can be present. Record what is being wrapped for the manifest.
    print("Wrapping", SubprocessManager.start.__qualname__, "for test-dependency injection only")
    if getattr(sandbox_pkg, "SubprocessManager", SubprocessManager) is not SubprocessManager:
        raise EvalError("swegemma.sandbox.SubprocessManager is a different class; hook would not apply everywhere")
    original = SubprocessManager.start

    def inject(venv_dir: Path) -> None:
        emit_progress("sandbox_dependency_injection_started", venv=str(venv_dir))
        sites = list(Path(venv_dir).glob("lib/python*/site-packages"))
        if not sites:
            raise RuntimeError(f"No site-packages in sandbox venv {venv_dir}")
        for site in sites:
            for item in testdeps_site.iterdir():
                if item.name == "__pycache__":
                    continue
                dest = site / item.name
                if dest.is_dir() and not dest.is_symlink():
                    shutil.rmtree(dest)
                elif dest.exists() or dest.is_symlink():
                    dest.unlink()
                if item.is_dir():
                    shutil.copytree(item, dest)
                else:
                    shutil.copy2(item, dest)
        emit_progress("sandbox_dependency_injection_completed", venv=str(venv_dir),
                      site_count=len(sites))

    def start_with_test_deps(self):
        emit_progress("sandbox_start_entered")
        try:
            sandbox_id = original(self)
            emit_progress("sandbox_start_returned", sandbox_id=sandbox_id)
            inject(self._sandboxes[sandbox_id]["venv"])
            emit_progress("sandbox_ready", sandbox_id=sandbox_id)
            return sandbox_id
        except BaseException as exc:
            emit_progress("sandbox_start_or_injection_failed",
                          error=f"{type(exc).__name__}: {exc}")
            raise

    start_with_test_deps._dependency_only = True
    SubprocessManager.start = start_with_test_deps


def load_task_map(data_dir: Path) -> dict:
    from swegemma.models import load_tasks
    return {task.instance_id: task for task in load_tasks(data_dir / "tasks.jsonl")}


# ---------------------------------------------------------------------------
# Stage: controls (gold + empty patch, control-only sandboxes)
# ---------------------------------------------------------------------------

def run_controls(args) -> None:
    require_python()
    set_env()
    task_ids = resolve_task_set(args.task_set)
    data_dir = find_data_dir()
    run_id = utc_stamp()
    out = args.output_root / "controls" / args.task_set / run_id
    logs = out / "logs"
    logs.mkdir(parents=True)
    work = args.output_root / "shared"
    deps = prepare_test_deps(work, data_dir)
    install_dependency_hook(Path(deps["testdeps_site"]))

    from adk_submission import ModelRegistry
    from swegemma.config import EvalConfig
    from swegemma.deduplication import resolve_task_snapshot_paths
    from swegemma.harness.verification import verify_task
    from swegemma.sandbox import SubprocessManager

    tasks = load_task_map(data_dir)
    missing = [t for t in task_ids if t not in tasks]
    if missing:
        raise EvalError(f"Tasks not in tasks.jsonl: {missing}")

    # Verification needs a submission_dir but runs no agent; use a writable copy.
    agent_dir = work / "control_submission"
    shutil.rmtree(agent_dir, ignore_errors=True)
    copy_shipped(REPO_ROOT / "kaggle_submissions" / REFERENCE, agent_dir)

    def verify(task, patch: str, label: str) -> dict:
        scratch = Path(tempfile.mkdtemp(prefix="control_"))
        sandbox = None
        try:
            cfg = EvalConfig(tasks_path=data_dir / "tasks.jsonl", snapshots_dir=data_dir / "snapshots",
                submission_dir=agent_dir, results_dir=scratch, models=ModelRegistry(),
                sandbox="subprocess", timeout_seconds=300, verification_timeout_seconds=300,
                wheels_dir=Path(deps["wheels_merged"]), verbose=False,
            )
            snapshot, base_snapshot, snapshot_patch = resolve_task_snapshot_paths(cfg.snapshots_dir, task.instance_id, task.repo)
            sandbox = SubprocessManager(timeout_seconds=300, system_site_packages=True)
            result = asyncio.run(verify_task(sandbox, cfg, task, snapshot, base_snapshot_path=base_snapshot,
                patch_path=snapshot_patch, agent_patch=patch, start_time=time.perf_counter()))
            output = getattr(result, "test_output", "") or ""
            (logs / f"{task.instance_id}.{label}.test.log").write_text(output, encoding="utf-8")
            return {"resolved": bool(result.resolved), "test_exit_code": result.test_exit_code,
                    "error": str(getattr(result, "error", "") or "") or None}
        except Exception as exc: # recorded, never hidden
            (logs / f"{task.instance_id}.{label}.error.log").write_text(traceback.format_exc(), encoding="utf-8")
            return {"resolved": None, "test_exit_code": None, "error": f"{type(exc).__name__}: {exc}"}
        finally:
            if sandbox is not None:
                try:
                    sandbox.close()
                except Exception:
                    pass
            # The harness may write the verified patch into its results dir; remove it so
            # no gold patch is left on disk for later agent runs.
            shutil.rmtree(scratch, ignore_errors=True)

    rows = []
    for index, task_id in enumerate(task_ids, 1):
        task = tasks[task_id]
        gold_patch = task.patch or ""
        print(f"[{index}/{len(task_ids)}] controls {task_id}")
        gold = verify(task, gold_patch, "gold") if gold_patch.strip() else {
            "resolved": None, "test_exit_code": None, "error": "task has no gold patch"}
        empty = verify(task, "", "empty")
        if gold["resolved"] is None or empty["resolved"] is None:
            status = "control_error"
        elif not gold["resolved"]:
            status = "env_invalid_gold_failed"
        elif empty["resolved"]:
            status = "invalid_empty_passed"
        else:
            status = "valid"
        rows.append({
            "task_identifier": task_id, "status": status,
            "gold_resolved": gold["resolved"], "gold_exit_code": gold["test_exit_code"], "gold_error": gold["error"],
            "empty_resolved": empty["resolved"], "empty_exit_code": empty["test_exit_code"],
            "empty_error": empty["error"],
        })
        print(f" -> {status}")
        write_csv(out / "controls.csv", rows)

    valid = [r["task_identifier"] for r in rows if r["status"] == "valid"]
    report = {
        "task_set": args.task_set, "task_ids": task_ids, "run_id": run_id,
        "valid_task_ids": valid, "rows": rows, "test_deps": deps,
        "fair_eval_sha256": sha256_file(Path(__file__)),
        "note": "Gold patches were passed in memory to verify_task in control-only sandboxes "
                "and their scratch results directories were deleted.",
    }
    write_json(out / "controls.json", report)
    (args.output_root / "controls" / args.task_set / "LATEST").write_text(run_id + "\n", encoding="utf-8")
    print(f"Valid {len(valid)}/{len(task_ids)}. Wrote {out / 'controls.json'}")
    flagged = [r for r in rows if r["status"] != "valid"]
    if flagged:
        print("Not scored (investigate before comparing):")
        for row in flagged:
            print(f" {row['task_identifier']}: {row['status']}")


# ---------------------------------------------------------------------------
# Stage: compare
# ---------------------------------------------------------------------------

def plain(value, depth: int = 0):
    if depth > 8:
        return None
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return plain(dataclasses.asdict(value), depth + 1)
    if isinstance(value, dict):
        return {str(k): plain(v, depth + 1) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [plain(v, depth + 1) for v in value]
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    if hasattr(value, "model_dump"):
        try:
            return plain(value.model_dump(), depth + 1)
        except Exception:
            pass
    if hasattr(value, "__dict__"):
        return plain(vars(value), depth + 1)
    return repr(value)


def collect_tool_records(roots: list) -> list[dict]:
    calls = []

    def visit(node):
        if isinstance(node, dict):
            name = node.get("tool_name") or node.get("function_name")
            extra = node.get("extra") if isinstance(node.get("extra"), dict) else {}
            if not name and (node.get("content") or node.get("tool_result")):
                name = extra.get("tool_name")
            function = node.get("function")
            if not name and isinstance(function, dict):
                name = function.get("name")
            if not name and any(k in node for k in ("arguments", "args", "tool_input", "function")):
                name = node.get("name")
            is_event = (node.get("event_type") in ("tool_call", "tool_response")
                or any(k in node for k in ("function_name", "arguments", "tool_args"))
                or bool(node.get("content") or node.get("tool_result"))
            )
            if name in HARNESS_TOOLS and is_event:
                calls.append({"name": name, "record": node})
            for value in node.values():
                visit(value)
        elif isinstance(node, list):
            for value in node:
                visit(value)

    visit(roots)
    return calls


def harness_trace_roots(files: list[Path]) -> list:
    roots = []
    for path in files:
        if path.suffix not in (".json", ".jsonl") or path.stat().st_size > 50 * 1024 * 1024:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
            if path.suffix == ".json":
                roots.append(json.loads(text))
            else:
                roots.extend(json.loads(line) for line in text.splitlines() if line.strip())
        except Exception:
            continue
    return roots


def _tool_event(record_item: dict, index: int) -> dict | None:
    """Normalize one exposed harness tool record without changing execution."""
    record = record_item.get("record", record_item)
    if not isinstance(record, dict):
        return None
    extra = record.get("extra") if isinstance(record.get("extra"), dict) else {}
    name = (record_item.get("name") or record.get("tool_name")
            or record.get("function_name") or extra.get("tool_name"))
    if name not in HARNESS_TOOLS:
        return None
    event_type = record.get("event_type", "")
    if event_type not in ("tool_call", "tool_response"):
        event_type = "tool_response" if (record.get("tool_result") or record.get("content")) else "tool_call"
    args = record.get("tool_args")
    if args is None:
        args = record.get("arguments")
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except Exception:
            args = {"_raw": args}
    if not isinstance(args, dict):
        args = {}
    timestamp = record.get("timestamp", extra.get("timestamp"))
    result = record.get("tool_result", record.get("content", ""))
    if not isinstance(result, str):
        result = json.dumps(result, default=str)
    return {
        "index": index, "name": name, "event_type": event_type,
        "args": args, "result": result, "timestamp": timestamp,
    }


def _unique_tool_events(records: list[dict]) -> list[dict]:
    """Collapse duplicate views of the same harness event, preserving chronology."""
    events, seen = [], set()
    for index, item in enumerate(records):
        event = _tool_event(item, index)
        if event is None:
            continue
        signature = json.dumps([
            event["event_type"], event["name"], event["timestamp"],
            event["args"], event["result"],
        ], sort_keys=True, default=str)
        if signature in seen:
            continue
        seen.add(signature)
        events.append(event)
    def sort_key(event):
        timestamp = event["timestamp"]
        if isinstance(timestamp, (int, float)):
            return 0, float(timestamp), event["index"]
        if timestamp is not None:
            return 1, str(timestamp), event["index"]
        return 2, event["index"], event["index"]

    events.sort(key=sort_key)
    return events


def _result_payload(text: str) -> dict:
    try:
        value = json.loads(text)
        return value if isinstance(value, dict) else {}
    except Exception:
        return {}


def detect_retry_behavior(records: list[dict]) -> dict:
    """Observe retry phases in chronological tool records; never influence the run."""
    events = _unique_tool_events(records)
    snapshot = edit1 = attempt1_after_edit = first_failed = False
    revert_ok = edit2 = attempt2_after_edit2 = False
    sequence_valid = True
    first_marker_count = second_marker_count = 0
    malformed_edit_calls = repeated_calls = submit_count = 0
    false_success_tests = xfailed = xpassed = 0
    last_call_signature = None
    last_calls: dict[str, dict] = {}

    for event in events:
        name, event_type = event["name"], event["event_type"]
        args, result = event["args"], event["result"]
        if event_type == "tool_call":
            call_signature = json.dumps([name, args], sort_keys=True, default=str)
            if call_signature == last_call_signature:
                repeated_calls += 1
            last_call_signature = call_signature
            last_calls[name] = event
            if name == "edit_file" and not {"filepath", "old_string", "new_string"} <= set(args):
                malformed_edit_calls += 1
                event["malformed_counted"] = True
            if name == "submit_patch":
                submit_count += 1
            continue

        payload = _result_payload(result)
        stdout = str(payload.get("stdout", ""))
        stderr = str(payload.get("stderr", ""))
        output = "\n".join((stdout, stderr, str(payload.get("error", "")))) if payload else result
        exit_code = payload.get("exit_code")
        if exit_code == 0 and re.search(r"\bTests? failed\b", output, re.I):
            false_success_tests += 1
        xfailed += sum(int(value) for value in re.findall(r"(\d+) xfailed", output))
        xpassed += sum(int(value) for value in re.findall(r"(\d+) xpassed", output))

        if name == "edit_file":
            last_edit = last_calls.get("edit_file", {})
            if "mandatory input parameters" in output and not last_edit.get("malformed_counted"):
                malformed_edit_calls += 1
            if payload.get("status") == "ok":
                if not snapshot:
                    sequence_valid = False
                elif revert_ok:
                    if edit2:
                        sequence_valid = False
                    else:
                        edit2 = True
                elif not edit1:
                    edit1 = True
                else:
                    sequence_valid = False

        if name != "run_command":
            continue
        if exit_code == 0 and "SNAPSHOT_OK" in output:
            if edit1 or first_marker_count or revert_ok or second_marker_count:
                sequence_valid = False
            snapshot = True

        first_codes = [int(value) for value in re.findall(r"RETRY_ATTEMPT1_RC=(\d+)", output)]
        for code in first_codes:
            first_marker_count += 1
            if not (snapshot and edit1) or attempt1_after_edit or revert_ok:
                sequence_valid = False
                continue
            attempt1_after_edit = True
            if code != 0:
                first_failed = True

        if "REVERT_OK=1" in output:
            if not (snapshot and edit1 and attempt1_after_edit and first_failed) or revert_ok:
                sequence_valid = False
            else:
                revert_ok = True

        second_codes = [int(value) for value in re.findall(r"RETRY_ATTEMPT2_RC=(\d+)", output)]
        for _code in second_codes:
            second_marker_count += 1
            if not (revert_ok and edit2) or attempt2_after_edit2:
                sequence_valid = False
            else:
                attempt2_after_edit2 = True

    retry_triggered = first_failed and revert_ok and edit2 and attempt2_after_edit2
    if second_marker_count and not retry_triggered:
        sequence_valid = False
    return {
        "retry_snapshot_observed": snapshot,
        "retry_edit1_success_observed": edit1,
        "retry_attempt1_after_edit": attempt1_after_edit,
        "retry_first_test_failed": first_failed,
        "retry_eligible_observed": first_failed and snapshot and edit1,
        "retry_revert_observed": revert_ok,
        "retry_edit2_after_revert": edit2,
        "retry_second_attempt_observed": attempt2_after_edit2,
        "retry_triggered_observed": retry_triggered,
        "retry_sequence_valid": sequence_valid,
        "retry_protocol_valid": sequence_valid,
        "retry_attempt1_marker_count": first_marker_count,
        "retry_attempt2_marker_count": second_marker_count,
        "malformed_edit_calls": malformed_edit_calls,
        "repeated_identical_tool_calls": repeated_calls,
        "submit_patch_count": submit_count,
        "test_failed_text_with_zero_exit": false_success_tests,
        "pytest_xfailed_reported": xfailed,
        "pytest_xpassed_reported": xpassed,
    }


def changed_files(patch: str) -> list[str]:
    files = []
    for line in patch.splitlines():
        match = re.match(r"diff --git a/(.+) b/(.+)$", line)
        if match and match.group(2) not in files:
            files.append(match.group(2))
    return files


def sign_test_p(only_ref: int, only_cand: int) -> float | None:
    n = only_ref + only_cand
    if n == 0:
        return None
    k = min(only_ref, only_cand)
    p = 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, p)


def stage_order_check(args) -> None:
    prerequisite = {"val18": "smoke5", "val32": "val18"}.get(args.task_set)
    if not prerequisite or args.skip_order_check:
        return
    summaries = list((args.output_root / "runs" / prerequisite).glob("*/summary.json"))
    done = []
    for path in summaries:
        try:
            architectures = {row["architecture"] for row in json.loads(path.read_text())["per_architecture"]}
        except (KeyError, TypeError, json.JSONDecodeError, OSError):
            continue
        if {REFERENCE, CANDIDATE} <= architectures:
            done.append(path)
    if not done:
        raise EvalError(f"Run and review a {prerequisite} comparison for {CANDIDATE} before {args.task_set} "
                        f"(or pass --skip-order-check deliberately).")


def stage_compare(args) -> None:
    require_python()
    set_env()
    if args.task_set != "val18":
        raise EvalError("The batched evaluator supports only --task-set val18")
    stage_order_check(args)
    task_ids = resolve_task_set(args.task_set)
    data_dir = find_data_dir()

    controls_root = args.output_root / "controls" / args.task_set
    controls_path = args.controls or (controls_root / (controls_root / "LATEST").read_text().strip() / "controls.json"
                                      if (controls_root / "LATEST").exists() else None)
    controls = json.loads(need(controls_path, f"Run `controls --task-set {args.task_set}` first.").read_text())
    if controls["task_ids"] != task_ids:
        raise EvalError("Controls were run on a different task list")
    full_valid_ids = [t for t in task_ids if t in set(controls["valid_task_ids"])]
    if not full_valid_ids:
        raise EvalError("No gold-valid tasks in the controls; nothing to compare")
    batch_spec, batch_records = resolve_batch(args.batch_id, task_ids, full_valid_ids)
    valid_ids = [record["task_identifier"] for record in batch_records]

    run_id = utc_stamp()
    run_dir = args.output_root / "runs" / args.task_set / run_id
    run_dir.mkdir(parents=True)
    configure_telemetry(run_dir)
    _RUN_STATE.update({
        "state": "preparing",
        "task_set": args.task_set,
        "evaluation_kind": batch_spec["evaluation_kind"],
        "batch_id": args.batch_id,
        "candidate": CANDIDATE,
        "reference": REFERENCE,
    })
    emit_progress("comparison_preparation_started", task_count=len(valid_ids))
    work = args.output_root / "shared"
    deps = prepare_test_deps(work, data_dir)
    if deps["selected_wheels"] != controls["test_deps"]["selected_wheels"]:
        raise EvalError("Test-dependency wheels differ from the controls run; rerun controls")
    install_dependency_hook(Path(deps["testdeps_site"]))

    agent_dirs = {}
    for arm in ARMS:
        agent_dirs[arm] = copy_shipped(REPO_ROOT / "kaggle_submissions" / arm, run_dir / "agents" / arm)
    package_report = check_packages(agent_dirs)
    if package_report["config_check"] != "yaml_resolved":
        raise EvalError("PyYAML is required on Kaggle for full config comparison")
    limits_cfg = package_report["eval_config"]

    import litellm
    import torch
    from adk_submission import VllmConfig, VllmServer, discover_adapters
    from adk_submission.discovery import discover_declared_models
    from google.adk.agents.context_cache_config import ContextCacheConfig
    from google.adk.apps._configs import EventsCompactionConfig
    from swegemma.config import ALLOWED_ADAPTER_EXTENSIONS, EvalConfig, build_submission_limits
    from swegemma.evaluate import Evaluator
    from swegemma.models import load_tasks

    for arm, folder in agent_dirs.items():
        if discover_declared_models(folder) != {DECLARED_MODEL}:
            raise EvalError(f"{arm} declares an unexpected model")
    adapters = {arm: discover_adapters(str(folder), adapter_extensions=ALLOWED_ADAPTER_EXTENSIONS)
                for arm, folder in agent_dirs.items()}
    for arm, manifest in adapters.items():
        if getattr(manifest, "adapters", None):
            raise EvalError(f"{arm} unexpectedly contains adapters")

    gpus = torch.cuda.device_count() if torch.cuda.is_available() else 0
    if gpus < 4:
        raise EvalError(f"L4 x4 required; found {gpus} GPUs")
    model_path = find_input(f"/kaggle/input/models/google/gemma-4/other/{DECLARED_MODEL}/2",
                            f"/kaggle/input/gemma-4/other/{DECLARED_MODEL}/2", marker="config.json")
    if model_path is None:
        hits = [p.parent for p in KAGGLE_INPUT.rglob("config.json") if DECLARED_MODEL in str(p)]
        model_path = hits[0] if hits else None
    model_path = need(model_path, f"Attach the {DECLARED_MODEL} model (version 2).")
    litellm.drop_params = True

    manifest = {
        "run_id": run_id, "task_set": args.task_set, "task_ids": task_ids, "scored_task_ids": valid_ids,
        "evaluation_kind": batch_spec["evaluation_kind"],
        "batch_id": args.batch_id, "batch_records": batch_records,
        "expected_full_valid_task_ids": full_valid_ids,
        "batch_spec_file": str(BATCH_SPEC_FILE), "batch_spec_sha256": sha256_file(BATCH_SPEC_FILE),
        "controls_file": str(controls_path), "controls_sha256": sha256_file(Path(controls_path)),
        "model": DECLARED_MODEL, "model_path": str(model_path), "gpus": gpus, "python": sys.version,
        "eval_limits": limits_cfg, "packages": package_report, "test_deps": deps,
        "fair_eval_sha256": sha256_file(Path(__file__)),
        "order": "alternating: even task index reference first, odd task index candidate first",
        "gold_patch_injection": False,
    }
    write_json(run_dir / "manifest.json", manifest)

    vllm_config = VllmConfig(model=str(model_path), port=8000, host="127.0.0.1",
        tool_call_parser="gemma4", reasoning_parser="gemma4", max_model_len=32768,
        dtype="bfloat16" if torch.cuda.is_bf16_supported() else "auto",
        gpu_memory_utilization=0.90, enable_auto_tool_choice=True,
        enable_lora=False, max_loras=1, max_lora_rank=128,
        scheduler_reserve_full_isl=False, tensor_parallel_size=4, startup_timeout=60 * 20, extra_args=(),
    )
    server = VllmServer(vllm_config, adapter_manifest=adapters[REFERENCE])

    rows: list[dict] = []
    try:
        emit_progress("model_server_start_entered")
        server.start()
        emit_progress("model_server_ready")
        models = server.create_model_registry(aliases=[DECLARED_MODEL], model_prefix="openai/", api_key=os.environ["LOCAL_API_KEY"])
        limits, constraints = build_submission_limits()
        evaluators, harness_dirs, fresh_tasks = {}, {}, {}
        for arm in ARMS:
            harness_dirs[arm] = run_dir / arm / "harness_results"
            harness_dirs[arm].mkdir(parents=True)
            evaluators[arm] = Evaluator(EvalConfig(tasks_path=data_dir / "tasks.jsonl", snapshots_dir=data_dir / "snapshots",
                results_dir=harness_dirs[arm], submission_dir=agent_dirs[arm], models=models,
                sandbox="subprocess",
                timeout_seconds=int(limits_cfg.get("timeout_seconds", 120)),
                verification_timeout_seconds=int(limits_cfg.get("verification_timeout_seconds", 300)),
                max_time_minutes=float(limits_cfg.get("max_time_minutes", 5.0)),
                max_tool_calls=int(limits_cfg.get("max_tool_calls", 30)),
                max_turns=int(limits_cfg.get("max_turns", 40)),
                limits=limits, generation_constraints=constraints, adapter_manifest=adapters[arm],
                context_cache_config=ContextCacheConfig(min_tokens=2048, ttl_seconds=1800, cache_intervals=10),
                events_compaction_config=EventsCompactionConfig(compaction_interval=15, overlap_size=2, token_threshold=14336, event_retention_size=5),
                graph_dir=str(data_dir / "graphs"), embeddings_dir=str(data_dir / "embeddings"),
                wheels_dir=Path(deps["wheels_merged"]), verbose=False,
            ))
            # Separate task objects per arm.
            fresh_tasks[arm] = {t.instance_id: t for t in load_tasks(data_dir / "tasks.jsonl")}

        max_calls = int(limits_cfg.get("max_tool_calls", 30))
        for record in batch_records:
            task_id = record["task_identifier"]
            index = record["global_valid_index"]
            order = ARMS if index % 2 == 0 else tuple(reversed(ARMS))
            if order[0] != record["first_arm"]:
                raise EvalError(f"Execution order mismatch for {task_id}")
            for position, arm in enumerate(order):
                begin_task_arm(arm, task_id, index, position, len(full_valid_ids))
                row = run_one(arm, task_id, index, len(full_valid_ids), position, evaluators[arm],
                              fresh_tasks[arm][task_id], run_dir / arm, harness_dirs[arm], max_calls)
                row["batch_id"] = args.batch_id
                row["global_valid_index"] = index
                row["canonical_val18_index"] = record["canonical_val18_index"]
                rows.append(row)
                persist_completed_row(run_dir, rows, row)
    finally:
        try:
            emit_progress("model_server_stop_entered")
            server.stop()
            print("vLLM stopped.")
            emit_progress("model_server_stop_returned")
        except Exception as exc:
            print(f"WARNING: vLLM stop failed: {exc}")
            emit_progress("model_server_stop_failed", error=f"{type(exc).__name__}: {exc}")

    expected_order = [
        (record["task_identifier"], arm)
        for record in batch_records
        for arm in ((REFERENCE, CANDIDATE) if record["global_valid_index"] % 2 == 0
                    else (CANDIDATE, REFERENCE))
    ]
    observed_order = [(row["task_identifier"], row["architecture"]) for row in rows]
    complete = (observed_order == expected_order
        and len(rows) == 2 * len(batch_records)
        and not any(row["infrastructure_error"] for row in rows)
    )
    # Preserve the exact typed canonical rows for strict offline aggregation.
    # CSV remains the human-readable record; this JSON prevents type inference
    # from changing booleans, nulls, lists, or numeric values after download.
    write_json(run_dir / "batch_rows.json", rows)
    write_json(run_dir / "batch_completion.json", {
        "schema_version": 1,
        "evaluation_kind": batch_spec["evaluation_kind"],
        "batch_id": args.batch_id,
        "expected_order": expected_order,
        "observed_order": observed_order,
        "expected_sessions": 2 * len(batch_records),
        "observed_sessions": len(rows),
        "infrastructure_error_sessions": sum(bool(row["infrastructure_error"]) for row in rows),
        "complete": complete,
    })
    if not complete:
        raise EvalError(f"{args.batch_id} is infrastructure-incomplete; refusing final batch summary")
    summarize(run_dir, rows, controls, valid_ids)
    summary_path = run_dir / "summary.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    summary.update({
        "evaluation_kind": batch_spec["evaluation_kind"],
        "result_scope": "single_deterministic_batch_not_complete_val18",
        "batch_id": args.batch_id,
        "batch_records": batch_records,
        "expected_full_valid_tasks": len(full_valid_ids),
        "expected_full_sessions": 2 * len(full_valid_ids),
    })
    write_json(summary_path, summary)
    (args.output_root / "runs" / args.task_set / "LATEST").write_text(run_id + "\n", encoding="utf-8")
    _RUN_STATE["state"] = "complete"
    _RUN_STATE["active"] = None
    emit_progress("comparison_completed", completed_count=len(rows))


def run_one(arm, task_id, index, total, position, evaluator, task, out_dir, harness_dir, max_calls) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    before = {p for p in harness_dir.rglob("*") if p.is_file()}
    started = time.monotonic()
    patch, test_output, error, trace = "", "", "", ""
    resolved, exit_code, tool_calls, duration, timed_out = False, None, None, None, None
    infrastructure_error = False
    result_dump = None
    emit_progress("evaluate_task_entered")
    try:
        result = asyncio.run(evaluator.evaluate_task(task=task, task_index=index + 1, total_tasks=total))
        emit_progress("evaluate_task_returned")
        patch = result.agent_patch or ""
        test_output = getattr(result, "test_output", "") or ""
        error = str(getattr(result, "error", "") or "")
        resolved = bool(result.resolved)
        exit_code = getattr(result, "test_exit_code", None)
        tool_calls = getattr(result, "tool_calls", None)
        duration = getattr(result, "duration_seconds", None)
        if hasattr(result, "timed_out"):
            timed_out = bool(result.timed_out)
        result_dump = plain({k: v for k, v in vars(result).items() if k not in ("agent_patch", "test_output")}) \
            if hasattr(result, "__dict__") else repr(result)
    except Exception as exc:
        infrastructure_error = True
        error = f"{type(exc).__name__}: {exc}"
        trace = traceback.format_exc()
        emit_progress("evaluate_task_raised", error=error)
    elapsed = time.monotonic() - started

    new_files = sorted(p for p in harness_dir.rglob("*") if p.is_file() and p not in before)
    roots = [result_dump] if result_dump is not None else []
    roots += harness_trace_roots(new_files)
    calls = collect_tool_records(roots)
    records_text = [json.dumps(c["record"], default=str) for c in calls]
    if calls:
        self_check = any(c["name"] == "run_command" and "DIFF_CHECK_RC" in t for c, t in zip(calls, records_text))
        submit_called = any(c["name"] == "submit_patch" for c in calls)
        suspicious = sorted({m for t in records_text for m in SUSPICIOUS_ACCESS_MARKERS if m in t})
        retry_behavior = detect_retry_behavior(calls)
    else:
        self_check = submit_called = None
        suspicious = None
        retry_behavior = {key: None for key in ("retry_snapshot_observed", "retry_edit1_success_observed",
            "retry_attempt1_after_edit", "retry_first_test_failed",
            "retry_eligible_observed", "retry_revert_observed",
            "retry_edit2_after_revert", "retry_second_attempt_observed",
            "retry_triggered_observed", "retry_sequence_valid", "retry_protocol_valid",
            "retry_attempt1_marker_count", "retry_attempt2_marker_count",
            "malformed_edit_calls", "repeated_identical_tool_calls", "submit_patch_count",
            "test_failed_text_with_zero_exit", "pytest_xfailed_reported",
            "pytest_xpassed_reported",
        )}

    files = changed_files(patch)
    row = {
        "task_identifier": task_id, "architecture": arm, "task_index": index, "order_position": position,
        "status": "infrastructure_error" if infrastructure_error else ("resolved" if resolved else "failed"),
        "resolved": resolved, "test_exit_code": exit_code,
        "tool_call_count": tool_calls,
        "hit_tool_call_cap": (tool_calls >= max_calls) if isinstance(tool_calls, int) else None,
        "harness_duration_seconds": duration, "wall_seconds": round(elapsed, 1),
        "timed_out": timed_out,
        "patch_bytes": len(patch.encode("utf-8")), "empty_patch": not patch.strip(),
        "changed_files": files,
        "scratch_like_files": [f for f in files if SCRATCH_RE.search(f)],
        "files_outside_library": [f for f in files if not f.startswith(LIBRARY_PREFIXES)],
        "test_files_touched": [f for f in files if re.search(r"(^|/)(tests?/|test_[^/]*\.py$|conftest\.py$)", f)],
        "tool_records_found": len(calls),
        "self_check_observed": self_check, "submit_patch_observed": submit_called,
        "suspicious_access_markers": suspicious,
        "infrastructure_error": infrastructure_error, "error": error or None,
        **retry_behavior,
    }
    stem = out_dir / task_id
    artifact_paths = [
        Path(f"{stem}.raw.patch"),
        Path(f"{stem}.test.log"),
        Path(f"{stem}.result.json"),
        Path(f"{stem}.tool_records.json"),
    ]
    try:
        emit_progress("task_artifact_write_started")
        artifact_paths[0].write_text(patch, encoding="utf-8")
        artifact_paths[1].write_text(test_output, encoding="utf-8")
        write_json(artifact_paths[2], {
            "result_attributes": result_dump, "error": error,
            "harness_files_written": [str(p.relative_to(harness_dir)) for p in new_files],
        })
        write_json(artifact_paths[3], calls)
        if trace:
            infrastructure_path = Path(f"{stem}.infrastructure.log")
            infrastructure_path.write_text(trace, encoding="utf-8")
            artifact_paths.append(infrastructure_path)
        evidence_paths = artifact_paths + [path for path in new_files if path.exists()]
        artifact_manifest = Path(f"{stem}.artifact_manifest.json")
        write_json(artifact_manifest, {
            "schema_version": 1,
            "task_identifier": task_id,
            "architecture": arm,
            "status": row["status"],
            "resolved": row["resolved"],
            "artifacts": [
                file_record(path, out_dir.parent) for path in evidence_paths
            ],
        })
        emit_progress("task_artifact_write_completed",
                      artifact_manifest=str(artifact_manifest.relative_to(out_dir.parent)),
                      artifact_count=len(evidence_paths))
    except BaseException as exc:
        emit_progress("canonical_evidence_write_failed",
                      error=f"{type(exc).__name__}: {exc}")
        raise
    print(f"{arm} {task_id}: {row['status']} patch={row['patch_bytes']}B tools={tool_calls} "
          f"self_check={self_check} wall={elapsed:.0f}s", flush=True)
    return row


def summarize(run_dir: Path, rows: list[dict], controls: dict, valid_ids: list[str]) -> None:
    write_csv(run_dir / "comparison.csv", rows)
    by = {(r["task_identifier"], r["architecture"]): r for r in rows}

    def mean(values):
        values = [v for v in values if isinstance(v, (int, float)) and not isinstance(v, bool)]
        return (round(sum(values) / len(values), 2), len(values)) if values else (None, 0)

    summary_rows = []
    for arm in ARMS:
        arm_rows = [r for r in rows if r["architecture"] == arm]
        tools_mean, tools_n = mean(r["tool_call_count"] for r in arm_rows)
        wall_mean, _ = mean(r["wall_seconds"] for r in arm_rows)
        harness_mean, harness_n = mean(r["harness_duration_seconds"] for r in arm_rows)

        def count(key, value=True):
            return sum(1 for r in arm_rows if r[key] is value)

        def total(key):
            return sum(r[key] for r in arm_rows
                       if isinstance(r[key], int) and not isinstance(r[key], bool))

        summary_rows.append({
            "architecture": arm, "tasks_run": len(arm_rows),
            "resolved": count("resolved"),
            "resolution_rate": round(count("resolved") / len(arm_rows), 3) if arm_rows else None,
            "empty_patches": count("empty_patch"),
            "patches_with_scratch_files": sum(1 for r in arm_rows if r["scratch_like_files"]),
            "patches_touching_tests": sum(1 for r in arm_rows if r["test_files_touched"]),
            "infrastructure_errors": count("infrastructure_error"),
            "timed_out_reported": count("timed_out"),
            "hit_tool_call_cap": count("hit_tool_call_cap"),
            "hit_cap_unknown": sum(1 for r in arm_rows if r["hit_tool_call_cap"] is None),
            "mean_tool_calls": tools_mean, "tool_calls_reported_n": tools_n,
            "mean_wall_seconds": wall_mean,
            "mean_harness_seconds": harness_mean, "harness_seconds_reported_n": harness_n,
            "self_check_observed_true": count("self_check_observed"),
            "self_check_observed_false": count("self_check_observed", False),
            "self_check_unknown": sum(1 for r in arm_rows if r["self_check_observed"] is None),
            "retry_triggered_true": count("retry_triggered_observed"),
            "retry_triggered_false": count("retry_triggered_observed", False),
            "retry_triggered_unknown": sum(1 for r in arm_rows if r["retry_triggered_observed"] is None),
            "retry_snapshots_observed": count("retry_snapshot_observed"),
            "retry_first_edits_observed": count("retry_edit1_success_observed"),
            "retry_eligible_failures_observed": count("retry_eligible_observed"),
            "retry_protocol_violations": count("retry_protocol_valid", False),
            "malformed_edit_calls": total("malformed_edit_calls"),
            "repeated_identical_tool_calls": total("repeated_identical_tool_calls"),
            "submit_patch_calls": total("submit_patch_count"),
            "false_success_test_outputs": total("test_failed_text_with_zero_exit"),
            "pytest_xfailed_reported": total("pytest_xfailed_reported"),
            "pytest_xpassed_reported": total("pytest_xpassed_reported"),
            "suspicious_access_tasks": sum(1 for r in arm_rows if r["suspicious_access_markers"]),
        })
    write_csv(run_dir / "summary.csv", summary_rows)

    paired = []
    for task_id in valid_ids:
        ref, cand = by.get((task_id, REFERENCE)), by.get((task_id, CANDIDATE))
        if not ref or not cand:
            continue
        both_valid = not ref["infrastructure_error"] and not cand["infrastructure_error"]
        outcome = ("excluded_infrastructure_error" if not both_valid else
                   "both_pass" if ref["resolved"] and cand["resolved"] else
                   "reference_only" if ref["resolved"] else
                   "candidate_only" if cand["resolved"] else "neither")
        paired.append({"task_identifier": task_id, "reference_resolved": ref["resolved"],
                       "candidate_resolved": cand["resolved"], "outcome": outcome})
    write_csv(run_dir / "paired.csv", paired)
    counts = {k: sum(1 for p in paired if p["outcome"] == k)
              for k in ("both_pass", "reference_only", "candidate_only", "neither", "excluded_infrastructure_error")}
    summary = {
        "task_set": controls["task_set"], "tasks_in_set": len(controls["task_ids"]),
        "gold_valid_tasks": len(valid_ids),
        "not_scored": [r for r in controls["rows"] if r["status"] != "valid"],
        "per_architecture": summary_rows, "paired_counts": counts,
        "sign_test_p_two_sided": sign_test_p(counts["reference_only"], counts["candidate_only"]),
        "caveats": [
            "One run per agent; generation is stochastic (temperature 0.2).",
            "Local results do not predict the leaderboard (see logs/experiments/val18_task_set.md).",
            "null means the harness did not expose that metric.",
            "suspicious_access_markers only covers tool records the harness exposed.",
        ],
    }
    write_json(run_dir / "summary.json", summary)
    print(json.dumps({"paired_counts": counts, "per_architecture": summary_rows}, indent=2, default=str))
    print("Wrote", run_dir)


# ---------------------------------------------------------------------------
# Stage: check (static, local-safe)
# ---------------------------------------------------------------------------

def stage_check(args) -> None:
    report = {"python": sys.version}
    report["task_sets"] = {name: resolve_task_set(name) for name in TASK_SETS}
    for name, ids in report["task_sets"].items():
        print(f"{name}: {len(ids)} tasks: {', '.join(ids)}")
    wheels = load_embedded_wheels()
    report["embedded_wheels"] = {n: sha256_bytes(d) for n, d in wheels.items()}
    print("Embedded support wheels verified against manifest:", ", ".join(sorted(wheels)))
    agent_dirs = {arm: REPO_ROOT / "kaggle_submissions" / arm for arm in ARMS}
    package_report = check_packages(agent_dirs)
    report["packages"] = package_report
    print("Config check:", package_report["config_check"])
    for warning in package_report["warnings"]:
        print("WARNING:", warning)
    missing = package_report["prompt_lines"]["reference_lines_missing_from_candidate"]
    print(f"fast_v3 prompt lines not present verbatim in candidate: {len(missing)}")
    for line in missing:
        print(" -", line[:160])
    own = Path(__file__).read_text(encoding="utf-8")
    # The only gold access in this file must be inside run_controls().
    gold_uses = [m.start() for m in re.finditer(r"\.patch\b(?!\w)", own) if own[m.start() - 4:m.start()] == "task"]
    controls_span = (own.index("def run_controls"), own.index("# Stage: compare"))
    report["gold_access_outside_controls"] = [p for p in gold_uses if not controls_span[0] <= p < controls_span[1]]
    if report["gold_access_outside_controls"]:
        raise EvalError("The gold patch attribute is used outside run_controls()")
    print("Gold patch access confined to run_controls():", len(gold_uses), "use(s)")
    if args.json:
        print(json.dumps(report, indent=2, default=str))
    print("Static checks passed. Runtime behaviour is NOT verified by this stage.")


# ---------------------------------------------------------------------------

def main(argv=None) -> int:
    configure_unbuffered_output()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    sub = parser.add_subparsers(dest="stage", required=True)
    check = sub.add_parser("check", help="static checks (local-safe)")
    check.add_argument("--json", action="store_true")
    check.add_argument("--candidate", choices=SUPPORTED_CANDIDATES,
                       default="phase2_selfcheck_v1")
    sub.add_parser("env", help="install the offline runtime on Kaggle")
    controls = sub.add_parser("controls", help="gold/empty controls for a task set")
    controls.add_argument("--task-set", choices=sorted(TASK_SETS), required=True)
    compare = sub.add_parser("compare", help="paired A/B run on gold-valid tasks")
    compare.add_argument("--task-set", choices=sorted(TASK_SETS), required=True)
    compare.add_argument("--batch-id", choices=[f"batch_{index:02d}" for index in range(1, 7)], required=True)
    compare.add_argument("--candidate", choices=SUPPORTED_CANDIDATES,
                         default="phase2_selfcheck_v1")
    compare.add_argument("--controls", type=Path, default=None, help="controls.json (default: latest)")
    compare.add_argument("--skip-order-check", action="store_true",
                         help="allow val18/val32 without an earlier smaller run")
    args = parser.parse_args(argv)
    if hasattr(args, "candidate"):
        select_candidate(args.candidate)
    {"check": stage_check, "env": stage_env, "controls": run_controls, "compare": stage_compare}[args.stage](args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
