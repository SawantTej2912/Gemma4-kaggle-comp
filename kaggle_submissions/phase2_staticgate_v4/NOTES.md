
**Architecture type:** Static-analysis gate (distinct from Budget-Fit and verify-loop).

## What / why
After every edit, require `py_compile` (+ import when possible) before further exploration or `submit_patch`. Hypothesis: many failures are broken syntax/imports; a hard static gate reduces invalid patches.

## Base knobs
Model `gemma-4-31b-it-qat-w4a16-ct`; 8 min / 28 calls / 80 turns / 240s; think 4096.

## Result
- Kaggle LB 0.15 (ref 58963575). Static gate did not lift above the 0.18 primary.
- Local package/zip validation: run at submit time
- Kaggle LB: **0.15** (ref 58963575, submitted 2026-11-26, scored 2026-11-27). Below arch 1 (0.18).
- Dry-run: not run

## Dry-run
`SUBMISSION = 'phase2_staticgate_v4'`
