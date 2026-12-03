
**Status:** training data + notebook + agent folder on `main` (PR #17). Adapter trained (50 traj / 946 steps); weights gitignored under `adapters/main_lora/`. Smoke Nov 28; local A/B on 16 tasks in progress. **Not LB submitted.**

Base agent: `phase2_budgetfit_v10` (LB 0.17). Same prompt, tools and sampling, plus `adapter: main_lora`. `eval_config.yaml` uses 7 min instead of 8, because an adapter slows each step and LoRA v1 timed out at 7 min / 40 calls.

## Why another LoRA
`phase2_lora_v1` scored 0.10. Three problems, all fixed here:

| | v1 | v2 |
|---|---|---|
| Training data | public trajectories from another agent | **our own passing runs**: 50 trajectories, 946 agent steps, 17 tasks, from 7 val32 runs of budgetfit v9–v13 |
| What the model saw | the first 512 tokens of each whole trajectory (mostly prompt) | **one sample per agent step**: the context so far → the next action (≤ 3072 tokens) |
| Format and loss | plain `### ROLE` text, loss on every token | **Gemma chat template with tool calls**, loss on the agent's own tokens only |
| Base agent | fast loop, 5 min | Budget-Fit v10, 7 min |

The error analysis (`logs/experiments/error_analysis.md`) shows the remaining failures are wrong fixes and incomplete multi-file edits: model ability, which prompts did not fix (v11–v13 all scored lower). Fine-tuning on successful runs is the one lever left that targets that.

## Files
| File | What |
|---|---|
| `experiments/lora/build_sft_from_traces.py` | Turns passing traces into training conversations (keeps resolved, non-empty, scratch-free runs; ≤ 3 per task, shortest first) |
| `experiments/lora/lora_v2_sft.jsonl` | The training data (2.4 MB). Also on Kaggle as dataset `ritikamukeshneema/group4-lora-v2-sft` (private; share it with whoever runs training) |
| `notebooks/group4_lora_v2_train.ipynb` | Training notebook. Model loading reused from `group4-lora-train` (works on 4×L4). New: per-step samples, chat template, assistant-only loss, time guard |
| `kaggle_submissions/phase2_lora_v2/` | Agent folder; put the trained adapter in `adapters/main_lora/` |
| `notebooks/group4_kaggle_5task_dryrun.ipynb` | Now copies an attached adapter when `agent.yaml` has `adapter:` |

## Runbook (about 11 GPU hours on one account)
1. **Smoke (~15 min):** open `group4_lora_v2_train.ipynb` on Kaggle, attach the inputs listed in its first cell, accelerator **L4×4**, internet off. Run with `MODE = 'smoke'`. Check: no OOM, `tools template True` (or the flat fallback message), loss printed for 2 steps, adapter saved. If OOM: set `MAX_SEQ = 2048`.
2. **Train (≤ 9 h):** set `MODE = 'train'`, Save & Run All. 946 samples / 8 = 118 optimizer steps for one epoch. The time guard stops at 9 h and still saves. Note `train_sec` and the loss curve in `lora_train/train_log.json`.
3. **A/B on 16 unseen tasks (2 × ~1.3 h):** use `group4_kaggle_5task_dryrun.ipynb`, with `TASK_IDS` set to the list below, twice:
   - **A:** `SUBMISSION='phase2_budgetfit_v10'`, v10 files in Cell 1.
   - **B:** `SUBMISSION='phase2_lora_v2'`, this folder's files in Cell 1, plus the training notebook's output attached as an input (the notebook copies the adapter automatically).
4. **Gate for the leaderboard:** B passes at least 2 more tasks than A, has no more empty patches, and its mean seconds per task × 120 stays well under 12 h (≤ about 300 s). Otherwise record it as a measured result and do not submit.
5. **Submit:** zip this folder with `adapters/main_lora/{adapter_config.json, adapter_model.safetensors}` (about 400 MB). See `kaggle_submissions/HOW_TO_SUBMIT_LORA.md`.

**A/B tasks:** 16 from the training split, never used in the LoRA data or in prompt tuning (seed 266, 9 FastAPI / 5 Rich / 2 Requests, patches ≤ 150 lines):
`fastapi_13713, fastapi_13920, fastapi_14246, fastapi_14349, fastapi_14512, fastapi_14605, fastapi_14786, fastapi_14953, fastapi_15280, rich_3006, rich_3063, rich_3064, rich_3180, rich_3953, requests_7315, requests_7427`

## Risks (honest)
- **Small data:** 17 distinct tasks, mostly small single-file fixes. The adapter may learn habits (search, edit early, check, submit) rather than better fixes.
- **Speed:** an adapter slows inference. If the whole LB run passes 12 h, the submission gets **no score**, as LoRA v1's first attempt did.
- **The val32 set is no longer a clean test** for this adapter (it was trained on those tasks), hence the 16-task A/B on unseen tasks.
- **Not tested end to end:** the data logic was checked locally with a stand-in tokenizer (946 samples, all ≤ 3072 tokens, assistant-only labels). The Gemma chat template with tool messages and the memory fit need the smoke run.
