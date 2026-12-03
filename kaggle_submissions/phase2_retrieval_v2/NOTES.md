# Phase 2 — retrieval_v2 (LB zip)

**Status:** scored **0.12** (ref **58038995**, scored ~Nov 6). Below fast_v3/v4 (**0.13**). Do not resubmit.

Prior submit ref 58015858 — Notebook Threw Exception (no score).

## Zip contents (minimal scored zip)
`agent.yaml`, `eval_config.yaml` (6 min / 30), `configs/sampling.yaml` (think 256), `prompts/system.md` (Path A–D + HARD STOP + field_alias; graph ≤1 call).

## Levers vs fast_v4 (0.13)
- Graph tools re-enabled (≤1 call; Path cookbooks first)
- HARD STOP + `field_alias` schema title

## Result
Graph + cookbooks did **not** lift LB vs fast loop. Next agent `phase2_multagent_v1` scored **0.08** (also below fast 0.13).

## Evidence
Dry-run notebook: https://www.kaggle.com/code/snehasjsu/gemma-notebook/versions/45 (retrieval Saves v39–45). LB zip ref **58038995**.
