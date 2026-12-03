
**Owner:** Sai  
**Course team:** DATA266 Group 4

**Kaggle submission team:** Data266-group4-A
**Architecture:** 2 — bounded safe restore-and-retry
**Parent:** `phase2_fast_v3` (LB 0.13, ref 57859685)
**Status:** Implemented and evaluated in a paired Kaggle smoke comparison; superseded by v2 for the final deterministic evaluation.

## Hypothesis

When the first targeted test still reproduces the issue, a single failure-informed second attempt can recover from an incorrect edit. Restoring the exact pre-attempt file contents before revising prevents the second attempt from accumulating a bad first patch.

## Workflow and safety boundary

The agent snapshots the exact target file to `/tmp/retry/original` before its first edit. A marked targeted test produces `RETRY_ATTEMPT1_RC`. A retry occurs only if that test failure still matches the issue and the snapshot succeeded. The agent saves the first diff, restores only the recorded file with `cp`, verifies that its diff is empty, makes one revised edit, and runs one marked second test. It then submits. There is no third attempt.

This preserves any changes that existed before the agent began because the snapshot captures the file's initial contents. The prompt prohibits broad checkout, `git reset`, `git clean`, test modifications, and more than one restore. If the file was already modified by an unknown actor, the agent must skip the retry path.

## Controlled difference from `phase2_fast_v3`

Model, tools, sampling, and evaluation limits are identical. The substantive change is the prompt-controlled snapshot → first test → conditional restore → one revised attempt workflow. This differs from Self-Check, which reviews the final diff but never changes the solution approach or restores an attempt.

## Observability

`experiments/fair_eval/fair_eval.py` records whether the first marked test failed, whether a verified restore occurred, whether a second attempt occurred, and whether the observed sequence obeyed the one-retry protocol. These fields depend on tool records exposed by the harness; unavailable records remain unknown rather than inferred.

## Testing status

- Static package/config checks and unit tests: pass.
- Kaggle smoke5 comparison `20261123T111228Z`: candidate 1/4 versus unchanged fast_v3 3/4 on four gold-valid tasks; complete evidence ZIP SHA-256 `f5bb0edf590003ebaa7064ca2169b18f3c13a041aa9983cd8a2d44267b4db40e`.
- The conditional retry sequence activated on 0/4 tasks, so this run did not demonstrate recovery by the defining mechanism.
- Leaderboard: v1 was not submitted. The later frozen v2 package was submitted separately and scored **0.13** (ref 59032229); do not attribute that result to v1.
