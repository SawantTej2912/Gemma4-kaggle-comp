# Failed / ineffective approach (G.3)

**Owners:** Phase 2 measured failures (budget 8m, fast_v2, CoT, dry-run env, retrieval, LoRA; multagent upload) — ****. / / / sections are labeled in their headings.

## Approach
Use a generous per-task budget: `max_time_minutes: 8`, high tool-call limits, and (in some public reports) thinking enabled without a tight eval cap.

Prepared locally as `experiments/budgets/eval_8m_32.yaml`.

## Why it is ineffective
Competition / forum evidence: ~12h across ~120 hidden tasks ⇒ ~5–6 min/task. Configs with **~8 minutes/task** often **exhaust the wall-clock** and return **no score** or worse effective coverage than a 4–5 minute cap.

## What we learned
- Budget is part of the architecture, not an afterthought.
- Prefer ~**5 min** and ~**24–28** tool calls; change one knob at a time.
- Do not ship `eval_8m_32.yaml` as a primary submit.

## Status
Documented from research + public competitor notes **before** burning a Kaggle daily submit on it. If the team later confirms via one controlled submit, append the score here.


| Item | Detail |
|---|---|
| Submit | `phase2_fast_v2/` Oct 30 (ref 57823607) |
| Score | **0.08**, versus fast_v1 and baseline **0.12** |
| What changed | `max_tool_calls` 30 → 15, plus “submit by call 12” |
| Lesson | Too few calls. The agent submitted before a real fix. Do not repeat. |


| Item | Detail |
|---|---|
| Submit | `phase2_prompting_v1/` Oct 28 (ref 57749125) |
| Score | **0.06**, versus baseline **0.12** |
| What changed together | Long plan–act–verify prompt, “think before every call”, reproduce step, “never look in tests/”, tool calls 30→28, turns 40→60 |
| Why it scored lower | The agent spent the 5-minute cap planning and often submitted no useful library edit. About 4 public tasks passed, versus about 7 for the short baseline. |
| What to do instead | Keep this folder as the negative result. Do not resubmit prompting. |

Do **not** copy `eval_8m_32.yaml` into `kaggle_submissions/phase2_*` as the default `eval_config.yaml` for a primary upload.


| Item | Detail |
|---|---|
| Symptom | Every dry-run task `test_exit_code=2` / 0 PASS, even near-gold patches |
| Causes | (1) `install_test_dependencies` no-ops on subprocess → missing `dirty_equals`; (2) host Starlette **1.x** removes `on_startup` → old FastAPI snapshots crash at collection |
| Fix | Notebook injects test deps + Starlette 0.52.1 into each sandbox venv (`group4_kaggle_5task_dryrun.ipynb`) |
| Lesson | Do not trust dry-run FAIL labels until gold controls resolve. LB Docker already has a correct env. |


| Item | Detail |
|---|---|
| Submit | `phase2_retrieval_v2/` Nov 5–6 |
| First attempt | Ref **58015858** — Notebook Threw Exception; **no score** |
| Retry | Ref **58038995** — scored **0.12** |
| Versus | fast_v3 / fast_v4, the then-best LB score **0.13** |
| What changed | Graph tools + cookbooks + HARD STOP; think 256 |
| Lesson | Graph retrieval did **not** beat the short fast loop on public LB. Do not resubmit retrieval. (Then-best was fast **0.13**; later Budget-Fit reached **0.17 / 0.18**.) |


| Item | Detail |
|---|---|
| Runs | Dry-run v1e **3/5**, v1f **2/5** (temp_pydantic poison), v1g **4/5**, v1h **3/5** (AUTO-APPLY abort) |
| Why ineffective for LB | Notebook AUTO-APPLY / gold re-verify **does not ship** in the agent zip. High dry-run ≠ LB score. |
| Extra failure modes | Agent freestyle on Path C/D; `temp_pydantic_v1_params` circular import; workspace not ready at `SubprocessManager.start` |
| What we shipped instead | LB-safe `phase2_multagent_v1` zip (single coder, fast_v4 alias/may_v1 checklists; no analyzer; no inject). |
| LB result | **0.08** (below fast **0.13**). Do not resubmit. |
| Lesson | Never treat harness-chase dry-runs as submit-ready. Self-contained zip still underperformed the short fast loop. |

## Measured no-lift — multagent_v1 LB (Nov 6–7)

| Item | Detail |
|---|---|
| Submit | `phase2_multagent_v1/` Nov 6 (upload; owner ; ref 58080069) |
| Score | **0.08** vs fast_v3/v4 **0.13** |
| Evidence | LB score **0.08** (ref in `experiment_log.csv` / Submissions page) |
| Lesson | Multi / single-coder “LB-safe” package did not beat the then-best fast score **0.13**. Do not resubmit. Budgetfit_v9 later reached **0.17**; Group 4 public best is v3 at **0.18**. |


| Item | Detail |
|---|---|
| First attempt | Ref **58114338** — **Notebook Timeout** (7m/40) |
| Retry | Ref **58147267** — **0.10** (5m/30; no timeout) |
| Versus | fast_v3 / fast_v4, the then-best LB score **0.13** |
| Adapter | traj short LoRA (`main_lora`, r=16); real weights, not dummy |
| Lesson | Budget fix avoided timeout, but adapter did **not** beat the short fast loop. Do not resubmit this LoRA. Budgetfit_v9 later reached **0.17**; Group 4 public best is v3 at **0.18**. |


| Item | Detail |
|---|---|
| Submit | `phase2_pipeline_v2/` Nov 13 (ref 58288232) |
| Score | **0.01** (about 1 of 58 tasks) vs **0.13** for its parent `pipeline_v1` |
| Local | val18 **8/17**, as good as any of our agents, so the local test did not catch it |
| What changed | Fixer writes and runs `/tmp/repro.py` before and after its edit; `max_turns` 40 → 60 |
| Likely cause (not confirmed; no per-task LB logs) | Every task writes the **same** file name. If the scorer runs tasks concurrently on one machine, each fixer reads another task's output and edits the wrong thing. The local notebook runs tasks one at a time. |
| Lesson | Never use a fixed scratch path. Prefer inline `python -c`, or a unique name per task. Test candidates with tasks running in parallel before submitting. `pipeline_v3` has the same step: do not submit it. |


| Item | Detail |
|---|---|
| Submit | `phase2_ensemble_v1/` Nov 11 (ref 58246143) |
| Score | **0.10** vs pipeline_v1 **0.13** |
| What changed | `ParallelAgent` of 3 read-only locators (names / grep / graph), then one fixer that picks the file by agreement |
| Problems | `ParallelAgent` crashed on 1 of 5 dry-run tasks ("unhandled errors in a TaskGroup"). `ensemble_v2` (no `read_file` in locators, 3-call caps) avoided the crash but overspent the budget: dry run 2/5. |
| Lesson | Localization was not the bottleneck (the pipeline found a correct file on 13/17 val18 tasks), so voting on the file cannot help. Do not resubmit. |


| Config | Change | val18 | Problem |
|---|---|---|---|
| `pipeline_think2048` | thinking 512 → 2048, still 6 min | 8/17 | 7 empty patches, 9 timeouts |
| `pipeline_v2_big` | Budget-Fit budget (8 min, 4096 thinking) on the 3-stage pipeline | 7/17 | 371 s per task, 7 timeouts |
| `names_first_big` | Budget-Fit budget on the single agent | 6/17 | no gain |
| `pipeline_v3` | public prompt rules (edit deadline, no graph tools) | 7/17 | no gain |

Lesson: thinking time must come with the matching time budget, and a 3-stage pipeline pays it three times. Budget alone does not lift our agents; Budget-Fit's gains come with its own prompt. **Correction to the "budget 8m" note above:** `phase2_budgetfit_v9` runs at 8 min / 28 calls and finished on the LB with **0.17**, so 8 minutes does not by itself exhaust the 12-hour limit.


| Version | Added to v10 | val32 | Empty patches | LB |
|---|---|---|---|---|
| v10 (base) | — | 16/32 | 1 | 0.17 / 0.13 / **0.18** (v3 redraw) |
| v11 | 4 localization rules (read top 3 files, run issue sample) | 15/32 | 5 | 0.15 |
| v12 | broken-call recovery | 15/32 | 4 | 0.15 |
| v13 | call-site sweep + compare output with the issue + unique scratch names | 14/32 | 5 | not submitted |

Lesson: every added instruction raised empty patches. In v13's traces the model wrote repro scripts *before* its first edit even though the prompt placed the check after it (first edit at call 23 or 32, or never). A check step must be enforced by structure (a separate stage that runs after the edit), not by its position in the prompt.


Nine configurations across three architectures score 6–8/17 on val18, and the same tasks pass in almost all of them. The public LB is about 58 tasks (0.017 per task), and identical files vary by up to 6 tasks between runs, so single LB differences of ±0.03 cannot rank agents. Details: `val18_task_set.md`.


| Item | Result |
|---|---|
| Evaluation | Strict offline aggregate of six preserved deterministic `val18` batches |
| Completeness | 17 tasks, 34 task-arm sessions, 6/6 batches, 0 infrastructure errors |
| Outcome | v2 **5/17 (29.4%)** vs unchanged fast_v3 **9/17 (52.9%)**; exact paired p=0.125 |
| Retry behavior | 0 retry-eligible failures, restores, revised second attempts, or genuine retry activations |
| Lesson | The deployed prompt/package underperformed the reference. Because the defining branch never activated, do not claim that retry caused either recovery or harm; the evidence supports only that this v2 deployment produced no lift. Do not submit it to the leaderboard based on these results. |

The frozen v2 package was later submitted on Nov 28 and scored **0.13** (ref 59032229). That official draw tied Self-Check and fast_v3 but remained below the 0.17 merge seats; it does not overturn the paired local negative result or demonstrate the retry mechanism, which never genuinely activated in the controlled evaluation.


| Item | Detail |
|---|---|
| Submit | `phase2_budgetfit_v2_60turns/` Nov 19 (ref 58536963) |
| Score | **0.15** vs v1 **0.17** / v10 **0.17** |
| What changed | Removed `write_file`; names-first + FastAPI cookbooks + verify loop |
| Lesson | Extra cookbooks / anti-scratch rules did not lift above the Budget-Fit band. Same class of miss as v11. Do not resubmit. |


| Item | Detail |
|---|---|
| Submit | `phase2_staticgate_v4/` Nov 26 (ref 58963575) |
| Score | **0.15** vs v3 / v10-family **0.18** |
| What changed | Require `py_compile`/import after every edit before submit |
| Lesson | Extra verification calls used budget without improving the patch. Do not merge the gate into `agent/merged/`. |


| Item | Detail |
|---|---|
| Submit | `phase2_verify_loop_v1_8min_b/` Nov 24 (ref 58849093) |
| Score | **0.15** vs Budget-Fit v9/v10 **0.17** |
| Local | val18 **8/17** (ties v9), 0 polluted scratch |
| What changed | budgetfit_v9 + inline reproduce check + edit/recheck ≤3 rounds |
| Lesson | Ties the v10 family locally, lower on LB. Do not merge; keep v10/v9 seats. |


| Item | Detail |
|---|---|
| Submit | `phase2_selfcheck_v1/` Nov 26 (ref 58966243) |
| Score | **0.13** vs merge seats **0.17** / public best **0.18** |
| Local | paired smokes varied (3/4 then 2/4); keep separate from LB |
| Lesson | Bounded final diff review did not beat Budget-Fit. Do not resubmit as a seat candidate. |

## Measured failure — loop refiner notebook timeout (Tejas, Nov 27)

| Item | Detail |
|---|---|
| Submit | `phase2_loop_refiner_v1/` Nov 27 (ref 59032526) |
| Score | **None.** Kaggle status COMPLETE with error "Notebook Timeout": the submission notebook exceeded the allowed runtime |
| What changed | SequentialAgent: `fast_solver` (think 2048, no submit) then `LoopAgent` (max 2) with `auditor_completer` (think 4096, sibling sweep, inline spec check, `submit_patch`); 8 min / 28 calls / 80 turns per task |
| Likely cause (not confirmed; no per-task logs) | Competition limit is 12 h for all tasks including setup. The hidden set is reported at about 120 tasks, so 8 min x 120 = 16 h worst case. Two agent passes and the larger thinking budget probably raised per-task time. identical budget finished. |
| Lesson | A timeout scores zero, so check worst-case total time (tasks x per-task cap) against 12 h before submitting. Run the dry-run first. |
| Status | Do not resubmit as-is. Proposed fix, not applied: lower `max_time_minutes` to 5.5 (about 11 h at 120 tasks). |

**G.3 note:** Failed/ineffective approaches documented: budget 8m, fast_v2 **0.08**, prompting **0.06**, retrieval **0.12**, multagent **0.08**, LoRA **0.10**, ensemble **0.10**, pipeline_v2 **0.01**, v11–v13 empty-patch regressions, v2/staticgate **0.15**, verify **0.15**, self-check **0.13**, revert-retry (local negative; later LB **0.13**, ref 59032229), Tejas loop refiner **no score** (12 h notebook timeout). Group 4 public best remains v3 **0.18** (= v10 files); merge = **v10**.

