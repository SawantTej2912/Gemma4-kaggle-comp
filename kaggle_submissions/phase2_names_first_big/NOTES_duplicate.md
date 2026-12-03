
**Status:** val18 **6/17**, mean 278 s. **Not submitted** (worse than pipeline_v2).

Parent: `phase2_names_first_v1` (LB 0.12). Prompt and tools byte-identical; only `eval_config.yaml` and `configs/sampling.yaml` change, to the public Budget-Fit budget (8 min, 28 calls, 80 turns, 240 s commands, 8192 output, 4096 thinking; verracodeguacas, Apache 2.0, ~0.17 averaged over ten public runs).

## Why
The same budget on the 3-stage pipeline (`phase2_pipeline_v2_big`) scored 7/17 on val18 and averaged 371 s per task: three stages each spend thinking and turns. The public agents that use this budget are single agents. This tests whether our single agent gains from it.

## Risk
Mean time per task; compare with pipeline_v2_big's 371 s.
