# Phase 2.5 — LoRA (measured — no lift)

> **LoRA v2 (Phase 4, PR #17):** trained on our own passing runs (50 traj / 946 steps), one sample per agent step, chat template, assistant-only loss, on the v10 agent. Smoke Nov 28; local A/B in progress; **not LB submitted**. Runbook: `kaggle_submissions/phase2_lora_v2/NOTES.md`. Data: `lora_v2_sft.jsonl`. Weights gitignored under `adapters/main_lora/`.

**LB:** ref **58114338** Notebook Timeout (7m/40) → ref **58147267** **0.10** (5m/30).  
Below Group 4 best (**0.18** / seats **0.17**). LB **0.10** vs early fast **0.13**. **Do not resubmit.**

Adapter weights are **gitignored** (`*.safetensors`). Config + docs live in:
- `kaggle_submissions/phase2_lora_v1/` (agent + `eval_config` 5.0/30)
- [`RESEARCH.md`](RESEARCH.md) (papers + train gotchas)
- [`../../kaggle_submissions/HOW_TO_SUBMIT_LORA.md`](../../kaggle_submissions/HOW_TO_SUBMIT_LORA.md)

## What we ran

| Step | Result |
|---|---|
| Train smoke v9 | 1 step on 31B QAT — pipeline works |
| Traj short + AB dry-runs | 3/5→4/5; GATE_PASS only with notebook gold inject ≠ LB |
| LB 7m/40 | Timeout |
| LB 5m/30 | **0.10** |

## Layout (shipped)

```text
kaggle_submissions/phase2_lora_v1/
  agent.yaml # adapter: main_lora
  eval_config.yaml # 5.0 min / 30 calls
  adapters/main_lora/
    adapter_config.json
    adapter_model.safetensors # local only / gitignored
```

## Local stub
`train_lora_stub.py` — documents steps; does not download models or train.

## Kernels
- Train: `notebooks/group4_lora_train.ipynb` → Kaggle `snehasjsu/group4-lora-train`
- AB dry-run: `snehasjsu/group4-lora-ab` (evidence uses **v23**)
- Internet **OFF** on competition kernels. Never ship sample dummy LoRAs (~0.2 MB).
