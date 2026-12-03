# Phase 2 — budgetfit_v1

Public Budget-Fit single agent. **Our LB score: 0.13** (Nov 13–14 upload, ref **58324324**). Tied fast_v3/v4 — no lift.

Same four files as the public bundle that scored **0.17** twice for others (Kaggle refs 58109075 and 58144231). One later identical upload scored **0.01** when scoring broke. Usual range for this zip is about **0.13–0.18** (LB noise). Do **not** resubmit identical v1.

## Source

Public Kaggle notebook [Gemma 4 Agent: Budget-Fit Single Agent](https://www.kaggle.com/code/verracodeguacas/gemma-4-agent-budget-fit-single-agent) by Wilmer E. Henao (Apache 2.0). Copied from [SebAustin/gemma4-developer-agent](https://github.com/SebAustin/gemma4-developer-agent) `submissions/v5_budgetfit` (bundle hash `a975adbcd250`).

## What is in the zip

One model: `gemma-4-31b-it-qat-w4a16-ct`. No second agent. No LoRA.

| Knob | Value |
|---|---|
| Time / calls / turns | 8 min / 28 / 80 |
| Command timeout | 240 s |
| Thinking | 4096, thoughts included |
| Sampling | temp 0.2, top_p 0.95, no top_k, output 8192 |
| Pace | edit a source file by call 12 |

`NOTES.md` stays out of the zip.

## Submit

Direct upload. This zip is a few KB, so no Kaggle notebook run is required. On the competition page, upload `~/Downloads/submission.zip`. One upload uses the daily slot.
