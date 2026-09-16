#!/usr/bin/env python3
"""refute_check.py <project_dir> <Ref.Module> <Refutation.Decl> <Claim.Module> <Claim.Decl> [--json]

Refutation shape gate. A `refuted_by` row in the runner is a nomination.
It is admissible only if the nominated declaration's type is `¬ T` (or
`T → False`) where T's canonical form (same canonicalization as lock.py:
level params renamed, binder names erased, pp.all) is byte-identical to the
claim's canonical type. Both modules are imported so both declarations are
visible. Axiom cleanliness of the refutation is checked separately.

Without this gate any clean theorem under any name could mark any claim
`refuted` (control N8).

Exit 0: admissible. Exit 1: not. Exit 3: Lean failed. Served through leanbatch (Q-13).
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from leanbatch import one
from leanenv import extra_from_argv

PRELUDES = ["erase", "canon"]
BLOCK = r'''run_meta do
  let r ← getConstInfo `__REF__
  let c ← getConstInfo `__CLAIM__
  let rt := r.type.consumeMData
  let negated? : Option Expr :=
    match rt.getAppFnArgs with
    | (``Not, #[t]) => some t
    | _ => match rt with
      | .forallE _ t (.const ``False []) _ => some t
      | _ => none
  match negated? with
  | none => emit "__RID__" "REFUTE-BAD refutation type is not a negation"
  | some t =>
    let a ← canon r t
    let b ← canon c c.type
    emit "__RID__" "CANON-REF-BEGIN"; emit "__RID__" a; emit "__RID__" "CANON-REF-END"
    emit "__RID__" "CANON-CLAIM-BEGIN"; emit "__RID__" b; emit "__RID__" "CANON-CLAIM-END"
    if a == b then emit "__RID__" "REFUTE-OK negated statement equals the claim"
    else emit "__RID__" "REFUTE-BAD negated statement differs from the claim"
'''


def snippet(rid, ref, claim):
    return BLOCK.replace("__RID__", rid).replace("__REF__", ref).replace("__CLAIM__", claim)


def parse(text, ref, claim):
    if "REFUTE-" not in text:
        return None
    ok = "REFUTE-OK" in text
    reason = next(l for l in text.splitlines() if l.startswith("REFUTE-"))
    return {"refutation": ref, "claim": claim, "ok": ok, "reason": reason}


def imports(module, cmodule):
    return [module] if module == cmodule else [module, cmodule]


def main() -> int:
    argv = sys.argv[1:]
    skip = {i + 1 for i, a in enumerate(argv) if a == "--extra-path"}
    args = [a for i, a in enumerate(argv) if not a.startswith("--") and i not in skip]
    if len(args) != 5:
        print(__doc__); return 2
    proj, module, ref, cmodule, claim = args
    text, b = one(proj, imports(module, cmodule), snippet("r", ref, claim), PRELUDES, extra_from_argv(sys.argv))
    res = parse(text, ref, claim)
    if res is None:
        sys.stdout.write(text + "\n"); return 3
    print(json.dumps(res, indent=1) if "--json" in sys.argv else res["reason"])
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
