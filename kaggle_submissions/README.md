# kaggle_submissions/

**Source of truth for what you upload.** Edit agent configs here, zip locally, upload to Kaggle. Do **not** commit `.zip` files.

> **IMPORTANT — team:** Download the Kaggle **dataset** for local work. Full size is **~20–21 GB** (includes `snapshots/`). Team standard: selective **~880 MB** in `data/raw/` (skip `snapshots/`). See [README §2.4](../README.md#24-competition-data--required-team).

| Folder | Phase | Architecture | What it is |
|---|---|---|---|
| `phase1_baseline/` | **Phase 1** | Baseline | Minimal baseline. Scored **0.12**. |
| `phase2_prompting_v1/` | **Phase 2** | Structured CoT | Plan–act–verify. Scored **0.06**. Do not resubmit. |
| `phase2_fast_v1/` | **Phase 2** | Fast loop | Fast single agent. Scored **0.12** (tied). Do not resubmit. |
| `phase2_fast_v2/` | **Phase 2** | Fast loop | 15-call cap. Scored **0.08**. Do not resubmit. |
| `phase2_fast_v3/` | **Phase 2** | Fast loop | Submitted Oct 31. 6 min session. Ref 57859685. Do not re-upload. |
| `phase2_fast_v4/` | **Phase 2** | Fast loop | Scored **0.13** (tied v3). Do not resubmit. |
| `phase2_retrieval_v2/` | **Phase 2** | Graph retrieval | Graph + cookbooks. Scored **0.12** (ref 58038995). Do not resubmit. |
| `phase2_multagent_v1/` | **Phase 2** | Multi-agent | Scored **0.08** (Nov 6 submit). Below fast **0.13**. Do not resubmit. |
| `phase2_lora_v1/` | **Phase 2** | LoRA | Scored **0.10** (ref 58147267; prior timeout 58114338). Below fast **0.13**. Do not resubmit. |
| `phase2_budgetfit_v1/` | **Phase 2** | Budget-Fit | Scored **0.13**. Do not resubmit identical v1. |
| `phase2_budgetfit_v2/` | **Phase 2** | Budget-Fit | Scored **0.12**. Do not resubmit. |
| `phase2_budgetfit_v9/` / `v10/` | **Phase 2–3** | Budget-Fit | **0.17** — preferred seats; **v10 = merge** (`agent/merged/`) |
| `phase2_budgetfit_v10_resubmit/` | **Phase 2–3** | Budget-Fit (= v10 files) | **0.18** — Group 4 public best |
| `phase2_lora_v2/` | **Phase 4** | LoRA | Own-traj adapter on v10 base (PR #17). Not LB submitted. |
| `phase2_deadline_loop_v1/` | **Phase 4** | Deadline loop | fast_v4 seat package; zip `centhur_deadline_loop_v1_submission.zip` (submitted — score pending (Kaggle ref 59168189)); owner ; no Kaggle access — team submitted on his behalf |
| `phase2_adaptive_v1/` | **Phase 4** | Adaptive routing | classify issue, then per-type plan; Budget-Fit budget; submitted — score pending; team submitted on his behalf |
| `phase2_ameya_*` / `phase2_rajesh_*` / `phase2_prathamesh_*` / `phase2_tejas_*` / `phase2_*` / `phase2_ritika_*` | **Phase 2–3** | Member variants | See `GROUP_STATUS.md` + `member_architectures.md` |
| `evidence/` | After scores | — | Kaggle screenshots + checklist |
| `HOW_TO_SUBMIT_BASELINE.md` | — | — | Zip + upload steps |
| `HOW_TO_SUBMIT_LORA.md` | — | — | Large LoRA zip (≤3 GiB) submit path |

**Group 4 = one course team.** Live scores → [`../GROUP_STATUS.md`](../GROUP_STATUS.md).

Notebook / version URLs → [`evidence/EVIDENCE_TODO.md`](evidence/EVIDENCE_TODO.md) only.

## Notebooks (team rule — read before you push)

| Keep in repo | Purpose |
|---|---|
| [`../notebooks/group4_gemma4_agent.ipynb`](../notebooks/group4_gemma4_agent.ipynb) | Bible — exploration / phase notes |
| [`../notebooks/group4_kaggle_5task_dryrun.ipynb`](../notebooks/group4_kaggle_5task_dryrun.ipynb) | **Only** dry-run template for **any** agent |

**Do not** add or commit per-agent dry-run notebooks (e.g. `…_names_first.ipynb`, `…_retrieval.ipynb`).  
On Kaggle: upload/open the **canonical** dry-run → change Cell 1 only (`SUBMISSION = 'phase2_your_folder'`) → Save & Run All → paste the Kaggle version URL in `evidence/EVIDENCE_TODO.md`.

Full rule: [README §2.3](../README.md#23-notebooks).

Kaggle requires the upload filename **`submission.zip`**.

Extras (budgets / LoRA research notes): [`../experiments/`](../experiments/README.md)  
Tracking / scores: [`../logs/experiments/`](../logs/experiments/)
