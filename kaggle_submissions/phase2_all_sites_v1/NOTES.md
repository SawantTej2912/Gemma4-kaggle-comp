
**Status:** not submitted. Dry-run with canonical `notebooks/group4_kaggle_5task_dryrun.ipynb` (`SUBMISSION=phase2_all_sites_v1`). Include at least 2 val tasks whose reference patch touches 2+ library files.

Parent: `phase2_names_first_v1` (dry run 4/5, LB ref 57992173). Same tools, eval budget (6 min / 30 calls) and sampling.

## Change: new step 4, "find every other place that needs the same fix"
After the first edit, the agent spends up to 3 calls looking for other sites: callers/callees (`get_code_neighbors`), sibling functions (`search_similar_code`), and a `git grep` for the old line. It applies the same edit where the same bug is present.

The graph tools move from v1's step 2c (file search) to this step, because the offline study showed embeddings are weak at finding the first file (top-1 27%) but can work from a known symbol.

## Why
Public `tasks.jsonl`: **37 of 129** reference fixes (29%) change two or more library `.py` files. An agent that stops after one edit cannot pass those.

## Risk
Extra edits can break a fix that was already correct. The prompt limits step 4 to 3 calls, skips matches that are only similar by name, and skips the step when time is low.

## No task-specific hints
No file names, function names or fixes from any public task are in the prompt.
