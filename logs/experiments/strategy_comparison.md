# Phase 2–3 — Strategy comparison (G.3)

Side-by-side vs baseline. Chronological scores → `performance_over_time.md`. Run log → `experiment_log.csv`. One Group 4 course team (Kaggle A/B = platform cap only).

| Strategy | Architecture | Folder | What changed | Kaggle / status | vs baseline |
| --- | --- | --- | --- | --- | --- |
| Baseline | Baseline | `phase1_baseline/` | Minimal prompt + 6 tools | **0.12** (ref 57713680) | — |
| Prompting v1 | Structured CoT | `phase2_prompting_v1/` | Plan–act–verify; 5m/28 | 0.06 (ref 57749125) | −0.06 |
| Fast v1 | Fast loop | `phase2_fast_v1/` | Short loop; think 512 | **0.12** (ref 57789284) | 0 |
| Fast v2 | Fast loop | `phase2_fast_v2/` | 15-call cap | 0.08 (ref 57823607) | −0.04 |
| Fast v3 | Fast loop | `phase2_fast_v3/` | Session 5→6 min | **0.13** | +0.01 |
| Fast v4 | Fast loop | `phase2_fast_v4/` | No `write_file`; alias prompt | **0.13** (ref 57910852) | +0.01 |
| Retrieval v2 | Graph retrieval | `phase2_retrieval_v2/` | Graph tools + cookbooks + HARD STOP | **0.12** (ref 58038995) | 0 (tied baseline; −0.01 vs fast) |
| Multi-agent | Multi-agent | `phase2_multagent_v1/` | LB-safe single coder (fast_v4 checklists) | **0.08** (ref 58080069) | −0.05 vs fast |
| LoRA | LoRA | `phase2_lora_v1/` | Traj short PEFT `main_lora` r16; 5m/30 after 7m timeout | **0.10** (ref 58147267) | −0.03 vs fast |
| Budget-Fit | Budget-Fit | `phase2_budgetfit_v1/` | Public pacing: think 4096, 8 min / 28 calls, edit by call 12 | **0.13** (ref 58324324) | 0 (tied fast) |
| Budget-Fit v2 | Budget-Fit | `phase2_budgetfit_v2/` | Same knobs as v1; prompt: edit recovery + verify ≤2 + git diff→submit | **0.12** (ref 58360550) | −0.01 vs v1 |
| Budget-Fit v9 | Budget-Fit | `phase2_budgetfit_v9/` | v2 + batching rule: chain shell steps in one `run_command`, check edit in the same call | **0.17** (ref 58405808) | **+0.05** — Group 4 seat |
| Budget-Fit v10 | Budget-Fit | `phase2_budgetfit_v10/` | Prompt rewrite of v9: one budget plan, title-only issue search, no backslash heredocs | **0.17** (ref 58449389) | **+0.05** — merge base; ties v9 |
| Budget-Fit v11 | Budget-Fit | `phase2_budgetfit_v11/` | v10 + 4 localization rules (read top 3 files, run issue sample) | **0.15** (ref 58495968) | +0.03; below v10 (more empty patches) |
| Names-first | Single agent | `phase2_names_first_v1/` | fast_v3 + names-first localization (`git grep "(def\|class) NAME"` before keywords) | **0.12** (ref 57992173) | 0 |
| Pipeline | SequentialAgent | `phase2_pipeline_v1/` | locator → fixer → reviewer, separate prompts and tools; 6m/30 | **0.13** (ref 58212197) | +0.01 (tied fast) |
| Pipeline budget45 | SequentialAgent | `phase2_pipeline_budget45/` | pipeline_v1 at 4.5 min / 26 calls | **0.13** (ref 58261221) | +0.01 (no change vs 6 min) |
| Pipeline v2 | SequentialAgent | `phase2_pipeline_v2/` | fixer reproduces with `/tmp/repro.py` before/after edit; max_turns 60 | **0.01** (ref 58288232) | −0.11 — broken on LB (shared scratch file); see `failed_approach.md` |
| Ensemble | ParallelAgent → fixer | `phase2_ensemble_v1/` | 3 parallel locators (names / grep / graph) vote; one fixer | **0.10** (ref 58246143) | −0.02 |
| Pipeline think2048 / v2_big / v3, names_first_big | SequentialAgent / single | `phase2_ritika_*` | more thinking; Budget-Fit budget on our agents; public prompt rules | not submitted (val18 6–8/17) | see `val18_task_set.md` |
| Budget 8m | Budgets | `experiments/budgets/eval_8m_32.yaml` | Too long per task | not submitted | see `failed_approach.md` |
| Budget-Fit v1 | Single agent | `phase2_budgetfit_v1_50turns/` | Budget-Fit package | **0.17** (ref 58487702) | +0.05 |
| Budget-Fit v2 | Single agent | `phase2_budgetfit_v2_60turns/` | Cookbooks / no `write_file` | **0.15** (ref 58536963) | +0.03; no lift |
| Budget-Fit v3 | Single agent | `phase2_budgetfit_v10_resubmit/` | Files = `budgetfit_v10` | **0.18** (ref 58757014) | **+0.06 — Group 4 public best** (v10 redraw) |
| staticgate | Static-analysis gate | `phase2_staticgate_v4/` | Compile/import gate after edits | **0.15** (ref 58963575) | −0.03 vs v3 |
| surgical | Surgical minimal-diff | `phase2_surgical_v5/` | Tiny diffs; no write_file | not submitted | — |
| verify loop | Patch verification | `phase2_verify_loop_v1_8min_b/` | Inline reproduce + edit/recheck | **0.15** (ref 58849093) | +0.03; below v10 |
| self-check | Final diff review | `phase2_selfcheck_v1/` | Bounded status/diff before submit | **0.13** (ref 58966243) | +0.01; no lift vs v10 |
| revert-retry v2 | Bounded retry | `phase2_revert_retry_v2/` | Snapshot / restore / one retry | **0.13** (ref 59032229); val18 **5/17** vs fast_v3 **9/17** | +0.01 vs baseline; local negative, no genuine retry activation |
| Prathamesh verify / static / diffguard | Verify / static / SequentialAgent | `phase2_prathamesh_*` | Budget-Fit v9 + loop / compile gate / coder→guard | verify_loop **0.13** (ref 58636107) | +0.01 vs baseline; below v10 |
| Prathamesh lean schema | Lean schema (6 tools) | `phase2_lean_v1/` | budgetfit_v10 + drop graph tools from schema | **0.17** (ref 59115368) | on `main` (PR #41) |
| Tejas verify loop | Patch verification | `phase2_verify_loop_v1_6min/` | fast_v4 + capped edit→verify→retry | **0.10** (ref 58326657) | −0.02 vs baseline |
| Tejas loop refiner | Asymmetric LoopAgent | `phase2_loop_refiner_v1/` | fast_solver → LoopAgent auditor | no score (Notebook Timeout, ref 59032526) | do not resubmit as-is |

| Deadline loop | Fast loop seat | `phase2_deadline_loop_v1/` | same files as fast_v4; renamed agent | submitted — score pending (Kaggle ref 59168189) | owner ; no Kaggle access — team submitted on his behalf; zip `centhur_deadline_loop_v1_submission.zip` |
| Adaptive routing | Budget-Fit + routing prompt | `phase2_adaptive_v1/` | classify issue type, then per-type plan | submitted — score pending | team submitted on his behalf |

**G.3:** ≥2 strategies compared. Group 4 public best **0.18** (v3 = v10 files). Preferred merge/seats: **budgetfit_v10 / v9 at 0.17**. Architecture (single / sequential / parallel) did not separate on LB beyond Budget-Fit noise. LoRA **0.10** is a measured no-lift (`failed_approach.md`). Merge decision: `merge_decision.md`.
