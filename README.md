# Gemma 4 Developer Agent

**DATA 266 · Generative AI · Fall 2026 · San José State University**  
Kaggle: [Google — The Gemma 4 Developer Agent](https://www.kaggle.com/competitions/gemma-4-developer-agent) · Repo: [data266-gemma4-agent](https://github.com/SawantTej2912/Gemma4-kaggle-comp)

Autonomous software-engineering agent on **Gemma 4** (Google ADK). Given a GitHub-style issue and a frozen Python repo, the agent localizes the bug, edits with harness tools, and submits a patch that must pass hidden tests (SWE-bench-style % resolve).

| | |
|---|---|
| **Metric** | % of issues resolved (PASS / FAIL after hidden pytest) |
| **Model** | `gemma-4-31b-it-qat-w4a16-ct` (required) |
| **Submit artifact** | Zip of an agent folder (`agent.yaml` at zip root) — **not** a CSV |
| **Budget** | ~12 hours total · **1 Kaggle submit / day** per Kaggle account |
| **Public data** | 129 tasks (FastAPI, Requests, Rich, HTTPX) |
| **Course** | 35 marks (G.1–G.6) · baseline by **Nov 1** · final by **Dec 2** |

**Live status / scores:** [`GROUP_STATUS.md`](GROUP_STATUS.md) · **Experiment log:** [`logs/experiments/experiment_log.csv`](logs/experiments/experiment_log.csv) · **Report:** [`reports/report.md`](reports/report.md) · **Plan:** [`PROJECT_PLAN.md`](PROJECT_PLAN.md)

> **Team data download:** selective ~**880 MB** → `data/raw/` (skip `snapshots/` ~21 GB). See [§2.4](#24-competition-data--required-team).

---

## 0.0 Architecture

One architecture for the whole project. Phases only implement pieces of it — we do not redesign later.

![Project workflow — Gemma 4 Developer Agent competition pipeline](assets/architecture_diagram.webp)

### Final agent (as built)

The submitted agent is `agent/merged/` (= `kaggle_submissions/phase2_budgetfit_v10/`): one Gemma 4 agent with a fixed budget and a four-step plan. Zoom, pan or open full screen with the controls on the diagram.

```mermaid
flowchart LR
  subgraph TASK["Kaggle task, about 120 hidden"]
    direction TB
    I["GitHub issue text"]
    R["Frozen repo at /workspace"]
  end
  subgraph HARNESS["Competition harness, Google ADK"]
    direction TB
    A["Single LlmAgent<br/>Gemma 4 31B, 4-bit QAT<br/>agent/merged = budgetfit_v10"]
    T["Tools<br/>run_command, read_file, edit_file<br/>write_file, get_status, submit_patch"]
    A <--> T
  end
  subgraph PLAN["Prompt plan, per task: 8 min, 28 calls, 80 turns, 4096 thinking tokens"]
    direction TB
    P1["1. Find the code, about 8 calls<br/>grep the issue's names in source, not tests"]
    P2["2. First edit by call 12<br/>a best guess beats an empty patch"]
    P3["3. Check in one call<br/>targeted test or issue example, plus git diff"]
    P4["4. Submit by call 20<br/>scratch files only in /tmp"]
    P1 --> P2 --> P3 --> P4
  end
  I --> A
  R --> A
  A -.-> PLAN
  A --> D["Patch: git diff"]
  D --> V["Scoring: fresh checkout,<br/>apply patch, run hidden pytest"]
  V --> S["Score = share of issues resolved<br/>best 0.18 vs baseline 0.12"]

  classDef input fill:#E3ECF7,stroke:#2F6DB5,color:#14213D
  classDef agent fill:#2F6DB5,stroke:#14213D,color:#FFFFFF
  classDef tool fill:#F3F5F9,stroke:#9AA3B2,color:#14213D
  classDef step fill:#FBEDE5,stroke:#D9622B,color:#14213D
  classDef out fill:#F3F5F9,stroke:#6B7385,color:#14213D
  classDef score fill:#D9622B,stroke:#A94A1C,color:#FFFFFF
  class I,R input
  class A agent
  class T tool
  class P1,P2,P3,P4 step
  class D,V out
  class S score
```

### Everything we tried (public leaderboard score)

Orange = best family. Scores are single leaderboard runs; identical files varied by about ±0.03 (see `logs/experiments/error_analysis.md`).

```mermaid
flowchart TB
  B["Baseline<br/>0.12"]
  B --> PD["Prompt design, one agent"]
  B --> BF["Budget-Fit, one agent"]
  B --> SC["Self-checking"]
  B --> MA["Multi-agent"]
  B --> TW["Tools and weights"]

  PD --> PD1["Plan-act-verify 0.06"]
  PD --> PD2["Fast loop 0.13"]
  PD --> PD3["Names-first search 0.12"]
  PD --> PD4["Adaptive routing, pending"]

  BF --> BF1["v1 / v2: 0.13 / 0.12"]
  BF --> BF2["v9 / v10 prompt: 0.17"]
  BF --> BF3["v10 files, later run: 0.18<br/>FINAL AGENT"]

  SC --> SC1["Verify loops 0.10 to 0.15"]
  SC --> SC2["Self-Check 0.13"]
  SC --> SC3["Revert-and-Retry 0.13"]
  SC --> SC4["Static gate 0.15"]

  MA --> MA1["Analyzer + coder 0.08"]
  MA --> MA2["Sequential pipeline 0.13"]
  MA --> MA3["Parallel ensemble 0.10"]
  MA --> MA4["Loop refiner: timeout"]

  TW --> TW1["Graph retrieval 0.12"]
  TW --> TW2["LoRA v1 0.10"]
  TW --> TW3["LoRA v2: 6/16 vs 5/16 local,<br/>not submitted"]

  classDef root fill:#14213D,stroke:#14213D,color:#FFFFFF
  classDef fam fill:#E3ECF7,stroke:#2F6DB5,color:#14213D
  classDef best fill:#D9622B,stroke:#A94A1C,color:#FFFFFF
  classDef bestfam fill:#FBEDE5,stroke:#D9622B,color:#14213D
  classDef leaf fill:#F3F5F9,stroke:#9AA3B2,color:#14213D
  class B root
  class PD,SC,MA,TW fam
  class BF bestfam
  class BF3 best
  class PD1,PD2,PD3,PD4,BF1,BF2,SC1,SC2,SC3,SC4,MA1,MA2,MA3,MA4,TW1,TW2,TW3 leaf
```

| Piece | Where |
|---|---|
| Final agent | [`agent/merged/`](agent/merged/) · [`phase2_budgetfit_v10/`](kaggle_submissions/phase2_budgetfit_v10/) |
| Why it was chosen | [`logs/experiments/merge_decision.md`](logs/experiments/merge_decision.md) |
| Every architecture, owner and score | [`logs/experiments/member_architectures.md`](logs/experiments/member_architectures.md) · [`GROUP_STATUS.md`](GROUP_STATUS.md) |
| Where the agent fails | [`logs/experiments/error_analysis.md`](logs/experiments/error_analysis.md) |
| What did not work | [`logs/experiments/failed_approach.md`](logs/experiments/failed_approach.md) |

Member architecture table: [`logs/experiments/member_architectures.md`](logs/experiments/member_architectures.md).

### Repository structure

```text
data266-gemma4-agent/
├── GROUP_STATUS.md ← live scores (update after every Kaggle score)
├── PROJECT_PLAN.md
├── README.md
├── agent/
│ ├── baseline/ ← Phase 1 mirror
│ └── merged/ ← Phase 3 merge (= budgetfit_v10; zip for final seat)
├── experiments/ ← extras only (budgets/, lora/, fair_eval/)
├── notebooks/
│ ├── group4_gemma4_agent.ipynb
│ └── group4_kaggle_5task_dryrun.ipynb ← canonical dry-run (Cell 1 only)
├── kaggle_submissions/ ← zip these folders for Kaggle (never commit *.zip)
│ ├── phase1_baseline/
│ ├── phase2_*/ ← experiments + member architectures
│ ├── evidence/ ← screenshots + EVIDENCE_TODO.md
│ └── HOW_TO_SUBMIT_*.md
├── data/
│ ├── raw/ ← LOCAL ONLY (~880 MB; gitignored)
│ └── splits/local_split.json ← 97/32 seed-42
├── logs/experiments/ ← CSV + merge/error/failed/architectures docs
├── reports/report.md ← course report
├── presentation/ ← final slides (PDF)
└── reference_docs/ ← notes, architecture.svg, proposal PDF
```

Folder map: [`kaggle_submissions/README.md`](kaggle_submissions/README.md)

### Design rules

| Rule | Detail |
|---|---|
| Model | Same Gemma 4 QAT model on every agent / sub-agent |
| Analyzer | Read-only — no `edit_file` / `write_file` / `submit_patch` |
| Coder | Owns edits + `submit_patch` |
| Budget | Final agent: 8 min · 28 tool calls · 80 turns (Budget-Fit). Earlier agents: ~5–6 min · ~24–30 calls |
| Logging | Every meaningful run → `logs/experiments/experiment_log.csv` (`owner` column) |

Local split: **97 train / 32 val**, seed 42 → [`data/splits/local_split.json`](data/splits/local_split.json)

---

## 0.1 Kaggle submit (team)

**Limit:** 1 submit / day · artifact = **zip** (not CSV)  
Competition: https://www.kaggle.com/competitions/gemma-4-developer-agent  
Rules: https://www.kaggle.com/competitions/gemma-4-developer-agent/rules  

### One course team, two Kaggle accounts (platform cap)

**DATA 266 Group 4 is one course team** (8 members): shared repo, report, merge decision, and architectures.

Kaggle allows **at most 5 members per competition team**, so we **cannot** put all 8 on one Kaggle team. We therefore use **two Kaggle teams, split equally (4 + 4)** — only to satisfy that platform limit:

| Kaggle team | Members (4 each) |
|---|---|
| **Data266-group4-A** | , , Sai , |
| **Data266-group4-B** | , Mankar, , Tejas Nandkishor Sawant |

This is **not** two course teams for grading. Scores below are Group 4 results; each Kaggle account still has its own 1 submit / day.

Zip a folder under `kaggle_submissions/phase*/` with `agent.yaml` at archive root.  
Step-by-step: [`kaggle_submissions/HOW_TO_SUBMIT_BASELINE.md`](kaggle_submissions/HOW_TO_SUBMIT_BASELINE.md)

```bash
cd kaggle_submissions/phase2_fast_v4
zip -r ../phase2_fast_v4.zip agent.yaml eval_config.yaml prompts configs
# rename to submission.zip for Kaggle UI if needed
```

### After a score (same day)

| Update | Where |
|---|---|
| Score + who | [`GROUP_STATUS.md`](GROUP_STATUS.md) |
| Run row (`kaggle_score`) | [`logs/experiments/experiment_log.csv`](logs/experiments/experiment_log.csv) |
| Timeline | [`logs/experiments/performance_over_time.md`](logs/experiments/performance_over_time.md) |
| Evidence checklist + screenshot | [`kaggle_submissions/evidence/EVIDENCE_TODO.md`](kaggle_submissions/evidence/EVIDENCE_TODO.md) + drop image in `kaggle_submissions/evidence/` |

Optional later (not every score): score line in [`reports/report.md`](reports/report.md); architecture row in [`logs/experiments/member_architectures.md`](logs/experiments/member_architectures.md) if that agent’s LB score changed.

Do **not** keep a duplicate score table in this README.

---

## 1.0 Prerequisites

1. Python **3.10+** and `pip`
2. Git
3. Kaggle account + API (`kaggle` CLI)
4. Optional: Jupyter for the notebooks below

---

## 2.0 First-time setup

### 2.1 Clone + venv + deps

```bash
git clone https://github.com/SawantTej2912/Gemma4-kaggle-comp.git
cd data266-gemma4-agent
python3 -m venv .venv
source .venv/bin/activate # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2.2 Kaggle auth + rules

```bash
python3 -m kaggle auth login
```

Accept rules (required or submit returns **403**):  
https://www.kaggle.com/competitions/gemma-4-developer-agent/rules

### 2.3 Notebooks (only two)

| Notebook | Purpose |
|---|---|
| [`group4_gemma4_agent.ipynb`](notebooks/group4_gemma4_agent.ipynb) | Exploration / phase notes |
| [`group4_kaggle_5task_dryrun.ipynb`](notebooks/group4_kaggle_5task_dryrun.ipynb) | Dry-run template for any agent |

Dry-run: set `SUBMISSION = 'phase2_your_folder'` in Cell 1 → GPU L4 ×4 · Internet Off → Run All.  
**Do not** add per-agent notebooks. Dry-run ≠ LB (notebook inject does not ship in the zip).

### 2.4 Competition data (required for local work)

| | Size |
|---|---|
| Full dataset | ~20–21 GB (includes `snapshots/`) |
| **Team standard** | **~880 MB** → `data/raw/` (skip `snapshots/`) |

Use notebook Step 0 after auth. Zip/upload alone does not need `data/raw/` on that machine.

### 2.5 Daily workflow

1. `git pull` · activate `.venv`  
2. Edit under `kaggle_submissions/phase*/`  
3. Log in `experiment_log.csv`  
4. Dry-run → zip → Kaggle submit (1/day)  
5. Update `GROUP_STATUS.md` + evidence when the score appears  

---

## 3.0 What’s in the zip

```text
agent.yaml # REQUIRED at archive root
prompts/
configs/
eval_config.yaml
```

Do not commit `.zip` files (`kaggle_submissions/*.zip` is gitignored).

---

## 4.0 Timeline

| Phase | Window | Deliverable |
|---|---|---|
| 0 — Proposal | Done | Abstract |
| 1 — Baseline | Oct 26 – Nov 1 | First Kaggle score (**0.12**) |
| 2 — Experiments | Nov 2 – Nov 15 | Budget-Fit v9/v10 **0.17**; fast/pipeline **0.13**; LoRA **0.10** |
| 3 — Merge | Nov 16 – Nov 25 | Done. Group 4 best **0.18** (v3 = v10 files). `agent/merged/` = **v10**. See `merge_decision.md` |
| 4 — Final | Nov 26 – Dec 2 | ≤2 final picks + report |
| 5 — Present | Early Dec | Slides + peer reviews |

Live checklist: [`GROUP_STATUS.md`](GROUP_STATUS.md)


 Self-Check and Revert-and-Retry architectures were evaluated against `phase2_fast_v3`. Revert-and-Retry v2 was a negative local result (5/17 versus 9/17; no genuine retry activation). Full run IDs and hashes are maintained in [`EVIDENCE_TODO.md`](kaggle_submissions/evidence/EVIDENCE_TODO.md). Self-Check submission `58966243` and Revert-and-Retry v2 submission `59032229` each scored **0.13** on the official leaderboard; those results remain separate from the local evaluations.


---

## 5.0 Troubleshooting

| Problem | Fix |
|---|---|
| Submit **403** | Accept Rules; `kaggle auth login` |
| No zip in git | Zip a `kaggle_submissions/phase*/` folder locally |
| Huge download | Skip `snapshots/`; selective ~880 MB |
| Score not recorded | Screenshot + CSV + `GROUP_STATUS.md` same day |

---

## 6.0 Key links

| Document | Path |
|---|---|
| Master status | [`GROUP_STATUS.md`](GROUP_STATUS.md) |
| Experiment log | [`logs/experiments/experiment_log.csv`](logs/experiments/experiment_log.csv) |
| Member architectures | [`logs/experiments/member_architectures.md`](logs/experiments/member_architectures.md) |
| Evidence checklist | [`kaggle_submissions/evidence/EVIDENCE_TODO.md`](kaggle_submissions/evidence/EVIDENCE_TODO.md) |
| Submit folders | [`kaggle_submissions/README.md`](kaggle_submissions/README.md) |
| How to zip | [`kaggle_submissions/HOW_TO_SUBMIT_BASELINE.md`](kaggle_submissions/HOW_TO_SUBMIT_BASELINE.md) |
| Report | [`reports/report.md`](reports/report.md) |

Follow Kaggle competition rules for code sharing.
