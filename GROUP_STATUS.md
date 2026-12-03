# Group 4 — Status

**Repo:** https://github.com/SawantTej2912/Gemma4-kaggle-comp  
**Competition:** [Gemma 4 Developer Agent](https://www.kaggle.com/competitions/gemma-4-developer-agent)  
**Deadlines:** course baseline Nov 1 · Kaggle final Dec 2, 2026 · **Last updated:** 2026-12-01 (PST) · **one Group 4 course team**

Live status only. Plan → [`PROJECT_PLAN.md`](PROJECT_PLAN.md) · Architectures (2–3 each) → [`logs/experiments/member_architectures.md`](logs/experiments/member_architectures.md) · Experiments → [`logs/experiments/experiment_log.csv`](logs/experiments/experiment_log.csv) · Evidence → [`kaggle_submissions/evidence/EVIDENCE_TODO.md`](kaggle_submissions/evidence/EVIDENCE_TODO.md)

**Data:** selective ~880 MB → `data/raw/` (skip `snapshots/` ~21 GB). See [README §2.4](README.md#24-competition-data--required-team).

---

## Scoreboard (G.1–G.6)

| ID | Component | Marks | Status | What's pending |
|---|---|---|---|---|
| G.1 | Competition understanding + setup | 5 | ✅ | Task, metric, rules, limits and submission format in report §1.1 / `competition_notes.md` |
| G.2 | Data/env + baseline | 5 | ✅ 0.12 | Evidence screenshot ✅ |
| G.3 | Experiments | 5 | ✅ Group 4 best **0.18** | Best agent = budgetfit_v10 family (draws 0.17 / 0.13 / 0.18) |
| G.4 | Kaggle tracking | 5 | ✅ | Screenshots Nov 4 / Nov 22 / Nov 30 + final picks Dec 1 ✅; timeline in `performance_over_time.md` |
| G.5 | Report + presentation | 5 | ✅ | Report ✅ · slides ✅ (`presentation/`) · presentation Dec 2 ✅ · peer reviews ✅ |
| G.6 | Ranking vs baseline | 10 | ✅ | vs baseline 0.12 → best **0.18**; standing **#2,146** (Dec 1); final picks selected |
| | **Total** | **35** | | |

---

## Kaggle submits

After each score: update this table + `experiment_log.csv` + `EVIDENCE_TODO.md`. **1 submit / day.**

| Folder | Architecture | Score | Built by | Submitted by | Date | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| `phase1_baseline/` | Baseline | **0.12** | — | — | Oct 27 | ref **57713680**; do not resubmit |
| `phase2_prompting_v1/` | Structured CoT | 0.06 | — | — | Oct 28 | ref **57749125**; do not resubmit |
| `phase2_fast_v1/` | Fast loop | **0.12** | — | — | Oct 29–30 | ref **57789284**; do not resubmit |
| `phase2_fast_v2/` | Fast loop | 0.08 | — | — | Oct 30 | ref **57823607**; do not resubmit |
| `phase2_fast_v3/` | Fast loop | **0.13** | — | — | Oct 31 | ref 57859685 |
| `phase2_fast_v4/` | Fast loop | **0.13** | — | — | Nov 2 | ref **57910852**; tied v3 |
| `phase2_retrieval_v2/` | Graph retrieval | **0.12** | — | — | Nov 5–6 | ref **58038995**; do not resubmit |
| `phase2_multagent_v1/` | Multi-agent | **0.08** | — | — | Nov 6 | ref **58080069**; below fast 0.13; do not resubmit |
| `phase2_lora_v1/` | LoRA | **0.10** | — | — | Nov 8–9 | ref **58147267** (5m/30); below fast 0.13; prior 7m zip timeout **58114338**; do not resubmit |
| `phase2_names_first_v1/` | Names-first (arch 1: single agent) | **0.12** | — | — | Nov 4 | ref 57992173; dry-run 4/5 |
| `phase2_pipeline_v1/` | Pipeline (arch 2: locator → fixer → reviewer) | **0.13** | — | — | Nov 10 | ref 58212197; val18 7/17 |
| `phase2_ensemble_v1/` | Ensemble (arch 3: 3 parallel locators → fixer) | **0.10** | — | — | Nov 11 | ref 58246143; ParallelAgent crash on 1/5 dry-run tasks; do not resubmit |
| `phase2_pipeline_budget45/` | Pipeline, 4.5 min / 26 calls | **0.13** | — | — | Nov 12 | ref 58261221; val18 8/17; no lift vs 6 min |
| `phase2_pipeline_v2/` | Pipeline, reproduce-first fixer | **0.01** | — | — | Nov 13 | ref 58288232; val18 8/17 but broken on LB (likely shared `/tmp/repro.py` across concurrent tasks); **do not resubmit v2/v3** |
| `phase2_budgetfit_v1/` | Budget-Fit | **0.13** | — | — | Nov 13–14 | ref **58324324**; tied fast 0.13; no lift; do not resubmit identical v1 |
| `phase2_budgetfit_v2/` | Budget-Fit | **0.12** | — | — | Nov 14–15 | ref **58360550**; prompt-only v2; below v1 0.13; do not resubmit |
| `phase2_budgetfit_v9/` | Budget-Fit + batching rule | **0.17** | — | — | Nov 16 | ref 58405808; Group 4 seat; rerun **0.15** (ref 58751212, Nov 23); val32 16/32 |
| `phase2_budgetfit_v10/` | Budget-Fit, prompt rewrite | **0.17** | — | — | Nov 17 | ref 58449389; merge base; rerun 0.13 (ref 58534768); same files scored **0.18** as v3; val32 16/32 |
| `phase2_budgetfit_v11/` | Budget-Fit, v10 + 4 localization rules | **0.15** | — | — | Nov 18 | ref 58495968; val32 15/32 (5 empty); below v10, do not build on |
| `phase2_budgetfit_v12/` | Budget-Fit, v10 + broken-call recovery | **0.15** | — | — | Nov 20 | ref 58597328; LB only (folder not retained on `main`); below v10 |
| `phase2_budgetfit_v13/` | Budget-Fit, v10 + sweep + compare-with-issue (Phase 3 candidate) | not submitted | — | — | — | val32 14/32, 5 empty; rejected; see `merge_decision.md` |
| `phase2_budgetfit_v1_50turns/` | Budget-Fit single agent | **0.17** | — | — | Nov 18 | ref **58487702**; local zip validation PASS |
| `phase2_budgetfit_v2_60turns/` | Budget-Fit + cookbooks / no write_file | **0.15** | — | — | Nov 19 | ref **58536963**; no lift vs v1; do not resubmit |
| `phase2_budgetfit_v10_resubmit/` | Budget-Fit v10 resubmit (files identical to `phase2_budgetfit_v10`) | **0.18** | — | — | Nov 23 | ref **58757014**; **Group 4 public best**; fourth draw of the v10 agent; local zip validation PASS |
| `phase2_staticgate_v4/` | Static-analysis gate | **0.15** | — | — | Nov 26 | ref **58963575**; below v3 (0.18); folder renamed from `staticgate_v1` |
| `phase2_surgical_v5/` | Surgical minimal-diff | not submitted | — | — | — | submit when a daily slot is free; folder renamed from `surgical_v1` |
| `phase2_verify_loop_v1_8min_b/` | Patch verification loop | **0.15** | — | — | Nov 24 | ref 58849093; val18 8/17 (ties v9), 0 polluted; below v10 |
| `phase2_critic_v1/` | Post-edit critic | not submitted | — | — | — | val18 6/17, 7 polluted (scratch repro files); first run 0/17 = YAML bug, fixed b12f615 |
| `phase2_critic_v2/` | Post-edit critic v2 | pending | — | — | Nov 30 | ref 59180216; val18 **9/17** (beats v9 8/17), 0 polluted; v1 + inline checks, scratch cleanup, reviewer ≤2 calls |
| `phase2_selfcheck_v1/` | Final diff self-check | **0.13** | — | — | Nov 26 | ref 58966243; score recorded by merged PR #27; local smoke evidence remains separate |
| `phase2_revert_retry_v2/` | Bounded safe revert-and-retry | **0.13** | — | — | Nov 28 | ref 59032229; official LB result; local `val18` remained negative and separate |
| `phase2_verify_loop_v1_8min_a/` | Patch verification loop (Prathamesh arch 1) | **0.13** | — | — | Nov 20 | ref **58636107**; below v10; on `main` (PR #23) |
| `phase2_static_v1/` | Static analysis pass (Prathamesh arch 2) | not submitted | — | — | — | on `main`; no dry-run/LB recorded |
| `phase2_diffguard_v1/` | Diff-guard sequential (Prathamesh arch 3) | not submitted | — | — | — | on `main`; no dry-run/LB recorded |
| `phase2_lean_v1/` | Lean Schema Budget-Fit (Prathamesh arch 4) | **0.17** | — | — | Nov 29 | ref **59115368**; ties v9/v10; on `main` (PR #41) |
| `phase2_verify_loop_v1_6min/` | Patch verification loop (Tejas arch 1) | **0.10** | — | — | Nov 13 | ref 58326657; logged Nov 29 (was missing); do not resubmit |
| `phase2_loop_refiner_v1/` | Asymmetric LoopAgent refine-and-complete (Tejas arch 2) | **no score: Notebook Timeout** | — | — | Nov 27 | ref 59032526; exceeded 12 h runtime (8 min/task x ~120 tasks); no dry-run before submit; do not resubmit as-is |
| `phase2_lora_v2/` | LoRA v2 (Budget-Fit v10 + own traj) | not submitted | — | — | — | Phase 4 experiment (PR #17); adapter weights gitignored; A/B done: 6/16 vs 5/16 without it, 12% slower → not submitted |
| `phase2_deadline_loop_v1/` | Deadline loop v1 (; fast_v4 seat) | submitted — score pending (Kaggle ref 59168189) | — | — | Nov 30 | had no Kaggle submit access; team submitted zip on his behalf; `centhur_deadline_loop_v1_submission.zip`; same files as fast_v4 (~0.13) |
| `phase2_adaptive_v1/` | Adaptive routing agent | submitted — score pending | — | — | Dec 1 | Classify issue, then per-type plan; Budget-Fit budget; zip validation PASSED |


Four paired smoke runs and the six-batch Revert-and-Retry v2 evaluation are preserved in `EVIDENCE_TODO.md`. The final local result was negative: v2 scored 5/17 versus `fast_v3` 9/17 (p=0.125), with zero genuine retry activations. These are local results, separate from the later official Revert-and-Retry v2 LB score of **0.13** (ref 59032229).

---

## Phase status

| Phase | Window | Status | Pending |
|---|---|---|---|
| 0 Proposal | done | ✅ | — |
| 1 Baseline | Oct 26 – Nov 1 | ✅ 0.12 | — |
| 2 Experiments | Nov 2 – Nov 15 | ✅ best **0.17** (budgetfit_v9, v10) | — |
| 3 Merge | Nov 16 – Nov 25 | ✅ Done. `agent/merged/` = v10 (= v3 files, 0.17 / 0.18); all 8 members' architectures on `main`; merge decision updated Nov 27 | — |
| 4 Final | Nov 26 – Dec 2 | ✅ Done. Final picks v10 + v9 (A), v3 + v1 (B); best **0.18**; standing **#2,146**; report complete | — |
| 5 Present | Dec 2 | ✅ Done. Slides in `presentation/`; presentation on Dec 2; peer review forms | — |

---

## Current focus

1. Do **not** resubmit multagent / retrieval / prompting / fast_v2 / LoRA / budgetfit v1–v2 / v2  
2. **Group 4 best 0.18** (`phase2_budgetfit_v10_resubmit` = `budgetfit_v10` files). Preferred seats **v9/v10 at 0.17**. v10 draws 0.17 / 0.13 / 0.18 ≈ noise ±0.03  
3. `agent/merged/` = v10 (= v3 files). Select ≤2 final submissions before Dec 2  
4. Self-Check `58966243` and Revert-and-Retry v2 `59032229` each scored **0.13**; keep LB separate from local smoke / `val18`
5. verify_loop **0.15** (ref 58849093) — below v10; do not merge extras that only tie locally

---

## Kaggle accounts (platform only)

**Course team = one Group 4** (8 members). Kaggle caps a competition team at **5**, so we split **equally into two Kaggle teams (4 + 4)** — platform logistics only, not two course teams. Repo, report, merge, and architectures stay shared. See [README §0.1](README.md#01-kaggle-submit-team).

| Kaggle team | Members |
|---|---|
| **Data266-group4-A** | , , Sai , |
| **Data266-group4-B** | , , , Tejas |

**Group 4 public best:** **0.18** (`phase2_budgetfit_v10_resubmit` = v10 files). **Merge / preferred seats:** `budgetfit_v10` + `budgetfit_v9` (both **0.17**).

**Final picks (Kaggle "select up to 2"):** Data266-group4-A ✅ **`budgetfit_v10` + `budgetfit_v9`** (both 0.17), selected Dec 1 — screenshot `kaggle_submissions/evidence/team_a_final_picks_dec1.png`. Data266-group4-B: Nov 30 screenshot (`kaggle_submissions_nov30.jpg`) shows **0/2 selected**; if left unselected, Kaggle auto-picks the highlighted candidates `final_reproducible_v3` (**0.18**) + `final_reproducible_v1` (0.17).
