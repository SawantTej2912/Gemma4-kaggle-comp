"""Build LoRA v2 training data from our own *passing* agent runs.

Input: one or more dry-run result folders, each holding `triage.json` and
`traces/trace_<instance_id>.json` (ATIF-v1.7 traces written by the harness).
Output: JSONL, one record per passing trajectory, in chat-message form:

    {"instance_id", "run", "repo", "n_tool_calls",
     "messages": [{"role": "system"|"user"|"assistant"|"tool", ...}]}

Assistant messages carry `content` (the model's visible text) and `tool_calls`
(OpenAI-style: {"id", "type": "function", "function": {"name", "arguments"}}).
Tool messages carry `tool_call_id`, `name` and `content` (the tool output).

The training notebook turns each trajectory into one sample per assistant step
(context so far -> next action) with loss on the assistant tokens only.

A trajectory is kept only if it resolved the task, produced a non-empty patch,
and left no scratch files in the patch. At most --per-task trajectories are kept
per task, so the few always-solved tasks do not dominate.

Usage:
    python experiments/lora/build_sft_from_traces.py RUN_DIR [RUN_DIR ...] \
        -o lora_v2_sft.jsonl --per-task 3 [--exclude-tasks a,b,c]
"""
from __future__ import annotations

import argparse
import collections
import json
import random
from pathlib import Path

LIBRARY_PREFIXES = ('fastapi/', 'docs_src/', 'rich/', 'requests/', 'httpx/',
    'src/fastapi/', 'src/rich/', 'src/requests/', 'src/httpx/',
)


def find(run_dir: Path, name: str) -> Path | None:
    hits = sorted(run_dir.rglob(name))
    return hits[0] if hits else None


def is_clean(patch_files: list[str]) -> bool:
    return bool(patch_files) and all(f.startswith(LIBRARY_PREFIXES) for f in patch_files)


def trace_to_messages(trace: dict) -> tuple[list[dict], int]:
    msgs: list[dict] = []
    n_calls = 0
    for step in trace.get('steps', []):
        src = step.get('source')
        text = step.get('message') or ''
        if src == 'system':
            msgs.append({'role': 'system', 'content': text})
        elif src == 'user':
            msgs.append({'role': 'user', 'content': text})
        elif src == 'agent':
            calls = step.get('tool_calls') or []
            asst = {'role': 'assistant', 'content': text}
            if calls:
                asst['tool_calls'] = [
                    {
                        'id': c.get('tool_call_id') or f'call_{step.get("step_id")}_{i}',
                        'type': 'function',
                        'function': {'name': c.get('function_name'), 'arguments': c.get('arguments') or {}},
                    }
                    for i, c in enumerate(calls)
                ]
            msgs.append(asst)
            obs = (step.get('observation') or {}).get('content')
            for i, c in enumerate(calls):
                n_calls += 1
                msgs.append({
                    'role': 'tool',
                    'tool_call_id': asst['tool_calls'][i]['id'],
                    'name': c.get('function_name'),
                    # one observation per step; attach it to the first call
                    'content': obs if (i == 0 and obs is not None) else '',
                })
    return msgs, n_calls


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('runs', nargs='+', type=Path)
    ap.add_argument('-o', '--out', type=Path, required=True)
    ap.add_argument('--per-task', type=int, default=3)
    ap.add_argument('--exclude-tasks', default='', help='comma-separated instance ids to leave out')
    ap.add_argument('--seed', type=int, default=0)
    args = ap.parse_args()
    exclude = {t for t in args.exclude_tasks.split(',') if t}

    by_task: dict[str, list[dict]] = collections.defaultdict(list)
    skipped = collections.Counter()
    for run in args.runs:
        triage_path = find(run, 'triage.json')
        if triage_path is None:
            print('no triage.json in', run)
            continue
        for row in json.loads(triage_path.read_text()):
            iid = row['instance_id']
            if iid in exclude:
                skipped['excluded'] += 1
                continue
            if not row.get('resolved'):
                skipped['not resolved'] += 1
                continue
            if not is_clean(row.get('patch_files') or []):
                skipped['scratch file in patch'] += 1
                continue
            tpath = find(run, f'trace_{iid}.json')
            if tpath is None:
                skipped['trace missing'] += 1
                continue
            msgs, n_calls = trace_to_messages(json.loads(tpath.read_text()))
            if not any(m['role'] == 'assistant' for m in msgs):
                skipped['no assistant steps'] += 1
                continue
            by_task[iid].append({
                'instance_id': iid, 'run': run.name, 'repo': iid.rsplit('_', 1)[0],
                'n_tool_calls': n_calls, 'messages': msgs,
            })

    rng = random.Random(args.seed)
    kept = []
    for iid in sorted(by_task):
        trajs = by_task[iid]
        trajs.sort(key=lambda r: r['n_tool_calls']) # prefer shorter, more decisive runs
        pick = trajs[: args.per_task]
        skipped['over per-task cap'] += len(trajs) - len(pick)
        kept += pick
    rng.shuffle(kept)

    with args.out.open('w') as f:
        for rec in kept:
            f.write(json.dumps(rec, ensure_ascii=False) + '\n')

    n_steps = sum(sum(m['role'] == 'assistant' for m in r['messages']) for r in kept)
    print(f'wrote {len(kept)} trajectories ({n_steps} assistant steps) from {len(by_task)} tasks -> {args.out}')
    print('per task:', {k: min(len(v), args.per_task) for k, v in sorted(by_task.items())})
    print('skipped:', dict(skipped))


if __name__ == '__main__':
    main()
