
**Architecture type:** Surgical minimal-diff (distinct from Budget-Fit and critic).

## What / why
No `write_file`; force tiny `edit_file` patches and a diff-stat self-check. Hypothesis: smaller focused diffs fail fewer hidden tests and avoid patch pollution.

## Base knobs
Model `gemma-4-31b-it-qat-w4a16-ct`; 8 min / 28 calls / 80 turns / 240s; think 4096.

## Result
- Local package/zip validation: run at submit time
- Kaggle LB: not submitted yet (submit after staticgate, next day)
- Dry-run: not run

## Dry-run
`SUBMISSION = 'phase2_surgical_v5'`
