"""Documents the LoRA pipeline. Does NOT train.

Measured LB: timeout @ 7m (58114338) → 0.10 @ 5m/30 (58147267).
Do not resubmit the current phase2_lora_v1 adapter.
See experiments/lora/NOTES.md and RESEARCH.md.
"""
from __future__ import annotations


def main() -> None:
    print("LoRA already measured on LB (0.10, no lift vs fast 0.13).")
    print("1) Real train kernel: notebooks/group4_lora_train.ipynb → snehasjsu/group4-lora-train")
    print("2) Submit package: kaggle_submissions/phase2_lora_v1/ (eval 5.0/30)")
    print("3) Weights gitignored; keep adapter_config.json in git")
    print("4) Do not ship sample dummy LoRAs (~0.2 MB)")
    print("See experiments/lora/NOTES.md")


if __name__ == "__main__":
    main()
