# experiments/

**Agent configs for Phase 2 live in `kaggle_submissions/phase2_*/`** (edit there, then zip). `phase2_fast_v2/` (15-call cap) scored **0.08**. Do not resubmit it.  
This folder only holds **extras** that are not a full submit package:

| Path | What |
|---|---|
| `budgets/` | Optional `eval_config` variants (copy into a phase2 folder to try). Best: `eval_8m_28.yaml` (Budget-Fit seats **0.17**; same budget drew **0.18**) |
| `fair_eval/` | paired A/B evaluator, val18 batch aggregator and 42 regression tests for `phase2_*` (Self-Check LB **0.13**; revert-retry local negative) |
| `lora/` | LoRA research notes; LB agent is `phase2_lora_v1/` (**0.10**). Phase 4: `phase2_lora_v2/` trained (PR #17), not LB submitted |

Do not put duplicate `agent.yaml` trees here.
