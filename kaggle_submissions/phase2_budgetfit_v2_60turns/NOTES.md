
**Status:** LB **0.15** (ref **58536963**, submitted 2026-11-19). Below v1 — do not resubmit.

## What changed
Heavier single-agent prompt vs v1: removed `write_file`, added names-first localization, FastAPI alias/may_v1 cookbooks, patch verification loop, anti-scratch rules. Budget 8 min / 28 calls / 60 turns / 240s; `temperature` 0.12.

## Why
Hypothesis: cookbooks + anti-scratch would lift above 0.17 without multi-agent/LoRA (those measured worse on team LB).

## Result
- **Kaggle LB: 0.15** (ref 58536963) — no lift vs v1 0.17
- Same failure mode as budgetfit_v11: extra instruction/load can delay first edit
- Local package/zip validation: **PASSED** (2026-11-24)
- 5-task dry-run: **not run** (API direct submit)

## Dry-run
Set Cell 1: `SUBMISSION = 'phase2_budgetfit_v2_60turns'`
