# Phase 2 — diffguard_v1 (Prathamesh arch 3)

**Architecture type:** Diff-guard SequentialAgent (new — not previously claimed)  
**Parents:** Budget-Fit pacing (v9) + lessons from pipeline reviewer + v9 scratch-file risk  
**Status:** ready to dry-run / zip — not yet submitted

## Design decision (why)
`budgetfit_v9` noted scratch files in the patch on 9/32 val tasks. Scorer may clean locally, but LB risk remains. Split roles:

1. **Coder** — localize + edit + light verify (no submit)
2. **Guard** — purge scratch/tests from the tree, optional one correction, `submit_patch`

Hypothesis: role-separated hygiene raises the fraction of clean library-only patches without giving up Budget-Fit's 8m/28/think-4096 knobs.

## What changed vs prior pipelines
| | pipeline_v1 | this agent |
|---|---|---|
| Stages | locator → fixer → reviewer | **coder → guard** (2 stages) |
| Focus | localization split | **patch hygiene / pollution** |
| Budget | 6m / 30 | **8m / 28** (Budget-Fit) |
| Thinking | 512-class | **4096 + include_thoughts** |

## How to submit
1. Dry-run: `SUBMISSION = 'phase2_diffguard_v1'`
2. Zip this folder → `submission.zip`
3. If Parallel/Sequential harness quirks appear in dry-run, prefer submitting arch 1 or 2 first (single `LlmAgent` is safer on LB).

## Owner / credit
** Mankar** ([prathmesh0550](https://github.com/prathmesh0550)). On `main` (PR #23 / #35).
