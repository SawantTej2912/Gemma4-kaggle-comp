# data/

Competition data lives here for local work. **Do not commit** the large Kaggle download.

| Path | What |
|---|---|
| `raw/` | Selective download (~880 MB). Skip `snapshots/` (~21 GB). See README §2.4 |
| `splits/local_split.json` | Fixed 97 train / 32 val split (seed 42) used for val18/val32 |
| `processed/` | Optional derived artifacts (usually empty in git) |

Team rule: keep `data/raw/` local/gitignored; only `local_split.json` (+ gitkeeps) ship in the repo. Live agent scores → `GROUP_STATUS.md`.
