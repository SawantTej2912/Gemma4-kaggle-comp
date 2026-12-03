
**Status:** submitted 2026-11-04 (ref 57992173), LB **0.12**. Dry run 4/5 — see `logs/experiments/experiment_log.csv` (`ritika_names_first_v1_dryrun`).

Parent: `phase2_fast_v3` (LB 0.13). Same eval budget (6 min / 30 calls), sampling (temp 0.2, thinking 512) and steps 3–6.

## One change
Prompt step 2 ("find the file") now searches **names first**, then falls back to text grep, with optional graph tools around a found symbol. Adds `get_code_neighbors` and `search_similar_code` to support that step.

## Why
Offline localization study on 124 public tasks (`experiments/retrieval/localization_eval.py`):

| Method | Top-1 | Top-5 | Top-10 |
|---|---|---|---|
| Symbol names | 41.9% | 74.2% | 81.5% |
| Text grep | 31.5% | 69.4% | 85.5% |
| Embeddings alone | 27.4% | 57.3% | 65.3% |

Names find the right file first most often; grep is the best fallback; embeddings only help around a symbol already found. 27% of issues name no code, so grep stays in.

## No task-specific hints
The prompt contains no file names, function names or fixes from any public task, so dry-run results on public tasks reflect general behaviour.
