# Phase 2/4 — lean_v1 (Prathamesh arch 4)

**Owner:** Mankar ([`prathmesh0550`](https://github.com/prathmesh0550))  
**Architecture type:** Lean Schema Budget-Fit (new — not claimed by teammates)  
**Parent:** `phase2_budgetfit_v10` (team merged agent; LB draws **0.17 / 0.13 / 0.18**)  
**Status:** **LB 0.17** (ref **59115368**, submitted 2026-11-29 by Mankar). Ties v9/v10 public seat.  
**Branch:** `prathmesh_phase2_architecture`

## Why this (vs teammates)
Merge analysis (Nov 27): every architecture that **changed v10 behaviour** (verify loops, critic, self-check, revert-retry, extra localization rules) scored the same or **lower**. **0.18** used v10 files unchanged.

This package keeps the **v10 prompt + 8m/28/think-4096 knobs** and changes only the **tool schema**:
- Drops `get_code_neighbors`, `search_similar_code`, `get_code_subgraph` from `agent.yaml`
- Prompt already forbade them; unused schemas still consume tokens on every turn

Hypothesis (public write-up “schema-size trim”): leaner tool JSON leaves more context for the issue and file text, without delaying the first edit (the failure mode of v11–v13).

## Diff vs your earlier arches
| Arch | Idea | Risk |
|---|---|---|
| verify_loop / static / diffguard | Extra post-edit steps | Team evidence: no lift |
| **lean_v1** | Same v10 loop; fewer tools | Low behaviour change; score should sit in the 0.15–0.18 band |

## Files
`agent.yaml` (6 tools) · `prompts/system.md` (v10 + lean note) · `eval_config.yaml` / `configs/sampling.yaml` (identical to v10)
