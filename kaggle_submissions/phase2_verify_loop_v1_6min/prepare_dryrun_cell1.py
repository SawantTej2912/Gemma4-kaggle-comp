"""Write Cell 1 paste block for notebooks/group4_kaggle_5task_dryrun.ipynb.

Output: cell1_paste.py next to this script (UTF-8). Copy into Kaggle Cell 1, then Run All.
Does not modify the notebook — team rule: one canonical dry-run notebook.
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent
SUBMISSION = ROOT.name
OUT = ROOT / "cell1_paste.py"


def main() -> None:
    agent_yaml = (ROOT / "agent.yaml").read_text(encoding="utf-8")
    eval_yaml = (ROOT / "eval_config.yaml").read_text(encoding="utf-8")
    sampling_yaml = (ROOT / "configs" / "sampling.yaml").read_text(encoding="utf-8")
    system_md = (ROOT / "prompts" / "system.md").read_text(encoding="utf-8")

    lines = [
        "# Paste this entire file into dry-run Cell 1 (replace existing assignments).",
        f"SUBMISSION = {SUBMISSION!r}",
        "",
        'DRY_RUN_GATE = "Gate: beat LB best 0.13. Tejas verify-loop v1 on fast_v4 base."',
        "",
        "TASK_IDS = [",
        " 'fastapi_11194',",
        " 'fastapi_13537',",
        " 'fastapi_14186',",
        " 'fastapi_14303',",
        " 'fastapi_14371',",
        "]",
        "",
        f"AGENT_YAML = {agent_yaml!r}",
        "",
        f"EVAL_CONFIG_YAML = {eval_yaml!r}",
        "",
        f"SAMPLING_YAML = {sampling_yaml!r}",
        "",
        f"# Source of truth: kaggle_submissions/{SUBMISSION}/prompts/system.md",
        f"SYSTEM_MD = {system_md!r}",
        "",
        'print(f"Config: {SUBMISSION}")',
        'print("Gate:", DRY_RUN_GATE)',
        'print("Tasks:", TASK_IDS)',
    ]
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {OUT}")
    print(f"SUBMISSION={SUBMISSION} system.md chars={len(system_md)}")


if __name__ == "__main__":
    main()
