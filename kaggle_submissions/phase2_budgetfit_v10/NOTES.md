
**Status:** **LB 0.17** (ref 58449389, submitted 2026-11-17 00:17 UTC). Ties v9; **merge base** (`agent/merged/`). Same files scored **0.18** as v3.

Parent: `phase2_budgetfit_v9` (LB 0.17). `agent.yaml`, `eval_config.yaml` and `configs/sampling.yaml` are byte-identical to v9 (8 min, 28 calls, 80 turns, 240 s commands, 8192 output, 4096 thinking). Files recovered from the Kaggle notebook `ritikamukeshneema/group4-val32-budgetfit-v10` (Cell 1); the submission description matches that notebook.

## Change: prompt rewrite (feedback from v9 traces)
`prompts/system.md` is rewritten, not extended: shorter, with one consistent set of budget numbers.
- **One budget plan at the top:** find the code in about 8 calls, first edit by call 12, check and submit by call 20, and batch shell steps in one `run_command`. v9 stated the budget twice with different numbers ("under 8–10 turns" and "28 calls").
- **Find the code:** search source only (`':!tests'`). For issues with no code names: grep 2–3 nouns from the title, mirror a sibling feature, look at the feature's test file, `git show` a mentioned commit.
- **Edit:** never write code through a shell heredoc with `\n` / `\t` escapes (they become literal text). Apply the same fix to other library files that use the same function or parameter.
- **Check:** one call that runs the targeted test file or a short script, then `git diff`. If an existing test asserts the opposite of the change, treat it as evidence the guess is wrong.
- **Submit:** scratch scripts in `/tmp`; check `patch_size > 0` and `files_changed > 0`.
- Long "anti-patterns" section reduced to three "Never" lines.

## Local results (32-task val set, one run)
16/32, 1 empty patch, mean 254 s per task (v9: 16/32, 244 s).

## Reading the 0.17
Second 0.17 in a row for this family (v9, v10), after 0.13 and 0.12 for v1 and v2. With the public LB at about 58 tasks (0.017 per task), v9 and v10 together are the first evidence that the family sits above our old 0.13 level.
