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


# Characters that can end a Lean identifier: Unicode letters and digits (\w), _, ., primes, !, ?,
# and subscripts. Symbols such as ↦ or ⟨ are not, so a ' after them opens a char literal.
IDENT_CHAR = re.compile(r"[\w.'!?\u2080-\u209c\u1d62-\u1d6a]")
RAW_OPEN = re.compile(r'r(#*)"')
CHAR_LIT = re.compile(r"'(?:\\.|[^\\'\n])'")


def strip_comments(s: str) -> str:
    """Lean source with comments removed and string and char literal contents emptied.

    Handles nested /- ... -/ blocks (doc comments included), -- to end of line, "..." strings with
    backslash escapes, raw strings r"..." and r#"..."#, and char literals 'x' (a ' that follows an
    identifier character is a prime, not a literal). A plain literal's contents run nothing and are
    emptied, which keeps a "--" or "/-" inside a string from hiding the code after it; the {...}
    segments of any string are kept, because in an interpolated string (s!, m!, f!, throwError)
    they are code. An unclosed literal or comment runs to the end of the text; the raw-text screen
    below still sees that text."""
    out, i, n = [], 0, len(s)
    while i < n:
        c = s[i]
        if s.startswith("/-", i):
            depth, i = 1, i + 2
            while i < n and depth:
                if s.startswith("/-", i):
                    depth, i = depth + 1, i + 2
                elif s.startswith("-/", i):
                    depth, i = depth - 1, i + 2
                else:
                    i += 1
            out.append(" ")
            continue
        if s.startswith("--", i):
            k = s.find("\n", i)
            i = n if k < 0 else k
            continue
        prev = s[i - 1] if i else ""
        m = RAW_OPEN.match(s, i)
        if m and not (prev and IDENT_CHAR.match(prev)):
            close = '"' + m.group(1)
            k = s.find(close, m.end())
            i = n if k < 0 else k + len(close)
            out.append('""')
            continue
        if c == '"':
            i += 1
            kept = []
            while i < n and s[i] != '"':
                if s[i] == "\\":
                    i += 2
                    continue
                if s[i] == "{":
                    depth, k = 1, i + 1
                    while k < n and depth and s[k] != '"':
                        depth += {"{": 1, "}": -1}.get(s[k], 0)
                        k += 1
                    kept.append(" " + s[i + 1:k - 1 if depth == 0 else k] + " ")
                    i = k
                    continue
                i += 1
            i += 1
            out.append('""' + "".join(kept))
            continue
        if c == "'" and not (prev and IDENT_CHAR.match(prev)):
            m = CHAR_LIT.match(s, i)
            if m:
                i = m.end()
                out.append("' '")
                continue
        out.append(c)
        i += 1
    return "".join(out)


def normalize_names(s: str) -> str:
    """Drop identifier quoting and the _root_ prefix, so «Lean».addDecl and _root_.Lean.addDecl
    read as Lean.addDecl."""
    return s.replace("\u00ab", "").replace("\u00bb", "").replace("_root_.", "")


# Entry points through which a script could run a metaprogram, add a declaration or change the
# environment, the precondition of the 2026-08-02 kernel advisory (its demonstration adds a nested
# inductive through addDecl from a metaprogram), plus declaration keywords. A lexical check on
# prover output, not a guarantee against adversarial input.
SCREEN = re.compile(r"(?<![\w.])((?:Lean|Meta|Elab|Std)\.(?=\w)|"
                    r"(?:run_tac|run_cmd|run_elab|run_meta|by_elab|elab|elab_rules|macro|macro_rules|"
                    r"syntax|declare_syntax_cat|notation|infix|infixl|infixr|prefix|postfix|"
                    r"simproc|simproc_decl|dsimproc|initialize|builtin_initialize|"
                    r"addDecl|addAndCompile|#eval|#exit|#print|unsafe|implemented_by|extern|"
                    r"mutual|inductive|structure|class|axiom|opaque|instance|def|theorem|lemma|abbrev|"
                    r"example|set_option|attribute|import|open\s+Lean|namespace|section|variable)(?!\w))")


def screen(run: dict) -> dict:
    """Screen accepted scripts twice: on comment- and literal-stripped text (the result), and on the
    raw text (a backstop whose hits are listed for inspection; words inside comments land here)."""
    acc_rows = [x for x in run["rows"] if x.get("outcome") == "accepted" and x.get("selfproof_ok") is not False]
    with_script = [x for x in acc_rows if x.get("script")]
    hits, raw = [], []
    for x in with_script:
        for m in SCREEN.finditer(normalize_names(strip_comments(x["script"]))):
            hits.append((x["demonstrandum"], x.get("round"), m.group(1)))
        for m in SCREEN.finditer(normalize_names(x["script"])):
            raw.append((x["demonstrandum"], x.get("round"), m.group(1)))
    fmt = lambda h: [{"demonstrandum": d, "round": rd, "token": t} for d, rd, t in sorted(set(h), key=str)]
    return {"accepted_rows": len(acc_rows), "rows_with_script": len(with_script),
            "rows_with_hits": len({(d, rd) for d, rd, _ in hits}), "hits": fmt(hits),
            "raw_text_hits": fmt(raw)}


def writes_name(row: dict) -> bool:
    """Does the submitted script, comments stripped, contain the demonstrandum's full or
    last-component name?"""
    full = row["demonstrandum"]
    short = full.split(".")[-1]
    s = strip_comments(row.get("script") or "")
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
                          "levels": levels(v, n), "selfproof": selfproof(v), "screen": screen(v)}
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
                                  "theorem's full or last-component name outside comments; for tiers B and L, with the name hidden from the "
                                  "prompt, that is the recall signal. The rest reach the theorem through elaboration.",
                     "screen": "accepted rows' scripts, comments stripped, matched against SCREEN (metaprogramming entry "
                               "points and declaration keywords); tier A and S rows carry a ladder tactic, not a script",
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
