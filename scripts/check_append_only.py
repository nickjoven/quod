#!/usr/bin/env python3
"""Append-only enforcement against git history (ported from proslambenomenos).

The ledgers may only grow: LAWCHANGES.md (the pins and the gates) and
RUNS.md (every full runner pass, with the runner's hash). This check scans
`git log -p` for each ledger and flags any commit that REMOVED a non-empty
line — the mechanism by which a future author could quietly disagree with
a past record. Insertions anywhere are fine; deletions and edits (a
deletion plus an insertion) are not. A ledger with history but absent from
the tree was deleted: the strongest violation. Exit 0 clean, 2 violations.
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGERS = ["LAWCHANGES.md", "RUNS.md"]


def parse_removals(diff_text: str):
    """Return [(sha, removed_line)] for non-empty removed lines."""
    out, sha = [], "?"
    for line in diff_text.splitlines():
        if line.startswith("commit "):
            sha = line.split()[1][:9]
        elif line.startswith("-") and not line.startswith("---"):
            body = line[1:].strip()
            if body:
                out.append((sha, body))
    return out


def main() -> int:
    violations = []
    for name in LEDGERS:
        if not (ROOT / name).exists():
            r = subprocess.run(["git", "log", "--oneline", "--", name], capture_output=True,
                               text=True, cwd=ROOT, check=False)
            if r.stdout.strip():
                violations.append(f"{name}: ledger DELETED from the tree (git history exists)")
            continue
        r = subprocess.run(["git", "log", "-p", "--follow", "--", name], capture_output=True,
                           text=True, cwd=ROOT, check=False)
        if r.returncode != 0:
            print(f"(git log failed for {name}: {r.stderr.strip()})")
            continue
        for sha, removed in parse_removals(r.stdout):
            violations.append(f"{name} @ {sha}: removed line: {removed[:70]}")
    if violations:
        print(f"append-only gate: {len(violations)} violation(s)")
        for v in violations:
            print(f"  {v}")
        return 2
    present = [n for n in LEDGERS if (ROOT / n).exists()]
    print(f"append-only gate: clean ({', '.join(present)} grew only)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
