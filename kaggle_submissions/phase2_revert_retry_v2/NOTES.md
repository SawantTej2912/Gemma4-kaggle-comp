
**Owner:** Sai  
**Course team:** DATA266 Group 4

**Kaggle submission team:** Data266-group4-A
**Architecture:** 2 — bounded safe restore-and-retry
**Parent:** `phase2_fast_v3`
**Status:** Implementation, smoke, deterministic six-batch `val18`, and leaderboard submission complete. Official submission ref 59032229 scored **0.13**.

## Change from v1

This reliability revision preserves the v1 architecture while making its prompt-controlled phases explicit: locate, snapshot, first edit, first test, conditional single-file revert, one revised edit/test, and one submission followed by a plain-text final response.

The revision addresses observed v1 failures generically: malformed `edit_file` argument recovery is bounded to one corrected call; repository scratch scripts and repeated reproduction rewrites are prohibited; failed checks must propagate a nonzero status; retry markers count only after snapshot and edit; and submission is called exactly once. It does not use `pytest --runxfail`.

Model, official tools, sampling, session time, tool-call budget, and turn budget remain identical to `phase2_fast_v3` and v1. No task-specific identifiers or solutions are included.

## Evaluation results

- Smoke run `20261123T185407Z`: v2 3/4 versus fast_v3 2/4 on four gold-valid tasks; complete evidence ZIP SHA-256 `8ae8f0526276cbc655c685c975a4213107988127f2c8a17de046e8841aaa5e27`. The retry sequence activated on 0/4 tasks.
- Final deterministic `val18`: six complete batches, exactly 17 tasks and 34 task-arm sessions, correct global order, and zero infrastructure errors.
- Scores: fast_v3 **9/17 (52.9%)**; v2 **5/17 (29.4%)**. Paired outcomes: 5 both-pass, 4 reference-only, 0 candidate-only, and 8 neither; exact two-sided sign-test p-value **0.125**.
- Telemetry: 0 retry-eligible failures, 0 restores, 0 revised second attempts, and therefore **0 genuine failure-triggered retry activations**. Snapshots were observed on 16/17 candidate sessions and first edits on 13/17, but those partial markers do not count as retries.
- Descriptive diagnostics: v2 averaged 17.47 tool calls and 204.56 wall seconds versus 16.94 calls and 170.54 seconds for fast_v3; v2 produced 4 empty patches versus 2 and hit the tool-call cap once. These observations may help explain the deployment's inefficiency but do not establish causation.

This is a negative local result: the deployed v2 package did not improve on the unchanged reference. The experiment validates execution and comparison of the architecture, but it does not establish whether the conditional retry mechanism would help when genuinely triggered. No performance-improvement claim is made from either the local result or the later 0.13 leaderboard tie.

## Official leaderboard result

The frozen v2 package was submitted on the Kaggle API date 2026-11-28 as ref **59032229** and scored **0.13**. This official score ties Self-Check and `fast_v3` but remains below the 0.17 merge seats. It is not pooled with the local `val18` comparison and does not demonstrate that retry caused a recovery, because the controlled evaluation observed zero genuine retry activations. The authenticated API rows are preserved in `kaggle_submissions/evidence/submissions_api_2026-11-29.csv`.

## Controlled retry-mechanism validation

On 2026-11-26, 10 committed architecture regressions and four temporary controlled-fixture tests passed (**14/14**). The four cases covered a valid retry, first-test success, an unrelated failure, and rejection of a third attempt. The four-case fixture and output were retained only in local temporary/session records, not committed, so this is historical mechanism evidence rather than a repository-reproducible test suite. Genuine model-triggered retry behavior remains unverified.

The six raw evidence ZIPs and generated aggregate artifacts are preserved outside Git. The strict aggregator and regression tests are under `experiments/fair_eval/`; evaluation notebooks are excluded under the team no-per-agent-notebook policy.
