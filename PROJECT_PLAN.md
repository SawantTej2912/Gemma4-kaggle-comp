# Project Plan — Group 4 Gemma 4 Agent

**Architecture:** [README §0.0](README.md#00-architecture) — one ADK design; phases only fill it in.  
**Live status:** [`GROUP_STATUS.md`](GROUP_STATUS.md) · **Architectures:** [`logs/experiments/member_architectures.md`](logs/experiments/member_architectures.md)  
**Report:** [`reports/report.md`](reports/report.md) · **Research:** [`reference_docs/phase2_research_brief.md`](reference_docs/phase2_research_brief.md)  
**Setup:** [README §2.0](README.md#20-first-time-setup-new-teammate)

Roles rotate. Phases = timeline. One notebook: `notebooks/group4_gemma4_agent.ipynb` (no `phase1/` folders).

---

## Phase 0 — Proposal ✅ DONE

- One-page abstract submitted; archived under `reference_docs/proposal/`

---

## Phase 1 — Setup + baseline (G.1 + G.2) · Oct 26 – Nov 1 · ✅ DONE

| Must do | Status |
|---|---|
| Competition notes | ✅ Done |
| Data (selective, no snapshots) + 97/32 split | ✅ Done |
| Minimal baseline agent + `kaggle_submissions/phase1_baseline/` | ✅ Done |
| **Zip folder → Kaggle upload + log score** | ✅ **Done — 0.12 (Oct 27)** |

Handoff: [`kaggle_submissions/HOW_TO_SUBMIT_BASELINE.md`](kaggle_submissions/HOW_TO_SUBMIT_BASELINE.md) · folder map: [`kaggle_submissions/README.md`](kaggle_submissions/README.md)

**Exit:** ✅ first official baseline score on Kaggle (G.6 reference).

---

## Phase 2 — Experiments (G.3 + G.4) · Nov 2 – Nov 15 · ✅ DONE

**Goal:** Beat early LB **0.13** with one change per daily submit. Reached **0.17** (v9/v10); Group 4 high later **0.18** (v3 = v10 files).

| # | Architecture | Folder / files | Local status |
| --- | --- | --- | --- |
| 2.1 | **Structured CoT** — plan–act–verify | `kaggle_submissions/phase2_prompting_v1/` | Scored **0.06**. Do not resubmit |
| 2.1b | **Fast loop** — one search, one edit, one test, thinking 512 | `kaggle_submissions/phase2_fast_v1/` | Scored **0.12**. Tied baseline |
| 2.1c | **Fast loop** — tool calls 30→15 | `kaggle_submissions/phase2_fast_v2/` | Scored **0.08**. Do not resubmit |
| 2.1d | **Fast loop** — session 5→6 min | `kaggle_submissions/phase2_fast_v3/` | Scored **0.13**. Do not re-upload |
| 2.1e | **Fast loop** — drop write_file; alias/may_v1 prompt | `kaggle_submissions/phase2_fast_v4/` | Scored **0.13**. Tied v3 |
| 2.2 | **Budgets** — ~5 min/task, ~24–28 tool calls | `experiments/budgets/` | Done. Not a separate LB zip |
| 2.3 | **Graph retrieval** — cookbook gates + think 256 | `kaggle_submissions/phase2_retrieval_v2/` | **0.12** (ref 58038995). Do not resubmit |
| 2.4 | **Multi-agent** — LB-safe single coder | `kaggle_submissions/phase2_multagent_v1/` | Scored **0.08**. Do not resubmit |
| 2.5 | **LoRA** — traj short PEFT `main_lora` r16 | `kaggle_submissions/phase2_lora_v1/` | **0.10** (ref 58147267). Do not resubmit |
| 2.6 | **Budget-Fit** — think 4096, 8 min / 28 calls, edit by call 12 | `kaggle_submissions/phase2_budgetfit_v1/`, `v2` | v1 **0.13**, v2 **0.12** |
| 2.6b | **Budget-Fit + batching / prompt rewrite** | `kaggle_submissions/phase2_budgetfit_v9/`–`v12` | v9/v10 **0.17**; v11/v12 **0.15** . Merge base = **v10** |
| 2.6c | ** Budget-Fit / gates** | `phase2_budgetfit_v1_50turns`–`v3`, `staticgate_v4`, `surgical_v5` | v1 **0.17**, v2 **0.15**, **v3 0.18** (= v10 files); staticgate **0.15**; surgical not submitted |
| 2.8 | **Names-first single agent** | `kaggle_submissions/phase2_names_first_v1/` | **0.12** |
| 2.9 | **Sequential pipeline** locator → fixer → reviewer | `kaggle_submissions/phase2_pipeline_v1/` (+ budget45, v2, v3, think2048, v2_big) | v1 **0.13**, budget45 **0.13**, v2 **0.01** (shared scratch file). Others val18 only |
| 2.10 | **Parallel locator ensemble** | `kaggle_submissions/phase2_ensemble_v1/` | **0.10** |
| 2.11 | Verify loop / critic / static / diff-guard | `phase2_verify_loop_*`, `phase2_critic_*`, `phase2_static_*`, `phase2_diffguard_*` | On `main`. verify LB **0.15** (ref 58849093); other folders not LB-scored — not merge winners |
| 2.7 | **Course hygiene** — score log, screenshots, member architectures | `logs/experiments/`, README, `evidence/EVIDENCE_TODO.md` | Through //; screenshot Nov 22 |
| 2.12 | ** architectures** — self-check and bounded revert/retry | `kaggle_submissions/phase2_*/`, `experiments/fair_eval/` | Both LB **0.13** (refs 58966243 / 59032229); revert-retry local `val18` negative; evidence in `EVIDENCE_TODO.md` |

Notebook / version URLs → [`kaggle_submissions/evidence/EVIDENCE_TODO.md`](kaggle_submissions/evidence/EVIDENCE_TODO.md) only.

### What NOT to do in Phase 2

- Burn another daily slot on the same LoRA / 7m budget  
- Change five things in one submit  
- Require full 21 GB snapshots unless building a local pass/fail harness  

**Exit:** ✅ early best fast **0.13**; Budget-Fit **v9/v10 0.17**; Group 4 public high **0.18** (v3 = v10). Merge = **v10**. Details: `GROUP_STATUS.md` + `merge_decision.md`.

---

## Phase 3 — Merge + error analysis (G.3 + G.4) · Nov 16 – Nov 25 · ✅ DONE

| Must do | Exit criteria |
|---|---|
| Pick best pieces from Phase 2 into one agent | ✅ `agent/merged/` = budgetfit_v10 (0.17; same files scored 0.18 as v3). Decision: `logs/experiments/merge_decision.md` |
| Error taxonomy (localization / bad edit / fail tests / timeout) | ✅ `logs/experiments/error_analysis.md` (v10, 32 tasks × 4 runs) |
| **Write ≥1 failed approach** (required for full G.3) | ✅ `logs/experiments/failed_approach.md` |
| Keep submitting; finalize Kaggle team by **Nov 25** | ✅ One Group 4 course team; Kaggle A/B equal **4+4** for 5-member cap (README §0.1). Best **0.18**. Evidence screenshot Nov 22 |

**Exit:** ✅ `agent/merged/` = v10 + failed-approach write-up + one Group 4 course team. Do **not** re-promote prompting / retrieval / multi-agent / LoRA.

---

## Phase 4 — Final package (G.5 + G.6) · Nov 26 – Dec 2 · ✅ DONE

| Must do | Exit criteria |
|---|---|
| Final tune + submit before Dec 2 | ✅ Final picks: **v10 + v9** (account A, Dec 1); **v3 + v1** (account B, auto-selected). LoRA v2 A/B 6/16 vs 5/16, 12% slower → not submitted |
| Record best score vs Phase 1 baseline | ✅ Best **0.18** vs baseline **0.12** (+50%); standing **#2,146** (Dec 1); screenshots through Nov 30 + final picks in `kaggle_submissions/evidence/` |
| **Fill** [`reports/report.md`](reports/report.md) | ✅ All sections filled, incl. error analysis, lessons, what to try next / not repeat, open questions, contribution table. two packages on `main`; his scores added once Kaggle returns them |
| Reproducibility (how to zip phase folders) | ✅ Documented in `kaggle_submissions/HOW_TO_SUBMIT_BASELINE.md` / README |

**Exit:** ✅ final Kaggle seats locked + report complete. Re-check the rank after the Dec 2 deadline.

---

## Phase 5 — Present + peer review (G.5) · Dec 2 · ✅ DONE

| Must do | Exit criteria |
|---|---|
| Slides | ✅ 8 slides: [`presentation/Group4_Gemma4_Agent_8slides_white.pdf`](presentation/Group4_Gemma4_Agent_8slides_white.pdf) |
| Present | ✅ Presentation on **Dec 2**; all members present their slide(s) |
| Peer review forms | ✅ Each member submits their own form |

**Exit:** ✅ slides ready, presentation Dec 2, peer reviews filed.

---

## Rubric map

| Code | Marks | Main phases |
|---|---|---|
| G.1 Understanding + setup | 5 | 1 |
| G.2 Data + baseline | 5 | 1 (+ baseline score) |
| G.3 Experiments + failed approach | 5 | 2–3 |
| G.4 Submit tracking | 5 | 1–4 |
| G.5 Report + presentation | 5 | 4–5 |
| G.6 Ranking + improvement vs baseline | 10 | 1 baseline → 4 best |
