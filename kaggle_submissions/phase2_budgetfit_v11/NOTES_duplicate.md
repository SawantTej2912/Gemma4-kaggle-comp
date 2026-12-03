
**Status:** **LB 0.15** (ref 58495968, submitted 2026-11-18 05:20 UTC). Below v9/v10 (0.17).

Parent: `phase2_budgetfit_v10`. Only `prompts/system.md` changes; other files are byte-identical to v9/v10. Files recovered from the Kaggle notebook `ritikamukeshneema/group4-val32-budgetfit-v11` (Cell 1).

## Change: four localization rules (taken from v7) added to "Find the code"
1. Exclude `docs_src` from the first grep, and use `git grep -n "def name\|class Name"` to narrow to a definition.
2. A grep hit is only a clue: if several library files match, read about 40 lines of each of the top 3 and edit the one that produces the wrong behaviour.
3. If the issue has a short code sample, run it once (script in `/tmp`); the traceback names the file and line.
4. For a feature that does not exist yet, copy the pattern of a similar existing feature.

## Local results (32-task val set, one run)
15/32, **5 empty patches**, mean 281 s per task (v10: 16/32, 1 empty, 254 s).

## Lesson
The extra reading (rule 2) and the code-sample run (rule 3) cost calls and time, and more tasks ended with no edit. Same pattern as `pipeline_think2048`: anything that delays the first edit raises empty patches. Do not build on v11; keep v10 as the base.
