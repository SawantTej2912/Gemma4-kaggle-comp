# How to submit to Kaggle (any teammate)

This competition scores an **agent zip**, not a CSV.  
**Do not commit zips.** Zip a folder locally, rename to **`submission.zip`**, upload, then delete the local zip if you want.

**Course team = one Group 4.** Live scores → [`../GROUP_STATUS.md`](../GROUP_STATUS.md) · Evidence → [`evidence/EVIDENCE_TODO.md`](evidence/EVIDENCE_TODO.md).

## Which folder to use

| Phase | Architecture | Folder (ready to zip) | Status |
| --- | --- | --- | --- |
| **Phase 1** | Baseline | `kaggle_submissions/phase1_baseline/` | Done — **0.12**. Do not resubmit. |
| **Phase 2** | Structured CoT | `kaggle_submissions/phase2_prompting_v1/` | Done — **0.06**. Do not resubmit. |
| **Phase 2** | Fast loop | `kaggle_submissions/phase2_fast_v1/`–`v4/` | Best **0.13**. Do not resubmit. |
| **Phase 2** | Graph retrieval | `kaggle_submissions/phase2_retrieval_v2/` | Done — **0.12**. Do not resubmit. |
| **Phase 2** | Multi-agent | `kaggle_submissions/phase2_multagent_v1/` | Done — **0.08**. Do not resubmit. |
| **Phase 2** | LoRA | `kaggle_submissions/phase2_lora_v1/` | Done — **0.10**. Do not resubmit. Large zip → [`HOW_TO_SUBMIT_LORA.md`](HOW_TO_SUBMIT_LORA.md). |
| **Phase 2** | Budget-Fit | `phase2_budgetfit_v1/`–`v2/` | **0.13 / 0.12**. Do not resubmit. |
| **Phase 2–3** | Budget-Fit v9/v10 | `phase2_budgetfit_v9/`, `v10/` | **0.17** — preferred final seats / merge base |
| **Phase 2–3** | Budget-Fit v3 | `phase2_budgetfit_v10_resubmit/` | **0.18** — Group 4 public best (= v10 files) |
| **Phase 3 merge** | Merged agent | `../agent/merged/` | = `budgetfit_v10` |

Full folder map → [`README.md`](README.md). Do **not** resubmit rejected variants (v11–v13, v2, LoRA, etc.).

Each folder already has `agent.yaml` at its root (required by Kaggle).

Notebook / version URLs → [`evidence/EVIDENCE_TODO.md`](evidence/EVIDENCE_TODO.md) only.

## Dry-run before you zip (notebook rule)

1. Use **only** [`../notebooks/group4_kaggle_5task_dryrun.ipynb`](../notebooks/group4_kaggle_5task_dryrun.ipynb)  
2. Set Cell 1: `SUBMISSION = 'phase2_<your_folder>'`  
3. Run on Kaggle (GPU) → if gate passes, zip **that folder** (not a new `.ipynb`)  
4. **Do not** commit a separate per-agent notebook to this repo  
5. **Dry-run ≠ LB** — notebook AUTO-APPLY / gold inject does **not** ship in the zip  
6. Direct API zip submit is also valid (no notebook required)

Details: [`README.md` in this folder](README.md#notebooks-team-rule--read-before-you-push) · [root README §2.3](../README.md#23-notebooks)

## Zip + upload

**1 submit per day** (per Kaggle account). After the score appears, same day:

1. Screenshot → `kaggle_submissions/evidence/`
2. Update `kaggle_submissions/evidence/EVIDENCE_TODO.md`
3. Log score in `logs/experiments/experiment_log.csv` + `performance_over_time.md`
4. Update `GROUP_STATUS.md`

## Do you need `data/raw/`?

Only for local exploration. Kaggle scoring does not use your laptop `data/raw/`. Team download standard: selective ~880 MB (skip `snapshots/`). See [README §2.4](../README.md#24-competition-data--required-team).
