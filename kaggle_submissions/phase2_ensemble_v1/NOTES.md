
**Status:** dry run 4/5 — 1 crash in the parallel stage (`logs/experiments/dryrun_pipeline_ensemble_v1.md`). Submitted 2026-11-11 as is (ref 58246143): **LB 0.10**, below pipeline_v1 (0.13) and names_first_v1 (0.12). v2 dry run was worse (2/5). Not developed further.

## Structure: parallel localization ensemble, then one fixer
```
SequentialAgent
 ├─ ParallelAgent "locators" (all read-only, at most 4 calls each, run at the same time)
 │ ├─ names_locator code names → `git grep "(def|class) NAME"` → state["names_report"]
 │ ├─ grep_locator error text / keywords → `git grep -i` → state["grep_report"]
 │ └─ graph_locator search_similar_code, get_code_neighbors, subgraph → state["graph_report"]
 └─ fixer reads the 3 reports, picks the file by agreement, edits, tests, cleans up, submits
```

## How it differs
- vs **names_first_v1** (arch 1): one agent, one search order. Here three independent searches run in parallel and vote.
- vs **pipeline_v1** (arch 2): a straight line of stages. Here stage 1 fans out into parallel branches and the fixer merges them.
- vs **multagent_v1** (; Kaggle upload ): one analyzer called as a tool, graph tools only.

## Why
Offline localization study on 124 public tasks (`experiments/retrieval/localization_eval.py`): names top-1 41.9%, grep top-1 31.5%, embeddings top-1 27.4%; grep reaches 85.5% at top-10. Each method finds files the others miss, so independent searches plus a vote should beat any single one. The study's score-level fusion (RRF) did worse than names alone (36.3%), so here the fixer weighs the reports by agreement and confidence instead of merging ranks.

Running the three at the same time also saves wall-clock time.

## Fixer rule
Two or more reports agree → that file. All differ → names (if high/medium confidence), then text search, then graph. All none → fixer searches itself.

## Budget
Shared 6 min / 30 calls (unchanged `eval_config.yaml`): 3 × 4 for locators, about 18 left for the fixer.

## Risks to check in the dry run
- `ParallelAgent` inside `SequentialAgent` through `config_path` (supported per HARNESS_README §2.3, not yet run by our team).
- Three parallel requests share one vLLM server; check the time per task.

## No task-specific hints
No file names, function names or fixes from any public task are in the prompts.
