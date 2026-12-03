# Phase 2 — static_v1 (Prathamesh arch 2)

**Architecture type:** Static analysis pass (open slot in `member_architectures.md`)  
**Parent:** `phase2_budgetfit_v9` (Group 4 seat LB **0.17**)  
**Status:** ready to dry-run / zip — not yet submitted

## Design decision (why)
Bad edits often introduce syntax / import breakages that kill otherwise-correct logic. A mandatory **py_compile + ast.parse (+ package import)** gate after every edit catches those before pytest/submit.

## What changed vs budgetfit_v9
| Knob | budgetfit_v9 | this agent |
|---|---|---|
| Post-edit check | optional `py_compile` chained with diff | **Required static gate** before any pytest |
| Repair policy | general | Up to 2 static repairs; optional `git checkout` + smaller redo |
| Tools / sampling / eval | 8m / 28 / think 4096 | **unchanged** |

## Implementation note
No mypy/pyright dependency (offline wheels may omit them). Stdlib `py_compile` + `ast.parse` always works in the harness.

## How to submit
1. Dry-run: `SUBMISSION = 'phase2_static_v1'`
2. Zip folder → `submission.zip` (not CSV)
3. Upload (1/day); log score in `GROUP_STATUS.md` + `experiment_log.csv`

## Owner / credit
** Mankar** ([prathmesh0550](https://github.com/prathmesh0550)). On `main` (PR #23 / #35).
