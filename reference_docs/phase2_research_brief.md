# Phase 2 research brief (before coding)

Sources: Kaggle competition pages/forums, public write-ups, SWE-agent / ReAct literature, Hu et al. LoRA.  
Date: 2026-10-26 · Group 4

## Takeaways for our team

### 1. Do prompts + budgets before LoRA
Community beginner guides and paper-track notes agree: iterate **system prompts, tools/skills, eval budgets** first. LoRA helps after the agent loop is sane. Our Lab Hu (2021) LoRA paper supports PEFT adapters later — not as Phase 2 day-1 work.

### 2. Two-agent pattern is a strong Phase 2 target
Public write-ups (e.g. declarative ADK case study): **read-only analyzer** (localize / root cause / fix plan) + **coder** (smallest edit → verify → submit). Reduces context pollution vs one flat agent (our Phase 1 baseline).

### 3. Budget math beats fancy prompts if wrong
- ~12h total for ~120 hidden tasks → roughly **~5–6 min/task** if sequential.
- Forum experiments: `max_time_minutes: 8` often **times out with no score**; **~4–5 min** + ~24–28 tool calls scored better (e.g. 0.10 → 0.15 range in one series).
- Sample’s 1 minute / 10 calls is too tight (many zeros). Our 5 min / 30 calls is in a safer band — tune carefully, change **one** knob per submit.

### 4. Truncation & context are the real bottlenecks
Tool stdout capped (~5k chars). Prompts should force `tail`, `pytest --tb=short -q`, small `read_file` windows. Don’t edit tests. Submit before looping forever.

### 5. Retrieval ≠ classic Wikipedia RAG
Lewis et al. RAG is about parametric + non-parametric memory. Here, use **competition graph tools** (`get_code_neighbors`, `search_similar_code`, `get_code_subgraph`) + provided embeddings — not a separate Wikipedia index.

### 6. Research principles (SWE-agent / ReAct / Anthropic)
- ReAct: thought → one tool → observe → repeat.
- SWE-agent ACI: simple tools, concise feedback, edit guardrails.
- Keep plans short; bad/extra plan phases can hurt more than no plan.
- Start simple; add multi-agent only when single-agent plateaus.

### 7. Suggested Phase 2 order (for G.3)
1. **Prompting** — localize → reproduce → minimal patch → short verify → `submit_patch`  
2. **eval_config / sampling tune** — protect the 12h budget  
3. **Enable graph tools + light retrieval prompts**  
4. **Optional analyzer sub-agent**  
5. **LoRA last** — trajectories / PEFT when loop is stable  

### 8. Course note
Every member still needs 2–3 architectures. Rotate who owns each experiment; log every run in `logs/experiments/experiment_log.csv`. One failed approach must be written up (G.3).

## What NOT to prioritize early
- Full 21 GB snapshots (only if local harness needed)
- Heavy thinking budgets that blow wall-clock
- Copying sample dummy LoRAs as “improvements”
- Classic doc RAG / diffusion / prompt-injection papers (Lab set) for this competition

## Where packages live now
Early: prompting **0.06** · fast **0.13** · retrieval **0.12** · multagent **0.08** · LoRA **0.10**.  
Budget-Fit: v1/v2 **0.13/0.12** · v9/v10 **0.17** (merge = v10) · v3 **0.18** (= v10 files).  
Live status: `GROUP_STATUS.md` · merge: `logs/experiments/merge_decision.md` · architectures: `logs/experiments/member_architectures.md`.  
Zip locally — `kaggle_submissions/HOW_TO_SUBMIT_BASELINE.md` (LoRA → `HOW_TO_SUBMIT_LORA.md`).
