#!/usr/bin/env python3
"""registry_import.py [--no-ket] [--check]

  --check   recompute and DIFF against claims/millennium/*.yml and
            millennium/RESULTS.json; write nothing; exit 2 on any difference.

Imports the Millennium registry (millennium/PIN.yml) as claims: runs the same
gates as calibrate.evaluate on each `clay_prize_*` declaration at the
registry's own pin (own Lake project, own lean4checker build), writes
claims/millennium/<slug>.yml with the COMPUTED status and
millennium/RESULTS.json. Expected on import: every declaration `stated`
(bodies are sorry), custom constants listed, none anchored yet. Exit 0 iff
every declaration got a lock (a status of any kind); exit 1 if any lock
failed, which means the pin or the build is wrong, not the mathematics.
"""
import json, os, sys, yaml
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import calibrate as C

ROOT = C.ROOT
MILL = os.path.join(ROOT, "millennium")
REG = os.path.join(MILL, "registry")
CHECKER = os.path.join(MILL, "lean4checker", ".lake", "build", "bin", "lean4checker")


def module_of(decl):
    """Find the registry module declaring `decl` by grepping the source (the
    Registry.lean table names declarations, not modules)."""
    short = decl.rsplit(".", 1)[1]
    import subprocess
    r = subprocess.run(["grep", "-rl", "-E", rf"^(theorem|def) {short}\b", os.path.join(REG, "Problems")],
                       capture_output=True, text=True)
    files = [f for f in r.stdout.split() if f]
    if len(files) != 1:
        raise SystemExit(f"{decl}: expected one declaring file, found {files}")
    rel = os.path.relpath(files[0], REG)[:-5]
    return rel.replace(os.sep, ".")


def main() -> int:
    bad = [a for a in sys.argv[1:] if a not in ("--no-ket", "--check")]
    if bad:
        print(f"registry_import.py: unknown argument {bad[0]!r}\n" + __doc__); sys.exit(2)
    C.preflight(REG, CHECKER)
    t0 = C.time.time()
    pin = yaml.safe_load(open(os.path.join(MILL, "PIN.yml")))
    os.makedirs(os.path.join(ROOT, "claims", "millennium"), exist_ok=True)
    results, ok = [], True
    anchors = {k: (REG, v[0], v[1]) for k, v in (pin.get("anchors") or {}).items()}
    cs = []
    for decl in pin["declarations"]:
        slug = decl.rsplit(".", 1)[1].replace("clay_prize_", "")
        module = module_of(decl)
        cs.append(dict(id=f"M-{slug}", decl=decl, module=module, proj=REG, mutants=[],
                       checker_module=module, anchors=anchors, slug=slug))
    for c, rec in zip(cs, C.run_controls(cs, checker=CHECKER)):
        slug = c["slug"]
        got_lock = "lock" in rec
        ok &= got_lock
        results.append(rec)
        print(f"{rec['id']:28s} computed {rec['status']:11s} proof {rec.get('proof_verdict')}  custom {len(rec.get('custom_constants', []))}"
              f"  {'; '.join(rec['reasons'])[:100]}")
        claim = {"id": rec["id"], "registry": pin["source"], "pin": {k: pin[k] for k in ("rev", "lean", "mathlib", "physlib")},
                 "demonstrandum": rec["demonstrandum"], "lock": rec.get("lock"),
                 "offered": rec["offered"], "proof_verdict": rec.get("proof_verdict"),
                 "status": rec["status"],
                 "descriptors": {k: rec.get(k) for k in ("hypotheses", "custom_constants", "grounded",
                                                          "anchored", "reduces_to_True", "closure") if k in rec},
                 "reasons": rec["reasons"], "evidence": rec["evidence"]}
        C.emit(os.path.join(ROOT, "claims", "millennium", f"{slug}.yml"), claim)
    C.emit(os.path.join(MILL, "RESULTS.json"), {"pin": pin, "claims": results, "all_locked": ok})
    outcome = f"{'OK' if ok else 'LOCK FAILURES'} {len(results)} declarations"
    print("registry import:", outcome + (" (check mode: nothing written)" if C.CHECK else ""))
    rc = 0 if ok else 1
    if C.CHECK:
        rc = max(rc, C.check_report("registry_import"))
    C.record_run("registry_import", outcome + (" clean" if C.CHECK and not C.DIFFS else f" {len(C.DIFFS)} diffs" if C.CHECK else ""), t0,
                 f"{C.STATS['waves']} waves, {C.STATS['lean']} lean processes, {C.STATS['proc']} checker/mutant processes")
    return rc


if __name__ == "__main__":
    sys.exit(main())
