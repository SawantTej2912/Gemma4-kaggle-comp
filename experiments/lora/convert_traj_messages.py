"""Convert harness trajectory JSONL (messages) → plain text rows for SFT.

Expects records like adesolanke/gemma4-swe-agent-trajectories:
  {instance_id, repo, issue, n_turns, messages:[{role, content, reasoning, tool_calls}]}
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def msg_to_text(m: dict) -> str:
    role = m.get("role") or "user"
    parts = [f"### {role.upper()}"]
    if m.get("reasoning"):
        parts.append("REASONING:\n" + str(m["reasoning"])[:4000])
    if m.get("content"):
        parts.append(str(m["content"])[:6000])
    for tc in m.get("tool_calls") or []:
        fn = tc.get("function") or {}
        args = fn.get("arguments")
        if isinstance(args, (dict, list)):
            args = json.dumps(args, ensure_ascii=False)
        parts.append(f"TOOL_CALL {fn.get('name','')} {str(args)[:2000]}")
    return "\n".join(parts)


def record_to_text(o: dict) -> str:
    if o.get("text"):
        return o["text"]
    chunks = []
    if o.get("issue"):
        chunks.append("### ISSUE\n" + str(o["issue"])[:4000])
    for m in o.get("messages") or []:
        chunks.append(msg_to_text(m))
    return "\n\n".join(chunks)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("src", type=Path)
    ap.add_argument("-o", "--out", type=Path, required=True)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    n = 0
    with args.src.open() as fin, args.out.open("w") as fout:
        for line in fin:
            if not line.strip():
                continue
            o = json.loads(line)
            text = record_to_text(o)
            if len(text) < 80:
                continue
            fout.write(json.dumps({"text": text, "instance_id": o.get("instance_id")}, ensure_ascii=False) + "\n")
            n += 1
            if args.limit and n >= args.limit:
                break
    print(f"wrote {n} rows -> {args.out}")


if __name__ == "__main__":
    main()
