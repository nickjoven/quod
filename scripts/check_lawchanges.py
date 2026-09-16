#!/usr/bin/env python3
"""Constitutional layer (ported from proslambenomenos, OPEN.yml Q-10): the
runner, the gates and the pins cannot be edited silently.

Covered files: every scripts/*.py and scripts/*.sh, scripts/tools/*.py,
the Crouzeix pin (calib/lean-toolchain, lakefile, lake-manifest) and the
Millennium pin (millennium/PIN.yml). LAWCHANGES.md is an append-only
ledger; each entry records date, direction (strengthen | weaken | neutral),
a why, and the SHA-256 of every covered file AFTER the change. This check
recomputes current hashes and compares them to the LAST entry:

  - any covered file whose hash differs -> red (edit without an entry)
  - any covered file absent from the entry -> red (new script, no entry)
  - any entry file that no longer exists -> red (deleted silently)

Amending the law stays legal; amending it without a dated, directed,
justified ledger entry does not. Exit 0 clean, 2 violations.
"""

import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "LAWCHANGES.md"

HASH_LINE = re.compile(r"^  ([0-9a-f]{64})  (\S+)$")
DIRECTION = re.compile(r"^direction: (strengthen|weaken|neutral)$", re.M)

PINS = ["calib/lean-toolchain", "calib/lakefile.lean", "calib/lake-manifest.json",
        "millennium/PIN.yml"]


def covered_files():
    files = [str(p.relative_to(ROOT)) for p in (ROOT / "scripts").glob("*.py")]
    files += [str(p.relative_to(ROOT)) for p in (ROOT / "scripts").glob("*.sh")]
    files += [str(p.relative_to(ROOT)) for p in (ROOT / "scripts" / "tools").glob("*.py")]
    files += [p for p in PINS if (ROOT / p).exists()]
    return sorted(set(files))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def last_entry_hashes(text: str) -> dict:
    entries = re.split(r"^## ", text, flags=re.M)[1:]
    if not entries:
        return {}
    out = {}
    for line in entries[-1].splitlines():
        m = HASH_LINE.match(line)
        if m:
            out[m.group(2)] = m.group(1)
    return out


def main() -> int:
    errors = []
    if not LEDGER.exists():
        print("law gate: LAWCHANGES.md missing — the constitution has no ledger")
        return 2
    text = LEDGER.read_text()
    recorded = last_entry_hashes(text)
    if not recorded:
        errors.append("no hash block found in the last LAWCHANGES entry")
    entries = re.split(r"^## ", text, flags=re.M)[1:]
    if entries and not DIRECTION.search(entries[-1]):
        errors.append("last entry missing a direction: strengthen|weaken|neutral")

    current = {f: sha256(ROOT / f) for f in covered_files()}
    for f, h in current.items():
        if f not in recorded:
            errors.append(f"{f}: covered file has NO entry in the ledger")
        elif recorded[f] != h:
            errors.append(f"{f}: edited since the last LAWCHANGES entry "
                          f"(recorded {recorded[f][:12]}…, current {h[:12]}…)")
    for f in recorded:
        if f not in current:
            errors.append(f"{f}: in the ledger but gone from the tree")

    if errors:
        print(f"law gate: {len(errors)} violation(s)")
        for e in errors:
            print(f"  {e}")
        return 2
    print(f"law gate: clean ({len(current)} covered files match entry LAW-{len(entries)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
