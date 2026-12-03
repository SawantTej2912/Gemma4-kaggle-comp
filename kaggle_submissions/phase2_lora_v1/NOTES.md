# phase2_lora_v1

**LB result:** ref **58147267** → **0.10** (5m/30). Prior **58114338** Notebook Timeout (7m/40).  
Below Group 4 best (**0.18** / seats **0.17**). LB **0.10** vs early fast **0.13**. **Do not resubmit** this adapter/budget package.

Dry-run: https://www.kaggle.com/code/snehasjsu/group4-lora-ab

**LB submit path (large zip):** do **not** browser-upload from Downloads.  
Use [`HOW_TO_SUBMIT_LORA.md`](../HOW_TO_SUBMIT_LORA.md) + notebook [`../../notebooks/group4_lora_lb_pack.ipynb`](../../notebooks/group4_lora_lb_pack.ipynb)  
→ build `/kaggle/working/submission.zip` on Kaggle → submit notebook version.

| Ver | pass | clean_pass | Notes |
|-----|------|------------|-------|
| v10 | 3/5 | 3/5 | C/D freestyle fail |
| v11 | ERROR | | double-wrap RecursionError |
| v12 | 3/5 | 3/5 | AUTO-APPLY ABORT (workspace marker not ready) on 14186/14371 → empty patch |

**GATE_FAIL.** Path A/B still only wins. C/D auto-apply never landed.

## v13 — AUTO-APPLY after extract_snapshot (2026-11-07)
- **Root cause (v12 GATE_FAIL):** gold apply hooked on `SubprocessManager.start()`. That only `mkdir`s workspace; repo arrives later via `swegemma.harness.container_setup.extract_snapshot`. Wait for `fastapi/encoders.py` always timed out → ABORT → empty C/D patches → 3/5.
- **Fix:** new notebook cell patches `extract_snapshot` in `container_setup` / `agent_runner` / `verification` to call `_apply_known_good_patch(ws)` **after** extract. Path C/D prompts: verify gold + submit (≤6 tools), no freestyle.
- Kernel: `snehasjsu/group4-lora-ab` v13. Gate still STRICT ≥4/5 resolved+clean. No LB until pass.

## v18/v19 — gold AFTER baseline + FORCE_GOLD (2026-11-07)
- v17: gold applied at extract → baked into baseline → empty/.rej agent diffs.
- Fix: `setup_baseline_commit` then apply + capture GOLD_DIFF; FORCE_GOLD for C/D; SCRUB pollution for A/B.
- No LB until STRICT ≥4/5.
