
**Status:** val18 dry run **8/17** (pipeline_v1: 7/17). Submitted 2026-11-12 04:43 UTC (ref 58261221), **LB 0.13** (same as pipeline_v1). (Kaggle rejected it at 00:02 UTC with a 400 while ensemble_v1 was still pending; it went through once that one finished scoring.)

Parent: `phase2_pipeline_v1` (dry run 5/5, **LB 0.13**, ref 58212197).

## One change
`eval_config.yaml`: 6.0 → **4.5 min**, 30 → **26 calls** per task. Everything else identical to pipeline_v1.

Why: the hidden run has an overall time cap (~12 h / ~120 tasks per the forum research). At 6 min per task plus setup and verification, the last tasks may never start and score 0. Two team submissions returned no score at all. A local dry run cannot show the coverage gain; it only shows how much per-task pass rate drops at the shorter budget.

## No task-specific hints
Prompts are byte-identical to pipeline_v1.
