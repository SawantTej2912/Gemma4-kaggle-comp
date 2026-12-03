
**Status:** val18 **7/17**, mean 371 s, 7 timeouts. **Not submitted** (slower and not better than v2).

Parent: `phase2_pipeline_v2` (val18 8/17). Prompts, tools and stage structure are byte-identical; only `eval_config.yaml` and `configs/sampling.yaml` change.

## Change: per-task budget from the public Budget-Fit agent
| | ours (v1/v2) | here |
|---|---|---|
| Time per task | 6 min | **8 min** |
| Tool calls | 30 | 28 |
| Turns | 40 / 60 | **80** |
| Command timeout | 120 s | **240 s** |
| Output tokens | 4096 | **8192** |
| Thinking tokens | 512 | **4096** |

Source: `verracodeguacas/gemma-4-agent-budget-fit-single-agent` (Apache 2.0), which averages ~10 of 58 public tasks over ten runs (0.17); a public variant that lowered these limits scored 0.13, as all of ours have. Stage caps in the prompts (7/15/6) already sum to 28.

## Why
The public LB is 58 tasks (one task ≈ 0.017), and identical files vary by up to 6 tasks between runs. Our 0.10–0.13 range is noise around one level; the public configs that reach 0.17–0.24 all use this larger budget. think2048 failed locally because 2048 thinking does not fit in 6 min; here the time limit grows with it.

## Risk
The whole run has a 12-hour cap for ~120 tasks (360 s average). Check mean seconds on val18: above ~330 s, do not submit.
