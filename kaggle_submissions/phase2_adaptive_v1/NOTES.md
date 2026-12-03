
**Status:** submitted to Kaggle — score pending. Owner: .

## What it does
A single agent that first **classifies the issue** and then follows a plan for that type:
- **SIMPLE:** a named function, class, parameter or error string with a likely one-file fix.
- **AMBIGUOUS:** only a title or vague behaviour; the target symbol is unclear.
- **MULTI_FILE:** several components, cross-symbol API changes, call sites or exports.
- **DOCUMENTATION:** executable examples under `docs_src/`.

## Why
One fixed plan suits simple fixes but wastes the budget on vague or multi-file issues. Routing by issue type spends the 28 calls where each type needs them.

## Budget (Budget-Fit)
8 min / 28 calls / 80 turns / 240 s commands; temperature 0.2; 8192 output tokens; thinking 4096.

## Result
- Package validation: PASSED (`scripts/validate_submission_package.py`).
- Kaggle: submitted by a team A member on behalf (no Kaggle team access) — score pending.
