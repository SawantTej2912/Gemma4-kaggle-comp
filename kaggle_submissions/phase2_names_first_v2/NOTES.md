
**Status:** not submitted. Dry-run with canonical `notebooks/group4_kaggle_5task_dryrun.ipynb` (`SUBMISSION=phase2_names_first_v2`), same 5 val tasks as v1.

Parent: `phase2_names_first_v1` (dry run 4/5, LB ref 57992173). Same tools, eval budget (6 min / 30 calls) and sampling.

## Change: prompt only, aimed at v1's two dry-run problems
1. **New step 3, choose the file.** When searches hit several library files, read ~40 lines in each of the top 3 and edit the one whose code produces the wrong behaviour. v1 failed `rich_3067` by editing `rich/markup.py` instead of `rich/highlighter.py`. Offline, names reach the right file at top-5 74% of the time vs 42% at top-1, so checking a few candidates should help.
2. **Step 7, clean up.** `git status --short` and remove scratch files before `submit_patch`. v1 left `repro.py` in the patch on 2 of 5 tasks.

Step 1 now also asks the agent to note the wrong behaviour, which step 3 uses to choose.

## Risk
Step 3 adds up to 3 reads. v1 used up to 27 of 30 calls, so the prompt tells the agent to skip the comparison when time is low.

## No task-specific hints
No file names, function names or fixes from any public task are in the prompt.
