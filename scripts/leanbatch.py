"""leanbatch.py — one Lean process per (project, imports) answering many requests (OPEN.yml Q-13).

A Batch collects requests; each is a block of Lean commands (usually one `run_meta`)
whose every output line is printed through `emit "<rid>" s` and so arrives as
`@<rid> line`. The batch writes ONE file (imports, `emit`, the shared preludes the
tools need, then every block), runs `lake env lean` on it once, and splits the
output by rid. Lean error messages carry the file line, so an error inside a block
is attributed to the request whose span contains that line; errors outside every
span (a broken header) are attributed to all. Lean continues past a failing
block, and the file's exit code is nonzero whenever any block failed, so callers
must judge each request by its own markers, never by the exit code.
"""
import os, re, subprocess, tempfile
from leanenv import lean_env

EMIT = ('def emit (rid : String) (s : String) : IO Unit := do\n'
        '  for l in s.splitOn "\\n" do IO.println s!"@{rid} {l}"\n')

STD = ["Init", "Lean", "Std", "Mathlib", "Batteries", "Aesop", "Qq",
       "ProofWidgets", "Plausible", "ImportGraph", "LeanSearchClient"]

# Shared preludes, keyed so two tools asking for the same definitions get one copy.
PRELUDES = {
    "std": ("def stdPrefixes : List Name := [" + ", ".join("`" + s for s in STD) + "]\n"
            "def isStd (m : Name) : Bool := stdPrefixes.any fun p => p.isPrefixOf m\n"),
    "erase": r'''partial def eraseBinders : Expr → Expr
  | .forallE _ t b bi => .forallE `_ (eraseBinders t) (eraseBinders b) bi
  | .lam _ t b bi => .lam `_ (eraseBinders t) (eraseBinders b) bi
  | .letE _ t v b nd => .letE `_ (eraseBinders t) (eraseBinders v) (eraseBinders b) nd
  | .app f a => .app (eraseBinders f) (eraseBinders a)
  | .mdata _ e => eraseBinders e
  | .proj n i e => .proj n i (eraseBinders e)
  | e => e
''',
    "canon": r'''def canon (ci : ConstantInfo) (t : Expr) : MetaM String := do
  let k := ci.levelParams.length
  let us := (List.range k).map fun i => Level.param (Name.mkSimple s!"u_{i}")
  let t := eraseBinders (t.instantiateLevelParams ci.levelParams us)
  let fmt ← withOptions (fun o => ((o.setBool `pp.all true).setBool `pp.universes true).setBool `pp.fullNames true) do
    ppExpr t
  return toString fmt
''',
    "closure": r'''def kindOf : ConstantInfo → String
  | .thmInfo _ => "theorem" | .defnInfo _ => "def" | .axiomInfo _ => "axiom"
  | .opaqueInfo _ => "opaque" | .inductInfo _ => "inductive" | .ctorInfo _ => "ctor"
  | .recInfo _ => "rec" | .quotInfo _ => "quot"
partial def walk (env : Environment) (seen : NameSet) (todo : List Name)
    (out : Array (Name × String × Name)) : Array (Name × String × Name) :=
  match todo with
  | [] => out
  | n :: rest =>
    if seen.contains n then walk env seen rest out else
    let seen := seen.insert n
    match env.find? n with
    | none => walk env seen rest (out.push (n, "missing", `_none))
    | some ci =>
      let m := (env.getModuleFor? n).getD `_local
      if isStd m then walk env seen rest out else
      let k := kindOf ci
      let next := ci.type.getUsedConstants.toList ++
        (match ci with
         | .thmInfo _ => []
         | _ => (ci.value?.map (·.getUsedConstants.toList)).getD [])
      walk env seen (next ++ rest) (out.push (n, k, m))
''',
}
PRELUDE_ORDER = ["std", "erase", "canon", "closure"]   # canon needs erase; walk needs std

ERR = re.compile(r"^(.*?\.lean):(\d+):(\d+): (error|warning|info)")


class Batch:
    def __init__(self, proj, imports, extra_dirs=()):
        self.proj, self.imports, self.extra = proj, tuple(imports), tuple(extra_dirs)
        self.preludes, self.requests = set(), []

    def add(self, rid, block, preludes=()):
        """Queue a block whose output lines go through `emit "<rid>"`."""
        self.preludes.update(preludes)
        self.requests.append((rid, block.rstrip("\n") + "\n"))

    def source(self):
        src = "".join(f"import {m}\n" for m in self.imports) + "open Lean Meta\n" + EMIT
        for k in PRELUDE_ORDER:
            if k in self.preludes:
                src += PRELUDES[k]
        spans = []
        for rid, block in self.requests:
            start = src.count("\n") + 1
            src += block
            spans.append((rid, start, src.count("\n")))
        return src, spans

    def run(self):
        """Run once. Returns {rid: text}: the request's own lines (de-prefixed) plus any
        Lean error attributed to it as `LEAN-ERROR ...` lines. Also sets self.raw."""
        src, spans = self.source()
        with tempfile.NamedTemporaryFile("w", suffix=".lean", dir=self.proj, delete=False) as f:
            f.write(src); path = f.name
        try:
            r = subprocess.run(["lean", path], cwd=self.proj, env=lean_env(self.proj, self.extra),
                               capture_output=True, text=True)
        finally:
            os.unlink(path)
        self.raw, self.rc = r.stdout + r.stderr, r.returncode
        out = {rid: [] for rid, _ in self.requests}
        owner, cur = {}, None
        for rid, a, b in spans:
            for ln in range(a, b + 1):
                owner[ln] = rid
        for line in self.raw.splitlines():
            if line.startswith("@"):
                rid, _, rest = line[1:].partition(" ")
                if rid in out:
                    out[rid].append(rest); cur = None
                continue
            m = ERR.match(line)
            if m:
                cur = owner.get(int(m.group(2)))
                msg = line.replace(path, "<batch>")
                if cur is None:      # header/global: every request is affected
                    for rid in out:
                        out[rid].append("LEAN-ERROR " + msg)
                elif m.group(4) == "error":
                    out[cur].append("LEAN-ERROR " + msg)
                continue
            if cur is not None and line.startswith(" "):   # continuation of the last message
                out[cur].append("LEAN-ERROR " + line)
        return {rid: "\n".join(lines) for rid, lines in out.items()}


def one(proj, imports, block, preludes=(), extra_dirs=()):
    """Run a single request (the tools' CLI path). Returns (text, batch)."""
    b = Batch(proj, imports, extra_dirs)
    b.add("r", block, preludes)
    return b.run()["r"], b
