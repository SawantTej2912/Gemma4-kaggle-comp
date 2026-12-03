
**Status:** val18 **7/17**, mean 246 s (v2: 8/17). Not better than v2; not submitted.

Parent: `phase2_pipeline_v2` (val18 8/17, 241 s/task). Same 3-stage SequentialAgent, same budget (6 min / 30 calls / 60 turns, 512 thinking). Prompt and tool changes only.

## Changes (rules taken from the public Budget-Fit / budget-aware prompts, Apache 2.0, ~0.17 LB average)
1. **No graph tools.** `get_code_neighbors` / `search_similar_code` removed from the locator; the public agents forbid them as unhelpful. Locator cap 7 → 6.
2. **Edit deadline.** Fixer must have edited by its 6th call; a best-guess edit beats none. Repro cut to at most 2 calls before the edit.
3. **Issue as specification.** Fixer and reviewer use the issue's exact names, messages and exception types literally (hidden tests are written from the issue).
4. **Parallel implementations.** Locator lists sync/async, compat-module and backend twins; fixer applies the change to each (multi-file fixes were a v1 failure).
5. **Fixer cleans up its own scratch files** as its last call. In v2 a task ran out of time before the reviewer, and the patch was only `reproduce_issue.py`.
6. **Reviewer ends with `git status --short`** before `submit_patch` (`git diff` hides new files).

Fixer cap 15 → 16.

## No task-specific hints
No file names, function names or fixes from any public task are in the prompts.
