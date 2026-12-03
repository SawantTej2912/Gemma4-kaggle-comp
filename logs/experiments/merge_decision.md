# Phase 3 — Merge decision

**Last updated:** 2026-11-29  
**Merged agent:** `agent/merged/` — byte-identical to `kaggle_submissions/phase2_budgetfit_v10/` (single `LlmAgent`, Budget-Fit budget, v10 prompt).

**Course team:** one **Group 4**. Kaggle A/B (4+4) is platform-only for the 5-member cap — see README §0.1 / `GROUP_STATUS.md`.  
**Public best:** **0.18** (v3 = fourth v10 draw). **Selected seat family:** Budget-Fit v9/v10 at **0.17**. Baseline 0.12 → **+0.05 / +0.06**.

---

## Decision

Keep `agent/merged/` as **unchanged v10**. Nothing that changed v10’s behaviour beat it on local + LB. v3’s **0.18** uses **v10’s files** (agent name only); treat as redraw noise, not a new merge.

---

## Candidates and evidence

| Candidate | Owner | LB | Local | Decision |
|---|---|---|---|---|
| **budgetfit_v10** | | **0.17** (rerun 0.13) | **16/32**, 1 empty, 254 s | **Merged** |
| budgetfit_v9 | | **0.17** (rerun 0.15) | 16/32, 1 empty, 244 s | Equal evidence; v10 shorter → base for merge; keep as Phase 4 seat |
| budgetfit_v10_resubmit | | **0.18** | — | Same files as v10 (name only). Fourth v10 draw (0.17 / 0.13 / 0.18). Not a new architecture |
| budgetfit_v1_50turns / v2 | | 0.17 / 0.15 | — | v1 = Budget-Fit redraw; v2 longer/cookbooks lower. Rejected as merge |
| budgetfit_v13 | | — | 14/32, **5 empty**, 279 s | Rejected (failed gate ≥17/32, ≤1 empty) |
| budgetfit_v11 | | 0.15 | 15/32, 5 empty | Rejected |
| budgetfit_v12 | | 0.15 | 15/32, 4 empty | Rejected |
| v10 + 32 calls / temp 0 | — | — | 15/32 / 15/32 | Rejected (noise) |
| pipeline_v1 | | 0.13 | val18 7/17 (v10-family 8/17) | Rejected |
| names_first_v1 / ensemble_v1 | | 0.12 / 0.10 | — | Rejected |
| fast_v3 / v4, retrieval_v2, multagent_v1, lora_v1 | / | 0.13 / 0.13 / 0.12 / 0.08 / 0.10 | — | Rejected |
| verify_loop_v1_8min_b | | 0.15 | val18 8/17 (ties v10-family), 0 scratch | Ties locally, lower LB. Rejected |
| critic_v1 | | — | val18 6/17, 7 scratch-file patches | Rejected |
| selfcheck_v1 | | 0.13 | smoke 3/4 vs 2/4, then 2/4 vs 3/4 | Rejected |
| revert_retry_v2 | | 0.13 (ref 59032229) | val18 5/17 vs fast_v3 9/17 (p=0.125), 0 retries | Rejected; tied fast/Self-Check, below v10 |
| prathamesh_verify_loop / static / diffguard | Prathamesh | verify_loop **0.13** (ref 58636107) | no dry-run recorded | On `main` (PR #23); LB below v10 — not merge winner |
| lean_v1 | Prathamesh | — | not LB submitted | On `main` (PR #41); v10 schema trim; not merge winner yet |
| verify_loop_v1_6min | Tejas | 0.10 (ref 58326657) | — | Rejected; below v10 |
| loop_refiner_v1 (LoopAgent) | Tejas | no score (Notebook Timeout, ref 59032526) | — | Rejected; do not resubmit as-is |

**How to update this file:** edit the table row (Owner / LB / Local / Decision). Do **not** append a name list in prose.

---

## Provenance (what is in the merge, and who brought it)

| Piece | Origin |
|---|---|
| Single agent, 8 min / 28 calls / 80 turns / 240 s commands, thinking 4096, output 8192 | Public Budget-Fit (verracodeguacas, Apache 2.0) via `budgetfit_v1` |
| Issue text as literal hidden-test spec; edit by call 12; no graph tools | `budgetfit_v1` / `v2` |
| Edit recovery (re-read; smaller `old_string`) | `budgetfit_v2` |
| Batch shell steps into one `run_command` | `budgetfit_v9` |
| One budget plan; title-only issue search; no backslash heredocs; source-only grep; `patch_size > 0` | `budgetfit_v10` |
| Prefer `def`/`class` name search | names-first study → v10 “Find the code” |
| Scratch files in `/tmp` only | Team lesson (`pipeline_v2` LB 0.01) |

---

## Why nothing more was merged

`error_analysis.md`: v10-family configs pass the same ~12 tasks, fail the same ~15, differ on ~5 flaky ones. Extra steps (v11–v13, verify loops, critic, self-check, revert-retry) scored **same or lower** and often raised empty patches — more instruction delays the first edit. Safest merge = unchanged v10.

---

## Final Kaggle selection (Phase 4)

Select **v10** and **v9** (both **0.17**) unless a later candidate beats **16/32** locally **and** scores **≥0.17** on LB.

---

## Changelog (evidence only)

| Date | Update |
|---|---|
| 2026-11-22 | Initial merge choice: v10 |
| 2026-11-27 | All member folders on `main`. New LB: verify **0.15**, self-check **0.13**, v1–v3 **0.17 / 0.15 / 0.18**. No behaviour change beats v10 → merge unchanged |
| 2026-11-28 | revert-retry v2 scored **0.13** (ref 59032229). Local result remained negative with 0 genuine retries; merge unchanged |
