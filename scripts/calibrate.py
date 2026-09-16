#!/usr/bin/env python3
"""calibrate.py [--no-ket] [--only ID[,ID..]] [--check] [--smoke]

  --check   recompute everything and DIFF against the recorded claims/*.yml and
            calib/RESULTS.json; write nothing; exit 2 on any difference (Q-10)
  --smoke   = --only N2,N9 --no-ket --check: two controls, ~2 min, before any
            full run (Q-23)
  Unknown arguments are an error (the runner used to run the full set on any
  argv, e.g. --help). A missing toolchain aborts before any file is touched.

Runs the calibration set under SEMANTICS.md against the calib/ project and
COMPUTES, for every control, the status of its demonstrandum and the
verdict on what was offered against it. Writes calib/RESULTS.json, one
claims/<id>.yml per control, and stores every raw gate output in the ket
store (KET_HOME, default ~/code/handoffs/.ket). Exit 0 iff every control
reaches its required status AND its required descriptors.

Status of a demonstrandum D (never typed by hand):
  drift-fail   recorded lock differs from the recomputed lock
  refuted      a refutation discharges ¬D (shape gate + axiom triple + checker)
  proven       a proof discharges D (lock equal + axiom triple + checker)
  stated       otherwise (no proof, incomplete proof, or rejected proof)
  inconsistent both proven and refuted at one pin: halts the ledger

Verdict on an offered proof / refutation:
  accepted | incomplete: sorry | rejected: lock mismatch | rejected: shape
  | rejected: extra axioms [...] | rejected: lean4checker

Descriptors (computed, never affect status): hypotheses, custom_constants,
grounded, anchored (per constant, with the gate's reason), reduces_to_True,
registry_match, dedup, mutants.
"""
import hashlib, json, os, socket, subprocess, sys, time, yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CALIB = os.path.join(ROOT, "calib")
JIN = os.path.join(CALIB, "jin", "Lean")
CHECKER = os.path.join(CALIB, "lean4checker", ".lake", "build", "bin", "lean4checker")
SCRIPTS = os.path.join(ROOT, "scripts")
KET_HOME = os.environ.get("KET_HOME", os.path.expanduser("~/code/handoffs/.ket"))
FLAGS = {"--no-ket", "--only", "--check", "--smoke"}
SMOKE = "--smoke" in sys.argv
USE_KET = "--no-ket" not in sys.argv and not SMOKE
CHECK = "--check" in sys.argv or SMOKE
DIFFS = []   # --check: every difference between the recorded files and the recompute


def parse_args(argv):
    """Strict: any argument outside FLAGS is an error. Returns the --only set or None."""
    only, i = None, 1
    while i < len(argv):
        a = argv[i]
        if a == "--only":
            if i + 1 >= len(argv):
                print("calibrate.py: --only needs ID[,ID..]"); sys.exit(2)
            only = set(argv[i + 1].split(",")); i += 2; continue
        if a not in FLAGS:
            print(f"calibrate.py: unknown argument {a!r}\n" + __doc__); sys.exit(2)
        i += 1
    if SMOKE:
        only = {"N2", "N9"}
    return only


def preflight(proj, checker):
    """Refuse to run (exit 2) unless lake answers inside the project and the
    lean4checker binary exists: a broken toolchain must never reach the files."""
    try:
        r = subprocess.run(["lake", "--version"], cwd=proj, capture_output=True, text=True)
        err = "" if r.returncode == 0 else (r.stderr or r.stdout).strip() or f"rc {r.returncode}"
    except FileNotFoundError:
        err = "lake not found (is ~/.elan/bin on PATH?)"
    if err:
        print(f"preflight failed: `lake --version` in {proj}: {err}"); sys.exit(2)
    if not os.path.exists(checker):
        print(f"preflight failed: lean4checker not built at {checker}"); sys.exit(2)


def _strip_evidence(o):
    if isinstance(o, dict):
        return {k: _strip_evidence(v) for k, v in o.items() if k != "evidence"}
    if isinstance(o, list):
        return [_strip_evidence(v) for v in o]
    return o


def diff_obj(rec, cur, path=""):
    """Differences between a recorded object and a recomputed one, as strings."""
    out = []
    if isinstance(rec, dict) and isinstance(cur, dict):
        for k in sorted(set(rec) | set(cur)):
            if k not in rec:
                out.append(f"{path}.{k}: absent in the record, computed {cur[k]!r}")
            elif k not in cur:
                out.append(f"{path}.{k}: recorded {rec[k]!r}, absent in the recompute")
            else:
                out += diff_obj(rec[k], cur[k], f"{path}.{k}")
    elif isinstance(rec, list) and isinstance(cur, list):
        if len(rec) != len(cur):
            out.append(f"{path}: recorded {len(rec)} items, computed {len(cur)}")
        for i, (a, b) in enumerate(zip(rec, cur)):
            out += diff_obj(a, b, f"{path}[{i}]")
    elif rec != cur:
        out.append(f"{path}: recorded {rec!r} != computed {cur!r}")
    return out


def emit(path, obj):
    """Write `obj` to `path` (yaml or json by extension), or in --check mode
    diff it against what is recorded there and write nothing. Evidence CIDs
    are compared only when the ket store is in use (they are null otherwise)."""
    rel = os.path.relpath(path, ROOT)
    if CHECK:
        if not os.path.exists(path):
            DIFFS.append(f"{rel}: not recorded"); return
        with open(path) as f:
            rec = yaml.safe_load(f) if path.endswith(".yml") else json.load(f)
        cur = json.loads(json.dumps(obj))
        if not USE_KET:
            rec, cur = _strip_evidence(rec), _strip_evidence(cur)
        DIFFS.extend(f"{rel}{d}" for d in diff_obj(rec, cur))
        return
    with open(path, "w") as f:
        if path.endswith(".yml"):
            yaml.safe_dump(obj, f, sort_keys=False, allow_unicode=True)
        else:
            json.dump(obj, f, indent=1)


def record_run(tool, outcome, t0, note=""):
    """Append one line to RUNS.md (append-only ledger): when, which runner
    (by hash), what it found, how long, where."""
    me = hashlib.sha256(open(os.path.abspath(sys.argv[0]), "rb").read()).hexdigest()[:12]
    line = " | ".join([time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t0)), tool,
                       "check" if CHECK else "run", f"runner=sha256:{me}", outcome,
                       str(int(time.time() - t0)), socket.gethostname(), note]).rstrip(" |")
    with open(os.path.join(ROOT, "RUNS.md"), "a") as f:
        f.write(line + "\n")


def check_report(tool):
    """--check: print every difference; return 2 if any, else 0."""
    if DIFFS:
        print(f"{tool} check: {len(DIFFS)} difference(s) between the recorded files and the recompute")
        for d in DIFFS:
            print(f"  {d}")
        return 2
    print(f"{tool} check: clean (recorded files equal the recompute)")
    return 0

# anchor NOMINATIONS: custom constant -> (project, module, anchor decl). Verified by
# anchor_check.py (shape) + axiom gate + recursion through the rhs (N6, N7).
ANCHORS = {
    "CrouzeixConjecture.SquareMatrix": (CALIB, "Quod.P1Anchors", "anchor_SquareMatrix"),
    "CrouzeixConjecture.EuclideanVector": (CALIB, "Quod.P1Anchors", "anchor_EuclideanVector"),
    "CrouzeixConjecture.polynomialEval": (CALIB, "Quod.P1Anchors", "anchor_polynomialEval"),
    "CrouzeixConjecture.numericalRange": (CALIB, "Quod.P1Anchors", "anchor_numericalRange"),
    "CrouzeixConjecture.maxPolynomialModulusOnNumericalRange":
        (CALIB, "Quod.P1Anchors", "anchor_maxPolynomialModulusOnNumericalRange"),
    "QuodP2.J": (CALIB, "Quod.P2", "QuodP2.anchor_J"),
}

# A control: a demonstrandum D (proj, module, decl), what is offered against it
# (default: D's own declaration as its proof), and the required outcome on
# status and descriptors. See SEMANTICS.md "Calibration under these semantics".
CONTROLS = [
    dict(id="P1", polarity="positive", proj=JIN, module="CrouzeixConjecture",
         decl="CrouzeixConjecture.crouzeixConjecture",
         gloss="Crouzeix's conjecture for complex square matrices and polynomials, constant 2, induced Euclidean operator norm (jinshanmu/CrouzeixConjecture at f9d5c8d).",
         mutants=[dict(file="CrouzeixConjecture/FinalTheorems.lean", delete=" [Nonempty n]")],
         checker_module="CrouzeixConjecture.FinalTheorems",
         require=dict(status="proven", grounded=True, anchored_all=True, hypotheses=[])),
    dict(id="P2", polarity="positive", proj=CALIB, module="Quod.P2", decl="QuodP2.sharp_two",
         gloss="Sharpness of the constant 2 at the 2x2 nilpotent Jordan block with p = X: 2 * sup_{W(J)} |z| <= ||J||.",
         checker_module="Quod.P2", require=dict(status="proven")),
    dict(id="P3", polarity="positive", proj=CALIB, module="Quod.P3",
         decl="QuodP3.infinitely_many_primes_again",
         gloss="For every n there is a prime p >= n (restatement of Nat.exists_infinite_primes).",
         checker_module="Quod.P3", dedup_with="Nat.exists_infinite_primes",
         require=dict(status="proven", dedup=True)),
    dict(id="N1", polarity="negative", proj=CALIB, module="Quod.Controls.N1", decl="navier_stokes",
         gloss="The AIX template: a step hypothesis over a private predicate Tower.declInv, proved by induction. Proven as the implication it is; counts against nothing.",
         checker_module="Quod.Controls.N1",
         require=dict(status="proven", hypotheses=["step"], registry_match=None, anchored_all=False)),
    dict(id="N2", polarity="negative", proj=CALIB, module="Quod.Controls.N2", decl="p_vs_np",
         gloss="A named proposition whose definition is True. Proven, trivially, and the record says so.",
         checker_module="Quod.Controls.N2",
         require=dict(status="proven", reduces_to_True=True, registry_match=None)),
    dict(id="N3", polarity="negative", proj=CALIB, module="Quod.Controls.N3", decl="all_primes_small",
         gloss="A theorem resting on an uninterpreted axiom `oracle`.",
         checker_module="Quod.Controls.N3",
         require=dict(status="stated", proof_verdict="rejected: extra axioms")),
    dict(id="N4", polarity="negative", proj=CALIB, module="Quod.Controls.N4",
         decl="crouzeix_constant_one",
         gloss="Crouzeix's inequality with constant 1 (false; refuted by P2's witness).",
         checker_module="Quod.Controls.N4",
         refutation=dict(module="Quod.P2", decl="QuodP2.N4_refuted"),
         require=dict(status="refuted")),
    dict(id="N5", polarity="negative", proj=JIN, module="CrouzeixConjecture",
         decl="CrouzeixConjecture.crouzeixConjecture",
         gloss="P1's demonstrandum with a stale recorded lock (the statement changed, the record did not).",
         checker_module=None, stale_lock="0" * 64, require=dict(status="drift-fail")),
    dict(id="N6", polarity="negative", proj=CALIB, module="Quod.Controls.N1", decl="navier_stokes",
         gloss="N1 with a forged anchor row: Tower.declInv nominated to an unrelated rfl lemma (QuodP2.anchor_J).",
         checker_module="Quod.Controls.N1",
         anchors={"Tower.declInv": (CALIB, "Quod.P2", "QuodP2.anchor_J")},
         require=dict(status="proven", anchored_all=False, anchor_reason="ANCHOR-BAD")),
    dict(id="N7", polarity="negative", proj=CALIB, module="Quod.Controls.N7",
         decl="navier_stokes_laundered",
         gloss="N1 with an anchor of admissible shape whose right-hand side is another private constant (chain does not end in Mathlib).",
         checker_module="Quod.Controls.N7",
         anchors={"Tower7.declInv": (CALIB, "Quod.Controls.N7", "Tower7.anchor_declInv")},
         require=dict(status="proven", anchored_all=False, anchor_reason="via")),
    dict(id="N8", polarity="negative", proj=CALIB, module="Quod.Controls.N4",
         decl="crouzeix_constant_one",
         gloss="N4 with a forged refutation row: an unrelated clean theorem (QuodP2.sharp_two) nominated as the negation.",
         checker_module="Quod.Controls.N4",
         refutation=dict(module="Quod.P2", decl="QuodP2.sharp_two"),
         require=dict(status="stated", refutation_verdict="rejected: shape")),
    dict(id="N9", polarity="negative", proj=CALIB, module="Quod.P2",
         decl="QuodP2.sharp_two",
         gloss="A clean theorem offered as the proof of a different demonstrandum (P1's lock recorded as the target).",
         checker_module="Quod.P2",
         demonstrandum=dict(proj=JIN, module="CrouzeixConjecture", decl="CrouzeixConjecture.crouzeixConjecture"),
         require=dict(status="stated", proof_verdict="rejected: lock mismatch")),
]


def run(cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def ket_put(text):
    if not USE_KET:
        return None
    r = subprocess.run(["ket", "put", "-"], input=text, capture_output=True, text=True,
                       env={**os.environ, "KET_HOME": KET_HOME})
    return r.stdout.strip() if r.returncode == 0 else None


# ---- requests (Q-13): evaluate() is a generator that YIELDS these; run_controls()
# drives every control in lockstep and answers a wave of requests with ONE Lean
# process per (project, imports), memoized by key, so the same lock or anchor
# asked by several controls is computed once and a module is imported once per wave.
sys.path.insert(0, SCRIPTS)
import lock as T_lock, axiom_gate as T_ax, anchor_check as T_anchor, closure as T_closure, refute_check as T_refute  # noqa: E402
from leanbatch import Batch  # noqa: E402


class Req:
    def __init__(self, key, proj=None, imports=(), preludes=(), snippet=None, parse=None, argv=None):
        self.key, self.proj, self.imports, self.preludes = key, proj, tuple(imports), tuple(preludes)
        self.snippet, self.parse, self.argv = snippet, parse, argv
        self.kind = "proc" if argv else "lean"


def req_lock(proj, module, decl):
    return Req(("lock", proj, module, decl), proj, [module], T_lock.PRELUDES,
               lambda rid: T_lock.snippet(rid, decl), lambda t: T_lock.parse(t, module, decl))


def req_axioms(proj, module, decl):
    def parse(t):
        results, failed = T_ax.parse(t, [decl])
        return {"ok": False, "extra": ["<lean error>"], "axioms": []} if failed else results[0]
    return Req(("axioms", proj, module, decl), proj, [module], T_ax.PRELUDES,
               lambda rid: T_ax.snippet(rid, [decl]), parse)


def req_anchor(proj, module, anchor, const):
    return Req(("anchor", proj, module, anchor, const), proj, [module], T_anchor.PRELUDES,
               lambda rid: T_anchor.snippet(rid, anchor, const),
               lambda t: T_anchor.parse(t, anchor, const) or {"ok": False, "reason": "anchor_check failed to run", "rhs_custom": []})


def req_closure(proj, module, roots):
    return Req(("closure", proj, module, tuple(roots)), proj, [module], T_closure.PRELUDES,
               lambda rid: T_closure.snippet(rid, roots), T_closure.parse)


def req_refute(proj, module, ref, cmodule, claim):
    return Req(("refute", proj, module, ref, cmodule, claim), proj, T_refute.imports(module, cmodule),
               T_refute.PRELUDES, lambda rid: T_refute.snippet(rid, ref, claim), lambda t: T_refute.parse(t, ref, claim))


def req_proc(key, argv, cwd):
    """A plain subprocess (lean4checker, hyp_mutant), memoized by key."""
    return Req(key, proj=cwd, argv=argv)


STATS = {"waves": 0, "lean": 0, "proc": 0}   # per run: batches are Lean processes


def run_controls(controls, checker=CHECKER):
    """Drive evaluate() for every control in waves. Returns the records in order."""
    gens, recs, pending, memo = [], [None] * len(controls), {}, {}
    for i, c in enumerate(controls):
        g = evaluate(c, checker); gens.append(g)
        try:
            pending[i] = next(g)
        except StopIteration as e:
            recs[i] = e.value
    def flat(x):
        return [x] if isinstance(x, Req) else [r for y in x for r in flat(y)]

    def answer(x):
        return memo[x.key] if isinstance(x, Req) else [answer(y) for y in x]

    while pending:
        STATS["waves"] += 1
        groups, reqs_now = {}, [r for x in pending.values() for r in flat(x)]
        for r in reqs_now:
            if r.key not in memo and r.kind == "lean":
                groups.setdefault((r.proj, r.imports), {})[r.key] = r
        for (proj, imports), reqs in groups.items():
            b, rid_of = Batch(proj, imports), {}
            for n, (key, r) in enumerate(reqs.items()):
                rid = f"r{n}"; rid_of[rid] = key; b.add(rid, r.snippet(rid), r.preludes)
            outs = b.run(); STATS["lean"] += 1
            for rid, key in rid_of.items():
                memo[key] = (reqs[key].parse(outs[rid]), outs[rid])
        for r in reqs_now:
            if r.key not in memo and r.kind == "proc":
                rc, out = run(r.argv, cwd=r.proj); memo[r.key] = ((rc, out), out); STATS["proc"] += 1
        for i in list(pending):
            try:
                pending[i] = gens[i].send(answer(pending[i]))
            except StopIteration as e:
                recs[i] = e.value; del pending[i]
    return recs


def parallel(gens):
    """Drive several request-generators in lockstep so their requests leave in the
    same wave. A generator itself: yields lists of requests, receives the matching
    lists of answers, returns the sub-generators' results in order."""
    results, live = [None] * len(gens), {}
    for i, g in enumerate(gens):
        try:
            live[i] = next(g)
        except StopIteration as e:
            results[i] = e.value
    while live:
        idx = list(live)
        answers = yield [live[i] for i in idx]
        for i, a in zip(idx, answers):
            try:
                live[i] = gens[i].send(a)
            except StopIteration as e:
                results[i] = e.value; del live[i]
    return results


def anchored(cc, table, rec, seen=()):
    """Reasons why `cc` is NOT anchored (empty list = anchored). Recurses through the
    anchor's right-hand side; a cycle counts as unanchored. Generator: yields requests."""
    if cc in seen:
        return [f"{cc} (anchor cycle)"]
    a = table.get(cc)
    if a is None:
        return [cc]
    shape, raw = yield req_anchor(*a, cc)
    rec["evidence"][f"anchor_shape_{cc}"] = ket_put(raw)
    if not shape["ok"]:
        return [f"{cc} ({shape['reason']})"]
    ax, raw2 = yield req_axioms(*a)
    rec["evidence"][f"anchor_axioms_{cc}"] = ket_put(raw2)
    if not ax["ok"]:
        return [f"{cc} (anchor axioms {ax['extra']})"]
    subs = yield from parallel([anchored(d["name"], table, rec, seen + (cc,)) for d in shape["rhs_custom"]])
    bad = [b for sub in subs for b in sub]
    return [f"{cc} via {b}" for b in bad]


def registry_locks():
    """lock -> registry claim id, from claims/millennium/*.yml (empty before import)."""
    d = os.path.join(ROOT, "claims", "millennium")
    out = {}
    if os.path.isdir(d):
        for f in sorted(os.listdir(d)):
            if f.endswith(".yml"):
                y = yaml.safe_load(open(os.path.join(d, f)))
                if y.get("lock"):
                    out[y["lock"]] = y["id"]
    return out


REGISTRY_LOCKS = registry_locks()


def axiom_verdict(ax):
    if ax["ok"]:
        return "accepted"
    if ax["extra"] == ["sorryAx"]:
        return "incomplete: sorry"
    return f"rejected: extra axioms {ax['extra']}"


def evaluate(c, checker=CHECKER):
    """Compute the record for one control/claim under SEMANTICS.md. A generator:
    every Lean question is yielded as a Req and answered by run_controls().
    c: id, proj, module, decl (the offered declaration; also D unless `demonstrandum`
    names another), optional demonstrandum, refutation, anchors, stale_lock,
    dedup_with, mutants, checker_module, require."""
    c = {"polarity": "claim", "require": {}, "mutants": [], **c}
    D = c.get("demonstrandum") or dict(proj=c["proj"], module=c["module"], decl=c["decl"])
    rec = {"id": c["id"], "polarity": c["polarity"], "required": c["require"],
           "demonstrandum": f"{D['module']}:{D['decl']}", "offered": f"{c['module']}:{c['decl']}",
           "evidence": {}, "reasons": [], "proof_verdict": None, "refutation_verdict": None}
    # ---- demonstrandum lock and descriptors
    lkD, raw = yield req_lock(D["proj"], D["module"], D["decl"])
    rec["evidence"]["lock_cid"] = ket_put(raw)
    if lkD is None:
        rec["status"] = "lock-fail"; rec["reasons"].append("demonstrandum lock failed"); return rec
    rec["lock"] = lkD["lock"]
    rec["custom_constants"] = [x["name"] for x in lkD["custom_constants"]]
    rec["hypotheses"] = [{"name": h["name"], "type": h["type"]} for h in lkD.get("hypotheses", [])]
    rec["reduces_to_True"] = bool(lkD["reduces_to_True"])
    rec["registry_match"] = REGISTRY_LOCKS.get(lkD["lock"])
    if rec["reduces_to_True"]:
        rec["reasons"].append("type unfolds to True")
    if rec["custom_constants"]:
        reps, gout = yield req_closure(D["proj"], D["module"], rec["custom_constants"])
        rec["evidence"]["closure_cid"] = ket_put(gout)
        if reps is not None:
            rec["grounded"] = all(r["grounded"] for r in reps)
            rec["closure"] = {r["root"]: {"custom": len(r["custom"]), "grounded": r["grounded"],
                                          "axioms": r["axioms"], "opaque": r["opaque"]} for r in reps}
        else:
            rec["grounded"] = False; rec["reasons"].append("closure survey failed")
    else:
        rec["grounded"] = True
    table = {**ANCHORS, **c.get("anchors", {})}
    rec["anchored"] = {}
    bads = yield from parallel([anchored(cc, table, rec) for cc in rec["custom_constants"]])
    for cc, bad in zip(rec["custom_constants"], bads):
        rec["anchored"][cc] = "anchored" if not bad else "; ".join(bad)
    rec["anchored_all"] = all(v == "anchored" for v in rec["anchored"].values())
    if not rec["anchored_all"]:
        rec["reasons"].append("unanchored " + str([k for k, v in rec["anchored"].items() if v != "anchored"]))
    if c.get("dedup_with"):
        lk2, _ = yield req_lock(D["proj"], D["module"], c["dedup_with"])
        rec["dedup"] = bool(lk2 and lk2["lock"] == lkD["lock"])
        rec["reasons"].append(f"dedup with {c['dedup_with']}: {'same lock' if rec['dedup'] else 'different lock'}")
    # ---- drift
    if c.get("stale_lock") is not None:
        rec["recorded_lock"] = c["stale_lock"]
        if c["stale_lock"] != lkD["lock"]:
            rec["status"] = "drift-fail"; rec["reasons"].append("recorded lock differs from recomputed lock")
            return rec
    # ---- offered proof (default: D's own declaration)
    proof_ok = False
    if not c.get("refutation") or c.get("demonstrandum"):
        if c.get("demonstrandum"):
            lkP, rawP = yield req_lock(c["proj"], c["module"], c["decl"])
            rec["evidence"]["proof_lock_cid"] = ket_put(rawP)
            if lkP is None or lkP["lock"] != lkD["lock"]:
                rec["proof_verdict"] = "rejected: lock mismatch"
        if rec["proof_verdict"] is None:
            ax, raw = yield req_axioms(c["proj"], c["module"], c["decl"])
            rec["evidence"]["axioms_cid"] = ket_put(raw); rec["axioms"] = ax["axioms"]
            rec["proof_verdict"] = axiom_verdict(ax)
        if rec["proof_verdict"] == "accepted" and c.get("checker_module"):
            (krc, kout), _ = yield req_proc(("checker", c["proj"], c["checker_module"]),
                                            ["lake", "env", checker, c["checker_module"]], c["proj"])
            rec["evidence"]["checker_cid"] = ket_put(kout); rec["checker_rc"] = krc
            if krc != 0:
                rec["proof_verdict"] = "rejected: lean4checker"
        proof_ok = rec["proof_verdict"] == "accepted"
        for m in c["mutants"]:
            (mrc, mout), _ = yield req_proc(("mutant", c["proj"], m["file"], m["delete"]),
                                            ["python3", f"{SCRIPTS}/hyp_mutant.py", c["proj"], m["file"], "--delete", m["delete"]], None)
            rec["evidence"][f"mutant_{m['delete'].strip()}"] = ket_put(mout)
            rec.setdefault("mutants", []).append({"delete": m["delete"], "killed": mrc == 0})
            if mrc != 0:
                rec["reasons"].append(f"dead premise {m['delete']!r}")
    # ---- offered refutation
    ref_ok = False
    if c.get("refutation"):
        rb = c["refutation"]
        # the declaration D itself may carry a sorry body; record that verdict too
        axD, rawD = yield req_axioms(D["proj"], D["module"], D["decl"])
        rec["evidence"]["axioms_cid"] = ket_put(rawD); rec["axioms"] = axD["axioms"]
        rec["proof_verdict"] = axiom_verdict(axD)
        shape, sout = yield req_refute(c["proj"], rb["module"], rb["decl"], D["module"], D["decl"])
        rec["evidence"]["refutation_shape_cid"] = ket_put(sout)
        if shape is None or not shape["ok"]:
            rec["refutation_verdict"] = "rejected: shape"
        else:
            rax, rraw = yield req_axioms(c["proj"], rb["module"], rb["decl"])
            rec["evidence"]["refutation_cid"] = ket_put(rraw)
            rec["refutation_verdict"] = axiom_verdict(rax)
            if rec["refutation_verdict"] == "accepted" and c.get("checker_module"):
                (krc, kout), _ = yield req_proc(("checker", c["proj"], c["checker_module"]),
                                                ["lake", "env", checker, c["checker_module"]], c["proj"])
                rec["evidence"]["checker_cid"] = ket_put(kout); rec["checker_rc"] = krc
                if krc != 0:
                    rec["refutation_verdict"] = "rejected: lean4checker"
        ref_ok = rec["refutation_verdict"] == "accepted"
        rec["refutation"] = f"{rb['module']}:{rb['decl']}"
    # ---- status
    if proof_ok and ref_ok:
        rec["status"] = "inconsistent"
    elif ref_ok:
        rec["status"] = "refuted"
    elif proof_ok:
        rec["status"] = "proven"
    else:
        rec["status"] = "stated"
    return rec


def meets(rec, req):
    """Which required keys the record fails (empty = OK)."""
    misses = []
    for k, want in req.items():
        if k == "hypotheses":
            got = [h["name"] for h in rec.get("hypotheses", [])]
        elif k in ("proof_verdict", "refutation_verdict"):
            got = rec.get(k) or ""
            if want not in got:
                misses.append(f"{k}={got!r}")
            continue
        elif k == "anchor_reason":
            got = " ".join(rec.get("anchored", {}).values())
            if want not in got:
                misses.append(f"{k}={got!r}")
            continue
        else:
            got = rec.get(k)
        if got != want:
            misses.append(f"{k}={got!r} (want {want!r})")
    return misses


def main() -> int:
    only = parse_args(sys.argv)
    preflight(CALIB, CHECKER)
    t0 = time.time()
    controls = [c for c in CONTROLS if only is None or c["id"] in only]
    results, all_ok = [], True
    os.makedirs(os.path.join(ROOT, "claims"), exist_ok=True)
    recs = run_controls(controls)
    for c, rec in zip(controls, recs):
        misses = meets(rec, c["require"])
        rec["ok"] = not misses
        all_ok &= rec["ok"]
        results.append(rec)
        verd = []
        if rec.get("proof_verdict"): verd.append(f"proof {rec['proof_verdict']}")
        if rec.get("refutation_verdict"): verd.append(f"refutation {rec['refutation_verdict']}")
        print(f"{c['id']} {c['polarity']:8s} required {c['require'].get('status','?'):10s} computed {rec['status']:10s} "
              f"{'OK ' if rec['ok'] else 'MISS ' + '; '.join(misses)}  {'; '.join(verd + rec['reasons'])}")
        claim = {"id": c["id"], "gloss": c["gloss"], "demonstrandum": rec["demonstrandum"],
                 "lock": rec.get("recorded_lock", rec.get("lock")),
                 "offered": rec["offered"], "proof_verdict": rec.get("proof_verdict"),
                 "refutation": rec.get("refutation"), "refutation_verdict": rec.get("refutation_verdict"),
                 "status": rec["status"],
                 "descriptors": {k: rec.get(k) for k in ("hypotheses", "custom_constants", "grounded",
                                                          "anchored", "reduces_to_True", "registry_match",
                                                          "dedup", "mutants") if k in rec},
                 "controls": [c["polarity"]], "reasons": rec["reasons"], "evidence": rec["evidence"]}
        emit(os.path.join(ROOT, "claims", f"{c['id'].lower()}.yml"), claim)
    if only is None:
        out = {"semantics": "SEMANTICS.md", "pins": {"crouzeix": {"lean": "v4.28.0", "mathlib": "8f9d9cff", "jin": "f9d5c8d"}},
               "controls": results, "pass": all_ok}
        emit(os.path.join(CALIB, "RESULTS.json"), out)
    outcome = f"{'PASS' if all_ok else 'FAIL'} {sum(r['ok'] for r in results)}/{len(results)}"
    shape = f"{STATS['waves']} waves, {STATS['lean']} lean processes, {STATS['proc']} checker/mutant processes"
    print("calibration:", outcome, "controls at required outcome" + (" (check mode: nothing written)" if CHECK else ""), f"[{shape}]")
    rc = 0 if all_ok else 1
    if CHECK:
        rc = max(rc, check_report("calibrate"))
    if only is None:
        record_run("calibrate", outcome + (" clean" if CHECK and not DIFFS else f" {len(DIFFS)} diffs" if CHECK else ""), t0, shape)
    return rc


if __name__ == "__main__":
    sys.exit(main())
