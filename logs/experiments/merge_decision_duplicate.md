# Phase 3 — Merge decision (Nov 22)

**Merged agent:** `agent/merged/`, byte-identical to `kaggle_submissions/phase2_budgetfit_v10/` (single `LlmAgent`, Budget-Fit budget, v10 prompt).

## Candidates and evidence

| Candidate | LB | Local (32-task val) | Decision |
|---|---|---|---|
| **budgetfit_v10** | **0.17**, rerun 0.13 | **16/32**, 1 empty, 254 s | **Merged** |
| budgetfit_v9 | **0.17** (rerun pending) | 16/32, 1 empty, 244 s | Equal evidence; v10's prompt is shorter and states one budget plan, so v10 is the base |
| budgetfit_v13 (v10 + call-site sweep + compare-with-issue + unique scratch names) | — | 14/32, **5 empty**, 279 s | Rejected (failed gate ≥17/32, ≤1 empty) |
| budgetfit_v11 (v10 + 4 localization rules) | 0.15 | 15/32, 5 empty | Rejected |
| budgetfit_v12 (v10 + broken-call recovery) | 0.15 | 15/32, 4 empty | Rejected |
| v10 with 32 calls / temperature 0 | — | 15/32 / 15/32 | Rejected (noise) |
| pipeline_v1 | 0.13 | val18 7/17 (v10-family 8/17 on the same tasks) | Rejected |
| names_first_v1 / ensemble_v1 (arch 1 / 3) | 0.12 / 0.10 | — | Rejected |
| fast_v3 / v4, retrieval_v2, multagent_v1, lora_v1 | 0.13 / 0.13 / 0.12 / 0.08 / 0.10 | — | Rejected |
| verify loop (Tejas, , Prathamesh), critic , static check / diff-guard (Prathamesh), final_reproducible | — | not run | Not on `main`, no dry-run; cannot be chosen on evidence |

## What the merged agent contains, and where each piece came from
| Piece | Origin |
|---|---|
| Single agent, 8 min / 28 calls / 80 turns / 240 s commands, thinking 4096, output 8192 | Public Budget-Fit agent (verracodeguacas, Apache 2.0), brought in by (`budgetfit_v1`) |
| "Hidden tests are written from the issue: use its names and messages literally"; edit by call 12; no graph tools | Budget-Fit prompt (v1/v2) |
| Edit recovery (re-read and retry with a smaller `old_string`) | (`budgetfit_v2`) |
| Batch shell steps into one `run_command` | (`budgetfit_v9`) |
| One consistent budget plan; title-only issue search; no backslash heredocs; source-only grep; `patch_size > 0` check | (`budgetfit_v10`) |
| Search source before keywords (`def`/`class` names) | (names_first study, carried into v10's "Find the code") |
| Scratch files in `/tmp` only | All teams' lesson; `pipeline_v2` (0.01) showed the cost |

## Why nothing more was merged
The error analysis (`error_analysis.md`) shows every v10-family configuration passes the same 12 tasks, fails the same 15, and differs only on 5 flaky tasks. Three attempts to add steps (v11, v12, v13) each **lowered** the local score, and all three raised empty patches: any extra instruction, even one placed after the edit, delays the first edit. The safest merge is the unchanged v10.

## Final Kaggle selection (Phase 4)
Select **v10** and **v9** (both 0.17) as the two final submissions unless a later candidate beats 16/32 locally *and* scores ≥0.17 on the LB.
