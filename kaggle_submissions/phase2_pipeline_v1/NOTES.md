
**Status:** dry run **5/5** (2026-11-04, `logs/experiments/dryrun_pipeline_ensemble_v1.md`). Submitted 2026-11-10 (ref 58212197): **LB 0.13**.

## Structure: fixed 3-stage `SequentialAgent`
```
SequentialAgent
 ├─ locator (read-only: run_command, read_file, get_code_neighbors, search_similar_code) → state["location"]
 ├─ fixer (run_command, read_file, edit_file; no submit) → state["fix_summary"]
 └─ reviewer (run_command, read_file, edit_file, get_status, submit_patch) reads both, tests, cleans up, submits
```
Each stage is a separate `LlmAgent` with its own prompt and tools. Results pass between stages through session state (`output_key` → `{location?}`, `{fix_summary?}` in the next prompt).

## How it differs
- vs **names_first_v1** (arch 1): one agent does everything there. Here the order is fixed and no stage can skip ahead; the locator cannot edit and the fixer cannot submit.
- vs **multagent_v1** (; Kaggle upload ): there the coder *decides* when to call an analyzer through `agent_tool`. Here the harness runs every stage in order, and a separate reviewer checks the diff before submitting.

## Why
- v1's dry-run failures were a wrong file (`rich_3067`) and scratch files in the patch (2 of 5). A dedicated locator compares the top 3 files; a dedicated reviewer reads the diff and removes scratch files.
- Separate prompts are shorter, so each stage follows its instructions more closely.

## Budget
Shared 6 min / 30 calls (unchanged `eval_config.yaml`). Prompts cap stages at 8 + 12 + 8 calls. If the reviewer never calls `submit_patch`, the harness still extracts the diff (HARNESS_README §8.1).

## Risks to check in the dry run
- Every stage sees the full history (`include_contents` default), so long issues use more context.
- Sub-agent `config_path` and `!include ../prompts/...` paths resolve relative to each YAML file (same pattern as multagent_v1).

## No task-specific hints
No file names, function names or fixes from any public task are in the prompts.
