#!/usr/bin/env python3
"""lock.py <project_dir> <Module.Import> <Decl.Name> [--json]

Statement lock (L1): the canonical elaborated type of a declaration and the
transitive constants in that type that are NOT from the pinned standard
libraries. Runs a Lean meta script inside the project's own environment
(`lake env lean`), so the pin is the project's pin.

Canonical form: pp.all, universes printed and renamed to u_0.., binder
names erased, mdata dropped. lock = BLAKE3 (falls back to BLAKE2b and says
so) of the UTF-8 canonical string.

Exit 0: printed lock. Exit 2: usage. Exit 3: Lean failed (output shown).
The Lean block is also served through leanbatch (Q-13): snippet() + parse().
"""
import hashlib, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from leanbatch import one
from leanenv import extra_from_argv

PRELUDES = ["std", "erase"]
BLOCK = r'''run_meta do
  let env ← getEnv
  let n : Name := `__DECL__
  let ci ← getConstInfo n
  let k := ci.levelParams.length
  let us := (List.range k).map fun i => Level.param (Name.mkSimple s!"u_{i}")
  let t := eraseBinders (ci.type.instantiateLevelParams ci.levelParams us)
  let fmt ← withOptions (fun o => ((o.setBool `pp.all true).setBool `pp.universes true).setBool `pp.fullNames true) do
    ppExpr t
  emit "__RID__" "LOCKTYPE-BEGIN"
  emit "__RID__" (toString fmt)
  emit "__RID__" "LOCKTYPE-END"
  -- unfold the head of the statement through every definition: a claim whose
  -- type is `True` behind a name is not a claim
  let tw ← withTransparency .all (whnf ci.type)
  emit "__RID__" s!"WHNF-IS-TRUE {tw.isConstOf ``True}"
  -- binders of the statement: hypotheses are explicit Prop binders
  forallTelescope ci.type fun xs _ => do
    for x in xs do
      let d ← x.fvarId!.getDecl
      let isP ← isProp d.type
      let bi := match d.binderInfo with
        | .default => "default" | .implicit => "implicit"
        | .instImplicit => "inst" | .strictImplicit => "strict"
      let tyFmt ← ppExpr d.type
      emit "__RID__" s!"HYP {bi} {isP} {d.userName} :: {(toString tyFmt).replace "\n" " "}"
  let consts := t.getUsedConstants
  for c in consts do
    let m := (env.getModuleFor? c).getD `_local
    emit "__RID__" s!"CONST {c} {m} {if isStd m then "std" else "custom"}"
  match ci with
  | .thmInfo _ => emit "__RID__" "KIND theorem"
  | .defnInfo _ => emit "__RID__" "KIND def"
  | .axiomInfo _ => emit "__RID__" "KIND axiom"
  | .opaqueInfo _ => emit "__RID__" "KIND opaque"
  | _ => emit "__RID__" "KIND other"
'''


def snippet(rid, decl):
    return BLOCK.replace("__RID__", rid).replace("__DECL__", decl)


def parse(text, module, decl):
    """The lock record from a request's output, or None if Lean did not finish."""
    if "LOCKTYPE-END" not in text:
        return None
    canon = text.split("LOCKTYPE-BEGIN\n", 1)[1].split("\nLOCKTYPE-END", 1)[0]
    canon = re.sub(r"\s+", " ", canon).strip()
    try:
        import blake3  # type: ignore
        h = blake3.blake3(canon.encode()).hexdigest(); algo = "blake3"
    except ImportError:
        h = hashlib.blake2b(canon.encode(), digest_size=32).hexdigest(); algo = "blake2b"
    consts = [l.split()[1:] for l in text.splitlines() if l.startswith("CONST ")]
    binders = []
    for l in text.splitlines():
        if l.startswith("HYP "):
            head, ty = l[4:].split(" :: ", 1)
            bi, isp, name = head.split(" ", 2)
            binders.append({"name": name, "binder": bi, "prop": isp == "true", "type": ty})
    kind = [l.split()[1] for l in text.splitlines() if l.startswith("KIND ")][0]
    custom = [{"name": c, "module": m} for c, m, k in consts if k == "custom"]
    return {"decl": decl, "module": module, "kind": kind, "lock": h, "hash": algo,
            "canonical_type": canon, "constants": len(consts), "custom_constants": custom,
            "reduces_to_True": "WHNF-IS-TRUE true" in text,
            "binders": binders,
            "hypotheses": [b for b in binders if b["binder"] == "default" and b["prop"]]}


def main() -> int:
    argv = sys.argv[1:]
    skip = {i + 1 for i, a in enumerate(argv) if a == "--extra-path"}
    args = [a for i, a in enumerate(argv) if not a.startswith("--") and i not in skip]
    if len(args) != 3:
        print(__doc__); return 2
    proj, module, decl = args
    text, b = one(proj, [module], snippet("r", decl), PRELUDES, extra_from_argv(sys.argv))
    res = parse(text, module, decl)
    if res is None:
        sys.stdout.write(text + "\n"); return 3
    if "--json" in sys.argv:
        print(json.dumps(res, indent=1, ensure_ascii=False))
    else:
        h, custom = res["lock"], res["custom_constants"]
        print(f"lock {h} ({res['hash']}) {decl} [{res['kind']}] constants {res['constants']} custom {len(custom)}"
              + ("  TYPE UNFOLDS TO True" if res["reduces_to_True"] else "")
              + f"  binders {len(res['binders'])} hypotheses {len(res['hypotheses'])}")
        for hy in res["hypotheses"]: print(f"  hyp {hy['name']} : {hy['type']}")
        for c in custom: print(f"  custom {c['name']}  ({c['module']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
