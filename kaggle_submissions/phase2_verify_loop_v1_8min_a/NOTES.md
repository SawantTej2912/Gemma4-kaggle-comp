# Phase 2 — verify_loop_v1_8min_a (Prathamesh arch 1)

**Architecture type:** Patch verification loop (open slot in `member_architectures.md`)  
**Parent:** `phase2_budgetfit_v9` (Group 4 seat LB **0.17**)  
**Status:** **LB 0.13** (ref **58636107**, submitted 2026-11-20 by Mankar). Below v10.

## Design decision (why)
One-shot edit agents often leave edge cases red. Force an **edit → targeted test → re-edit** loop (max 3 cycles) so the patch is tightened against the failure signal before submit.

## What changed vs budgetfit_v9
| Knob | budgetfit_v9 | this agent |
|---|---|---|
| Verify policy | ≤2 verify calls then stop | **Up to 3 edit↔test cycles** when failure matches the issue |
| Prompt | Fast minimal fix | Explicit TDD-style verification loop section |
| Tools / sampling / eval | 8m / 28 calls / think 4096 | **unchanged** (keep winning Budget-Fit knobs) |

## Hypothesis
Tasks that almost-pass will convert if the agent sees the failing assertion and makes a second/third micro-edit. Budget gates prevent timeout regressions.

## How to submit
1. Dry-run: set `SUBMISSION = 'phase2_verify_loop_v1_8min_a'` in `notebooks/group4_kaggle_5task_dryrun.ipynb`
2. Zip folder root (must contain `agent.yaml`) → rename to `submission.zip`
3. Upload to Kaggle (1 submit/day). This competition does **not** use `submission.csv`.

## Owner / credit
** Mankar** ([prathmesh0550](https://github.com/prathmesh0550)) — LB **0.13** (ref **58636107**, Nov 20).  
For GitHub Contributors: set `git config user.email "prathamesh.0550@gmail.com"` (GitHub-linked). Do not use a `*.local` machine email.

GitHub: `prathmesh0550`.
