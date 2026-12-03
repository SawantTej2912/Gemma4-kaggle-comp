
**Status:** **LB 0.17** (ref 58405808, submitted 2026-11-16 00:01 UTC by ). Group 4 preferred seat (with v10).

Parent: `phase2_budgetfit_v2` (; LB 0.12, val32 15/32). `agent.yaml`, `eval_config.yaml` and `configs/sampling.yaml` are byte-identical to v2. Files recovered from the Kaggle notebook `ritikamukeshneema/group4-val32-budgetfit-v9` (Cell 1), which is the configuration that ran on val32.

## One change: batching rule (prompt only)
New bullet in step 1 of `prompts/system.md`: chain related shell steps in one `run_command` (`git grep ...; sed -n ...`), and after an edit check it in the same call (`python3 -m py_compile ...; git diff`). Each tool call does more, so the 28-call budget covers more work.

## Budget (unchanged from Budget-Fit)
8 min, 28 calls, 80 turns, 240 s per command; temperature 0.2, top_p 0.95, 8192 output tokens, 4096 thinking (`include_thoughts: true`).

## Local results (full 32-task val set, one run each)
| Version | val32 | Empty | Mean s/task |
|---|---|---|---|
| v2 | 15/32 | — | — |
| v7 | 13/32 | — | — |
| **v9** | **16/32** | 1 | 244 |
| v10 | 16/32 | 1 | 254 |
| v11 | 15/32 | 5 | 281 |

On the 17 val18 tasks, v9 passes 8/17, the same as `phase2_pipeline_v2` and `pipeline_budget45`. Scratch files in the patch on 9 of 32 tasks (removed by the scorer's clean step locally; a risk on the LB).

## Reading the 0.17
The public LB is about 58 tasks (0.017 per task), so 0.17 ≈ 10 tasks vs ≈ 8 for our 0.13 runs. Identical files vary by up to 6 tasks between runs, and the public Budget-Fit agent averages about 0.17. Locally v9 is level with our other agents, so part of the gain may be a good draw. A resubmission of the identical zip is the cheapest check.
