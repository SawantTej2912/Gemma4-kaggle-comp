
**Architecture type:** Multi-agent pipeline (analyzer + coder design)  
**Owner:**    
**Status:** LB **0.08** (Nov 6, ref **58080069**) — below fast **0.13**. **Do not resubmit.**

## Design
Intended as a two-agent pipeline: a read-only **analyzer** locates the bug; a **coder** edits and submits. Hypothesis: splitting diagnosis from editing reduces hallucinated patches.

## What shipped on the LB
The Kaggle zip is **LB-safe single coder** (analyzer tool removed). Prompt uses fast_v4-style alias / `may_v1` checklists. Dry-run notebook inject paths are **not** in this zip.

| Knob | Value |
|---|---|
| Model | `gemma-4-31b-it-qat-w4a16-ct` |
| Tools | `run_command`, `read_file`, `edit_file`, `get_status`, `submit_patch` |
| Think / out | 512 / 8192 |
| Budget | **6 min / 30 calls** |

## Result
| Run | Result |
|---|---|
| LB (Nov 6, ref 58080069) | **0.08** — no lift vs fast **0.13** |

Lesson: role-split design did not help on the public LB once reduced to a single coder zip. Keep folder for G.3 / architecture history; do not resubmit.

## Folder layout
`agent.yaml`, `eval_config.yaml`, `configs/`, `prompts/` (and optional `sub_agents/` for the unused analyzer design path). Zip locally with `agent.yaml` at archive root — see `HOW_TO_SUBMIT_BASELINE.md`.
