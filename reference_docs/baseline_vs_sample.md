# Baseline vs official sample_submission (Phase 1)

Compared `agent/baseline/` (synced to `kaggle_submissions/phase1_baseline/`) to `data/raw/sample_submission/`.

| Item | Sample | Our baseline |
|---|---|---|
| Model | gemma-4-31b-it-qat-w4a16-ct | same |
| Tools syntax | bare names (`- run_command`) | aligned to sample |
| Graph tools | yes | no (Phase 1 minimal) |
| Sub-agent | code_analyzer | no |
| LoRA adapters | dummy main_lora / tool_lora | no |
| eval budgets | 60s / 10 calls / 1 min | 90s / 30 calls / 5 min |

Phase 1 goal is a **valid minimal** agent we can improve on, not copy the full sample.  
**Scores (early):** baseline **0.12**; fast_v3/v4 **0.13**. **Group 4 later best:** Budget-Fit v9/v10 **0.17**; public high **0.18** (v3 = v10). See `GROUP_STATUS.md` and `kaggle_submissions/HOW_TO_SUBMIT_BASELINE.md`.
