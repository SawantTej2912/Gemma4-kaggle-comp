# Phase 2 — budgetfit_v2

Same Budget-Fit **model / eval / sampling** as `phase2_budgetfit_v1`. **Prompt-only** delta (edit recovery / verify cap / git diff→submit).

**Our LB score: 0.12** (Nov 14–15 upload, ref **58360550**). Below v1 / fast **0.13** — no lift. Do **not** resubmit.

## What changed vs v1

| Keep identical | Prompt-only adds |
|---|---|
| 8 min / 28 calls / 80 turns / timeout 240 | Issue text = literal hidden-test spec |
| think 4096, thoughts on, temp 0.2 | `edit_file` recovery after 2 fails (heredoc replace) |
| Same 9 tools; graph tools still banned in prompt | Verify ≤ 2 calls |
| Same model `gemma-4-31b-it-qat-w4a16-ct` | Always `git diff` then `submit_patch` |

## Zip

`agent.yaml`, `eval_config.yaml`, `configs/sampling.yaml`, `prompts/system.md`.  
`NOTES.md` stays out of the zip.
