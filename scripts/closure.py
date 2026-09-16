#!/usr/bin/env python3
"""closure.py <project_dir> <Module.Import> <Const> [<Const> ...] [--json]

Definitional closure survey. Starting from each constant, walks the constants
of its TYPE and, for definitions/structures/inductives/opaques, of its VALUE,
stopping at the pinned standard libraries (Mathlib, Lean core, ...). Reports:

  custom      non-std constants reached, with kind and module
  axioms      non-std axioms reached (any = not grounded)
  opaque      opaque constants reached (any = not grounded)
  sorry       sorryAx reached inside a definition (not grounded)
  grounded    every path ends in a std library and none of the above occurred

`grounded` says the notion is DEFINED in library terms with nothing hidden;
it says nothing about fidelity to a named problem (that is an anchor Iff).
Theorems reached inside definitions contribute their types only, not proofs.

Exit 0 always on Lean success (the report is the output). Exit 3: Lean failed.
Served through leanbatch (Q-13).
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from leanbatch import one
from leanenv import extra_from_argv

PRELUDES = ["std", "closure"]
BLOCK = r'''run_meta do
  let env ← getEnv
  for root in [__ROOTS__] do
    let res := walk env {} [root] #[]
    emit "__RID__" s!"ROOT {root}"
    for (n, k, m) in res do
      emit "__RID__" s!"  C {n} {k} {m}"
    emit "__RID__" "END"
'''


def snippet(rid, roots):
    return BLOCK.replace("__RID__", rid).replace("__ROOTS__", ", ".join("`" + r for r in roots))


def parse(text):
    """The list of root reports, or None if Lean did not finish."""
    if "ROOT " not in text:
        return None
    reports, cur = [], None
    for l in text.splitlines():
        if l.startswith("ROOT "):
            cur = {"root": l.split()[1], "custom": [], "axioms": [], "opaque": [], "missing": [], "sorry": False}
            reports.append(cur)
        elif l.startswith("  C ") and cur is not None:
            n, k, m = l.split()[1:4]
            if n == cur["root"]:
                cur["root_kind"] = k; cur["root_module"] = m
            if n == "sorryAx":
                cur["sorry"] = True; continue
            cur["custom"].append({"name": n, "kind": k, "module": m})
            if k == "axiom": cur["axioms"].append(n)
            if k == "opaque": cur["opaque"].append(n)
            if k == "missing": cur["missing"].append(n)
    for rep in reports:
        rep["grounded"] = not (rep["axioms"] or rep["opaque"] or rep["missing"] or rep["sorry"])
        rep["top_level_modules"] = sorted({c["module"].split(".")[0] for c in rep["custom"]})
    return reports


def main() -> int:
    argv = sys.argv[1:]
    skip = {i + 1 for i, a in enumerate(argv) if a == "--extra-path"}
    args = [a for i, a in enumerate(argv) if not a.startswith("--") and i not in skip]
    if len(args) < 3:
        print(__doc__); return 2
    proj, module, roots = args[0], args[1], args[2:]
    text, b = one(proj, [module], snippet("r", roots), PRELUDES, extra_from_argv(sys.argv))
    reports = parse(text)
    if reports is None:
        sys.stdout.write(text + "\n"); return 3
    if "--json" in sys.argv:
        print(json.dumps(reports, indent=1, ensure_ascii=False))
    else:
        for rep in reports:
            print(f"{rep['root']} [{rep.get('root_kind','?')}] custom {len(rep['custom'])} "
                  f"grounded={rep['grounded']} modules={rep['top_level_modules']}"
                  + (f" axioms={rep['axioms']}" if rep["axioms"] else "")
                  + (f" opaque={rep['opaque']}" if rep["opaque"] else "")
                  + (" SORRY-IN-DEFINITION" if rep["sorry"] else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
