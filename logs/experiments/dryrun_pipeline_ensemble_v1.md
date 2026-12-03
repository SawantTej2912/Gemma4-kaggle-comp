# Dry runs — `pipeline_v1` and `ensemble_v1` (2026-11-04)

Notebooks: `notebooks/group4_kaggle_5task_dryrun_pipeline_v1.ipynb`, `..._ensemble_v1.ipynb` · Kaggle: `ritikamukeshneema/group4-dryrun-pipeline-v1`, `...-ensemble-v1` (version 1) · GPU L4, internet off.

Same 5 val tasks, controls and budget (6 min / 30 calls) as the names-first dry-run (arch 1 column below), so the three compare directly. Controls passed in both runs (3 gold PASS, empty FAIL). Historical snapshot only — later LB best is Budget-Fit **0.17 / 0.18** (see `GROUP_STATUS.md`).

## Results

| Task | names_first_v1 (arch 1) | pipeline_v1 (arch 2) | ensemble_v1 (arch 3) |
|---|---|---|---|
| `fastapi_14463` | PASS (9 calls) | PASS (20) | PASS (16) |
| `fastapi_14873` | PASS (27) | PASS (28) | PASS (23) |
| `fastapi_15589` | PASS (25) | PASS (16) | **crash** (20) |
| `rich_2943` | PASS (16) | PASS (17) | PASS (24) |
| `rich_3067` | FAIL — wrong file (`markup.py`) | **PASS** — `highlighter.py` | **PASS** — `highlighter.py` |
| **Total** | 4/5 | **5/5** | 4/5 |
| Scratch file in patch | 2 of 5 | 1 of 5 | 0 of 5 |

## pipeline_v1
- Fixes the task v1 missed: the dedicated locator compared candidates and picked `rich/highlighter.py`.
- Scratch file: on `fastapi_14463` the locator wrote `reproduce_*.py` in `/workspace` (it has `run_command`); the reviewer deleted them, then wrote `reproduce_bug.py` again before `submit_patch`. Did not affect grading here.
- Stages ignore their per-stage call caps (locator used 13 of "at most 8"); the shared 30-call budget still held.

## ensemble_v1
- Also fixes `rich_3067`; no scratch files.
- `fastapi_15589`: `Sandbox execution error: unhandled errors in a TaskGroup (1 sub-exception)` after 120 s, during the `ParallelAgent` stage, so the patch was empty. The three locators had made 20 calls (cap 4 each) and the graph locator was reading whole files. The exception detail is not in the outputs; the likely cause is one branch exceeding the 32k context or a concurrent tool error, which ends the whole parallel stage.
- Next: ensemble_v2 — drop `read_file` from the locators (report from search output only) to keep each branch small.

## Caveat
Five public tasks; one task = 20%. Public FastAPI/Rich tasks may be in the model's training data.

---

# Dry run — `ensemble_v2` (2026-11-07)

Kaggle `ritikamukeshneema/group4-dryrun-ensemble-v2` (version 1), same tasks/controls/budget. Controls passed. **2/5 — worse than v1 (4/5). Do not submit.**

| Task | Result | Calls (names / grep / graph / fixer) | Note |
|---|---|---|---|
| `fastapi_14463` | PASS | 3 / 1 / 10 / 9 | |
| `fastapi_14873` | FAIL | 1 / 1 / 8 / 16 | hit the 6-min session timeout |
| `fastapi_15589` | FAIL | 9 / 6 / 3 / 6 | wrong edit; 3 scratch `repro*.py` files in patch |
| `rich_2943` | PASS | 3 / 3 / 2 / 11 | |
| `rich_3067` | FAIL (empty) | 3 / **21** / 6 / 3 | grep locator used 21 calls; 30-call budget gone before the fixer could edit |

No crash this time, so removing `read_file` fixed the parallel-stage error. But without file reads the locators searched more, not less: the prompt caps ("at most 3 calls") are ignored, and in a `ParallelAgent` every locator draws on the one shared 30-call / 6-min budget, leaving the fixer too little.

**Lesson:** per-agent limits written in the prompt do not hold, and the harness only enforces a session-wide budget. A parallel stage is risky under a fixed budget; a sequential pipeline (pipeline_v1, 5/5) spends it more predictably.
