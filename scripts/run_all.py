#!/usr/bin/env python3
"""Run every cheap gate; exit nonzero if any fails. The Lean recompute
(`calibrate.py --check`, ~15 min) is not in this roster: run it before
landing anything that touches scripts/ or the claims (see Makefile)."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CHECKS = [
    ("law gate", ["scripts/check_lawchanges.py"]),
    ("append-only gate", ["scripts/check_append_only.py"]),
    ("message gate", ["scripts/check_messages.py"]),
    ("claims gate", ["scripts/check_claims.py"]),
]


def main() -> int:
    worst = 0
    for label, cmd in CHECKS:
        print(f"=== {label} ===")
        r = subprocess.run([sys.executable, *cmd], cwd=ROOT, check=False)
        worst = max(worst, r.returncode)
        print()
    print(f"=== all checks done; worst rc: {worst} ===")
    return worst


if __name__ == "__main__":
    sys.exit(main())
