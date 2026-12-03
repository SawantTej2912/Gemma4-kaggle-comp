
**Status:** val18 dry-run **6/17**, not submitted (below v9 8/17, and 7/17 patches ship scratch files).

Parent: `phase2_budgetfit_v9` (LB 0.17, Group 4 seat). Coder `eval_config.yaml`, `configs/sampling.yaml` and tools are identical to v9.

## One change: post-edit critic
```
coder (v9): locate → edit → check ──► patch_reviewer_agent (agent_tool, read-only, ≤3 calls, thinking 1024)
                                        git diff · py_compile + import · git grep other call sites
           ◄── VERDICT: APPROVE | FIX (≤3 items)
coder: apply FIX items (≤3 edits) → git diff → submit_patch
```

## Why
- val18 analysis (`logs/experiments/val18_task_set.md`): **right file, wrong or incomplete fix** is the largest failure group (7/17), and multi-file fixes (14371, 14978, 3675) fail because only some files are changed. The reviewer's job is exactly that: compare the diff to the issue as a literal spec and look for other sites needing the same change.
- A reviewer that did not write the patch avoids self-review bias; it sees only the issue and the diff.

## How it differs
- vs **multagent_v1** (arch 1, 0.08): the sub-agent runs *after* the edit (critic), not before (analyzer).
- vs ** pipeline_v1** (0.13): there, a fixed third stage edits and submits, and every stage pays the full thinking cost. Here the reviewer is optional (skipped after call 20 / ~6 min), read-only, short, with less thinking; the coder owns every edit.
- vs **verify_loop_v1** : an independent reviewer instead of the agent's own check.

## Implementation notes
- `agent_tool` sub-agents start with an empty conversation, but session state is copied in: the reviewer reads the issue from `{problem_description?}` (HARNESS_README §5.1). The coder only passes `CHANGED:` and `PACKAGE:`.
- Reviewer tool calls count toward the shared 28-call budget (HARNESS_README §6), hence the ≤3-call cap.
- Reviewer writes no files (safe with concurrent tasks). `skip_summarization: true` passes the verdict through unedited.
- Unknown until the dry-run: whether the reviewer's tool calls count toward the coder's 28-call cap. Watch `tool_calls` in triage.

## Dry-run
`python3 scripts/make_dryrun_cell1.py phase2_critic_v1 --notebook-out ~/Desktop/dryrun_critic.ipynb` (17 val18 tasks; v9 = 8/17 there).

## Result
| Run | Result |
|---|---|
| val18 dry-run #1 | 0/17: every task failed in `compile_submission` (YAML `ScannerError`: unquoted `Input:` in `patch_reviewer.yaml` description). Fixed in b12f615. |
| val18 dry-run #2 | **6/17**, 2 empty, **7 polluted**, 22.1 calls / 333 s per task |

Why it lost to v9 and verify_loop:
- The reviewer's calls share the 28-call budget, so 6 tasks hit the cap and 2 ended without an edit.
- The coder wrote `reproduce_issue.py` / `repro.py` into `/workspace`, which `submit_patch` includes in the diff (same failure class as pipeline_v2's LB 0.01). Not safe to submit.

Possible v2: forbid scratch files (inline checks as in verify_loop_v1), delete any before `submit_patch`, cap the reviewer at 2 calls.
