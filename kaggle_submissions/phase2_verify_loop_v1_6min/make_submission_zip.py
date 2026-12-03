"""Build kaggle_submissions/submission.zip with agent.yaml at archive root (POSIX paths)."""
from __future__ import annotations

import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT.parent / "submission.zip"

INCLUDE = [
    ROOT / "agent.yaml",
    ROOT / "eval_config.yaml",
    ROOT / "prompts" / "system.md",
    ROOT / "configs" / "sampling.yaml",
]


def main() -> None:
    missing = [p for p in INCLUDE if not p.is_file()]
    if missing:
        raise SystemExit(f"Missing files: {missing}")

    if OUT.exists():
        OUT.unlink()

    with zipfile.ZipFile(OUT, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in INCLUDE:
            arcname = path.relative_to(ROOT).as_posix()
            zf.write(path, arcname=arcname)

    print(f"Wrote {OUT}")
    print("Archive entries:")
    with zipfile.ZipFile(OUT, "r") as zf:
        for name in zf.namelist():
            print(f" {name}")
        if "agent.yaml" not in zf.namelist():
            raise SystemExit("ERROR: agent.yaml missing at zip root")


if __name__ == "__main__":
    main()
