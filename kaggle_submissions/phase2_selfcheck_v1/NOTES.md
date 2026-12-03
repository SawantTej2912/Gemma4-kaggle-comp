
**Owner:** Sai  

**Course team:** DATA266 Group 4

**Kaggle submission team:** Data266-group4-A

**Architecture:** 1 — structured final Git-diff self-check

**Parent:** `phase2_fast_v3` (LB **0.13**, ref 57859685)

**Status:** Implemented and evaluated in two separate Kaggle smoke comparisons on 2026-11-23. Leaderboard submission ref 58966243 scored **0.13**, confirmed by the authenticated Kaggle API export and recorded by merged PR #27.

## Hypothesis

One structured review of the final working-tree diff, just before `submit_patch`, reduces polluted, malformed, or issue-inconsistent patches (scratch files, test edits, debug prints, whitespace errors, conflict markers, mismatched names or messages), and it costs few enough tool calls that tasks still reach submission.

## Change from `fast_v3`

Only the prompt workflow changes. Before submission, the agent runs one bounded status/diff check, compares the patch with the issue, and may make one cleanup correction followed by one re-check. It never restores or retries the solution approach. Model, tools, sampling, and evaluation limits remain unchanged; enforcement is prompt-based.

## Evaluation

Paired A/B against unmodified `phase2_fast_v3` with `experiments/fair_eval/fair_eval.py`. See `experiments/fair_eval/README.md` for the protocol, contamination safeguards, and Kaggle steps. Stages: `smoke5` → `val18` → `val32`, each started by hand.

## Current testing status

- Static checks (`fair_eval.py check --candidate phase2_selfcheck_v1`): pass.
- Kaggle environment controls: completed for `smoke5`; 4/5 valid. `fastapi_14186` was excluded because the gold patch did not satisfy the verifier's required-test rule (46 passed, 6 skipped; required formfeed test was skipped).
- Historical A/B run `20261123T092803Z`: baseline 2/4 (50%); Self-Check 3/4 (75%). Mean tool calls 17.25 vs 12.50; mean wall time 236.50 s vs 140.47 s; empty patches 2 vs 0. Self-check was observed on 4/4 candidate tasks and 0/4 baseline tasks. The executed notebook is preserved with SHA-256 `9e85c19598d31ffaf88cb135f491131d4e8b9bf3d774cfc8b553155a92d901ff`; the original raw ZIP was not recovered.
- Separate evidence-completion run `20261123T194616Z`: baseline 3/4 (75%); unchanged Self-Check 2/4 (50%). Candidate mean wall time was 216.50 s/task and self-check was observed on 4/4 candidate tasks. Its complete evidence ZIP has SHA-256 `bdfeced3222667d9afdd26bc94a71dd45bbad2cb5610cb9bce0ebe0efb47126e`.
- The second run is not substituted for or merged with the historical run. Their differing outcomes are evidence of small-sample stochastic variability, not a general performance gain.
- Kaggle leaderboard: submission ref 58966243 scored **0.13**, as recorded by merged PR #27 and the authenticated API export in `kaggle_submissions/evidence/submissions_api_2026-11-29.csv`. This official result is separate from the paired smoke evaluations above.

Implementation and the planned smoke evaluation are complete. No performance-improvement claim is made.

## History

- `468e9a4`: first version. It removed fast_v3's one-more-edit retry and ran the diff review before the test. Corrected here so the self-check is the only major difference from fast_v3.
