
**Status:** val18 dry-run **8/17** (ties v9 8/17), 1 empty, 0 polluted patches, 18.9 calls / 269 s per task. Submitted Nov 24 (ref 58849093), LB **0.15** (below v10).

Parent: `phase2_budgetfit_v9` (LB 0.17, Group 4 seat). `eval_config.yaml` and `configs/sampling.yaml` are byte-identical to v9; tools are the same.

## One change: verification loop (prompt step 3)
v9 allows at most 2 verify calls and then submits. Here the agent reproduces the issue with an **inline** check and loops until it passes:
```
edit → python3 -m py_compile FILE; python3 - <<'PY' (check from the issue) PY → EXIT=0? → submit
          ↑______________________ no, max 3 rounds ______________________|
```

## Why
- val18 analysis (`logs/experiments/val18_task_set.md`): the biggest failure group is **right file, wrong or incomplete fix** (7/17). Hidden tests are written from the issue text, so a check built from the issue is the closest proxy the agent has.
- `pipeline_v2` tried reproduce-first and scored **0.01** on the LB, most likely because every task wrote the same `/tmp/repro.py` while tasks ran concurrently. This agent never writes the check to disk: it is piped to `python3 -` from a heredoc, so nothing is shared between tasks and nothing ships in the patch.
- v9's batching rule keeps each round to one call (`py_compile` + check together).

## How it differs
- vs **budgetfit_v9**: edit → recheck loop (≤3 rounds) with an issue-derived check instead of ≤2 verify calls.
- vs **pipeline_v2** : single agent, no stages; the check is inline instead of a shared file.
- vs **critic_v1** : the agent checks itself; there is no second agent.

## Dry-run
`python3 scripts/make_dryrun_cell1.py phase2_verify_loop_v1_8min_b --notebook-out ~/Desktop/dryrun_verify_loop.ipynb` (17 val18 tasks; v9 = 8/17 there).
Note: the notebook runs tasks one at a time, so it cannot catch shared-file bugs. This design avoids files entirely for that reason.

## Result
| Run | Result |
|---|---|
| val18 dry-run (Kaggle L4 x4, notebook `rajeshparuchuri/group4-val18-rajesh-verify-loop-v1` v3) | **8/17**; pass: fastapi 9425, 13537, 14303, 14372, 14430, 14492, rich 3718, 3882 |
| LB | **0.15** (ref 58849093) |

The inline check worked: no scratch files in any patch. It did not raise the pass count over v9: the remaining failures are still "right file, wrong fix" (8) plus one empty patch (fastapi_11194, 28 calls without an edit).
