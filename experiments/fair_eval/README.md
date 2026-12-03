
> **Location (Nov 26):** moved from the repo root `fair_eval/` to `experiments/fair_eval/` to keep the project layout (experiment code lives under `experiments/`). Only path lines changed (repo root is now `parents[2]`; folder joins now `"experiments" / "fair_eval"`). The Kaggle evidence runs used the files at commit `0f557a2` (root path). Evaluator hashes before → after the path change:
>
> | File | SHA-256 used in the evidence runs (`0f557a2`) | SHA-256 now |
> |---|---|---|
> | `fair_eval.py` | `f4fd6ea61cc3be3a3887d8a548f07ea957e07cf8b0a1b9f8e659654b98759459` | `d8d3b40b8b207d16adc725abc8ce60a5ea4ace335cdceb93d75810435f6ee7f9` |
> | `fair_eval_observable_v1.py` | `c3b459fe13b5dfc4f0acaf7645aebb330ef9324787a99dbca828166421f728eb` | `9a1f62b23182eabb6bfad8838cda5af82b1878ac490b3bfcbc1ce3d43100a926` |
>
> To reproduce an evidence run byte-for-byte, check out `0f557a2`. The tests pin the new hashes and pass 42/42.


`fair_eval.py` runs a paired A/B comparison of the reference (`phase2_fast_v3`, LB 0.13) and a selected architecture on Kaggle. `fair_eval_observable_v1.py` and `fair_eval_batched_v1.py` add the frozen observability and deterministic-batch support used for the final Architecture 2 v2 evaluation. Select the candidate with `--candidate`. The workflow reuses the team's canonical dry-run setup (`notebooks/group4_kaggle_5task_dryrun.ipynb`) **without** its gold-patch AUTO-APPLY block.

**Status:** Architecture 1 completed two separate smoke comparisons: the historical notebook-only run scored 3/4 versus 2/4, while a later complete-evidence run scored 2/4 versus 3/4. Architecture 2 v1 and v2 completed smoke comparisons, and v2 completed a strict six-batch `val18` evaluation: fast_v3 9/17 versus v2 5/17, exact paired p=0.125, zero infrastructure errors, and zero genuine retry activations. These local evaluations remain separate from leaderboard submissions. **Later LB:** Self-Check scored **0.13** (ref 58966243), and Revert-and-Retry v2 scored **0.13** (ref 59032229). Group 4 public best remains Budget-Fit **0.18** (v10 files); merge seats **0.17**.

## Stages

Each stage is a separate command. Nothing chains automatically.

| Stage | Needs GPU | What it does | Output (under `/kaggle/working/fair_eval/`) |
|---|---|---|---|
| `check` | no | Resolves task sets, verifies the 4 embedded support wheels against `dependency_bundle/manifest.json`, checks that the two agents differ only in `name` and prompt, and scans shipped agent files for known-answer tokens | printed only |
| `env` | no (but use the GPU session) | Installs the offline runtime exactly as the canonical notebook does: CPython 3.13 check first, wheelhouse, cp313 support wheels, torch 2.10 / torchvision 0.25 / torchaudio 2.10 (cu128), vLLM 0.19.1, then an import probe in a fresh interpreter | `env/env_report.json` |
| `controls --task-set S` | no | For every task in `S`: gold patch and empty patch, each verified in its own control-only sandbox | `controls/S/<run>/controls.json`, `controls.csv`, `logs/` |
| `compare --task-set S` | L4 ×4 | Runs both agents on the gold-valid tasks of `S`, alternating which agent goes first per task | `runs/S/<run>/…` (see Outputs) |

Task sets (exact repository IDs, never inferred):

| Set | Source | Size |
|---|---|---|
| `smoke5` | `TASK_IDS` in Cell 1 of the canonical dry-run notebook | 5 |
| `val18` | "Tasks" table in `logs/experiments/val18_task_set.md` | 18 listed (the team recorded 17 gold-valid; the controls decide here) |
| `val32` | `val_ids` in `data/splits/local_split.json` | 32 |

Run order: `check` → `env` → `controls smoke5` → `compare smoke5` → review → `controls val18` → `compare val18` → review → (if GPU time allows) `controls val32` → `compare val32`. `compare val18` refuses to start without a finished `smoke5` comparison, and `val32` without `val18`, unless you pass `--skip-order-check`.

## Contamination safeguards

- **No answer injection.** The canonical notebook's `_apply_known_good_patch` / `_start_v1h` code is not reused. The only sandbox start hook (`install_dependency_hook`) copies test-helper packages into the sandbox venv and does nothing else.
- **Gold patches stay in controls.** The task's gold patch is read in exactly one place (`run_controls()`; `check` fails if that changes). It is passed in memory to the official `verify_task` in a sandbox created only for that control. The harness scratch results directory of each control is deleted afterwards. Controls run in a separate process before any agent runs.
- **Agents are checked first.** Before every comparison, the copied agent folders must differ only in `name` and `instruction` (with `!include` resolved), use the declared model, ship no adapters, and contain no known-answer tokens (`known_good`, `AUTO-APPLY`, `FORCE_GOLD`, task IDs, or the `may_v1` / `validation_alias` / `field_alias` hints that earlier team prompts carried). Only the four files that would ship in the zip are copied.
- **Raw patches are scored unchanged.** Patches and test logs are saved exactly as the harness returns them. There is no sanitising step.
- **Gold-invalid tasks are excluded.** If a gold patch fails, the task is `env_invalid_gold_failed`. If an empty patch passes, it is `invalid_empty_passed`. Either way the task is not run or scored, and it is listed in `summary.json` under `not_scored`.
- **Access audit.** If the harness exposes tool-call records, any record mentioning `/kaggle/input`, `tasks.jsonl`, `known_good`, or the controls folder is listed in `suspicious_access_markers`.

**Known limit.** In the subprocess sandbox the agent runs on the same machine. The competition's own `tasks.jsonl` (which contains gold patches) and the repository snapshot (whose canonical notebook embeds two known-good patches) are mounted read-only under `/kaggle/input`. This is the same as every team dry-run. The access audit can only flag such reads when tool records are available.

## Dependency strategy

Same as the canonical notebook (team records show gold controls passing with it), minus AUTO-APPLY:

- Sandbox test helpers are the 4 wheels embedded in the canonical notebook (asttokens 3.0.2, dirty-equals 0.11, executing 2.2.1, inline-snapshot 0.35.4), each checked by SHA-256 against `dependency_bundle/manifest.json`, plus the newest `starlette-0.*` and `anyio-4.*` wheels found in the wheelhouse or competition wheels.
- Nothing else is injected into sandboxes. pytest, rich, packaging, and typing-extensions come from the harness environment, so there is no typing-extensions pin. inline-snapshot declares `typing-extensions` without a version.
- No downloads, and no new wheel dataset. The 16-wheel bundle in `dependency_bundle/` is not used.
- As in the canonical notebook, the test-helper folder is also put on `sys.path` and `PYTHONPATH` of the evaluation process. Both agents get the same environment, and `compare` refuses to run if its helper wheels differ from the controls run.

## Kaggle inputs

| Input | Kaggle source |
|---|---|
| Competition data (`tasks.jsonl`, `snapshots/`, `graphs/`, `embeddings/`, `wheels/`) | Competition **Google — The Gemma 4 Developer Agent** |
| Official wheelhouse | Dataset `metric/gemma-4-developer-agent-wheelhouse` |
| Model | `google/gemma-4` → `other` → `gemma-4-31b-it-qat-w4a16-ct`, version **2** |
| cp313 support wheels + torchvision 0.25 + torchaudio 2.10 | Dataset `snehasjsu/group4-cp313-wheels` (named in the canonical notebook) |
| torch 2.10 cu128 | Dataset `group4-torch210` (named in the canonical notebook; check the owner on Kaggle) |
| This repository | A **private** dataset you create from this branch (below) |

Repository dataset contents (keep the paths; no `.git`, no credentials, no zips):

```
kaggle_submissions/phase2_fast_v3/
kaggle_submissions/phase2_selfcheck_v1/
kaggle_submissions/phase2_revert_retry_v1/
experiments/fair_eval/
notebooks/group4_kaggle_5task_dryrun.ipynb # read for the 5 task IDs and the 4 embedded wheels only
logs/experiments/val18_task_set.md
data/splits/local_split.json
```

## Step-by-step on Kaggle

1. Create a new Kaggle notebook (do not commit it; team rule: no per-agent notebooks in the repo). Settings: **Accelerator GPU L4 ×4**, **Internet off**, persistence on for `/kaggle/working` if you want to resume.
2. Add all inputs from the table above.
3. Cell 1, locate the script:
   ```python
   import sys
   from pathlib import Path
   FAIR = next(Path('/kaggle/input').rglob('fair_eval/fair_eval.py'))
   PY = sys.executable
   print(FAIR, PY)
   ```
4. Cell 2: `!{PY} {FAIR} check --candidate phase2_revert_retry_v1`. It must end with "Static checks passed" and show `Config check: yaml_resolved`. Use `phase2_selfcheck_v1` to reproduce Architecture 1.
5. Cell 3: `!{PY} {FAIR} env`. It must print `Runtime OK` with torch 2.10 and 4 GPUs.
6. Cell 4: `!{PY} {FAIR} controls --task-set smoke5`. Read the valid count and the not-scored list.
7. Cell 5: `!{PY} {FAIR} compare --task-set smoke5 --candidate phase2_revert_retry_v1`. This starts vLLM once (up to 20 min) and runs 2 × (gold-valid) tasks.
8. Download `/kaggle/working/fair_eval/` (or Save Version) and review it before going on.
9. If the smoke run is clean, repeat 6–8 with `--task-set val18`, then decide on `val32` from the results and remaining GPU quota. As a rough guide (assumption): about 2 × N × 4–6 min plus vLLM start-up.

## Outputs of `compare`

```
runs/<set>/<run>/
  manifest.json task IDs, scored IDs, controls file + hash, model path, GPUs, limits,
                             agent file hashes, test-dep wheel hashes, fair_eval.py hash
  agents/<arm>/ the exact 4 shipped files each agent ran with
  <arm>/<task>.raw.patch raw agent patch, unchanged
  <arm>/<task>.test.log harness test output
  <arm>/<task>.result.json all result attributes the harness exposes + list of harness files written
  <arm>/<task>.tool_records.json tool-call records found (empty list if none exposed)
  <arm>/harness_results/ whatever the harness itself wrote (traces, if any)
  results_incremental.csv written after every task
  comparison.csv one row per task per arm
  paired.csv per task: both_pass / reference_only / candidate_only / neither
  summary.csv, summary.json per-arm totals, paired counts, exact two-sided sign test on discordant pairs
```

Fields the harness does not expose are `null` (for example tool calls, timeouts, `self_check_observed`). `null` is unknown, not false. Per-arm totals count every task the arm ran, including its own infrastructure errors. `paired.csv` excludes a task when either arm had an infrastructure error.

## Before trusting a result

- `env_report.json`: probe return code 0, torch 2.10, 4 GPUs, no unexpected install failures.
- `controls.json`: every scored task has gold PASS and empty FAIL. Team records suggest two tasks may come out gold-invalid: `fastapi_15785` (gold failed in the sandbox, `val18_task_set.md`) and `fastapi_14186` (gold needed a "formfeed harness override", `experiment_log.csv` row of 2026-11-01). This script applies no such override.
- `manifest.json`: `gold_patch_injection: false`; agent hashes match this branch.
- `result.json` / `tool_records.json`: confirm the harness exposes tool records. Otherwise self-check use and the access audit are unknown.
- For Self-Check, candidate `self_check_observed` should be true on most tasks; reference should be false.
- For Revert-and-Retry, inspect `retry_first_test_failed`, `retry_revert_observed`, `retry_second_attempt_observed`, `retry_triggered_observed`, and `retry_protocol_valid`. A task that passes its first test correctly has no retry.
- One run is noisy: identical zips have varied by up to 6 tasks on the LB (`logs/experiments/failed_approach.md`).

## Deterministic batch aggregation

The final Architecture 2 evaluation uses `val18_batches_v1.json` to declare six batches and the global task order. `aggregate_val18_batches.py` consumes the six preserved evidence ZIPs and refuses incomplete, corrupt, duplicated, reordered, or configuration-incompatible evidence. Cross-batch dependency comparison ignores only the two batch-local absolute paths `testdeps_site` and `wheels_merged`; all substantive wheel, package, installation, site-entry, evaluator, control, architecture, model, and limit evidence remains exact.

The regression suite is:

```bash
python -m unittest discover -s experiments/fair_eval -p 'test_*.py'
```

The final local run passed 42/42 tests and generated an aggregate for 17 tasks, 34 sessions, and six complete batches with zero infrastructure errors. Raw ZIPs, extracted traces, control bundles, and aggregate outputs stay outside Git. Per-agent evaluation notebooks also stay outside Git under the team policy.

## Historical files

- `notebooks/selfcheck_fair_eval.ipynb`: the earlier notebook version (never executed). It is preserved outside Git and excluded from this PR under the team's no-per-agent-notebook policy.
- `dependency_bundle/`: the earlier 16-wheel offline bundle plan. Not used by `fair_eval.py`, except `manifest.json` for the 4 support-wheel hashes.
