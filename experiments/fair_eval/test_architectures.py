"""Local-safe regression tests for candidate packages and telemetry."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVAL_PATH = ROOT / "experiments" / "fair_eval" / "fair_eval.py"
SPEC = importlib.util.spec_from_file_location("fair_eval", EVAL_PATH)
assert SPEC and SPEC.loader
FAIR_EVAL = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(FAIR_EVAL)

V1_HASHES = {
    "agent.yaml": "e2b5cfb31fe58e4e37c4990ac737e4ad0d8b9053d1f560dbbda53335d87af36c",
    "configs/sampling.yaml": "46bf60ad4f972b3bc95f0655d024ed80aab7b3d7f2f659fd02099c2fe679ac38",
    "eval_config.yaml": "0850f8e3eaeae6f6eb396f5b972426dd977f95eaaf0ec68b5118b88b5986314e",
    "prompts/system.md": "3e8165708b2d44ac031c487e37887c8a22beffb4e7e91b2dec461a409a0c9d80",
}


def tool_call(timestamp: float, name: str, args: dict) -> dict:
    return {"name": name, "record": {
        "timestamp": timestamp, "event_type": "tool_call", "tool_name": name,
        "tool_args": args, "tool_result": "",
    }}


def tool_response(timestamp: float, name: str, payload: dict) -> dict:
    return {"name": name, "record": {
        "timestamp": timestamp, "event_type": "tool_response", "tool_name": name,
        "tool_args": None, "tool_result": json.dumps(payload),
    }}


class ArchitecturePackagesTest(unittest.TestCase):
    def setUp(self) -> None:
        self.baseline = ROOT / "kaggle_submissions" / "phase2_fast_v3"
        self.retry_v1 = ROOT / "kaggle_submissions" / "phase2_revert_retry_v1"
        self.retry_v2 = ROOT / "kaggle_submissions" / "phase2_revert_retry_v2"

    def test_v1_package_hashes_are_preserved(self) -> None:
        for relative, expected in V1_HASHES.items():
            actual = hashlib.sha256((self.retry_v1 / relative).read_bytes()).hexdigest()
            self.assertEqual(actual, expected, relative)

    def test_retry_packages_have_same_non_prompt_configuration(self) -> None:
        for retry in (self.retry_v1, self.retry_v2):
            for relative in ("eval_config.yaml", "configs/sampling.yaml"):
                baseline = FAIR_EVAL.strip_comments((self.baseline / relative).read_text())
                candidate = FAIR_EVAL.strip_comments((retry / relative).read_text())
                self.assertEqual(baseline, candidate, f"{retry.name}/{relative}")

            baseline_agent = [
                line for line in FAIR_EVAL.strip_comments((self.baseline / "agent.yaml").read_text())
                if not line.startswith("name:")
            ]
            candidate_agent = [
                line for line in FAIR_EVAL.strip_comments((retry / "agent.yaml").read_text())
                if not line.startswith("name:")
            ]
            self.assertEqual(baseline_agent, candidate_agent, retry.name)

    def test_v2_prompt_is_bounded_ordered_and_non_destructive(self) -> None:
        prompt = (self.retry_v2 / "prompts" / "system.md").read_text()
        ordered = [
            "**LOCATE.**", "**SNAPSHOT.**", "**EDIT1.**", "**TEST1.**",
            "**DECIDE.**", "**REVERT ONCE.**", "**EDIT2 + TEST2.**", "**SUBMIT.**",
        ]
        self.assertEqual([prompt.index(value) for value in ordered],
                         sorted(prompt.index(value) for value in ordered))
        for marker in ("SNAPSHOT_OK", "RETRY_ATTEMPT1_RC", "REVERT_OK",
            "RETRY_ATTEMPT2_RC", "There is no third attempt",
            'edit_file(filepath="relative/package/file.py", old_string=',
            "Call `submit_patch` exactly once", "plain-text completion response",
        ):
            self.assertIn(marker, prompt)
        self.assertIn("Do not use `--runxfail`", prompt)
        for forbidden in ("AUTO-APPLY", "FORCE_GOLD"):
            self.assertNotIn(forbidden, prompt)
        self.assertIn("Never repeat an identical failed call", prompt)
        self.assertIn("Do not create scratch or reproduction files", prompt)
        self.assertIn("a failed check must exit nonzero", prompt)
        self.assertIn('cp -p -- /tmp/retry/original "$file"', prompt)
        self.assertNotIn("git reset", prompt.split("Never use `git reset`")[0])
        self.assertNotIn("git clean", prompt.split("Never use `git reset`")[0])
        self.assertNotIn("git checkout", prompt)

    def test_candidate_selection(self) -> None:
        for candidate in FAIR_EVAL.SUPPORTED_CANDIDATES:
            FAIR_EVAL.select_candidate(candidate)
            self.assertEqual(FAIR_EVAL.ARMS, (FAIR_EVAL.REFERENCE, candidate))
        with self.assertRaises(FAIR_EVAL.EvalError):
            FAIR_EVAL.select_candidate("not_a_candidate")

    def test_single_file_restore_preserves_unrelated_change(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            repo = Path(directory) / "repo"
            saved = Path(directory) / "saved"
            repo.mkdir()
            saved.mkdir()
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.email", "test@example.invalid"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True)
            target, unrelated = repo / "package.py", repo / "unrelated.py"
            target.write_text("value = 1\n")
            unrelated.write_text("other = 1\n")
            subprocess.run(["git", "add", "package.py", "unrelated.py"], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-qm", "fixture"], cwd=repo, check=True)
            unrelated.write_text("other = 2\n")

            shutil.copy2(target, saved / "original")
            target.write_text("value = 999\n")
            first_patch = subprocess.run(["git", "diff", "--", "package.py"], cwd=repo, check=True,
                text=True, capture_output=True,
            ).stdout
            self.assertIn("value = 999", first_patch)
            shutil.copy2(saved / "original", target)
            subprocess.run(["git", "diff", "--quiet", "--", "package.py"], cwd=repo, check=True)
            remaining = subprocess.run(["git", "diff", "--", "unrelated.py"], cwd=repo, check=True,
                text=True, capture_output=True,
            ).stdout
            self.assertIn("other = 2", remaining)

    def test_failing_assertion_propagates_nonzero(self) -> None:
        result = subprocess.run(["python3", "-c", "assert False"], capture_output=True)
        self.assertNotEqual(result.returncode, 0)


class RetryTelemetryTest(unittest.TestCase):
    def test_valid_sequence_requires_snapshot_edits_failure_and_revert(self) -> None:
        records = [
            tool_call(1, "run_command", {"command": "snapshot"}),
            tool_response(2, "run_command", {"status": "ok", "stdout": "SNAPSHOT_OK\n", "exit_code": 0}),
            tool_call(3, "edit_file", {"filepath": "pkg.py", "old_string": "a", "new_string": "b"}),
            tool_response(4, "edit_file", {"status": "ok"}),
            tool_call(5, "run_command", {"command": "test1"}),
            tool_response(6, "run_command", {"status": "error", "stdout": "RETRY_ATTEMPT1_RC=1\n", "exit_code": 1}),
            tool_call(7, "run_command", {"command": "revert"}),
            tool_response(8, "run_command", {"status": "ok", "stdout": "REVERT_OK=1\n", "exit_code": 0}),
            tool_call(9, "edit_file", {"filepath": "pkg.py", "old_string": "a", "new_string": "c"}),
            tool_response(10, "edit_file", {"status": "ok"}),
            tool_call(11, "run_command", {"command": "test2"}),
            tool_response(12, "run_command", {"status": "ok", "stdout": "RETRY_ATTEMPT2_RC=0\n", "exit_code": 0}),
            tool_call(13, "submit_patch", {}),
            tool_response(14, "submit_patch", {"status": "ok"}),
        ]
        observed = FAIR_EVAL.detect_retry_behavior(records)
        self.assertTrue(observed["retry_triggered_observed"])
        self.assertTrue(observed["retry_sequence_valid"])
        self.assertEqual(observed["submit_patch_count"], 1)

    def test_pre_edit_attempt_marker_is_sequence_violation(self) -> None:
        records = [
            tool_call(1, "run_command", {"command": "pytest"}),
            tool_response(2, "run_command", {"status": "ok", "stdout": "RETRY_ATTEMPT1_RC=0\n", "exit_code": 0}),
        ]
        observed = FAIR_EVAL.detect_retry_behavior(records)
        self.assertFalse(observed["retry_attempt1_after_edit"])
        self.assertFalse(observed["retry_sequence_valid"])

    def test_duplicate_malformed_edits_and_false_success_are_counted(self) -> None:
        bad_args = {"filepath": "pkg.py", "new_string": "broken"}
        records = []
        for offset in (1, 3, 5):
            records.extend([
                tool_call(offset, "edit_file", bad_args),
                tool_response(offset + 1, "edit_file", {"error": "mandatory input parameters: old_string"}),
            ])
        records.extend([
            tool_call(7, "run_command", {"command": "python check.py"}),
            tool_response(8, "run_command", {
                "status": "ok", "stdout": "Test failed: assertion\n2 xfailed, 1 xpassed\n", "exit_code": 0,
            }),
        ])
        observed = FAIR_EVAL.detect_retry_behavior(records)
        self.assertEqual(observed["malformed_edit_calls"], 3)
        self.assertEqual(observed["repeated_identical_tool_calls"], 2)
        self.assertEqual(observed["test_failed_text_with_zero_exit"], 1)
        self.assertEqual(observed["pytest_xfailed_reported"], 2)
        self.assertEqual(observed["pytest_xpassed_reported"], 1)

    def test_committed_v1_phase_fixtures_replay_to_expected_phases(self) -> None:
        fixtures = {
            "fastapi_11194": [
                tool_call(1, "edit_file", {"filepath": "pkg.py", "new_string": "broken"}),
                tool_response(2, "edit_file", {"error": "mandatory input parameters: old_string"}),
                tool_call(3, "edit_file", {"filepath": "pkg.py", "new_string": "broken"}),
                tool_response(4, "edit_file", {"error": "mandatory input parameters: old_string"}),
                tool_call(5, "run_command", {"command": "python check.py"}),
                tool_response(6, "run_command", {
                    "status": "ok", "stdout": "Test failed: assertion\n", "exit_code": 0,
                }),
            ],
            "fastapi_13537": [
                tool_call(1, "run_command", {"command": "snapshot"}),
                tool_response(2, "run_command", {
                    "status": "ok", "stdout": "SNAPSHOT_OK\n", "exit_code": 0,
                }),
                tool_call(3, "edit_file", {"filepath": "pkg.py", "new_string": "broken"}),
                tool_response(4, "edit_file", {"error": "mandatory input parameters: old_string"}),
                tool_call(5, "edit_file", {"filepath": "pkg.py", "new_string": "broken-again"}),
                tool_response(6, "edit_file", {"error": "mandatory input parameters: old_string"}),
            ],
            "fastapi_14303": [
                tool_call(1, "run_command", {"command": "snapshot"}),
                tool_response(2, "run_command", {
                    "status": "ok", "stdout": "SNAPSHOT_OK\n", "exit_code": 0,
                }),
                tool_call(3, "edit_file", {
                    "filepath": "pkg.py", "old_string": "before", "new_string": "after",
                }),
                tool_response(4, "edit_file", {"status": "ok"}),
            ],
            "fastapi_14371": [
                tool_call(1, "run_command", {"command": "pytest"}),
                tool_response(2, "run_command", {
                    "status": "error", "stdout": "RETRY_ATTEMPT1_RC=1\n1 xfailed\n", "exit_code": 1,
                }),
                tool_call(3, "submit_patch", {}),
                tool_response(4, "submit_patch", {"status": "ok"}),
                tool_call(5, "submit_patch", {}),
                tool_response(6, "submit_patch", {"status": "ok"}),
            ],
        }

        def observe(task: str) -> dict:
            return FAIR_EVAL.detect_retry_behavior(fixtures[task])

        task_11194 = observe("fastapi_11194")
        self.assertFalse(task_11194["retry_snapshot_observed"])
        self.assertGreater(task_11194["repeated_identical_tool_calls"], 0)
        self.assertGreater(task_11194["test_failed_text_with_zero_exit"], 0)

        task_13537 = observe("fastapi_13537")
        self.assertTrue(task_13537["retry_snapshot_observed"])
        self.assertFalse(task_13537["retry_edit1_success_observed"])
        self.assertGreaterEqual(task_13537["malformed_edit_calls"], 2)

        task_14303 = observe("fastapi_14303")
        self.assertTrue(task_14303["retry_snapshot_observed"])
        self.assertTrue(task_14303["retry_edit1_success_observed"])
        self.assertFalse(task_14303["retry_attempt1_after_edit"])

        task_14371 = observe("fastapi_14371")
        self.assertGreater(task_14371["retry_attempt1_marker_count"], 0)
        self.assertFalse(task_14371["retry_sequence_valid"])
        self.assertGreater(task_14371["submit_patch_count"], 1)
        self.assertGreater(task_14371["pytest_xfailed_reported"], 0)


if __name__ == "__main__":
    unittest.main()
