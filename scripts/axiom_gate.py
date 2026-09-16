#!/usr/bin/env python3
"""axiom_gate.py <project_dir> <Module.Import> <Decl.Name>... [--json]

The axiom gate that can fail. Collects the axioms of each declaration
(`Lean.collectAxioms`, the same walk `#print axioms` performs) inside the
project's environment and FAILS unless every declaration's axiom set is a
subset of {propext, Classical.choice, Quot.sound}. `sorryAx` fails.
A declaration that does not exist fails (Lean error).

Exit 0: all clean. Exit 1: at least one declaration outside the triple.
Exit 3: Lean failed. Prints one line per declaration and the raw output
block so the record can be stored by CID. Served through leanbatch (Q-13).
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from leanbatch import one
from leanenv import extra_from_argv

ALLOWED = {"propext", "Classical.choice", "Quot.sound"}
PRELUDES = []
BLOCK = r'''run_meta do
  for n in [__DECLS__] do
    let _ ← getConstInfo n
    let axs ← collectAxioms n
    emit "__RID__" s!"AXIOMS {n} {axs.toList}"
'''


def snippet(rid, decls):
    return BLOCK.replace("__RID__", rid).replace("__DECLS__", ", ".join("`" + d for d in decls))


def parse(text, decls):
    """(results, lean_failed). results: one dict per decl as before."""
    failed = "LEAN-ERROR" in text
    results = []
    for d in decls:
        m = re.search(rf"^AXIOMS {re.escape(d)} \[([^\]]*)\]$", text, re.M)
        axs = {a.strip() for a in m.group(1).split(",") if a.strip()} if m else {"<unparsed>"}
        extra = sorted(axs - ALLOWED)
        results.append({"decl": d, "axioms": sorted(axs), "extra": extra, "ok": not extra})
    return results, failed


def main() -> int:
    argv = sys.argv[1:]
    skip = {i + 1 for i, a in enumerate(argv) if a == "--extra-path"}
    args = [a for i, a in enumerate(argv) if not a.startswith("--") and i not in skip]
    if len(args) < 3:
        print(__doc__); return 2
    proj, module, decls = args[0], args[1], args[2:]
    text, b = one(proj, [module], snippet("r", decls), PRELUDES, extra_from_argv(sys.argv))
    results, failed = parse(text, decls)
    if failed:
        sys.stdout.write(text + "\n"); print("axiom gate: LEAN ERROR"); return 3
    bad = False
    for r in results:
        bad |= not r["ok"]
        print(f"{'ok  ' if r['ok'] else 'FAIL'} {r['decl']}: {r['axioms']}" + (f"  EXTRA {r['extra']}" if r["extra"] else ""))
    if "--json" in sys.argv:
        print(json.dumps({"results": results, "raw": text}, indent=1))
    print("axiom gate:", "FAIL" if bad else "clean", f"({len(decls)} declaration(s))")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
