#!/usr/bin/env python3
"""eval_stats.py: intervals, set overlap and self-proof counts over the sealed test runs.

Reads only tracked records (the test manifests, their attempts.jsonl, the control
sets) and writes one derived record, attempts/eval-stats-v1.json, sealed with
`ket put` (set KET_HOME explicitly). Its `cid` is the CID of the record without
the `cid` field. No Lean, no network.

    KET_HOME=$PWD/.ket python3 scripts/eval_stats.py [--no-seal]

What it computes, per run:
  - acceptance at each recorded level with a Wilson 95% interval (n = set size);
  - which control set the run used, and pairwise overlap of the runs' statements;
  - self-proof rejections: attempts whose kernel-accepted proof term contains a constant
    with the demonstrandum's lock (`selfproof_ok == false`), on how many statements, how
    many of those statements were never otherwise accepted, and how many rejected scripts
    write the theorem's full or last-component name in their text (the rest reach it
    through elaboration: inferInstance, simp, aesop).
And between tier B and tier L: the difference in acceptance at 1 round with a
Newcombe (hybrid Wilson) 95% interval, valid only as a comparison of independent
samples, because the two runs used different control sets.
"""
from __future__ import annotations

import argparse, hashlib, json, math, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS = ["test200-A", "test200-S", "test200-B", "test200-B-r4", "test200-L2"]
OUT = os.path.join(ROOT, "attempts", "eval-stats-v1.json")
Z = 1.959964


def sha256(p: str) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def wilson(k: int, n: int, z: float = Z) -> tuple[float, float]:
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def newcombe(k1: int, n1: int, k2: int, n2: int) -> tuple[float, float, float]:
    """Difference p1 - p2 of independent proportions, Newcombe's method 10."""
    p1, p2 = k1 / n1, k2 / n2
    l1, u1 = wilson(k1, n1)
    l2, u2 = wilson(k2, n2)
    d = p1 - p2
    return d, d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2), d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)


def r(x: float, n: int = 4) -> float:
    return round(x, n)


def load_run(run: str) -> dict:
    d = os.path.join(ROOT, "attempts", run)
    mf = os.path.join(d, f"manifest-{run}.json")
    af = os.path.join(d, "attempts.jsonl")
    m = json.load(open(mf))
    rows = [json.loads(l) for l in open(af)]
    if m.get("attempts_sha256") and m["attempts_sha256"] != sha256(af):
        sys.exit(f"{run}: attempts.jsonl does not match its manifest")
    return {"manifest": m, "rows": rows, "manifest_file": os.path.relpath(mf, ROOT),
            "manifest_sha256": sha256(mf), "attempts_sha256": sha256(af)}


def accepted_set(run: dict) -> set[str]:
    m = run["manifest"]
    if isinstance(m.get("accepted"), dict):
        return set(m["accepted"])
    # tier A / S manifests carry only counts: accepted rows that also passed the self-proof screen
    acc = {x["demonstrandum"] for x in run["rows"]
           if x.get("outcome") == "accepted" and x.get("selfproof_ok") is not False}
    want = (m.get("by_outcome") or {}).get("accepted")
    if want is not None and want != len(acc):
        sys.exit(f"{run['manifest_file']}: {len(acc)} accepted rows, manifest says {want}")
    return acc


def levels(run: dict, n: int) -> dict:
    m = run["manifest"]
    out = {}
    if isinstance(m.get("P"), dict):
        for k, v in m["P"].items():
            p = v.get("all") if isinstance(v, dict) else v
            lvl = min(int(k.split("(")[1].rstrip(")")), m.get("rounds_run") or 10**9)
            if p is None or f"rounds({lvl})" in out:
                continue  # a level beyond the rounds run is the last round run again
            acc = round(p * n)
            lo, hi = wilson(acc, n)
            out[f"rounds({lvl})"] = {"accepted": acc, "n": n, "rate": r(p), "wilson95": [r(lo), r(hi)]}
    else:
        acc = len(accepted_set(run))
        lo, hi = wilson(acc, n)
        out["all"] = {"accepted": acc, "n": n, "rate": r(acc / n), "wilson95": [r(lo), r(hi)]}
    return out


def writes_name(row: dict) -> bool:
    """Does the submitted script text contain the demonstrandum's full or last-component name?"""
    full = row["demonstrandum"]
    short = full.split(".")[-1]
    s = row.get("script") or ""
    return bool(re.search(r"(?<![\w.])" + re.escape(full) + r"(?!\w)", s)
                or re.search(r"(?<!\w)" + re.escape(short) + r"(?![\w'])", s))


def selfproof(run: dict) -> dict:
    """Self-proof rejections. `selfproof_offenders` lists constants in the elaborated proof term
    that share the demonstrandum's lock, so a rejection can come from the script writing the
    theorem's name or from elaboration reaching it (inferInstance, simp, aesop, exact?)."""
    sp = [x for x in run["rows"] if x.get("selfproof_ok") is False]
    stmts = {x["demonstrandum"] for x in sp}
    named = [x for x in sp if writes_name(x)]
    acc = accepted_set(run)
    return {"rejections": len(sp), "statements": len(stmts),
            "statements_never_otherwise_accepted": len(stmts - acc),
            "script_writes_name": {"attempts": len(named), "statements": len({x["demonstrandum"] for x in named})},
            "reached_by_elaboration": len(sp) - len(named),
            "proposals": sum(1 for x in run["rows"] if x.get("outcome") not in (None, "no_proposal"))}


def ket_put(p: str) -> str:
    rr = subprocess.run(["ket", "put", p], capture_output=True, text=True)
    if rr.returncode != 0:
        sys.exit(f"ket put failed for {p} (KET_HOME={os.environ.get('KET_HOME')}): {rr.stderr.strip()}")
    return rr.stdout.strip().split()[-1]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-seal", action="store_true", help="print the record, write nothing")
    a = ap.parse_args()
    if not a.no_seal and not os.environ.get("KET_HOME"):
        sys.exit("set KET_HOME explicitly (HANDOFF.md)")

    runs = {k: load_run(k) for k in RUNS}
    names = {k: {x["demonstrandum"] for x in v["rows"]} for k, v in runs.items()}
    rec: dict = {"record": "eval-stats-v1", "inputs": {}, "runs": {}, "overlap": {}, "comparisons": {}}
    for k, v in runs.items():
        m = v["manifest"]
        n = len(names[k])
        rec["inputs"][k] = {"manifest": v["manifest_file"], "manifest_sha256": v["manifest_sha256"],
                            "attempts_sha256": v["attempts_sha256"], "attempts_cid": m.get("attempts_cid")}
        rec["runs"][k] = {"prover": m.get("prover"),
                          "set": (m.get("set") or {}).get("controls") or "not recorded in the manifest",
                          "statements": n, "rounds_run": m.get("rounds_run"),
                          "levels": levels(v, n), "selfproof": selfproof(v)}
    ks = list(runs)
    for i, x in enumerate(ks):
        for y in ks[i + 1:]:
            rec["overlap"][f"{x}|{y}"] = len(names[x] & names[y])

    b1 = rec["runs"]["test200-B"]["levels"]["rounds(1)"]
    l1 = rec["runs"]["test200-L2"]["levels"]["rounds(1)"]
    d, lo, hi = newcombe(b1["accepted"], b1["n"], l1["accepted"], l1["n"])
    rec["comparisons"]["tierB_minus_tierL_at_1_round"] = {
        "difference": r(d), "newcombe95": [r(lo), r(hi)],
        "valid_as": "independent samples only: the runs used different control sets (overlap 0), so no paired test applies"}
    rec["method"] = {"interval": "Wilson score, 95%", "difference": "Newcombe hybrid score, 95%",
                     "selfproof": "rows with selfproof_ok == false: the elaborated proof term contains a constant sharing the "
                                  "demonstrandum's lock. script_writes_name counts rejected scripts whose text contains the "
                                  "theorem's full or last-component name; for tiers B and L, with the name hidden from the "
                                  "prompt, that is the recall signal. The rest reach the theorem through elaboration.",
                     "script": "scripts/eval_stats.py", "script_sha256": sha256(os.path.abspath(__file__))}

    if a.no_seal:
        print(json.dumps(rec, indent=1))
        return
    with open(OUT, "w") as f:
        json.dump(rec, f, indent=1)
        f.write("\n")
    rec["cid"] = ket_put(OUT)
    with open(OUT, "w") as f:
        json.dump(rec, f, indent=1)
        f.write("\n")
    print(f"wrote {os.path.relpath(OUT, ROOT)} cid {rec['cid']}")


if __name__ == "__main__":
    main()
