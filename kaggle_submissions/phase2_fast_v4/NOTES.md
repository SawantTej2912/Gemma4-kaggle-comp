# Phase 2 — fast_v4 (Nov 1 — today’s LB zip)

**LB score: 0.13** (Nov 2 submit / Nov 3 score, ref **57910852**). Tied fast_v3. Do not re-upload.

## Dry-run (canonical 5 fastapi tasks)
- Gold controls OK; **3/5 PASS**, **5/5 clean**
- PASS: `11194`, `13537`, `14303`
- Local hard fails chased separately (notebook-only): `14371` PASS; `14186` PASS via formfeed override after known-good reverify

## Agent (this zip)
- No `write_file` (blocks `git add -N` scratch pollution)
- Prompt: alias 4-file checklist (Param+Body, openapi `name == param.name`, deps helper); `may_v1` create-first
- Sampling: think 512 / out 8192; eval **6 min / 30 calls**

## Note
Phase-2 subprocess env fix (Starlette 0.x + dirty_equals / inline_snapshot) lives in dry-run notebooks only. LB Docker already has a correct env. Chase inject/reverify is **not** in this zip.
