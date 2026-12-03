# Phase 2/3 — loop_refiner_v1 (Tejas, Architecture 2)

**Architecture type:** Asymmetric `LoopAgent` Refine-and-Complete  
**Status:** Built & locally validated; ready for Kaggle val18/val32 dry-run and LB submission.  
**Owner:** Tejas Nandkishor Sawant

---

## Architecture Diagram

```text
SequentialAgent (loop_refiner_v1_developer_agent)
 ├── Stage 1: fast_solver_agent (LlmAgent)
 │ • thinking_budget: 2048 (fast localization + first edit)
 │ • tools: run_command, read_file, edit_file, get_status
 │ (NO submit_patch, NO write_file)
 │ • prompt: lean Budget-Fit v10 core (zero post-edit clutter)
 │ • output_key: initial_fix
 │
 └── Stage 2: refine_loop (LoopAgent, max_iterations: 2)
       └── auditor_completer_agent (LlmAgent)
             • thinking_budget: 4096 (deep multi-file & spec audit)
             • tools: run_command, read_file, edit_file, get_status, submit_patch
               (NO write_file)
             • reads: {problem_description?}, {initial_fix?}, {audit_state?}
             • Pass 1: batched git diff + py_compile + sibling git grep + inline python3 - <<'PY' check
                 ├─ Clean & passing → calls submit_patch (ends session; Pass 2 costs 0 calls)
                 └─ Missed sibling / failed spec → repairs + outputs STATUS: REPAIRED (triggers Pass 2)
             • Pass 2 (only if Pass 1 repaired): re-verifies inline + hygiene check + submit_patch
```

---

## Why This Architecture (Grounded in Group 4 Error Analysis)

Directly targets the exact failure modes measured in `logs/experiments/error_analysis.md` and `logs/experiments/failed_approach.md`:

1. **Solves the single-prompt procrastination paradox (`v11`/`v12`/`v13`):**
   Adding post-edit checks or call-site sweeps to a single prompt caused empty patches to jump from 1 → 5 because the model delayed its first edit. Putting auditing/sweeping inside Stage 2 (`LoopAgent`) enforces it **structurally after Stage 1 has already edited**, while keeping Stage 1's prompt lean like `budgetfit_v10` / `budgetfit_v10_resubmit` (0.17–0.18).
2. **Directly attacks the top two failure categories of `v10` (12/16 failures on val32):**
   - **Missed sibling/call-site files (6/16):** Stage 2 runs an explicit `git grep` on modified symbols across non-test source to catch missed compat/twin/caller files.
   - **Right file, wrong fix (6/16) & flaky tasks (5/32):** Stage 2 verifies actual runtime behavior against `{problem_description?}` using an **inline** `python3 - <<'PY'` check (zero disk files, immune to the shared `/tmp/repro.py` concurrency bug that dropped `pipeline_v2` to `0.01`).
3. **Avoids 3× thinking latency (`pipeline_v2_big` 371s / 7 timeouts):**
   Asymmetric thinking budgets (`2048` for fast localization/first edit → `4096` only for deep post-edit audit/repair) plus zero Pass 2 overhead when Pass 1 already passes and calls `submit_patch`.
4. **Zero scratch-file pollution by construction:**
   Neither sub-agent has `write_file`, and Stage 2 checks `git status --short` before `submit_patch`.

## Distinct From All Teammates & Tejas Arch 1
- **vs Tejas Arch 1 (`phase2_verify_loop_v1_6min`):** Arch 1 was a single `LlmAgent` on `fast_v4` (6m/30/think 512) using `/tmp/repro_verify.py`. Arch 2 uses ADK `LoopAgent` + asymmetric thinking (2048→4096) + Budget-Fit 8m/28 envelope + structural sibling sweep + strictly inline verification.
- **vs `pipeline_v1`:** 3-stage `locator → fixer → reviewer` split localization (already 91% solved) and paid 3× overhead. Here Stage 1 both localizes and edits cleanly; Stage 2 is a bounded `LoopAgent` focused on sibling completion + inline spec repair.
- **vs `critic_v1`:** Used optional `agent_tool` (empty conversation history, 7/17 polluted). Here `LoopAgent` runs unconditionally after Stage 1 and can directly repair and re-verify.
- **vs Prathamesh `diffguard_v1`:** 2-stage `SequentialAgent` focused only on diff hygiene/cleanup; no `LoopAgent`, no asymmetric thinking, no sibling-file sweep or inline spec loop.
- **vs / / single-agent Budget-Fit:** Single `LlmAgent` with no structural post-edit loop.

---

## Dry-Run (Kaggle)

Generate Cell 1 or a filled-in copy of the canonical notebook (do **not** commit the generated notebook):

```bash
.venv/bin/python scripts/make_dryrun_cell1.py phase2_loop_refiner_v1 \
  --notebook-out /tmp/dryrun_tejas_loop_refiner_v1.ipynb
```

Upload `/tmp/dryrun_tejas_loop_refiner_v1.ipynb` to Kaggle → GPU L4 ×4 · Internet Off → Save & Run All.
Gate: beat `budgetfit_v9` (`8/17` on val18) with `0` polluted patches and `≤1` empty patches.

## Build Submission ZIP

```bash
.venv/bin/python scripts/build_submission_zip.py \
  --package-dir kaggle_submissions/phase2_loop_refiner_v1 \
  --out kaggle_submissions/submission.zip \
  --no-validate
```

> Note: `scripts/validate_submission_package.py --zip` only inspects root `agent.yaml` for `model:`, which does not recursively check `sub_agents/*.yaml` on `SequentialAgent` roots. Always validate the package directory (`--package-dir`) plus archive member layout.

## Submission result (Nov 27)
- Submitted as `submission.zip` (ref 59032526). Kaggle status: COMPLETE, **no score**, error "Notebook Timeout" (submission notebook exceeded the allowed runtime).
- Likely cause (not confirmed): the 12 h limit covers all tasks including setup. With about 120 hidden tasks at 8 min each, the worst case is about 16 h.
- Status: **do not resubmit as-is.** Proposed fix, not applied: set `max_time_minutes` to 5.5 in `eval_config.yaml` (about 11 h at 120 tasks), then dry-run before submitting.
