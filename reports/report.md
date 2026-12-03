# Retrieval-Guided, Tool-Using Software Agents on Gemma 4:  
A Controlled Study of Prompting, Navigation, and Multi-Agent Strategies

**DATA 266 — Generative AI · Fall 2026 · San José State University**  
**Author:** Tejas Nandkishor Sawant

**Competition:** [Google — The Gemma 4 Developer Agent](https://www.kaggle.com/competitions/gemma-4-developer-agent)  
**Repo:** [data266-gemma4-agent](https://github.com/SawantTej2912/Gemma4-kaggle-comp)  
**Live status:** [`GROUP_STATUS.md`](../GROUP_STATUS.md) · **Plan:** [`PROJECT_PLAN.md`](../PROJECT_PLAN.md)

**Report layout:** matches the course Group Project Report requirements — (1) Introduction / literature / related work, (2) Data exploration & processing / problem formulation & model selection, (3) Evaluation / result analysis / visualization.

---

## Abstract

We enter the Gemma 4 Developer Agent competition on Kaggle, where an autonomous agent must navigate a frozen Python repository, reason about a GitHub-style issue, and produce a patch that passes hidden validation tests. Using the required Gemma 4 quantized instruction model and Google’s Agent Development Kit (ADK), we build a reproducible agent pipeline and improve it through controlled experiments. Phase 1 establishes a minimal single-agent baseline (simple prompt + core harness tools) and a fixed local validation split (97 train / 32 val). As **one Group 4 course team** (Kaggle A/B = equal 4+4 only for the 5-member platform cap), official leaderboard scores range from **0.06** to Group 4 public best **0.18** (`phase2_budgetfit_v10_resubmit` = `budgetfit_v10` files), vs baseline **0.12**. Preferred merge/seats are Budget-Fit **v10/v9 at 0.17** (`agent/merged/` = v10). Extra gates and multi-stage agents did not beat that family. Dry-run, local, and LB evidence are kept distinct. Phase 4 final picks (≤2), report polish, and presentation remain.

**Index terms:** software engineering agents, large language models, code retrieval, multi-agent systems, Kaggle, Gemma 4

---

# 1. Introduction / Literature Review / Related Work

## 1.1 Introduction and problem

Software-engineering benchmarks such as SWE-bench ask models to localize bugs and edit real repositories under test constraints. The Gemma 4 Developer Agent competition packages this setting on Kaggle: given an issue and a frozen repo, a Gemma 4 agent must use harness tools, edit code, and submit a patch that is graded PASS/FAIL after hidden tests. The official metric is the **percentage of issues resolved**.

Our objective is to (1) ship a valid baseline early, (2) improve resolve rate with controlled changes to prompts, retrieval, and agent structure, and (3) document what helps versus what does not. We use one fixed architecture for the project—an optional read-only **analyzer** and a **coder** that owns edits—and implement pieces of it across phases rather than redesigning later.

| Goal | How we address it |
|---|---|
| Understand the competition | Task, metric, zip submission format, model/tool constraints (G.1) |
| Establish a valid baseline | Minimal ADK agent → `kaggle_submissions/phase1_baseline/` (G.2) |
| Improve beyond baseline | ≥2 controlled strategies with logged changes (G.3) |
| Track Kaggle performance | Regular submits, score log, screenshots (G.4) |
| Document failure | Ineffective 8-minute budget written up (G.3) |
| Deliver final report | This document (Phase 4 package) |

**Team milestones (from proposal):** baseline submitted by Nov 1, 2026; Phase 2 experiments Nov 2–15; merge Nov 16–25; final package by Dec 2, 2026.

### Competition understanding (G.1)

| Item | Detail |
|---|---|
| **Task** | Navigate repo → reason about issue → patch → pass validation |
| **Inputs** | Issue text; frozen repo at `/workspace`; optional code graphs + 256-d embeddings; offline wheels |
| **Actions** | Harness tools (`read_file`, `edit_file`, `write_file`, `run_command`, …) and `submit_patch` |
| **Metric** | % issues resolved (PASS/FAIL after apply + hidden pytest) |
| **Submit artifact** | Zip with `agent.yaml` at archive root (not a CSV) |
| **Model** | Required Gemma 4 QAT: `gemma-4-31b-it-qat-w4a16-ct` |
| **Budget** | ~12 hours total compute across tasks; **1 Kaggle submit / day** |
| **Public data** | 129 tasks (FastAPI, Requests, Rich, HTTPX); ~120 hidden for LB |

Notes: [`reference_docs/competition_notes.md`](../reference_docs/competition_notes.md)

## 1.2 Literature review and related work

We situate the Gemma 4 Developer Agent against standard software-engineering agent literature and note where our Phase 1–2 agents follow or diverge from each idea.

| Paper / idea | How it relates to our agents |
|---|---|
| SWE-bench [6] | Same task shape: GitHub-style issue + frozen repo + hidden tests. Our competition metric is **% issues resolved**. |
| SWE-agent [7] | Tool loop (read / edit / run / submit). Our baseline and fast agents use the same ACI pattern on the required Gemma 4 model and Google ADK. |
| ReAct [8] | Plan–act–verify prompting. We tried this in `phase2_prompting_v1` (**0.06**), which underperformed the short fast loop (**0.13**). |
| RAG / retrieval [12] | Classic RAG retrieves documents. We used competition **code graphs + embeddings** in `phase2_retrieval_v2` (**0.12**), with no lift over fast_v3/v4 (**0.13**). |
| Multi-agent | `phase2_multagent_v1` — LB-safe single coder (fast_v4 alias/may_v1; analyzer removed). Scored **0.08** (below fast **0.13**). |
| LoRA [9] | `phase2_lora_v1` traj short PEFT (`main_lora`, r=16). Timeout at 7m/40 (ref 58114338); scored **0.10** at 5m/30 (ref 58147267). No lift vs fast **0.13**. |

Full citations appear in §4 References.

---

# 2. Data Exploration and Processing / Problem Formulation and Model Selection

## 2.1 Data exploration and processing

### Dataset

The public development set provides `tasks.jsonl`, code graphs, embeddings, wheels, and a sample agent. Full competition assets are about **~20–21 GB** (including `snapshots/`). **Team standard:** selective download into `data/raw/` (~**880 MB**), skipping `snapshots/`. Data are gitignored; see README §2.4.

### Exploration (public 129 tasks)

From `notebooks/group4_gemma4_agent.ipynb` (task-id repo buckets):

| Repo | Count |
|---|---|
| FastAPI | 67 |
| Rich | 48 |
| Requests | 13 |
| HTTPX | 1 |
| **Total** | **129** |

### Processing notes (what applies / does not)

| Step | Status for this project | What we did |
|---|---|---|
| Data sources | Applicable | Kaggle competition files: `tasks.jsonl`, graphs, embeddings, wheels |
| Cleansing | **N/A** | Tasks used as published; no missing-value fill, outlier removal, or row drops |
| Transformation / feature engineering | **N/A** | No tabular features. Graphs and 256-d embeddings are competition-provided |
| Validation split | Applicable | Fixed local split for fair agent comparison (not leaderboard scoring) |
| Visualization (data) | Applicable | Repo-count table above |

### Local validation split

| Split | Count | Seed |
|---|---|---|
| Train | 97 | 42 |
| Val | 32 | 42 |

Path: [`data/splits/local_split.json`](../data/splits/local_split.json)

### Stack

- **Model:** Gemma 4 31B IT QAT (competition-required)  
- **Framework:** Google ADK / YAML agent configs  
- **Repo layout:** submit folders under `kaggle_submissions/`; extras under `experiments/`  
- **Logging:** `logs/experiments/experiment_log.csv`

## 2.2 Problem formulation

**Problem.** Build an autonomous software-engineering agent that, for each issue, localizes the bug in a frozen Python repo, applies a minimal patch, and passes hidden pytest grading.

**Constraints that shape the formulation.**

- One allowed model family (Gemma 4 QAT); we use `gemma-4-31b-it-qat-w4a16-ct` on every agent / sub-agent.
- Submit a **zip** of agent configs (`agent.yaml` at archive root), not a CSV of predictions.
- ~12 h total compute → about **5–6 min/task**; **1 Kaggle submit / day**.
- Tools limited to the harness + declared AgentTools; sandbox is offline.

**Design rules (fixed architecture).**

![Gemma 4 Developer Agent — competition workflow](../assets/architecture_diagram.webp)

| Rule | Detail |
|---|---|
| Same model | Gemma 4 QAT on every agent / sub-agent |
| Analyzer | Read-only — no `edit_file` / `write_file` / `submit_patch` |
| Coder | Owns edits + `submit_patch` |
| Workflow | localize → reproduce → minimal patch → short verify → submit |
| Retrieval | Competition graph tools + embeddings (not Wikipedia RAG) |
| Budget | ~5 min/task · ~24–28 tool calls (protect the 12 h window) |
| LoRA | Tried after prompt/tools plateau; LB **0.10** (no lift). Do not resubmit. |

## 2.3 Model selection (agent / strategy selection)

**Classical model selection does not apply.** The base LLM is competition-required; we did not compare Gemma vs other LLMs or train a new backbone.

What we *select* and justify are **agent strategies** (prompt, tool set, budget, retrieval, multi-agent). Research before coding: [`reference_docs/phase2_research_brief.md`](../reference_docs/phase2_research_brief.md).

### Phase 1 — Baseline (G.2)

Minimal single-agent baseline: simple system prompt, core file/search/edit tools, no graph retrieval, no LoRA. Compared against the official sample in [`reference_docs/baseline_vs_sample.md`](../reference_docs/baseline_vs_sample.md).

| Artifact | Path |
|---|---|
| Dev source | `agent/baseline/` |
| Submit folder | `kaggle_submissions/phase1_baseline/` |
| Kaggle score | **0.12** (Oct 27, ref 57713680) |

### Phase 2 — Strategy overview (G.3)

| Strategy | Architecture | Submit folder | What changed vs baseline | Result |
| --- | --- | --- | --- | --- |
| Prompting v1 | Structured CoT | `phase2_prompting_v1/` | Plan–act–verify prompt; ~5 min / ~28 calls | **0.06** (ref 57749125) — do not resubmit |
| Fast v1 | Fast loop | `phase2_fast_v1/` | Short loop, one targeted test, thinking 512 | **0.12** (ref 57789284; tied baseline) |
| Fast v2 | Fast loop | `phase2_fast_v2/` | Tool calls 30→**15**; submit by call 12 | **0.08** (ref 57823607) — do not resubmit |
| Fast v3 | Fast loop | `phase2_fast_v3/` | Session 5→**6** min | **0.13** (ref 57859685) |
| Fast v4 | Fast loop | `phase2_fast_v4/` | No `write_file`; alias/may_v1 prompt | **0.13** (ref 57910852; tied v3) |
| Retrieval v2 | Graph retrieval | `phase2_retrieval_v2/` | Graph tools + cookbook A/C/D | **0.12** (ref 58038995); no lift |
| Multi-agent v1 | Multi-agent | `phase2_multagent_v1/` | LB-safe single coder (fast_v4 checklists; no analyzer in zip) | **0.08** (ref 58080069; below fast 0.13) |
| LoRA v1 | LoRA | `phase2_lora_v1/` | Traj short LoRA r16; 5m/30 after 7m timeout | **0.10** (ref 58147267); no lift |
| Budget-Fit v1/v2 | Budget-Fit | `phase2_budgetfit_v1/`, `phase2_budgetfit_v2/` | Think 4096, 8 min / 28 calls; v2 prompt recovery rules | **0.13 / 0.12** (refs 58324324 / 58360550) |
| Budget-Fit v9 | Budget-Fit + batching | `phase2_budgetfit_v9/` | v2 + one batching/verify-in-call prompt rule | **0.17** (ref 58405808; Group 4 seat) |
| Budget-Fit v10 | Budget-Fit, prompt rewrite | `phase2_budgetfit_v10/` | v9 rewritten: one budget plan, source-only search, no backslash heredocs | **0.17** (ref 58449389); rerun 0.13; same files 0.18 as v3. **Merged agent** (`agent/merged/`) |
| Budget-Fit v11 / v12 / v13 | Budget-Fit + added steps | `phase2_budgetfit_v11/`, `v13/` | v10 + localization / broken-call recovery / call-site sweep | **0.15 / 0.15** / not submitted (val32 15, 15, 14 of 32) |
| Names-first | Single agent | `phase2_names_first_v1/` | fast_v3 + `git grep "(def\|class) NAME"` before keyword search | **0.12** (ref 57992173) |
| Sequential pipeline | `SequentialAgent` | `phase2_pipeline_v1/` (+ budget45, v2, v3) | Locator → fixer → reviewer, separate prompts and tools | **0.13** (ref 58212197); budget45 **0.13**; v2 **0.01** |
| Parallel ensemble | `ParallelAgent` → fixer | `phase2_ensemble_v1/` | Three read-only locators (names, grep, graph) vote; one fixer | **0.10** (ref 58246143) |
| Budget-Fit v1/v2/v3 | Budget-Fit variants | `phase2_budgetfit_v1_50turns/` → `v3/` | v1 package; v2 cookbooks; v3 = v10 files | **0.17 / 0.15 / 0.18**; v3 = Group 4 public best (ref 58757014) |
| static-analysis gate (v4) | Static gate | `phase2_staticgate_v4/` | `py_compile`/import check after every edit before submit | **0.15** (ref 58963575); below v3 |
| surgical minimal-diff (v5) | Surgical | `phase2_surgical_v5/` | Tiny `edit_file` patches; diff-size check | Not submitted yet |
| verify loop | Patch verification | `phase2_verify_loop_v1_8min_b/` | budgetfit_v9 + inline reproduce + edit/recheck (≤3) | **0.15** (ref 58849093); below v10 |
| post-edit critic | Critic via `agent_tool` | `phase2_critic_v1/` | Read-only reviewer after edit | critic v2 LB pending (ref 59180216); earlier val18 6/17 scratch pollution |
| Prathamesh verify / static / diffguard | Verify / static / SequentialAgent | `phase2_prathamesh_*` | Budget-Fit v9 + TDD loop / compile gate / coder→guard | verify_loop LB **0.13** (ref **58636107**, Nov 20, ); static / diffguard on `main` (not LB submitted) |
| Prathamesh Lean Schema Budget-Fit (arch 4) | Lean schema (6 tools) | `phase2_lean_v1/` | budgetfit_v10 prompt/budget; **removed graph tools** from `agent.yaml` (schema-size trim) | LB **0.17** (ref **59115368**, Nov 29, ); on `main` (PR #41) |
| Tejas verify loop | Patch verification | `phase2_verify_loop_v1_6min/` | fast_v4 + capped edit→verify→retry | LB **0.10** (ref 58326657); do not resubmit |

| Deadline loop | Fast loop seat | `phase2_deadline_loop_v1/` | same files as fast_v4; agent `deadline_loop_v1_developer_agent` | submitted — score pending (Kaggle ref 59168189); owner ; team submitted on his behalf (no Kaggle access) |
| Self-Check | Final diff self-check | `phase2_selfcheck_v1/` | Bounded status/diff review before submit | two paired smoke runs; LB **0.13** (ref 58966243; merged PR #27) |
| Revert-and-Retry | Bounded retry | `phase2_revert_retry_v1/`, `phase2_revert_retry_v2/` | Snapshot/test/conditional one-retry workflow; v2 phase ordering and recovery | final local `val18`: v2 5/17 vs fast_v3 9/17; p=0.125; 0 infrastructure errors and 0 genuine retries; LB **0.13** (ref 59032229) |
| Budget 8m | Budgets | `experiments/budgets/eval_8m_32.yaml` | Too long per task | Not submitted; failed approach |

**Justification summary.** We change **one knob per submit**. Heavy ReAct-style prompting and a 15-call cap hurt. Graph retrieval, multagent (**0.08**), and LoRA (**0.10**) did not beat the fast loop on the public LB. Budget-Fit v9/v10 reached **0.17**; v3 (same files as v10) drew **0.18** — Group 4 public best / redraw noise. Merge stays **v10**. Architecture 2 local aggregate was negative vs fast_v3.

### Strategy details

**Prompting v1 .** Plan before every call, reproduce the bug, avoid `tests/`. Scored **0.06** (negative result).

**Fast v1–v4 .** Six tools; short localize → edit → verify → submit loop. v1 tied baseline (**0.12**). v2’s 15-call cap scored **0.08**. v3’s 6-minute session scored **0.13**. v4 dropped `write_file` and tied **0.13**.

**Retrieval v2 .** Code-graph lookup + cookbooks (not document RAG). LB **0.12**; no lift vs fast **0.13**.

**Multi-agent v1 .** Architecture owner: . LB zip (Nov 6, ref **58080069**): single coder, no analyzer, fast_v4 alias/may_v1 checklists. Scored **0.08**.

**LoRA v1 .** Traj short PEFT on competition QAT 31B (`main_lora`, r=16). First LB zip timed out at 7m/40; retry at 5m/30 scored **0.10**. Dry-run GATE_PASS needed notebook gold inject (does not ship). Do not resubmit.

**Deadline loop v1 .** Seat package for Kaggle daily submit: same files as `phase2_fast_v4` (6 min / 30 calls, no `write_file`), renamed agent `deadline_loop_v1_developer_agent`. had no Kaggle submit access; the **team submitted** `centhur_deadline_loop_v1_submission.zip` on his behalf (Nov 30). Local validation PASSED; score pending (Kaggle ref 59168189) (expected ~**0.13**).

**Budget-Fit v1/v2 .** Brought the public Budget-Fit recipe (Apache 2.0) into the repo: thinking 4096, 8 min / 28 calls / 80 turns, issue text as hidden-test spec, edit-by-call-12 pacing, graph tools listed but prompt-banned. v1 scored **0.13** (tied fast; no lift vs public ~0.17 draws). v2 was prompt-only (edit recovery / verify cap) and scored **0.12**. This base is what v9/v10 and the merged agent build on.


** Architecture 1 — names-first single agent.** One `LlmAgent` (fast_v3 budget, 6 min / 30 calls, thinking 512). The prompt searches for the code names the issue mentions (`git grep -n -E "(def|class) NAME\b"`) before falling back to keyword grep. Chosen from an offline localization study on 124 public tasks: names-first found the right file at top-1 in 41.9% of tasks, keyword grep 31.5%, embeddings 27.4%. LB **0.12**: better localization alone did not lift the score.

** Architecture 2 — sequential pipeline.** A `SequentialAgent` with three `LlmAgent` stages that pass results through session state (`output_key`): a read-only **locator** (search tools only, writes `{location}`), a **fixer** (edits, cannot submit, writes `{fix_summary}`), and a **reviewer** (reads both, checks the diff, removes scratch files, submits). Each stage sees only the tools its role needs, so no stage can skip ahead. LB **0.13** (ref 58212197), tied with fast_v3/v4. Variants: a 4.5-minute budget (**0.13**, no change), thinking 2048 (val18 8/17 but 7 empty patches), and a reproduce-first fixer (**0.01**, see failed approaches).

** Architecture 3 — parallel localization ensemble.** A `SequentialAgent` whose first stage is a `ParallelAgent` of three read-only locators (names-first, keyword grep, graph tools), each writing its own report; a fixer then picks the file the reports agree on, edits and submits. Motivated by the localization study: each method found files the others missed. LB **0.10**. The `ParallelAgent` crashed on one of five dry-run tasks, and capping the locators to avoid it overspent the budget (dry run 2/5).

**Budget-Fit v9 → v10 .** Starting from Budget-Fit v2 (0.12), v9 added one prompt rule (chain related shell steps in one `run_command`, check an edit in the same call) and scored **0.17**. Traces later showed the rule barely changed behaviour (1.19 → 1.25 shell steps per call), so the jump is best read as a good draw of a solid base. v10 rewrote the prompt around one budget plan (find the code in about 8 calls, first edit by call 12, check and submit by call 20) and also scored **0.17**. It is the merged agent (§3.3).

** Architecture 1 — Self-Check.** Starting from `phase2_fast_v3`, Self-Check adds one bounded final `git status` / `git diff --check` / diff review before submission, with at most one cleanup correction. Model, tools, sampling, and the 6-minute / 30-call / 40-turn limits remain fixed. Two four-task paired smoke runs varied: Self-Check scored 3/4 versus fast_v3 2/4, then 2/4 versus 3/4 in the separate evidence-completion run. This establishes execution and observability, not a general gain. The official frozen-package submission scored **0.13** (ref 58966243).

** Architecture 2 — Revert-and-Retry.** v1 snapshots the exact target file, runs a marked first test, and permits one single-file restore plus one revised edit/test only when the first failure still matches the issue; broad reset/checkout/clean operations and a third attempt are prohibited. v2 preserves that architecture while making phase ordering, nonzero test-status propagation, malformed-call recovery, scratch-file restrictions, and one-submission behavior explicit. v1 smoke scored 1/4 versus fast_v3 3/4; v2 smoke scored 3/4 versus 2/4. The larger strict six-batch `val18` comparison was negative: v2 **5/17** versus fast_v3 **9/17**, 34 sessions, zero infrastructure errors, paired p=0.125, and zero genuine retry activations. The later official frozen-v2 submission scored **0.13** (ref 59032229), tying Self-Check/fast_v3 but remaining below the 0.17 merge seats. The LB result is not pooled with the local comparison and does not prove retry recovery. Implementation and evaluation code were merged in [PR #21](https://github.com/RitikaMNeema/data266-gemma4-agent/pull/21), relocated under `experiments/` by [PR #22](https://github.com/RitikaMNeema/data266-gemma4-agent/pull/22), and documentation was finalized in [PR #26](https://github.com/RitikaMNeema/data266-gemma4-agent/pull/26). Run IDs, hashes, and authenticated API evidence are maintained in [`EVIDENCE_TODO.md`](../kaggle_submissions/evidence/EVIDENCE_TODO.md).

**Failed approaches (required).** Full write-up: [`logs/experiments/failed_approach.md`](../logs/experiments/failed_approach.md).
- **Structured CoT / prompting v1 :** Plan–act–verify scored **0.06** vs baseline **0.12** — the agent spent the 5-minute cap planning and often submitted no useful edit. Do not resubmit.
- **15-call cap / fast_v2 :** Cutting `max_tool_calls` 30→15 scored **0.08** — too few calls; the agent submitted before a real fix.
- **LoRA at 7 minutes :** Notebook Timeout (adapters slow inference); at 5 minutes it scored **0.10** (no lift vs fast **0.13**).
- **Reproduce-first pipeline (`pipeline_v2`, ):** **0.01** on the LB after 8/17 locally. Every task wrote and ran the same `/tmp/repro.py`; the likely cause is tasks running concurrently in the scorer and reading each other's script. Lesson: never use a fixed scratch path, and test with tasks in parallel.
- **More thinking at a fixed time limit :** thinking 2048 at 6 minutes produced 7 empty patches on val18; the larger Budget-Fit budget on a 3-stage pipeline averaged 371 s per task and passed fewer tasks (7/17).
- **Adding steps to the best agent :** v11, v12 and v13 each lowered the local score and raised empty patches (5, 4 and 5 versus 1). Traces show the model pulls any "check" step in front of its first edit, even when the prompt places it after.
- **Correction:** the earlier note that an 8-minute budget exhausts the 12 h window did not hold: Budget-Fit runs at 8 minutes (most tasks finish in 2–5) and produced the team's best scores.

** Phase 3 packages.** Budget-Fit folders on main are `phase2_budgetfit_v1_50turns` (0.17), `v2` (0.15), and `v3` (0.18, the same files as v10). Two further packages were added on this branch, each submitted or prepared separately (1 Kaggle submit per day). *Static-analysis gate (`phase2_staticgate_v4`)* adds a `py_compile`/import check after every edit; it scored **0.15** (ref 58963575), so the extra gate did not help. *Surgical minimal-diff (`phase2_surgical_v5`)* restricts edits to tiny patches with a diff-size check; it is prepared but not yet submitted.

---

# 3. Evaluation, Result Analysis, and Visualization

## 3.1 Evaluation protocol

| Item | Detail |
|---|---|
| **Official metric** | % of issues resolved (PASS/FAIL after patch apply + hidden pytest) |
| **Official scoring** | Kaggle scores the uploaded agent **zip** |
| **Local check** | Fixed 97/32 split + 5-task dry-run notebooks (dry-run ≠ LB) |
| **Local test sets** | **val18**: 18 held-out val tasks (12 FastAPI, 6 Rich), one correct-fix control per task, scored on the 17 whose control passes. **val32**: all 32 val tasks. Both use the official harness `Evaluator`, the same budget and GPU as Kaggle, and run tasks one at a time |
| **Run-to-run noise** | The public LB has about 58 tasks (≈0.017 per task). Identical v10 files scored 0.17, 0.13 and 0.18; identical v9 files 0.17 and 0.15 |
| **Tracking** | `logs/experiments/experiment_log.csv`, `performance_over_time.md`, `strategy_comparison.md` |

Group 4 public best: **0.18** (`phase2_budgetfit_v10_resubmit`, ref 58757014; = v10). Merge / preferred seats: **v10/v9 at 0.17**. Baseline **0.12**. Kaggle LB, smoke, and `val18` are different evaluations and are not compared as percentages.

## 3.2 Results (verified through Nov 28)

**Kaggle standing (Dec 1):** **#2,146** on the public leaderboard, with a best public score of **0.18**, +50% over our 0.12 baseline. Final picks: `budgetfit_v10` + `budgetfit_v9` (account A) and `final_reproducible_v3` + `v1` (account B, auto-selected). Evidence: [`EVIDENCE_TODO.md`](../kaggle_submissions/evidence/EVIDENCE_TODO.md).

| Date | Architecture | Folder submitted | Kaggle score | Public LB |
| --- | --- | --- | --- | --- |
| Oct 27 | Baseline | `phase1_baseline/` | **0.12** | ref 57713680; first score |
| Oct 28 | Structured CoT | `phase2_prompting_v1/` | **0.06** | ref 57749125; did not replace 0.12 |
| Oct 29–30 | Fast loop v1 | `phase2_fast_v1/` | **0.12** | tied (ref 57789284) |
| Oct 30 | Fast loop v2 | `phase2_fast_v2/` | **0.08** | did not replace 0.12 (ref 57823607) |
| Oct 31 | Fast loop v3 | `phase2_fast_v3/` | **0.13** | new best (ref 57859685; scored Nov 2) |
| Nov 2 | Fast loop v4 | `phase2_fast_v4/` | **0.13** | ref 57910852; tied v3 (scored Nov 3) |
| Nov 4 | Names-first | `phase2_names_first_v1/` | **0.12** | ref 57992173 |
| Nov 5–6 | Graph retrieval | `phase2_retrieval_v2/` | **0.12** | ref 58038995 |
| Nov 6 | Multi-agent | `phase2_multagent_v1/` | **0.08** | ref 58080069; below fast 0.13 |
| Nov 8 | LoRA | `phase2_lora_v1/` | — (timeout) | ref 58114338 (7m/40) |
| Nov 8–9 | LoRA | `phase2_lora_v1/` | **0.10** | ref 58147267 (5m/30) |
| Nov 10 | Sequential pipeline | `phase2_pipeline_v1/` | **0.13** | ref 58212197; tied fast best |
| Nov 11 | Parallel ensemble | `phase2_ensemble_v1/` | **0.10** | ref 58246143 |
| Nov 12 | Pipeline, 4.5 min / 26 calls | `phase2_pipeline_budget45/` | **0.13** | ref 58261221; no change vs 6 min |
| Nov 13 | Pipeline, reproduce-first fixer | `phase2_pipeline_v2/` | **0.01** | ref 58288232; shared scratch file (failed approach) |
| Nov 13–14 | Budget-Fit v1 | `phase2_budgetfit_v1/` | **0.13** | ref 58324324; tied fast_v3/v4 |
| Nov 14–15 | Budget-Fit v2 | `phase2_budgetfit_v2/` | **0.12** | ref 58360550; below v1 |
| Nov 16 | Budget-Fit v9 | `phase2_budgetfit_v9/` | **0.17** | Group 4 seat; ref 58405808 |
| Nov 17 | Budget-Fit v10 | `phase2_budgetfit_v10/` | **0.17** | ref 58449389; identical rerun later scored 0.13 |
| Nov 18 | Budget-Fit v11 | `phase2_budgetfit_v11/` | **0.15** | ref 58495968 |
| Nov 18 | Budget-Fit v1 | `phase2_budgetfit_v1_50turns/` | **0.17** | ref 58487702 |
| Nov 19 | Budget-Fit v2 | `phase2_budgetfit_v2_60turns/` | **0.15** | ref 58536963; no lift |
| Nov 19 | Budget-Fit v10 rerun | `phase2_budgetfit_v10/` | **0.13** | ref 58534768; identical files to the 0.17 run |
| Nov 20 | Budget-Fit v12 | `phase2_budgetfit_v12/` | **0.15** | ref 58597328 |
| Nov 13 | Tejas verify loop | `phase2_verify_loop_v1_6min/` | **0.10** | ref 58326657; do not resubmit |
| Nov 20 | Prathamesh verify loop | `phase2_verify_loop_v1_8min_a/` | **0.13** | ref **58636107** (Mankar); below v10 |
| Nov 23 | Budget-Fit v3 | `phase2_budgetfit_v10_resubmit/` | **0.18** | Group 4 public best (= v10); ref 58757014 |
| Nov 23 | Budget-Fit v9 rerun | `phase2_budgetfit_v9/` | **0.15** | ref 58751212; identical files to the 0.17 run |
| Nov 24 | verify loop | `phase2_verify_loop_v1_8min_b/` | **0.15** | ref 58849093; below v10 |
| Nov 26 | static-analysis gate (v4) | `phase2_staticgate_v4/` | **0.15** | ref 58963575; below v3 |
| Nov 26 | Self-Check | `phase2_selfcheck_v1/` | **0.13** | ref 58966243; score recorded by merged PR #27 |
| Nov 27 | Tejas loop refiner | `phase2_loop_refiner_v1/` | no score: Notebook Timeout | ref 59032526; do not resubmit as-is |
| Nov 28 | Revert-and-Retry v2 | `phase2_revert_retry_v2/` | **0.13** | ref 59032229; local `val18` negative and separate |
| Nov 29 | Prathamesh Lean Schema Budget-Fit | `phase2_lean_v1/` | **0.17** | ref **59115368** (Mankar); ties v9/v10 public seat |
| Nov 30 | Deadline loop | `phase2_deadline_loop_v1/` | submitted — score pending (Kaggle ref 59168189) | owner ; team submitted on his behalf (no Kaggle access); zip `centhur_deadline_loop_v1_submission.zip` |

### Result visualization (score deltas vs baseline)

| Architecture | vs baseline 0.12 |
|---|---|
| Prompting v1 | **−0.06** |
| Fast v1 | **0** |
| Fast v2 | **−0.04** |
| Fast v3 | **+0.01** |
| Fast v4 | **+0.01** (tied v3) |
| Retrieval v2 | **0** (tied baseline; −0.01 vs fast) |
| Multi-agent | **−0.04** |
| LoRA | **−0.02** |
| Budget-Fit v1 | **+0.01** |
| Budget-Fit v2 | **0** |
| Budget-Fit v9 / v10 | **+0.05** (preferred seats / merge) |
| Names-first | **0** |
| Sequential pipeline | **+0.01** |
| Parallel ensemble | **−0.02** |
| Pipeline v2 (reproduce-first) | **−0.11** |
| Budget-Fit v3 | **+0.06** (Group 4 public best; v10 redraw) |
| static-analysis gate (v4) | **+0.03** |
| verify loop | **+0.03** |
| Prathamesh verify loop | **+0.01** |
| Prathamesh Lean Schema Budget-Fit | **+0.05** (ties v9/v10) |
| Self-Check | **+0.01** |
| Revert-and-Retry v2 | **+0.01** |

The existing screenshots cover submissions through Nov 22: [`kaggle_submissions/evidence/kaggle_submissions_all_nov4.webp`](../kaggle_submissions/evidence/kaggle_submissions_all_nov4.webp) and [`kaggle_submissions/evidence/kaggle_submissions_nov22.png`](../kaggle_submissions/evidence/kaggle_submissions_nov22.png). Later verified submissions and remaining screenshot evidence are tracked in [`EVIDENCE_TODO.md`](../kaggle_submissions/evidence/EVIDENCE_TODO.md); two exact authenticated API rows are preserved in [`submissions_api_2026-11-29.csv`](../kaggle_submissions/evidence/submissions_api_2026-11-29.csv).

 local smoke and aggregate evidence is recorded in [`EVIDENCE_TODO.md`](../kaggle_submissions/evidence/EVIDENCE_TODO.md), separate from leaderboard results.

## 3.3 Result analysis

1. **Pacing matters, but a larger budget alone is not sufficient.** Fast v3 gained +0.01 over baseline; Budget-Fit v9/v10 reached +0.05 and v3 (v10 files) drew +0.06, while other 8-minute variants did not improve consistently.
2. **Heavy planning prompts hurt.** ReAct-style plan–act–verify scored **0.06**.
3. **Over-tight tool caps hurt.** Cutting to 15 tool calls scored **0.08**.
4. **Retrieval did not lift LB.** Graph tools + cookbooks scored **0.12** vs fast **0.13**.
5. **LoRA did not lift LB.** Traj short adapter scored **0.10**; 7m budget timed out.
6. **Dry-run ≠ leaderboard.** Notebook chase/inject fixes do not ship in the zip.
7. **Error taxonomy (Phase 3).** See *Error analysis* below and [`logs/experiments/error_analysis.md`](../logs/experiments/error_analysis.md).
8. ** Architecture 2 local result is negative despite an LB tie.** Revert-and-Retry v2 resolved 5/17 versus `fast_v3` 9/17, and the defining retry branch never activated. Its later official LB score was 0.13 (ref 59032229), equal to Self-Check/fast_v3 but below the merge seats.
9. **Static compile/import gate lowered the score (Phase 3).** static gate (v4) scored **0.15** versus **0.18** for v3 (same budget). A likely reason is that the extra verification calls use budget without improving the patch; this is a hypothesis we have not tested on traces.


v10 passed 16/32 val tasks. Each failure was classified by comparing the files the agent edited with the files in the reference fix:

| Outcome | Tasks |
|---|---|
| Passed | 16 |
| **Missed files** (edited some of the right files, not all) | **6** |
| **Right file, wrong fix** | **6** |
| Wrong file | 3 |
| Empty patch | 1 |

| | Passed tasks | Failed tasks |
|---|---|---|
| Mean files in the reference fix | 1.1 | 2.6 |
| Mean changed lines in the reference fix | 5.9 | 58.6 |

Across four runs on the same 32 tasks (v10, v10 with 32 calls, v10 at temperature 0, v12), **12 tasks passed every time, 15 never, and 5 only sometimes**. Every score difference between these configurations, and between identical LB reruns, comes from those five. Findings:
1. The agent reliably solves small single-file fixes and almost nothing larger. Finding the file is mostly solved (3/32 wrong file); the failures are incomplete multi-file edits and wrong fixes.
2. Budget and sampling knobs (32 calls, temperature 0) stayed inside run-to-run variation.
3. Nine pipeline and names-first configurations on val18 all landed at 6–8/17, passing the same tasks: a plateau that prompts and structure did not move.


`agent/merged/` is **byte-identical to `phase2_budgetfit_v10`**: a single `LlmAgent` with the Budget-Fit budget (8 min / 28 calls / 80 turns / 240 s commands, thinking 4096) and the v10 prompt. Every candidate was compared on LB and local evidence ([`merge_decision.md`](../logs/experiments/merge_decision.md)). The only score above 0.17 (v3, 0.18) used v10's files unchanged; every architecture that changed v10's behaviour (extra localization rules, broken-call recovery, call-site sweep, verify loop, critic, self-check, revert-and-retry) scored the same or lower. Its pieces came from the public Budget-Fit agent (Apache 2.0, brought in by ), edit-recovery rules, and batching rule and prompt rewrite.

### Challenges (so far)

| Challenge | Mitigation |
|---|---|
| ~12 h wall-clock across many tasks | Measure time per task, not the cap: the 8-minute Budget-Fit agent fits because most tasks finish in 2–5 min (v10 mean 254 s locally). LoRA adapters are slower: v1 timed out at 7 min |
| Truncated tool stdout | Prefer short pytest / `tail`; small `read_file` windows |
| Localization under limited context | Fast loop first; graph/analyzer only after LB rises |
| Large data footprint (~20–21 GB full) | Selective ~880 MB; skip `snapshots/` |
| 1 submit / day | One controlled change per upload |
| LoRA compute vs course timeline | Tried; **0.10** no lift — do not burn more days on same adapter |

### Lessons learned (preliminary)

1. A valid **minimal baseline** and fixed **local split** are prerequisites for fair comparisons.  
2. **Prompts and budgets** come before LoRA; an oversized per-task budget is an easy failure mode.  
3. Retrieval here means **graph/embedding tools**, not Wikipedia-style RAG.  
4. Multi-agent (analyzer + coder) is a Phase 2 track, not a Phase 1 requirement.  
5. Course credit needs **Kaggle uploads + documented scores**, not only local folders.
6. **One leaderboard run cannot rank agents** whose difference is under about ±3 tasks: identical files moved between 0.13 and 0.18. Repeated draws and paired local tests are needed.
7. **Simple beat structured.** Single-agent Budget-Fit beat the sequential pipeline, the parallel ensemble and the analyzer + coder design; extra stages cost time and thinking per stage.
8. **Anything that delays the first edit becomes an empty patch**, whatever its intent (more thinking, more search, check-first steps).
9. **Test the way the scorer runs.** A design that wrote a shared scratch file passed locally and scored 0.01 on Kaggle.

## 3.4 Status, future work, and contributions

### Status by phase (Dec 1)

| Phase | Local work | Status | Pending |
|---|---|---|---|
| 0 Proposal | Abstract + PDF archived | Done | — |
| 1 Setup + baseline | Notes, data, split, `phase1_baseline/` | Scored **0.12** | — |
| 2 Experiments | Budget-Fit v9/v10 **0.17**; smoke + Architecture 2 `val18` | Early best **0.17**; both architectures LB **0.13**; Architecture 2 local negative | — |
| 3 Merge | `agent/merged/` = v10; v3 **0.18** (= v10); extras ≤0.15 | ✅ Done (`merge_decision.md`) | — |
| 4 Final package | Final picks: v10 + v9 (account A), v3 + v1 (account B, auto-selected); report; standing **#2,146** | ✅ Done | Re-check rank after the Dec 2 deadline |
| 5 Present | 8-slide deck: [`presentation/Group4_Gemma4_Agent_8slides_white.pdf`](../presentation/Group4_Gemma4_Agent_8slides_white.pdf) | Slides done | Presentation delivery; each member's peer review form |

### Future work

| Direction | Why it matters | Status |
|---|---|---|
| Select ≤2 final Kaggle seats | Merge = v10; public best 0.18 is v10 redraw; prefer v10 + v9 | Done: v10 + v9 selected (account A); v3 + v1 auto-selected (account B) |
| Error analysis on failed tasks | Localization vs bad edit vs test fail | Phase 2 taxonomy + failure write-ups ; Phase 3 best-agent: v10, 32×4 — `error_analysis.md` / `failed_approach.md` |
| LoRA v2 on our own passing runs | Remaining failures are wrong fixes; v1 (0.10) was weak SFT | Done: 50 trajectories / 946 steps, trained 118 steps (4.1 h). A/B on 16 unseen tasks: **6/16 vs 5/16** without it, 12% slower (315 vs 280 s). Below the submit gate (+2 tasks, ≤300 s); not submitted |
| Stronger verify-before-submit policy | Reduce patches that fail hidden tests | Prompt-level versions lowered scores (v13, verify loops); a structural version is listed under *What we would try next* |

### What we would try next (more compute and time)

| Next step | Evidence that motivates it |
|---|---|
| **Fine-tune on far more of our own passing runs.** Run the final agent several times on all 97 training tasks, keep only passing trajectories (rejection sampling), and train on hundreds of them instead of 50 | LoRA v2 on 50 passing trajectories from only 17 distinct tasks gained 1 task on 16 unseen ones (6/16 vs 5/16) and ran 12% slower; v1 on another agent's runs scored 0.10. The remaining failures are wrong fixes, which no prompt change moved |
| **Enforce the check after the edit by structure**, as a separate stage that can only run tests and adjust the patch, instead of a prompt instruction | Prompts pulled checks in front of the first edit: v13's traces show repro scripts before any edit (first edit at call 23 or 32, or never), and every added step raised empty patches (1 → 4–5 of 32) |
| **A deterministic call-site sweep for multi-file fixes**: after the first edit, a tool lists every other definition and call site of the changed name | 6 of v10's 16 val failures edited a right file but missed others; 29% of public reference fixes change 2+ files. The prompt-level sweep in v13 did not change behaviour (still one file on 4 of 6 multi-file tasks) |
| **Local tests that behave like the scorer**: run tasks concurrently, and time a full ~120-task run before submitting | `pipeline_v2` passed 8/17 locally (tasks run one at a time) and scored **0.01** on Kaggle, most likely because concurrent tasks shared `/tmp/repro.py` |
| **Measure the final agent's true level with repeated leaderboard runs** before comparing designs | Identical v10 files scored 0.17, 0.13 and 0.18; across 4 local runs 12 tasks always pass, 15 never, and only 5 change |

### What we would not repeat

| Approach | What happened |
|---|---|
| **Spending daily submissions on single knob changes** (4.5-min budget, 32 calls, temperature 0, more thinking at a fixed time limit) | All landed inside run-to-run noise (budget45 0.13; 32 calls and temperature 0 both 15/32 locally vs 16/32); thinking 2048 at 6 min left 7 of 17 tasks with no patch |
| **Adding instructions or steps before the first edit** (v11 localization rules, v12 recovery, v13 checks, verify loops) | Each lowered the local score and raised empty patches; on the leaderboard they scored 0.10–0.15, never above the plain agent |
| **Multi-stage agents under a 6–8 minute budget** | Analyzer + coder 0.08, sequential pipeline 0.13, parallel ensemble 0.10, LoopAgent refiner timed out: every stage repeats reading and thinking |
| **A fixed scratch-file path** | `/tmp/repro.py` shared across concurrent tasks: 8/17 locally, **0.01** on Kaggle |
| **Trusting a 5-task dry run or notebook-only fixes** | pipeline_v1 scored 5/5 on the dry run and 0.13 on the LB; early dry-run passes that relied on a notebook gold-patch injection did not ship in the zip |
| **Short LoRA training on another agent's trajectories, with a longer time limit** | LoRA v1: 7-minute submission timed out; 5-minute retry scored 0.10 |

### Open questions

| Question | Why it is still open |
|---|---|
| What is the final agent's true leaderboard level? | Identical v10 files scored 0.17, 0.13 and 0.18; three draws cannot separate 0.15 from 0.17 |
| Would much more fine-tuning data fix the "wrong fix" failures? | LoRA v2 trained on 50 trajectories from only 17 distinct tasks; the 6/16 vs 5/16 gain is within noise |
| Does a check enforced as its own stage (after the first edit) help, when prompt-level checks hurt? | Every prompt version moved the check in front of the edit; the structural version was never built |
| How well does the public score predict the private score? | The public leaderboard is about 58 of about 120 hidden tasks; one task is about 0.017 |

### Remaining report placeholders and dependencies

| Placeholder | Dependency before it can be finalized |
|---|---|
| Final leaderboard score and ranking | Recorded in §3.2: #2,146, best 0.18 (Dec 1). Re-check the rank after the Dec 2 deadline |
| Open questions after the final leaderboard score | ✅ Written above (*Open questions*); revisit if the final rank changes |
| Presentation delivery and peer-review completion | Slides done: [`Group4_Gemma4_Agent_8slides_white.pdf`](Group4_Gemma4_Agent_8slides_white.pdf) (8 slides). Still to do: each member presents their part and submits their own peer review form |



---

# 4. References

[1] Google / Kaggle, “The Gemma 4 Developer Agent,” competition page.  
https://www.kaggle.com/competitions/gemma-4-developer-agent  

[2] Kaggle, Gemma 4 Developer Agent — Data.  
https://www.kaggle.com/competitions/gemma-4-developer-agent/data  

[3] Kaggle, Gemma 4 Developer Agent — Rules / model constraints.  
https://www.kaggle.com/competitions/gemma-4-developer-agent/rules  

[4] Google, Gemma 4 model card / QAT variants (competition-required checkpoint `gemma-4-31b-it-qat-w4a16-ct`).  

[5] Google, Agent Development Kit (ADK) documentation.  

[6] C. E. Jimenez et al., “SWE-bench: Can Language Models Resolve Real-World GitHub Issues?” ICLR, 2024.  

[7] J. Yang et al., “SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering,” NeurIPS, 2024.  

[8] S. Yao et al., “ReAct: Synergizing Reasoning and Acting in Language Models,” ICLR, 2023.  

[9] E. J. Hu et al., “LoRA: Low-Rank Adaptation of Large Language Models,” ICLR, 2022.  

[10] A. Paszke et al., “PyTorch: An Imperative Style, High-Performance Deep Learning Library,” NeurIPS, 2019.  

[11] Hugging Face, Transformers and PEFT libraries.  

[12] P. Lewis et al., “Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks,” NeurIPS, 2020. *(Contrast: we use competition code graphs/embeddings, not open-domain RAG.)*  

[13] Group 4, “DATA 266 Project Proposal,” Fall 2026. [`reference_docs/proposal/DATA266_Project_Proposal.pdf`](../reference_docs/proposal/DATA266_Project_Proposal.pdf)  

[14] DATA 266, “Group Project: Active Kaggle Competition,” Fall 2026 course handout. [`reference_docs/DATA_266_Group_Project_Fall_2026.pdf`](../reference_docs/DATA_266_Group_Project_Fall_2026.pdf)

[15] Group 4 internal notes: [`reference_docs/phase2_research_brief.md`](../reference_docs/phase2_research_brief.md), [`logs/experiments/failed_approach.md`](../logs/experiments/failed_approach.md).

---

*Report structured for the Canvas Group Project Report requirements. planned architecture implementation and evaluation work is complete; remaining team-level dependencies are listed in §3.4.*
