
**Status:** val32 **14/32**, **5 empty patches**, mean 279 s (v10: 16/32, 1 empty, 254 s). **Failed the gate; not submitted.** v10 stays the merged agent.

## Result (Nov 22)
| | v10 | v13 |
|---|---|---|
| Pass | 16/32 | 14/32 |
| Empty patches | 1 | **5** |
| Mean seconds | 254 | 279 |

- Gained `fastapi_14791` (a flaky wrong-fix task, so the compare-with-issue check may have helped once). Lost `fastapi_14430`, `fastapi_14873` (passed in all 4 earlier runs) and `fastapi_15589`, all three as **empty patches**.
- Multi-file tasks: 0/6, the same as v10. The call-site sweep did not get the agent to edit more files (still 1 file on 4 of 6 tasks).
- **Why (from traces):** "run the issue's own example" made the model write repro scripts *before* editing, against the prompt's order. On `fastapi_14873` the first edit came at call 23 and failed to apply. On `fastapi_15589` it wrote 5 repro scripts and made the first edit at call 32. On `fastapi_14430` it never edited. Same failure as v11: anything that delays the first edit becomes an empty patch.
- Gold controls 3/3; empty control failed. Scratch files in patches: 0 (v10: 2), so the unique-name rule worked.

## Lesson
Mentioning a check step anywhere in the prompt pulls it forward. A verify step has to be enforced by structure (a separate stage after the edit), not by prompt order. The pipeline architecture does that, but it pays the thinking cost per stage.

Parent: `phase2_budgetfit_v10` (LB 0.17, rerun 0.13; val32 16/32). `agent.yaml`, `eval_config.yaml` and `configs/sampling.yaml` are byte-identical to v10. Prompt changes only, all **after the first edit**: v11 showed that anything added before the first edit raises empty patches.

## Why (from `logs/experiments/error_analysis.md`)
v10's 16 val32 failures: 6 missed files in multi-file fixes, 6 wrong fixes in the right file, 3 wrong file, 1 empty. Across 4 runs, 12 tasks always pass, 15 never pass, and 5 are flaky; all score differences come from those 5, whose failures are wrong fixes.

## Changes
1. **Call-site sweep:** one `git grep` for the changed name right after the first edit, then update other definitions, sync/async twins, compat copies and call sites. Targets the small multi-file tasks (2–4 files).
2. **Compare with the issue:** check with the targeted test or the issue's own example (`python -c`), and compare the output with what the issue says should happen. At most one correction. Targets wrong fixes in the right file, including the flaky tasks.
3. **Unique scratch names:** prefer `python -c`; any file goes in `/tmp` with a unique name. Avoids the shared-file failure that sank `pipeline_v2` (LB 0.01).

## Gate
Submit only if val32 ≥ 17/32 with no more empty patches than v10 (1) and mean time ≤ ~270 s. A single run moves by ±1 task, so 16/32 is a tie.
