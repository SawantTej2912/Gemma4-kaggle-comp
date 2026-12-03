# Local rename map — contributor names removed from `kaggle_submissions/`

**Local only. Not committed, not pushed.** Done Dec 3, 2026 on `main` (`ca7b05b`).
Reason: personal record copy — folder names now show the architecture only, no contributor names.
Internal agent `name:` fields were left untouched (out of scope).

## Folder renames (31, via `git mv`, content unchanged)

| Old | New | Why (feature suffix) |
|---|---|---|
| `phase2_ameya_budgetfit_v1` | `phase2_budgetfit_v1_50turns` | collision with existing `budgetfit_v1`; this one: 300 s timeout / 50 turns |
| `phase2_ameya_budgetfit_v2` | `phase2_budgetfit_v2_60turns` | collision with existing `budgetfit_v2`; this one: 60 turns |
| `phase2_ameya_budgetfit_v3` | `phase2_budgetfit_v10_resubmit` | resubmit of `budgetfit_v10` files (LB 0.18) |
| `phase2_ameya_staticgate_v4` | `phase2_staticgate_v4` | |
| `phase2_ameya_surgical_v5` | `phase2_surgical_v5` | |
| `phase2_centhurvelan_adaptive_v1` | `phase2_adaptive_v1` | |
| `phase2_centhurvelan_deadline_loop_v1` | `phase2_deadline_loop_v1` | |
| `phase2_naga_revert_retry_v1` | `phase2_revert_retry_v1` | |
| `phase2_naga_revert_retry_v2` | `phase2_revert_retry_v2` | |
| `phase2_naga_selfcheck_v1` | `phase2_selfcheck_v1` | |
| `phase2_prathamesh_diffguard_v1` | `phase2_diffguard_v1` | |
| `phase2_prathamesh_lean_v1` | `phase2_lean_v1` | |
| `phase2_prathamesh_static_v1` | `phase2_static_v1` | |
| `phase2_prathamesh_verify_loop_v1` | `phase2_verify_loop_v1_8min_a` | 8 min; `_a/_b` in submission-date order |
| `phase2_rajesh_critic_v1` | `phase2_critic_v1` | |
| `phase2_rajesh_critic_v2` | `phase2_critic_v2` | |
| `phase2_rajesh_verify_loop_v1` | `phase2_verify_loop_v1_8min_b` | 8 min |
| `phase2_ritika_all_sites_v1` | `phase2_all_sites_v1` | |
| `phase2_ritika_ensemble_v1` | `phase2_ensemble_v1` | |
| `phase2_ritika_ensemble_v2` | `phase2_ensemble_v2` | |
| `phase2_ritika_names_first_big` | `phase2_names_first_big` | |
| `phase2_ritika_names_first_v1` | `phase2_names_first_v1` | |
| `phase2_ritika_names_first_v2` | `phase2_names_first_v2` | |
| `phase2_ritika_pipeline_budget45` | `phase2_pipeline_budget45` | |
| `phase2_ritika_pipeline_think2048` | `phase2_pipeline_think2048` | |
| `phase2_ritika_pipeline_v1` | `phase2_pipeline_v1` | |
| `phase2_ritika_pipeline_v2` | `phase2_pipeline_v2` | |
| `phase2_ritika_pipeline_v2_big` | `phase2_pipeline_v2_big` | |
| `phase2_ritika_pipeline_v3` | `phase2_pipeline_v3` | |
| `phase2_tejas_loop_refiner_v1` | `phase2_loop_refiner_v1` | |
| `phase2_tejas_verify_loop_v1` | `phase2_verify_loop_v1_6min` | 6 min / 120 s timeout |

The 16 clean-named folders (`phase1_baseline`, `phase2_budgetfit_v*`, `phase2_fast_*`, `phase2_lora_*`, `phase2_multagent_v1`, `phase2_prompting_v1`, `phase2_retrieval_v2`) were not renamed.

## Duplicate `" 2"` paths (60, all kept — nothing skipped)

- `"<name> 2.<ext>"` → `"<name>_duplicate.<ext>"` (19 in `kaggle_submissions/`, 3 in `logs/experiments/`)
- `"<dir> 2"` → `"<dir>_duplicate"` (36 empty dirs in `kaggle_submissions/`)
- `01_build_submission_kaggle 2.ipynb` → `01_build_submission_kaggle.ipynb` (sole copy restored to proper name)
- `02_validate_submission_kaggle 2.ipynb` → `02_validate_submission_kaggle.ipynb` (sole copy restored)
- 3 duplicates differ in content from their originals and were kept as-is: `phase2_budgetfit_v10/NOTES_duplicate.md`, `phase2_verify_loop_v1_8min_b/NOTES_duplicate.md` (was Rajesh's), `logs/experiments/merge_decision_duplicate.md`.
- `final_reproducible_v1/` (on disk only, no tracked files) and `submission.zip` kept as-is.

## References updated (folders + doc/code)

- 60 files, 374 replacements of old `phase2_<contributor>_...` strings: `GROUP_STATUS.md`, `PROJECT_PLAN.md`, `reports/report.md`, `kaggle_submissions/README.md`, `EVIDENCE_TODO.md`, `logs/experiments/*`, `experiments/naga_evaluation/*`, notebooks, and cross-referencing `NOTES.md`/`agent.yaml` files.
- Verified: notebooks/JSON still valid, Python compiles, `eval_config.yaml` contents unchanged (renames only), file count preserved (341 in `kaggle_submissions/`).
- Left as-is (not concrete folder paths): 7 glob patterns (`phase2_ritika_*` etc. in prose/tables), 2 agent `name:` fields (`phase2_ameya_staticgate_v1_agent`, `phase2_ameya_surgical_v1_agent`), 1 historical Kaggle CSV row, PDF files (report/slides still contain old names), and Built-by/Owner attribution columns.

## Still local

Nothing committed, nothing pushed. Your branch `tejas/loop-refiner-v1` still holds `36b087d` (unpushed). When you create the new repo under `SawantTej2912`, commit this working tree there.
