
**Status:** val18 **8/17** (same as budget45, v1 7/17) but 7 empty patches and 9 timeouts (`logs/experiments/val18_task_set.md`). **Not submitted**: the extra thinking runs out the 6-min budget.

Parent: `phase2_pipeline_v1` (dry run 5/5, **LB 0.13**, ref 58212197).

## One change
`configs/sampling.yaml`: thinking_budget 512 → **2048** for all three stages. Everything else identical to pipeline_v1.

Why: 512 thinking tokens is small for a 31B model reasoning about unfamiliar code. More thinking per step may give better fixes; it also costs time per step (watch timeouts).

## No task-specific hints
Prompts are byte-identical to pipeline_v1.
