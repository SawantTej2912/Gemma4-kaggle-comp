#!/usr/bin/env python3
"""Local-only tests for the nonbehavioral observable evaluator sibling."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
import textwrap
import time
import types
import unittest
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[2]
FROZEN = ROOT / "experiments" / "fair_eval" / "fair_eval.py"
OBSERVABLE = ROOT / "experiments" / "fair_eval" / "fair_eval_observable_v1.py"
FROZEN_SHA256 = "d8d3b40b8b207d16adc725abc8ce60a5ea4ace335cdceb93d75810435f6ee7f9"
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
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


obs = load(OBSERVABLE, "fair_eval_observable_tests")
frozen = load(FROZEN, "fair_eval_frozen_tests")


class FakeResult:
    def __init__(self, resolved=True):
        self.agent_patch = "diff --git a/fastapi/a.py b/fastapi/a.py\n"
        self.test_output = "synthetic test output\n"
        self.error = ""
        self.resolved = resolved
        self.test_exit_code = 0 if resolved else 1
        self.tool_calls = 3
        self.duration_seconds = 1.25
        self.timed_out = False


class FakeEvaluator:
    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error
        self.calls = 0

    async def evaluate_task(self, **_kwargs):
        self.calls += 1
        if self.error is not None:
            raise self.error
        return self.result


class ObservabilityTests(unittest.TestCase):
    def setUp(self):
        obs._TELEMETRY_RUN_DIR = None
        obs._ACTIVE_SESSION = {}
        obs._RUN_STATE = {}

    def run_fake(self, root: Path, evaluator: FakeEvaluator, arm="phase2_fast_v3", task_id="task_1"):
        run_dir = root / "runs" / "synthetic" / "run"
        out_dir = run_dir / arm
        harness_dir = out_dir / "harness_results"
        harness_dir.mkdir(parents=True)
        obs.configure_telemetry(run_dir)
        obs.begin_task_arm(arm, task_id, 0, 0, 1)
        row = obs.run_one(arm, task_id, 0, 1, 0, evaluator, object(),
            out_dir, harness_dir, 30,
        )
        return run_dir, row

    def events(self, run_dir: Path):
        return [
            json.loads(line)
            for line in (run_dir / "progress.jsonl").read_text(encoding="utf-8").splitlines()
        ]

    def test_frozen_original_hash_and_distinct_sibling(self):
        self.assertEqual(sha256(FROZEN), FROZEN_SHA256)
        self.assertNotEqual(sha256(OBSERVABLE), FROZEN_SHA256)
        self.assertIn("def select_candidate", OBSERVABLE.read_text(encoding="utf-8"))

    def test_frozen_candidate_and_reference_package_hashes(self):
        for package, files in PACKAGE_HASHES.items():
            for relative, expected in files.items():
                self.assertEqual(sha256(ROOT / "kaggle_submissions" / package / relative),
                    expected,
                    f"{package}/{relative}",
                )

    def test_completed_task_event_order_and_artifact_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            evaluator = FakeEvaluator(FakeResult(resolved=True))
            run_dir, row = self.run_fake(Path(tmp), evaluator)
            obs.persist_completed_row(run_dir, [row], row)
            self.assertTrue(row["resolved"])
            self.assertEqual(evaluator.calls, 1)
            names = [event["event"] for event in self.events(run_dir)]
            self.assertLess(names.index("evaluate_task_entered"), names.index("evaluate_task_returned"))
            self.assertLess(names.index("evaluate_task_returned"), names.index("task_artifact_write_started"))
            self.assertLess(names.index("task_artifact_write_started"),
                            names.index("task_artifact_write_completed"))
            self.assertLess(names.index("task_arm_started"), names.index("evaluate_task_entered"))
            self.assertLess(names.index("task_artifact_write_completed"),
                            names.index("task_arm_completed"))
            manifest_path = run_dir / "phase2_fast_v3" / "task_1.artifact_manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(manifest["status"], "resolved")
            for item in manifest["artifacts"]:
                artifact = run_dir / item["path"]
                self.assertEqual(artifact.stat().st_size, item["bytes"])
                self.assertEqual(sha256(artifact), item["sha256"])

    def test_normal_failed_task_remains_scored_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, row = self.run_fake(Path(tmp), FakeEvaluator(FakeResult(resolved=False)))
            self.assertEqual(row["status"], "failed")
            self.assertFalse(row["resolved"])
            self.assertFalse(row["infrastructure_error"])
            self.assertEqual(row["test_exit_code"], 1)

    def test_exception_is_explicit_infrastructure_error_with_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            run_dir, row = self.run_fake(Path(tmp), FakeEvaluator(error=RuntimeError("synthetic failure"))
            )
            self.assertEqual(row["status"], "infrastructure_error")
            self.assertIn("synthetic failure", row["error"])
            self.assertTrue((run_dir / "phase2_fast_v3" / "task_1.infrastructure.log").is_file()
            )
            names = [event["event"] for event in self.events(run_dir)]
            self.assertIn("evaluate_task_raised", names)
            self.assertIn("task_artifact_write_completed", names)

    def test_blocked_task_leaves_durable_entered_checkpoint_without_false_completion(self):
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = Path(tmp) / "run"
            code = textwrap.dedent(f"""
                import asyncio, importlib.util
                from pathlib import Path
                spec = importlib.util.spec_from_file_location("blocked_obs", {str(OBSERVABLE)!r})
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                class Blocked:
                    async def evaluate_task(self, **kwargs):
                        await asyncio.Event().wait()
                run_dir = Path({str(run_dir)!r})
                out = run_dir / "phase2_fast_v3"
                harness = out / "harness_results"
                harness.mkdir(parents=True)
                module.configure_telemetry(run_dir)
                module.set_active_session("phase2_fast_v3", "blocked_task", 0, 0)
                module.run_one("phase2_fast_v3", "blocked_task", 0, 1, 0,
                               Blocked(), object(), out, harness, 30)
            """)
            process = subprocess.Popen([sys.executable, "-u", "-c", code])
            try:
                deadline = time.time() + 8
                progress = run_dir / "progress.jsonl"
                while time.time() < deadline:
                    if progress.exists() and "evaluate_task_entered" in progress.read_text():
                        break
                    time.sleep(0.05)
                else:
                    self.fail("blocked evaluator did not persist its entered checkpoint")
                text = progress.read_text(encoding="utf-8")
                self.assertNotIn("evaluate_task_returned", text)
                self.assertFalse((run_dir / "phase2_fast_v3" / "blocked_task.result.json").exists())
            finally:
                process.terminate()
                process.wait(timeout=5)

    def test_telemetry_write_failure_does_not_change_result(self):
        with tempfile.TemporaryDirectory() as tmp:
            evaluator = FakeEvaluator(FakeResult(resolved=True))
            original_write_json = obs.write_json

            def fail_state(path, data):
                if Path(path).name == "run_state.json":
                    raise OSError("state disk full")
                return original_write_json(path, data)

            with (mock.patch.object(obs, "_write_progress_line", side_effect=OSError("log disk full")),
                mock.patch.object(obs, "write_json", side_effect=fail_state),
            ):
                _, row = self.run_fake(Path(tmp), evaluator)
            self.assertEqual(evaluator.calls, 1)
            self.assertEqual(row["status"], "resolved")
            self.assertTrue(row["resolved"])

    def test_canonical_evidence_failure_is_not_silently_scored(self):
        with tempfile.TemporaryDirectory() as tmp:
            original = Path.write_text

            def fail_raw(path, *args, **kwargs):
                if str(path).endswith(".raw.patch"):
                    raise OSError("synthetic canonical evidence failure")
                return original(path, *args, **kwargs)

            with mock.patch.object(Path, "write_text", fail_raw):
                with self.assertRaisesRegex(OSError, "canonical evidence failure"):
                    self.run_fake(Path(tmp), FakeEvaluator(FakeResult(resolved=True)))

    def test_incremental_manifest_indexes_completed_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            run_dir, row = self.run_fake(Path(tmp), FakeEvaluator(FakeResult()))
            rows = [row]
            obs.persist_completed_row(run_dir, rows, row)
            manifest = json.loads((run_dir / "incremental_manifest.json").read_text())
            self.assertEqual(manifest["completed_count"], 1)
            self.assertEqual(len(manifest["task_artifact_manifests"]), 1)
            csv_record = manifest["results_incremental"]
            self.assertEqual(sha256(run_dir / csv_record["path"]), csv_record["sha256"])

    def test_summary_scoring_is_byte_identical_to_frozen_evaluator(self):
        retry_fields = {
            "retry_triggered_observed": False,
            "retry_snapshot_observed": False,
            "retry_edit1_success_observed": False,
            "retry_eligible_observed": False,
            "retry_protocol_valid": True,
            "malformed_edit_calls": 0,
            "repeated_identical_tool_calls": 0,
            "submit_patch_count": 1,
            "test_failed_text_with_zero_exit": 0,
            "pytest_xfailed_reported": 0,
            "pytest_xpassed_reported": 0,
        }
        rows = [
            {
                "task_identifier": "task_1", "architecture": "phase2_fast_v3",
                "resolved": True, "infrastructure_error": False, "empty_patch": False,
                "scratch_like_files": [], "test_files_touched": [], "timed_out": False,
                "hit_tool_call_cap": False, "tool_call_count": 2, "wall_seconds": 1.0,
                "harness_duration_seconds": 0.9, "self_check_observed": False,
                "suspicious_access_markers": None,
                **retry_fields,
            },
            {
                "task_identifier": "task_1", "architecture": "phase2_revert_retry_v2",
                "resolved": False, "infrastructure_error": False, "empty_patch": False,
                "scratch_like_files": [], "test_files_touched": [], "timed_out": False,
                "hit_tool_call_cap": False, "tool_call_count": 3, "wall_seconds": 1.5,
                "harness_duration_seconds": 1.4, "self_check_observed": True,
                "suspicious_access_markers": None,
                **retry_fields,
            },
        ]
        controls = {"task_set": "synthetic", "task_ids": ["task_1"], "rows": []}
        frozen.select_candidate("phase2_revert_retry_v2")
        obs.select_candidate("phase2_revert_retry_v2")
        with tempfile.TemporaryDirectory() as left, tempfile.TemporaryDirectory() as right:
            frozen.summarize(Path(left), rows, controls, ["task_1"])
            obs.summarize(Path(right), rows, controls, ["task_1"])
            for name in ("comparison.csv", "paired.csv", "summary.csv", "summary.json"):
                self.assertEqual((Path(left) / name).read_bytes(), (Path(right) / name).read_bytes())

    def test_sandbox_start_and_dependency_injection_events_are_observational(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            deps = root / "deps"
            deps.mkdir()
            (deps / "helper.py").write_text("VALUE = 1\n")
            run_dir = root / "run"
            obs.configure_telemetry(run_dir)
            obs.set_active_session("phase2_fast_v3", "sandbox_task", 0, 0)

            class FakeManager:
                def __init__(self):
                    self._sandboxes = {}

                def start(self):
                    sandbox_id = "sandbox-1"
                    venv = root / "venv"
                    (venv / "lib" / "python3.13" / "site-packages").mkdir(parents=True)
                    self._sandboxes[sandbox_id] = {"venv": venv}
                    return sandbox_id

            sandbox_pkg = types.ModuleType("swegemma.sandbox")
            subprocess_pkg = types.ModuleType("swegemma.sandbox.subprocess")
            sandbox_pkg.SubprocessManager = FakeManager
            subprocess_pkg.SubprocessManager = FakeManager
            swegemma_pkg = types.ModuleType("swegemma")
            with mock.patch.dict(sys.modules, {
                "swegemma": swegemma_pkg,
                "swegemma.sandbox": sandbox_pkg,
                "swegemma.sandbox.subprocess": subprocess_pkg,
            }):
                obs.install_dependency_hook(deps)
                manager = FakeManager()
                self.assertEqual(manager.start(), "sandbox-1")
            names = [event["event"] for event in self.events(run_dir)]
            self.assertIn("sandbox_start_entered", names)
            self.assertIn("sandbox_start_returned", names)
            self.assertIn("sandbox_dependency_injection_started", names)
            self.assertIn("sandbox_dependency_injection_completed", names)
            self.assertIn("sandbox_ready", names)

    def test_committed_source_contract_is_hash_pinned_unbuffered_and_evidence_complete(self):
        self.assertEqual(obs.REFERENCE, frozen.REFERENCE)
        self.assertEqual(obs.DECLARED_MODEL, frozen.DECLARED_MODEL)
        self.assertEqual(obs.SHIPPED_FILES, frozen.SHIPPED_FILES)

        original_candidate, original_arms = obs.CANDIDATE, obs.ARMS
        try:
            obs.select_candidate("phase2_revert_retry_v2")
            self.assertEqual(obs.ARMS, (obs.REFERENCE, "phase2_revert_retry_v2"))
        finally:
            obs.CANDIDATE, obs.ARMS = original_candidate, original_arms

        class RecordingStream:
            def __init__(self):
                self.calls = []

            def reconfigure(self, **kwargs):
                self.calls.append(kwargs)

        stdout, stderr = RecordingStream(), RecordingStream()
        with mock.patch.object(obs.sys, "stdout", stdout), mock.patch.object(obs.sys, "stderr", stderr):
            obs.configure_unbuffered_output()
        for stream in (stdout, stderr):
            self.assertEqual(stream.calls, [{"line_buffering": True, "write_through": True}])

        source = OBSERVABLE.read_text(encoding="utf-8")
        self.assertGreaterEqual(source.count('"fair_eval_sha256": sha256_file(Path(__file__))'), 2
        )
        for required in ('emit_progress("task_arm_started"',
            'emit_progress("evaluate_task_entered"',
            'emit_progress("task_artifact_write_completed"',
            'emit_progress("task_arm_completed"',
            'write_csv(run_dir / "results_incremental.csv", rows)',
            'write_incremental_manifest(run_dir, rows)',
            'artifact_manifest = Path(f"{stem}.artifact_manifest.json")',
            '"sha256": sha256_file(path)',
        ):
            self.assertIn(required, source)


if __name__ == "__main__":
    unittest.main(verbosity=2)
