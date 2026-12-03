
**Status:** val18 **8/17**, 1 empty, 2 timeouts (`logs/experiments/val18_task_set.md`). Submitted 2026-11-13 00:02 UTC (ref 58288232): **LB 0.01** (about 1 of 58 tasks). Broken on the LB despite 8/17 locally; see "LB failure" below. **Do not resubmit.**

Parent: `phase2_pipeline_v1` (**LB 0.13**, val18 7/17). Same structure (SequentialAgent: locator → fixer → reviewer), same tools, sampling and time/call budget (6 min / 30 calls).

## Why
On val18, pipeline_v1 touched a correct file in 13 of 17 tasks, but 7 failures were a wrong or partial fix in the right file (`logs/experiments/val18_task_set.md`). Finding the file is no longer the main problem; checking the fix is. More thinking (think2048) did not help: it ran out of time.

## Changes
1. **Fixer reproduces first.** It writes `/tmp/repro.py` (≤25 lines, from the issue's example, ending in an `assert` of the expected behaviour), runs it before editing, then re-runs after. If it still fails, the output points to the next place to edit (at most 2 rounds). This targets wrong fixes and missed second sites in multi-file bugs.
2. **Scripts only in `/tmp`.** Scratch files in `/workspace` (`reproduce_issue.py`) appeared in v1 and think2048 patches.
3. **Reviewer re-runs the repro** when the fixer reports it still failing or the reviewer corrects the diff; otherwise one named test as before.
4. Stage caps 7 / 15 / 6 (were 8 / 12 / 8): calls move to the fixer.
5. `max_turns` 40 → 60: v1 hit the turn cap before any edit on `fastapi_14372`.

## Risk
Reproduction costs 2–3 calls and some time. If it raises timeouts or empty patches on val18 (think2048 had 7), do not submit.

## No task-specific hints
No file names, function names or fixes from any public task are in the prompts.

## LB failure (2026-11-13)
LB 0.01 vs 0.13 for pipeline_v1 and budget45; far outside run-to-run noise (±6 of 58). The only changes from v1 are the `/tmp/repro.py` reproduction step and `max_turns` 60.

Leading hypothesis (not confirmed): the scorer runs several tasks at once on one machine, so every task writes and runs the **same** `/tmp/repro.py`. Fixers then read another task's script output and edit the wrong thing. The local val18 notebook runs tasks one at a time, so it cannot show this. `pipeline_v3` has the same step and must not be submitted either.

If reproduction is tried again: give each task its own file name (for example `/tmp/repro_$$_$RANDOM.py` written and run in the same command), and test with tasks run in parallel before submitting.
