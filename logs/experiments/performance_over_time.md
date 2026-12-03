# G.4 — Performance over time

Newest first.

| Date | Folder submitted | Architecture | Kaggle score | Notes |
| --- | --- | --- | --- | --- |
| Nov 28 | `phase2_revert_retry_v2/` | Bounded safe revert-and-retry | **0.13** | Ref 59032229; local val18 negative and separate. |
| Nov 26 | `phase2_selfcheck_v1/` | Final diff self-check | **0.13** | Ref 58966243 (PR #27). |
| Nov 26 | `phase2_staticgate_v4/` | Static-analysis gate | **0.15** | Ref 58963575. Below v3 (0.18). |
| Nov 24 | `phase2_verify_loop_v1_8min_b/` | Patch verification loop | **0.15** | Ref 58849093; val18 8/17; below v10. |
| Nov 23 | `phase2_budgetfit_v9/` (rerun) | Budget-Fit + batching (identical files) | **0.15** | Ref 58751212. Identical to the 0.17 draw. |
| Nov 23 | `phase2_budgetfit_v10_resubmit/` | Budget-Fit v10 resubmit | **0.18** | Ref 58757014. **Group 4 public best** (same files as v10). |
| Nov 20 | `phase2_budgetfit_v12/` | Budget-Fit, v10 + broken-call recovery | **0.15** | Ref 58597328. Folder not retained on `main`. Below v10. |
| Nov 19 | `phase2_budgetfit_v2_60turns/` | Budget-Fit + cookbooks | **0.15** | Ref 58536963. No lift. |
| Nov 19 | `phase2_budgetfit_v10/` (rerun) | Budget-Fit, identical files | **0.13** | Ref 58534768. Identical to the 0.17 draw. |
| Nov 18 | `phase2_budgetfit_v1_50turns/` | Budget-Fit | **0.17** | Ref 58487702. |
| Nov 18 | `phase2_budgetfit_v11/` | Budget-Fit, v10 + 4 localization rules | **0.15** | Ref 58495968. val32 15/32 with 5 empty patches. Below v10. |
| Nov 17 | `phase2_budgetfit_v10/` | Budget-Fit, prompt rewrite | **0.17** | Ref 58449389. Ties v9. val32 16/32. |
| Nov 16 | `phase2_budgetfit_v9/` | Budget-Fit + batching rule | **0.17** | Ref 58405808. First Group 4 **0.17**; val32 16/32. |
| Nov 14–15 | `phase2_budgetfit_v2/` | Budget-Fit | **0.12** | Ref **58360550**. Prompt-only delta; below v1/fast **0.13**. Do not resubmit. |
| Nov 13–14 | `phase2_budgetfit_v1/` | Budget-Fit | **0.13** | Ref **58324324**. Tied fast_v3/v4. Public ~0.17 not reproduced this draw. Do not resubmit identical v1. |
| Nov 13 | `phase2_pipeline_v2/` | Pipeline, reproduce-first fixer | **0.01** | Ref 58288232. val18 8/17 but broken on LB (likely shared `/tmp/repro.py` across concurrent tasks). Do not resubmit v2/v3. |
| Nov 12 | `phase2_pipeline_budget45/` | Pipeline, 4.5 min / 26 calls | **0.13** | Ref 58261221. val18 8/17. No lift vs 6 min. |
| Nov 11 | `phase2_ensemble_v1/` | Ensemble (arch 3: 3 parallel locators → fixer) | **0.10** | Ref 58246143. ParallelAgent crash on 1/5 dry-run tasks. Do not resubmit. |
| Nov 10 | `phase2_pipeline_v1/` | Pipeline (arch 2: locator → fixer → reviewer) | **0.13** | Ref 58212197. val18 7/17. Tied fast best. |
| Nov 8–9 | `phase2_lora_v1/` | LoRA | **0.10** | Ref **58147267** (5m/30). Below fast **0.13**. Do not resubmit. |
| Nov 8 | `phase2_lora_v1/` | LoRA | — (timeout) | Ref **58114338** Notebook Timeout (7m/40). |
| Nov 7 | `phase2_lora_v1/` dry-runs | LoRA | (local 3/5→4/5) | Train smoke + AB dry-runs; GATE_PASS only with notebook gold inject ≠ LB zip. |
| Nov 6 | `phase2_retrieval_v2/` | Graph retrieval | **0.12** | Minimal zip retry (ref 58038995). No lift vs fast 0.13. Do not resubmit. |
| Nov 6 | `phase2_multagent_v1/` | Multi-agent | **0.08** | Ref **58080069**. Scored ~Nov 7. Below fast **0.13**. Do not resubmit. Dry-run ≠ LB. |
| Nov 5 | `phase2_retrieval_v2/` | Graph retrieval | — (error) | Ref 58015858 Notebook Threw Exception; no score. |
| Nov 4 | `phase2_names_first_v1/` | Names-first (arch 1: single agent) | **0.12** | Ref 57992173. Dry-run 4/5. |
| Nov 3 | `phase2_retrieval_v2/` dry-run | Graph retrieval | (local 4/5) | Graph + cookbooks; think 256; 14371 params-only. |
| Nov 2 | `phase2_fast_v4/` | Fast loop | **0.13** | Ref **57910852**. Scored Nov 3; tied v3. Same 6m/30; no-write_file + prompt did not lift LB. Do not re-upload. |
| Oct 31 | `phase2_fast_v3/` | Fast loop | **0.13** | Scored Nov 2 (ref 57859685). Session 5 → 6 min. New LB best. Do not re-upload. |
| Oct 30 | `phase2_fast_v2/` | Fast loop | 0.08 | 15-call cap (ref 57823607). Worse. Do not resubmit. |
| Oct 29–30 | `phase2_fast_v1/` | Fast loop | 0.12 | Tied baseline (ref 57789284). No gain. |
| Oct 28 | `phase2_prompting_v1/` | Structured CoT | 0.06 | Plan–act–verify (ref 57749125). Below baseline. Do not resubmit. |
| Oct 27 | `phase1_baseline/` | Baseline | 0.12 | Phase 1 baseline (ref 57713680). First LB score. |

Zip each folder locally before upload — see `kaggle_submissions/HOW_TO_SUBMIT_BASELINE.md`. Large LoRA zip → `HOW_TO_SUBMIT_LORA.md`.

**Current Group 4:** public best **0.18** (v3 = v10 files); merge / preferred seats **v10 + v9 at 0.17**. One course team; Kaggle A/B = 4+4 platform split only.
| Nov 30 | `phase2_deadline_loop_v1/` | Deadline loop | submitted — score pending (Kaggle ref 59168189) | Seat package = fast_v4 files; owner ; no Kaggle access — team submitted on his behalf; zip `centhur_deadline_loop_v1_submission.zip`. Expected ~0.13. |
| Dec 1 | `phase2_adaptive_v1/` | Adaptive routing agent | submitted — score pending | Classify issue, then per-type plan; Budget-Fit budget; team submitted on his behalf |
