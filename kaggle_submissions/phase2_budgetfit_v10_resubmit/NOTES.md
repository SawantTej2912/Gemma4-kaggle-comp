
**Status:** LB **0.18** (ref **58757014**, submitted 2026-11-23). **Group 4 public best.** Files = `budgetfit_v10` (redraw, not a new architecture).

## What changed
Phase 3 recovery after v2 scored 0.15. Restored the proven Budget-Fit **v10** short prompt + knobs (8 min / 28 calls / 80 turns / 240s, temp 0.2, thinking 4096, `write_file` kept). Model unchanged: `gemma-4-31b-it-qat-w4a16-ct`. Single root agent only.

## Why
v2’s longer rewrite underperformed. Hypothesis: return to the clean v10 recipe recovers the 0.17 band and can beat noisy draws without multi-agent/LoRA.

## Result
- **Kaggle LB: 0.18** (ref 58757014)
- Local package/zip validation: **PASSED** (2026-11-24)
- 5-task dry-run: **not run** (API direct submit)

## Dry-run
Set Cell 1: `SUBMISSION = 'phase2_budgetfit_v10_resubmit'`
