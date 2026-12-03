
**Status:** LB **0.17** (ref **58487702**, submitted 2026-11-18).

## What changed
Single-agent Budget-Fit style package (`final_reproducible_v1`): permitted model `gemma-4-31b-it-qat-w4a16-ct`, official tools, focused repair prompt, budget 8 min / 28 calls (timeout 300s, 50 turns), sampling near-deterministic (`temperature` 0.08, thinking 4096).

## Why
Reproduce a strong Budget-Fit single-agent baseline independently under -owned folder naming for Phase 3 credit (no overwrite of team `phase2_budgetfit_*`).

## Result
- **Kaggle LB: 0.17** (ref 58487702)
- Local package/zip validation: **PASSED** (2026-11-24)
- 5-task dry-run (`group4_kaggle_5task_dryrun.ipynb`): **not run** (API direct submit)

## Dry-run
Set Cell 1: `SUBMISSION = 'phase2_budgetfit_v1_50turns'`
