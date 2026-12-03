# Phase 2 — verify_loop_v1_6min (Tejas, architecture 1)

**Status:** on `main` (PR #25) — not dry-run scored, not LB submitted.  
**Parent:** `phase2_fast_v4` (LB **0.13**).  
**Owner:** Tejas Nandkishor Sawant

## One change
Keep fast_v4 tools, sampling, eval budget, and alias/may_v1 checklists. Replace the optional one-shot pytest step with a **capped patch verification loop**:

1. After every library edit → import smoke check  
2. Then ONE focused verify: `timeout 45` named pytest node **or** `timeout 30` `/tmp` repro asserting expected vs actual  
3. On failure → one targeted edit → verify again  
4. **Max 2 retries** after the first edit (3 edits total); stop looping by call **24**; `submit_patch` by call **28**

## Why
- Team lift so far came from a short disciplined loop (fast_v3/v4 **0.13**), not heavier prompting / retrieval / multi-agent / LoRA.
- One-shot edits often miss edge cases; forcing verify after each edit should catch incomplete fixes before submit.
- Caps prevent the prompting_v1 failure mode (0.06): spending the whole budget planning / looping forever.
- Architecture type **Patch verification loop** was open on `member_architectures.md`.

## What stayed the same as fast_v4
| Knob | Value |
|---|---|
| Model | `gemma-4-31b-it-qat-w4a16-ct` |
| Tools | `run_command`, `read_file`, `edit_file`, `get_status`, `submit_patch` (no `write_file`) |
| Sampling | temp 0.2, think 512, out 8192 |
| Eval | 6.0 min / 30 tool calls / 40 turns |
| Alias + may_v1 checklists | kept (incomplete alias patches fail hard) |

## What is NOT in this zip
- No notebook gold inject / AUTO-APPLY / chase fixes  
- No LoRA adapter  
- No graph retrieval tools  
- No sub-agents  
- Helpers `prepare_dryrun_cell1.py` / `make_submission_zip.ps1` / `NOTES.md` stay **out** of the Kaggle zip

## Dry-run (Kaggle)
Canonical notebook only: `notebooks/group4_kaggle_5task_dryrun.ipynb`.

The notebook embeds agent text in Cell 1 (it does **not** auto-read the folder on Kaggle). Generate the paste block locally:

```powershell
.\.venv\Scripts\python.exe kaggle_submissions\phase2_verify_loop_v1_6min\prepare_dryrun_cell1.py
```

1. Open generated `cell1_paste.py` and paste its contents into Cell 1  
2. Accelerator: GPU L4 ×4 · Internet: **Off**  
3. Save & Run All  
4. Gate: beat LB best **0.13** (aim ≥3/5 PASS + clean patches on the 5 fastapi tasks)  
5. Paste the Kaggle version URL into `evidence/EVIDENCE_TODO.md`  

**Dry-run ≠ LB** — notebook injects do not ship in the zip.

## Zip (when ready to submit)
```powershell
.\.venv\Scripts\python.exe kaggle_submissions\phase2_verify_loop_v1_6min\make_submission_zip.py
```
Writes `kaggle_submissions/submission.zip` (gitignored) with POSIX paths and `agent.yaml` at root. Do **not** include `NOTES.md` / helpers in the zip (script already excludes them).

## Risks
- Verify commands can burn wall-clock if pytest hangs → hard `timeout 45` / prefer `/tmp` repro when no node is named.
- Extra retries can starve late submit → hard cap at 2 retries + call **24** stop + submit by **28**.
- Alias tasks need the 4-file checklist before verify-looping a partial patch.

## No task-specific hints
Prompt has no file names / function names / fixes from any public task beyond the shared team alias/may_v1 checklists already in fast_v4.
