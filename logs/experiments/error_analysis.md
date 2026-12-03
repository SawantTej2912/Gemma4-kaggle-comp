# Error analysis (Phase 3)

**Owners:** Phase 2 taxonomy + failure classes — ****. Phase 3 per-task v10 analysis (32×4) — ****.

Taxonomy for failed public tasks / traces:

| Category | Meaning | Mitigation |
|---|---|---|
| Localization | Wrong file/symbol | Graph tools + analyzer |
| Bad edit | Wrong patch / API break | Smaller edits; exact old_string |
| Verify fail | Targeted test still red | Better reproduce step |
| Timeout / budget | Hit eval_config or 12h | Tighter budgets; submit earlier |
| Context truncation | Tool output clipped | `tail` / short reads |

**Earlier Phase 2 notes :** LoRA 7m budget → wall-clock **Notebook Timeout**; dry-run GATE_PASS via notebook gold/AUTO-APPLY ≠ LB zip (same class of error as multagent inject). CoT / 15-call / retrieval / LoRA no-lifts → `failed_approach.md`.

**Current Group 4 context:** merge = `budgetfit_v10`. Same files later scored **0.18** as v3 (fourth draw: 0.17 / 0.13 / 0.18). Preferred seats v10/v9 at **0.17**. Extra gates / verify loops / static checks did not change the failure taxonomy below — see `failed_approach.md` + `merge_decision.md`.

---


**Data:** full 32-task val set (seed-42 split), v10 run `ritikamukeshneema/group4-val32-budgetfit-v10`, plus three more runs on the same 32 tasks for consistency: v10 with 32 calls (`-c32`), v10 at temperature 0 (`-t0`), and v12 (v10 + broken-call recovery). Gold files and sizes come from the reference `patch` in `data/raw/tasks.jsonl`. Gold controls: 3/3 resolved, empty control failed, so FAIL labels are real.

### v10 outcome per task (16/32 pass)

| Category | Count | Tasks |
|---|---|---|
| PASS | 16 | fastapi 5077, 9425, 11194, 13537, 14303, 14372, 14430, 14463, 14492, 14873, 15589; requests 7309; rich 2943, 3067, 3718, 3882 |
| **Missed files** (edited at least one right file, not all) | **6** | fastapi 14186 (10 files), 14371 (4), 14978 (3), 15785 (2); rich 3675 (2), 4070 (9) |
| **Right file, wrong fix** | **6** | fastapi 14455, 14791, 15588; rich 3468, 3772; requests 6592 |
| Wrong file | 3 | fastapi 15023 (edited `tutorial001`, fix is in `tutorial002`); requests 6644 (`models.py` vs `adapters.py`); requests 6757 (edited `requirements-dev.txt`) |
| Empty patch | 1 | rich 4076 (28 calls, no edit) |

| | Passed tasks | Failed tasks |
|---|---|---|
| Mean files in the reference fix | 1.1 | 2.6 |
| Mean changed lines in the reference fix | 5.9 | 58.6 |

Of the 16 failures, 7 used all 28 calls and 2 ran past 470 s. Scratch files (`docs/*.md`, repro scripts) were in 2 failing patches (14978, 15023).

### Consistency across the 4 runs

| | Tasks |
|---|---|
| Pass in all 4 runs | 12 |
| Pass in 1–3 runs (**flaky**) | 5: fastapi 11194 (3/4), 9425 (3/4), 15589 (3/4), 14791 (3/4), 14430 (1/4) |
| Pass in no run | 15: all 6 missed-files tasks, 5 of 6 wrong-fix tasks, all 3 wrong-file tasks, rich 4076 |

Run scores: v10 16/32, v10-c32 15/32, v10-t0 15/32, v12 15/32.

### Findings
1. **The agent solves small, single-file fixes and almost nothing else.** Passed tasks need about 6 changed lines in one file; failed tasks need about 59 lines across 2–3 files. 15 tasks are never solved by any configuration.
2. **Finding the right file is mostly solved:** only 3 of 32 tasks went to the wrong file. Two failure types dominate: incomplete multi-file fixes (6) and a wrong fix in the right file (6).
3. **The score moves through 5 flaky tasks.** Every configuration passes the same 12 and fails the same 15; differences between configurations (and between LB runs) come from the 5 flaky tasks. This matches the LB: identical v10 files scored **0.17**, **0.13**, and **0.18** (v3 redraw).
4. **Knobs did not help:** 32 calls instead of 28, temperature 0, and v12's broken-call recovery each scored 15/32, inside the range of v10's own variation.
5. **Not a budget problem for most failures:** 9 of 16 failures finished early with a wrong patch; extra calls (c32) did not convert them.

### What this means for the Phase 3 merge (done — v10 kept)
- **Merge stayed unchanged v10.** Prompt add-ons (v11–v13), verify loops, critic, self-check, revert-retry, and staticgate all scored **same or lower** on local/LB and often raised empty patches.
- **Realistic gain was still the 5 flaky tasks** (up to +5/32 locally, roughly +0.03–0.05 on the LB). Those failures are wrong fixes in the right file — better checking before submit, not more search. Phase 4 seats remain **v10 + v9**.
- **Multi-file:** small multi-file fixes (2–4 files, under ~80 lines: 14371, 14978, 15785, 3675) still need call-site sweep; 9- and 10-file rewrites (4070, 14186) stay out of reach.
- **Do not spend submissions on budget or temperature changes;** 4 runs show they are noise.

### Tool/notebook issue found
The dry-run notebook's scratch-file check treats any file outside `fastapi/`, `docs_src/`, `rich/`, `requests/`, `httpx/` as scratch. Requests uses `src/requests/`, so correct Requests edits were marked polluted and dropped from `clean_patch_files` (4 of 6 "polluted" flags in v10 were false). Fixed in `notebooks/group4_kaggle_5task_dryrun.ipynb` (accepts `src/<pkg>/`).
