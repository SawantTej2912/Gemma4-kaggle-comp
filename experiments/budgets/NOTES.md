# Budget / sampling ablations

Copy a chosen yaml into a `kaggle_submissions/phase2_*/` folder as `eval_config.yaml`, then zip that folder for Kaggle. Change **one** knob per run.

**Current best budget:** `eval_8m_28.yaml` = the Budget-Fit config (8 min / 28 calls / 80 turns / 240 s commands, with thinking 4096 and 8192 output tokens in `configs/sampling.yaml`). `phase2_budgetfit_v9` / `v10` scored **0.17** with it; identical v10 files later drew **0.18** as v3. Merge = v10.

## Measured on LB

| Setting | Where | Result |
|---|---|---|
| 5 min / **15** calls | `phase2_fast_v2/` | **0.08** — too few calls; do not resubmit |
| **6** min / 30 calls, think 512 | `phase2_fast_v3/` / `v4`, `phase2_pipeline_v1` | **0.13** |
| **4.5** min / 26 calls, think 512 | `phase2_pipeline_budget45` | **0.13** — no change vs 6 min |
| **7** min / 40 calls | `phase2_lora_v1` first zip | **Notebook Timeout** (ref 58114338) — LoRA is slower than the base model |
| **5.0** min / 30 calls | `phase2_lora_v1` retry | **0.10** (ref 58147267); no timeout, still below fast |
| **8** min / 28 calls / 80 turns, think 4096 | `phase2_budgetfit_v1` / `v2` | **0.13** / **0.12** |
| same | `phase2_budgetfit_v9` / `v10` (prompt changes only) | **0.17** / **0.17** (v10 redraws: **0.13**, **0.18** as v3) |
| same | `phase2_budgetfit_v11` / `v12` | **0.15** / **0.15** |
| same | `phase2_staticgate_v4` / `phase2_verify_loop_v1_8min_b` | **0.15** / **0.15** — same budget, extra steps; no lift vs v10 |

## Measured locally (no LB submit)

| Setting | Agent | Local result | Lesson |
|---|---|---|---|
| think 512 → **2048**, still 6 min | `phase2_pipeline_think2048` | val18 8/17, **7 empty patches**, 9 timeouts | More thinking needs more time |
| Budget-Fit budget on a 3-stage pipeline | `phase2_pipeline_v2_big` | val18 7/17, 371 s/task | A pipeline pays the thinking cost three times |
| Budget-Fit budget on a single agent | `phase2_names_first_big` | val18 6/17 | Budget alone does not lift a weak prompt |
| 28 → **32** calls | `budgetfit_v10` (`-c32` run) | val32 15/32 (v10: 16/32) | No gain; failures are wrong fixes, not lack of calls |
| temperature 0.2 → **0** | `budgetfit_v10` (`-t0` run) | val32 15/32 | No gain |

## Rule of thumb (revised Nov 22)
- The 12-hour limit for about 120 tasks allows about **6 min on average**, not as a cap. The 8-minute cap works because most tasks finish in 2–5 minutes (v10 mean 254 s locally); only a few use the full 8.
- Thinking budget and time limit go together: 4096 thinking needs about 8 min; at 6 min keep thinking at 512.
- Calls, temperature and small time changes are inside run-to-run noise (identical v10 files scored 0.17 / 0.13 / 0.18). Do not spend a daily submit on them. See `logs/experiments/error_analysis.md`.
- LoRA adapters are slower than the base model: v1 used ≤5 min; Phase 4 `phase2_lora_v2` uses 7 min on the v10 base (not LB submitted).

## Local variant files

| Variant | max_time_minutes | max_tool_calls | Status |
|---|---|---|---|
| `eval_8m_28.yaml` | 8 | 28 | **Current best** (Budget-Fit seats 0.17; same budget drew 0.18) |
| (fast_v3/v4 in phase folders) | 6 | 30 | 0.13 with think 512 |
| `eval_5m_24.yaml` | 5 | 24 | Not submitted |
| `eval_4m_28.yaml` | 4 | 28 | Not submitted (4.5 min / 26 tested: 0.13) |
| `eval_8m_32.yaml` | 8 | 32 | Not submitted; 32 calls tested locally on v10: no gain |

LoRA live config lives in `kaggle_submissions/phase2_lora_v1/eval_config.yaml` (**5.0 / 30**). Details → `logs/experiments/failed_approach.md` + `HOW_TO_SUBMIT_LORA.md`.
