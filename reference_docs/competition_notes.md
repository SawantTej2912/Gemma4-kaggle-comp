# Competition notes (G.1)

## Task
Autonomous agent navigates a Python repo, reasons about a GitHub-style issue, and produces a patch that passes validation tests (SWE-bench style).

## Inputs / state
- Issue / problem statement (+ optional hints)
- Frozen repo snapshot at `/workspace`
- Optional code graphs + 256-d embeddings
- Offline wheels; no internet in sandbox

## Outputs / actions
- Edits via harness tools (`read_file`, `edit_file`, `write_file`, `run_command`, …)
- Final patch via `submit_patch` (or harness `git diff HEAD`)

## Official metric
Percentage of issues resolved (PASS/FAIL after patch apply + hidden tests).

## Submission format
Zip a folder that has `agent.yaml` at archive root (prompts, configs, optional skills/adapters).  
Upload filename on Kaggle must be **`submission.zip`**.  
Team folders: `kaggle_submissions/phase1_baseline/`, `kaggle_submissions/phase2_*` — zip locally; do not commit `.zip` files.

## Constraints
- Allowed models only (Gemma 4 QAT variants); one model per submission — we use `gemma-4-31b-it-qat-w4a16-ct`
- ~12 hour total compute budget across tasks → ~5–6 min/task band
- **1 Kaggle submission per day**
- Tools limited to harness tools + declared AgentTools
- Public set: 129 tasks (FastAPI, Requests, Rich, HTTPX)
- Sandbox offline; GPU notebooks subject to weekly accelerator quota

## Baseline (done) + current Group 4
Minimal agent (`phase1_baseline/`) scored **0.12** (Oct 27).  
**Current:** public best **0.18** (v3 = v10 files); merge / preferred seats **v10 + v9 at 0.17**. One course team; Kaggle A/B = equal 4+4 for the 5-member platform cap only.  
Live scores / agents → `GROUP_STATUS.md` · evidence → `kaggle_submissions/evidence/EVIDENCE_TODO.md` · architectures → `logs/experiments/member_architectures.md`

## Hard lessons (from our runs)
- **Dry-run ≠ LB** — notebook inject / formfeed override / chase fixes do not ship in the zip
- Prefer **`edit_file`**; `write_file` can pollute the patch with scratch files
- Alias tasks (e.g. PR #14371) need multi-file Path C + `field_alias` in schema — params-only fails
- Graph retrieval burns budget if overused; keep cookbooks tight
- After every LB score: update README score log, `GROUP_STATUS`, `experiment_log.csv`, and `EVIDENCE_TODO.md`
