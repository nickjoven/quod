# Handoff: taking over quod on another machine

State as of 2026-09-06 (see `git log` for the commit you are on).

## What this is

A ledger of theorems whose status is computed, never declared. Read in
this order:

1. `SEMANTICS.md` — the rule everything follows: proof requires a
   demonstrandum; `proven` means the demonstrandum's lock is discharged;
   everything else is a descriptor or a verdict on the offered proof.
2. `ARCHITECTURE.md` — layers, locks, gates, the calibration set and the
   three run records of 2026-09-06 (8/8 → 10/10 → 11/11 → 12/12 as the
   gates were tightened).
3. `OPEN.yml` — every known problem, Q-1 to Q-23, with severity and
   status. A known gap that is not in this file is a defect of the ledger.
4. `millennium/PIN.yml` — the registry pin, the seven demonstranda, the
   anchor nominations (Riemann only so far).

## Bootstrap

    git clone <this repo> ~/code/quod && cd ~/code/quod
    pip install pyyaml blake3            # blake3 optional (falls back to blake2b, and says so)
    scripts/bootstrap.sh                 # clones + builds both pins, ~30–60 min, ~20 GB

Everything heavy is gitignored and reproduced by the script from the
pins recorded in it. The ket store (`KET_HOME`, default
`~/code/handoffs/.ket`) holds evidence blobs by CID; without it, run the
tools with `--no-ket` and the claim files carry `null` evidence CIDs.

## Running

    export PATH="$HOME/.elan/bin:$PATH"     # a non-login shell has no lake; the runner refuses to start without it
    make gates                              # law, append-only, message, claims gates; seconds; run before every commit
    make smoke                              # two controls, recompute-and-diff, writes nothing, ~2 min (Q-23: always first)
    make check                              # full set recomputed and diffed against the recorded files, ~7 min
    python3 scripts/calibrate.py            # full set, WRITES claims/*.yml + calib/RESULTS.json, PASS 12/12 expected (~7 min)
    make check-registry                     # Millennium import recomputed and diffed, ~4 min
    python3 scripts/registry_import.py      # seven registry demonstranda, WRITES claims/millennium + millennium/RESULTS.json

Every full pass (run or check) appends one line to RUNS.md with the
runner's sha256; that line is the evidence that a recorded status was
computed by the pinned runner. Editing anything under scripts/ or a pin
file goes red at the law gate until `make law-pin N=<next> WHY=<file>` is
run LAST (it hashes the checkers themselves).

Per-declaration tools, all `<project_dir> <Module> <Decl>`-shaped:
`lock.py` (canonical type, lock, binders, custom constants),
`axiom_gate.py`, `anchor_check.py`, `refute_check.py`, `closure.py`,
`hyp_mutant.py`. Each prints a reason and exits non-zero on a rejection.

## Rules that are not in the code

- Every table the runner consults is a nomination; a gate verifies it.
  This was the class of hole found twice on 2026-09-06 (anchors, then
  refutations). Do not add a table without its gate and a control.
- A positive control failing means the gates are wrong, not the theorem.
- Do not edit the runner while a run is in flight (Q-23).
- Never cross-pin. The Crouzeix and Millennium subprojects have separate
  toolchains, Mathlib revisions, and lean4checker builds.
- Lean is asked in waves (Q-13): `calibrate.evaluate` is a generator that
  yields requests; `run_controls` answers each wave with one process per
  (project, imports) via `scripts/leanbatch.py`, memoized by request key.
  A new per-declaration check is a `snippet()` + `parse()` pair in its own
  script, served through leanbatch; do not spawn `lake env lean` yourself.
- Statuses live in generated files; nothing pins them yet (Q-10 is the
  highest-value open item). Until it is closed, trust a status only after
  a rerun.

## Next work, in order

1. Anchor descriptors for the six un-anchored Clay wrappers where the
   registry offers Iff theorems among its own formulations (they end in
   registry definitions, not Mathlib names; that is the recorded state).
2. Q-5: generate the gloss from the lock; sieve dimension for fidelity.

## Owner decisions on record

quod stays the name; lean4checker required for `proven`; one pin per
subproject; other provers via sieve from the start; proof requires a
demonstrandum (2026-09-06). When the program moves from calibration to
working the problems themselves, Poincaré is first (2026-09-16).
