# Tejas: Three Architectures, Spoken Script (about 4 minutes)

*Read aloud. Stage directions in brackets. Numbers are from our repo and Kaggle records.*

---

## 1. Context (30 seconds)

Our group is building a coding agent for the Gemma 4 Developer Agent competition on Kaggle. The agent gets a real bug in a Python library, such as FastAPI, Requests, Rich, or HTTPX. It has to find the bug, edit the code, and submit a patch that passes the hidden tests. We get about 12 hours of total compute for roughly 120 hidden tasks, and one Kaggle submission per day.

Our team's best public score so far is **0.18**. My work started from our fast single-agent loop, which scored **0.13**. Every design I tried was a change to that loop, so I could tell whether a change helped.

---

## 2. Architecture one: patch verification loop (about 1 minute)

[Pause.]

The first design adds a check after every edit. After each edit, the agent runs a quick import check. Then it runs one focused test, either a named pytest or a small reproduction script. If the test fails, the agent gets at most two retries. The budget is six minutes and 30 tool calls.

The idea was that one-shot edits often miss edge cases, so forcing a verify step after each change should catch an incomplete fix before submission.

**Result:** it scored **0.10** on Kaggle, on November 13. That is below its parent, the fast loop at 0.13, so it did not improve on it. With 58 public tasks, a single run can vary by about six tasks, so this is one draw and not a firm conclusion. We're not resubmitting it.

---

## 3. Architecture two: asymmetric loop refiner (about 1 minute)

[Pause.]

The second design splits the work into two stages. The first stage is a fast solver. It makes the first edit with less thinking, about 2,000 tokens, and it does not submit. The second stage is a loop with a maximum of two passes. Each pass is an auditor-completer with more thinking, about 4,000 tokens. It checks sibling files for the same bug, checks the fix against the issue text, and then submits.

The goal was to catch multi-file fixes and missed requirements without slowing down the first edit.

**Result:** on November 27, Kaggle returned **Notebook Timeout** (reference 59032526). The run produced no score. We believe the cause is the per-task time cap. It was eight minutes. With about 120 hidden tasks, the worst case is about 16 hours, which is over the 12-hour limit. We haven't confirmed this, because we don't have per-task logs. We did not dry-run it before submitting, and that was a mistake.

---

## 4. Architecture three: the planned rerun (about 1 minute)

[Pause.]

Architecture three is the same design with one change. The per-task cap goes from eight minutes to **5.0 minutes**. With 120 tasks, the worst case is now 600 minutes, or 10 hours, which leaves about two hours of margin under the 12-hour limit.

The cost is that some tasks may now run out of time. The team's eight-minute Budget-Fit agent scored 0.17 with a simpler design, so we don't know yet how much the shorter cap will cost.

**Where it stands:** the submission package is rebuilt, with the new budget inside it. The dry-run notebook is regenerated, but it hasn't run on Kaggle yet. The change is committed locally and not yet pushed to GitHub. There is **no score yet**. We'll upload it once my teammates' runs are finished, and I'll report the result either way.

---

## 5. Summary (30 seconds)

1. **Verification loop:** scored 0.10. Below the 0.13 parent, and not resubmitted.
2. **Loop refiner:** timed out with no score. The eight-minute cap has a worst case over the 12-hour limit.
3. **Loop refiner at 5.0 minutes:** the planned rerun. No score yet. The budget is inside the limit, but it still has to pass a dry-run on Kaggle.

The main lesson I took from this is to check the worst-case total runtime, which is tasks times per-task cap, against the limit before any submission. Thank you. I'm happy to take questions.

---

## Likely questions, with short answers

- **Why did you lower the cap instead of raising the budget?** The failure was a total time limit, so the only safe lever is the per-task cap.
- **Did you verify the timeout cause?** No. The arithmetic matches the failure, but we have no per-task logs.
- **Why does the 0.10 score matter?** It's a single run. The team's own runs of the same agent vary by about six tasks, around 0.10. So it can't rank the design yet.
- **What would you do next?** Run the dry-run on Kaggle, upload architecture three, and compare it with the team's best. If it can't beat 0.13, I'd stop the loop direction and keep the team's best agent.
