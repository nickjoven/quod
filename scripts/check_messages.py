#!/usr/bin/env python3
"""Message gate (ported from proslambenomenos; ARCHITECTURE.md §5): a commit
message may not say that something is proved, solved, settled or resolved
unless it carries a `[claim <id>]` tag naming a claim whose COMPUTED status
supports the word (proven or refuted). The ledger computes statuses; the
narrative layer does not get to announce them.

Usage:
    check_messages.py                # checks HEAD only
    check_messages.py RANGE          # e.g. origin/main..HEAD
    check_messages.py --all          # every commit since the gate was enacted
    check_messages.py --text FILE    # check a message file (no git)

Exit codes: 0 clean, 2 violations.
"""

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CONCLUSIVE = re.compile(r"(?i)\b(proves?|proved|proof of|solve[sd]?|settle[sd]?|resolve[sd]?)\b")
GRANDFATHER = "cc6829a74c751894361b64053420703cc363e980"  # the commit before the gate landed; --all governs everything after it
TAG = re.compile(r"\[claim ([A-Za-z0-9_-]+)\]")
SUPPORTING = {"proven", "refuted"}


def claim_statuses() -> dict:
    import yaml
    out = {}
    for p in list((ROOT / "claims").glob("*.yml")) + list((ROOT / "claims" / "millennium").glob("*.yml")):
        try:
            d = yaml.safe_load(p.read_text())
            out[d.get("id")] = d.get("status")
        except Exception:
            continue
    return out


def check_commit(sha, msg, statuses):
    """The message rule on one commit; returns a list of violations. Pure."""
    violations = []
    tags = TAG.findall(msg)
    hits = sorted({m.group(0).lower() for m in CONCLUSIVE.finditer(msg)})
    for t in tags:
        if t not in statuses:
            violations.append(f"{sha}: [claim {t}] names no claim")
    if hits:
        if not tags:
            violations.append(f"{sha}: uses {hits} with no [claim <id>] tag")
        elif not any(statuses.get(t) in SUPPORTING for t in tags):
            violations.append(f"{sha}: conclusive language {hits} but no tagged claim has a "
                              f"supporting status ({ {t: statuses.get(t) for t in tags} })")
    return violations


def main() -> int:
    statuses = claim_statuses()
    if len(sys.argv) == 3 and sys.argv[1] == "--text":
        violations = check_commit("<text>", Path(sys.argv[2]).read_text(), statuses)
    else:
        arg = sys.argv[1] if len(sys.argv) > 1 else "HEAD^..HEAD"
        rng = f"{GRANDFATHER}..HEAD" if arg == "--all" else arg
        r = subprocess.run(["git", "log", "--format=%H%x00%B%x01", rng], capture_output=True,
                           text=True, cwd=ROOT, check=False)
        if r.returncode != 0:
            print(f"(git log failed: {r.stderr.strip()})")
            return 0
        violations = []
        for entry in r.stdout.split("\x01"):
            if "\x00" not in entry:
                continue
            sha, msg = entry.split("\x00", 1)
            violations += check_commit(sha.strip()[:9], msg, statuses)
    if violations:
        print(f"message gate: {len(violations)} violation(s)")
        for v in violations:
            print(f"  {v}")
        return 2
    print("message gate: clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
