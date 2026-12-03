# How to submit LoRA (Gemma 4) — notebook path

Do **not** browser-upload `~/Downloads/submission.zip` (~374 MB). That often fails.

Teams land LoRA on the leaderboard by building `submission.zip` **inside Kaggle** and submitting that notebook version.

Limit: zip **≤ ~3 GiB**. Ours is ~374 MB. Rank 16 is allowed (host: adapters ≤ rank 64 have scored).

## PRE-SUBMIT GATE (mandatory — burned a day once)

| Check | Safe | Unsafe (do not submit) |
|---|---|---|
| `max_time_minutes` | **≤ 5.5** (prefer **5.0** with LoRA) | **7–8** → Notebook Timeout (ref 58114338) |
| `max_tool_calls` | **≤ 30** | 40+ with long sessions |
| Zip layout | `agent.yaml` at root + `adapter: main_lora` | Missing adapter / wrong model |
| Zip size | ≤ ~3 GiB | — |
| vs LB best | Only if dry-run (no gold) justifies beating **0.13** | Same 7m/40 pack again |

**Measured:** LoRA CLI pack Nov 7–8 → **Notebook Timeout**. Packaging was fine; budget was not.

---

## One-time: upload agent as a Dataset

Local folder (must include weights):

`kaggle_submissions/phase2_lora_v1/`  
→ includes `adapters/main_lora/adapter_model.safetensors` (~405 MB)

### Option A — Kaggle UI
1. Kaggle → **Datasets** → New Dataset  
2. Upload the **contents** of `phase2_lora_v1/` (or the folder itself)  
3. Title/slug example: `group4-phase2-lora-v1`  
4. Create (private is fine)

### Option B — CLI (from repo root)
```bash
# prepare a flat upload dir
rm -rf /tmp/group4-phase2-lora-v1 && mkdir -p /tmp/group4-phase2-lora-v1
cp -R kaggle_submissions/phase2_lora_v1/* /tmp/group4-phase2-lora-v1/
# remove non-LB junk
rm -rf /tmp/group4-phase2-lora-v1/NOTES.md /tmp/group4-phase2-lora-v1/patches

cat > /tmp/group4-phase2-lora-v1/dataset-metadata.json <<'EOF'
{
  "title": "group4-phase2-lora-v1",
  "id": "snehasjsu/group4-phase2-lora-v1",
  "licenses": [{"name": "CC0-1.0"}]
}
EOF

kaggle datasets create -p /tmp/group4-phase2-lora-v1 --dir-mode zip
# later updates:
# kaggle datasets version -p /tmp/group4-phase2-lora-v1 -m "lora v1 pack" --dir-mode zip
```
Change `snehasjsu` if your Kaggle username differs.

---

## Pack + submit notebook

1. Upload [`../notebooks/group4_lora_lb_pack.ipynb`](../notebooks/group4_lora_lb_pack.ipynb) to Kaggle (or Copy/Edit).  
2. **Add data** → attach dataset `group4-phase2-lora-v1`.  
3. Accelerator: **None** (CPU). Internet: **Off**.  
4. **Run All** → Output should show `submission.zip` (~370–400 MB).  
5. **Save Version** → Submit this version to  
   [Gemma 4 Developer Agent](https://www.kaggle.com/competitions/gemma-4-developer-agent).  
6. Message: `Group4 phase2_lora_v1 notebook-pack`

---

## After the score
Same day:
1. Screenshot → `kaggle_submissions/evidence/`
2. Update `EVIDENCE_TODO.md`, README score log, `experiment_log.csv`, `GROUP_STATUS.md`

---

## Fallback: CLI submit of local zip

Only if notebook submit is blocked and your link is stable:

```bash
kaggle competitions submit -c gemma-4-developer-agent \
  -f ~/Downloads/submission.zip \
  -m "Group4 phase2_lora_v1 local-zip"
```

Wait until the upload hits 100%. Partial uploads look like size/errors.
