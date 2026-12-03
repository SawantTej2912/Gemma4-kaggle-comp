# 18-task val dry-run set (from 2026-11-11)

Why: the 5-task dry run does not predict the leaderboard. pipeline_v1 scored 5/5 there and 0.13 on the LB; names_first_v1 scored 4/5 and 0.12. Five easy public tasks cannot separate a 0.13 agent from a 0.20 one.

Tasks: 18 of the 32 held-out **val** tasks (`data/splits/local_split.json`, seed 42). None was used to write a prompt, and none is in the old 5-task set.

| Repo | Tasks |
|---|---|
| FastAPI (12) | 9425, 11194, 13537, 14303, 14371 (4 files), 14372 (2 files), 14430 (no code named), 14455 (no code named), 14492 (docs_src), 14978 (3 files, new file), 15588, 15785 (2 files, 81 lines) |
| Rich (6) | 3468, 3675 (2 files), 3718, 3772, 3882, 4076 |

Excluded: `requests_*` (the src-layout gold patch fails in the dry-run sandbox), `fastapi_14186` (10-file, 364-line rewrite), `rich_4070` (9 files).

Protocol: every task gets a gold-patch control; tasks whose gold patch fails in the sandbox are dropped from the score. Score = PASS / gold-valid tasks. Same harness Evaluator, budget and GPU as the 5-task notebook. Notebooks are built per agent and run on Kaggle (`ritikamukeshneema/group4-val18-*`); per the team notebook rule they are not committed.

## Runs

| Agent | Kaggle | Score | Empty | Timeouts | Notes |
|---|---|---|---|---|---|
| pipeline_v1 (LB 0.13) | group4-val18-pipeline-v1 | **7/17 = 41%** | 2 | 1 timeout, 1 turn cap | reference; mean 18.7 calls, 214 s |
| pipeline_budget45 (LB 0.13) | group4-val18-pipeline-budget45 | **8/17 = 47%** | 1 | 4 timeouts, 1 turn cap | 4.5 min / 26 calls; mean 16.6 calls |
| pipeline_v2 (reproduce-first) | group4-val18-pipeline-v2 | **8/17 = 47%** | 1 | 2 timeouts | repro in /tmp before/after edit; max_turns 60; mean 19.3 calls, 241 s |
| pipeline_v2_big | group4-val18-pipeline-v2-big | **7/17 = 41%** | 2 | 7 timeouts (8-min cap) | v2 prompts + Budget-Fit budget (8 min, 4096 thinking); mean 20.7 calls, **371 s** |
| names_first_big | group4-val18-names-first-big | **6/17 = 35%** | 2 | 2 timeouts (8-min cap) | names_first_v1 prompt + Budget-Fit budget; mean 18.6 calls, 278 s |
| pipeline_v3 | group4-val18-pipeline-v3 | **7/17 = 41%** | 1 | 4 timeouts | v2 + edit deadline, no graph tools, issue-as-spec, fixer cleanup; mean 18.5 calls, 246 s |
| pipeline_think2048 | group4-val18-pipeline-think2048 (kernel v3) | **8/17 = 47%** | 7 | 9 timeouts | thinking 2048; mean 19.1 calls, 311 s |
| verify_loop_v1_8min_b (LB **0.15**) | group4-val18-rajesh-verify-loop-v1 | **8/17 = 47%** | 1 | — | ties v9; 0 polluted; mean 18.9 calls, 269 s |
| critic_v1 (not submitted) | group4-val18-rajesh-critic-v1 | **6/17 = 35%** | 2 | — | 7/17 patches ship scratch repro files |
| revert_retry_v2 (later LB **0.13**, ref 59032229) | six-batch aggregate (see `EVIDENCE_TODO.md`) | **5/17 = 29%** | — | — | vs fast_v3 **9/17**; p=0.125; 0 genuine retries; LB is separate |

## pipeline_v1 on val18 — where it loses (2026-11-11)

Gold controls: 17/18 valid (`fastapi_15785` gold fails in the sandbox, dropped). Empty control FAIL as expected.

| Outcome | Tasks | Count |
|---|---|---|
| PASS | 9425, 13537, 14303, 14430, 14492, 3718, 3882 | 7 |
| **Right file, wrong or incomplete fix** | 11194, 14371, 14455, 14978, 15588, 3468, 3675 | **7** |
| Wrong file | 4076 (edited `pretty.py`/`text.py`, fix is in `ansi.py`) | 1 |
| No patch (budget) | 14372 (hit the **40-turn** cap at 30 calls), 3772 (6-min timeout) | 2 |

Findings:
1. **Localization is not the bottleneck any more.** The agent touched a correct file in 13 of 17 tasks. Most failures are a wrong or partial fix in the right file.
2. **Multi-file fixes fail:** 14371 (needs 3 files), 14978 (3), 3675 (2) all had at least one right file but not all.
3. **Turn cap:** `max_turns: 40` stopped 14372 before any edit. A 3-agent pipeline spends more turns per tool call (each stage ends with a text report); 5 of 17 tasks used all 30 calls.
4. Scratch file in the patch again on 14455 (`reproduce_issue.py`).

Implications for next experiments: fix quality (reproduce-then-fix, more thinking) and multi-file completeness matter more than file search; raise `max_turns` for the pipeline.

## budget45 vs pipeline_v1 (2026-11-11)

Same 17 gold-valid tasks. Pass/fail identical on 16 of 17; budget45 gained `fastapi_14372` (v1 hit the 40-turn cap there, budget45 passed in 93 s). One task in 17 is within run-to-run noise, so the honest reading is **no loss from the shorter budget**, not a gain.

Per-task wall time did not drop locally (mean 239 s vs 214 s; it includes setup and verification), so the local run cannot confirm the coverage effect. That can only be tested on the leaderboard → submitted next (Nov 12 slot).

## think2048 vs pipeline_v1 / budget45 (2026-11-11)

Same 17 gold-valid tasks. Kernel v1 and v2 failed before any task ran (Kaggle mounted the inputs at `/kaggle/input/<slug>`; the notebook now checks both layouts).

| | pipeline_v1 | budget45 | think2048 |
|---|---|---|---|
| Pass | 7 | 8 | 8 |
| Empty patch | 2 | 1 | **7** |
| Hit 6-min timeout | 1 | 4 | **9** |
| Mean seconds | 214 | 239 | 311 |

- Gained vs v1: `fastapi_11194` (v1 wrong edit), `fastapi_14372` (v1 turn cap). Lost: `fastapi_14430` (empty patch at the timeout).
- **Slower thinking turns runs out of time.** 7 of the 9 failures are empty patches at 360 s. In 5 of them (`14371`, `14455`, `14978`, `3468`, `3675`) v1 had already edited the right file. More thinking did not buy better fixes within the budget.
- Where it finished, quality looked similar; scratch file again on `fastapi_9425` (`reproduce_issue.py`, removed by the scorer's clean step but not by the agent).
- 7 / 8 / 8 is within run-to-run noise on 17 tasks. Passed by at least one config: 9 of 17.

Decision: **do not submit think2048.** On the leaderboard the empty patches would be certain failures, and its timeout rate is the highest of the three. Nov 13 slot goes to the next structural change (reproduce-first pipeline_v2), not another knob.

## pipeline_v2 (reproduce-first) vs the others (2026-11-12)

| | pipeline_v1 | budget45 | think2048 | v2 |
|---|---|---|---|---|
| Pass | 7 | 8 | 8 | 8 |
| Empty patch | 2 | 1 | 7 | 1 |
| 6-min timeout | 1 | 4 | 9 | 2 |
| Mean seconds | 214 | 239 | 311 | 241 |
| LB | 0.13 | 0.13 | — | — |

- Same passes as think2048 (gained `fastapi_11194`, `fastapi_14372` vs v1; lost `fastapi_14430`), but without the timeouts: reproduction did not cost the budget the way extra thinking did.
- Still failing: the 7 "right file, wrong fix" tasks mostly stay wrong. `rich_4076` became an empty patch (30 calls used).
- **Scratch files still land in `/workspace`** despite the `/tmp` rule: `fastapi_14430` (patch was only `reproduce_issue.py`, timeout before the reviewer ran) and `rich_3772`. Next fix: a cleanup step that does not depend on the reviewer running.
- budget45 scored **0.13** on the LB, the same as v1: the shorter budget did not raise coverage of the hidden set. All of 7–8/17 here map to 0.13; the local set cannot separate these variants.

## pipeline_v2_big: larger budget on the pipeline (2026-11-12)

v2 prompts with the public Budget-Fit budget (8 min, 28 calls, 80 turns, 240 s commands, 8192 output, 4096 thinking). **7/17**, 2 empty, 7 runs hit the 8-min cap, mean **371 s** (median 347 s, max 782 s).

- vs v2: lost `fastapi_9425` (wrong edit) and stayed failing elsewhere; no new passes.
- Scratch files in `/workspace` on 8 tasks (`reproduce_*.py`, `fix_openapi_utils.py`) despite the `/tmp` rule: more thinking made the model ignore it more often.
- Too slow for ~120 tasks in 12 h on this hardware, and not better. **Not submitted.** A 3-stage pipeline pays the thinking cost three times; the public agents using this budget are single agents. Next: the same budget on the single agent (`names_first_big`).

Public-LB context (from public analyses of the competition): the public LB is **58 tasks** (one task ≈ 0.017), and identical files vary by up to 6 tasks between runs. Budget-Fit averages ~10/58 (0.17) over ten runs. At the time of these Nov 11–13 runs our LB draws were still in the **0.08–0.13** band.

## names_first_big: larger budget on the single agent (2026-11-12)

names_first_v1 prompt with the Budget-Fit budget. **6/17**, 2 empty, mean 278 s. Lost `fastapi_9425`, `fastapi_11194`, `fastapi_14430` vs v2; gained nothing.

**Conclusion on budget:** the larger public budget did not help either of our architectures on val18 (pipeline 7/17, single agent 6/17, vs 8/17 for pipeline_v2 at 6 min / 512 thinking). The public configs' higher LB average comes with their own prompt (edit by call 12, no graph tools), not from the budget alone. Nov 13 slot: **pipeline_v2** as is.

## pipeline_v3: public prompt rules on the pipeline (2026-11-13)

**7/17**, 1 empty, 4 timeouts, mean 246 s. Same passes as v2 except `fastapi_9425` (wrong file: `routing.py`). Scratch file in the patch on 1 task (was 2 in v2). Multi-file tasks (`14371`, `14978`, `3675`) still fail: listing parallel implementations did not get the agent to edit all needed files.

**Plateau.** Nine configurations of architectures 1–3 now score 6–8/17 on val18, and the same tasks pass in almost all of them (`13537`, `14303`, `14492`, `3718`, `3882`, plus `14372`/`11194` in most). The remaining tasks need fixes the 31B model does not produce within these budgets, whichever prompt or structure is used. On the 58-task public LB, run-to-run noise (±6 tasks) is larger than any difference we can measure locally.

---

## Later Group 4 context (after this log)

Budget-Fit **v9/v10** later reached LB **0.17** (merge = v10); identical v10 files also drew **0.18** as v3. Later val18-style checks: verify **8/17** (LB 0.15), critic **6/17**, revert-retry v2 **5/17** vs fast_v3 **9/17** (later LB 0.13, ref 59032229). Per-task v10 taxonomy → `error_analysis.md`. Live scores → `GROUP_STATUS.md`.
