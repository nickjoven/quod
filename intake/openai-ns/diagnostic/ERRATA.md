# Errata and currency note for the NS diagnostic (passes 1 and 2)

Checked on 2026-12-15 against `main` at `be3804c`. This note is not
hash-pinned and can be revised. The files it corrects are pinned, by SHA-256
in [`audit-record.json`](audit-record.json) and
[`pass2/checks.json`](pass2/checks.json) or by inclusion in the evidence
archive whose hash is in [`pass2/delivery.json`](pass2/delivery.json), so they
are left byte for byte as written and the corrections live here. Where a
pinned file and this note disagree about the state of this repository, this
note is the later reading.

Pass 1 is [`README.md`](README.md) in this directory; pass 2 is
[`pass2/REPORT.md`](pass2/REPORT.md) with its records. Scope of this note:
statements the two passes make about quod's own records. The comparisons of
manuscript equations with Lean declarations (the inverse estimate and the
pressure-flux estimate) were not re-examined for this note.
It neither confirms nor disputes them, and it changes no claim status.

## 1. Baseline

Both passes were written on 2026-10-23 against quod commit `40d5e5e`
(`quod_baseline_commit` in `audit-record.json`, `quod_baseline` in
[`sources.json`](sources.json)), which was the head of `main` from 2026-10-11
until 2026-11-05. On 2026-11-05, after both passes were written, the eight
commits `233255f` through `19cf3c4` reached `main`; neither pass read them
(`be3804c` followed and does not touch this intake). The work they record is
older than the passes: the run below was made on 2026-10-14, nine days before
them. So the passes do not predate the run. They predate its record on `main`.
The eight add the
fresh-checkout runner `reproduce.py`, the trust-boundary map
[`TRUST.md`](../TRUST.md), the definitions digest `scripts/defs_digest.py`
and the run record
[`runs/r-20261014T194322Z`](../runs/r-20261014T194322Z/RUN.json). None of
those four exists in the `40d5e5e` tree.

The pass-2 evidence archive was packed from that pre-rebase tree. Of its 83
intake files, 81 match the current tree. The two that differ are the intake
`README.md` and `write_claims.py`, both changed on `main` after the baseline
(checked against the manifest of the local archive).

## 2. The ported upstream Lean file is in the tree

What the pinned files say:

- [`README.md`](README.md), § "What the September record actually checked":
  "The ported upstream Lean file and build log are absent from this checkout."
- [`source-inspection.json`](source-inspection.json): `not_present_locally`
  for `repo/Intake/UpstreamNavierStokes.lean`.
- [`pass2/REPRODUCE.md`](pass2/REPRODUCE.md): "The historical generated port
  and build log remain unavailable".

Correction: the port is tracked at
[`../port/UpstreamNavierStokes.lean`](../port/UpstreamNavierStokes.lean). Its
SHA-256 is
`9dc64cfbccb246d9d0084c405a48268dc17f6fe105ae79eeaf093251a7620e89`, the value
[`RESULTS.json`](../RESULTS.json) records for
`repo/Intake/UpstreamNavierStokes.lean`. It has been tracked since `ab75b38`
(2026-09-14), which is an ancestor of the `40d5e5e` baseline, so the file was
in the tree the audit read. The record cites it by its path inside the
gitignored build clone `repo/`; `inspect_sources.py` looks only at that
literal path and therefore reports it as not present. The pass-2 evidence
archive carries the tracked copy too, with the same hash (checked against the
manifest of the local archive).

Only the September `build.log` (recorded SHA-256 `7760da0f…`) is not in the
tree. Whether its CID still resolves in any store was not checked for this
note. The fresh run below has its own `build.log` with a different hash: it is
the log of a new build, not a recovery of September's.

To check, from the repository root:

```sh
sha256sum intake/openai-ns/port/UpstreamNavierStokes.lean
python3 intake/openai-ns/reproduce.py integrity
```

On a clean checkout the second command hashes 16 of the 17 cited files, the
port among them through its tracked copy, reports `build.log` absent and exits
3 (incomplete, no mismatch). `tests/test_reproduce_ns.py` asserts the port's
hash and CID against the record in CI.

## 3. What `main` records that the passes do not

**A fresh executable replication exists.** Pass 1 lists "Fresh executable
replication" as a remaining question (§ "Remaining questions", item 3). It is
still true that neither pass ran Lean. But `main` holds a fresh-checkout run
at the same upstream pin, `r-20261014T194322Z`: both claims `proven`, with the
locks, the 610-module closure, the lean4checker binary hash, the port diff and
all 14 fidelity forms in agreement with the September record. See
[`../README.md` § Fresh runs](../README.md#fresh-runs) and
[`TRUST.md` §5](../TRUST.md#5-historical-record-and-fresh-reproduction). That
run is a new replay; it did not recover the September `build.log`.

**For statement identity, the September status rests on lock equality
alone.** Pass 1's opening
paragraph, the first row of its table and its closing paragraph say the
September record supports the pinned C/D statements, without qualification.
`main` qualifies that: the challenge and the offered proof use same-named
definitions declared in two different modules, and the September run made no
definition-level comparison
([`OPEN.yml`](../../../OPEN.yml) Q-32,
[`TRUST.md` §3.1](../TRUST.md#31-statement-identity-the-lock)). The 2026-10-14
run made that comparison and the digests are equal (15 constants for C, 16
for D). The current reading is: for statement identity, the September status
rests on lock equality alone and is preserved and labeled as such; identity
of the definitions is established by the fresh run. The axiom gate and the
independent replay were part of the September status and are not qualified by
this.

**Checker and closure.** Pass 1, § "What the September record actually
checked", describes the checker by its one-line patch and `closure.py` as
following statement types and definition bodies. Later facts on `main`: the
fresh run also replayed all 610 modules with the pinned toolchain's own
unpatched `leanchecker`, exit 0, recorded as a descriptor because that tool's
source calls itself "not an external verifier"
([`TRUST.md` §3.4](../TRUST.md#34-independent-replay)); and `closure.py`
follows a constant's type and, for a definition, its value, but a structure
has no value, so the fields of the custom structures were never visited and
its "grounded" verdict covers only the constants it reached (Q-32).
`scripts/defs_digest.py` walks constructor types; the same change to
`closure.py` is still open (Q-32 names github #12).

**Paper prose and Lean lemmas.** The subject of both passes, whether the
manuscript's prose matches the Lean lemmas, is recorded on `main` in
[`TRUST.md` §3.5(3)](../TRUST.md#35-correspondence-to-the-mathematical-prose-descriptor-only)
as a descriptor that changes no status. The passes should be read under that
rule: they are source comparisons and editorial assessments, not gates.

## 4. Commit identifiers cited in the pinned files

The pass-2 records cite commits made before the branch was rebased from
`40d5e5e` onto `19cf3c4`. Those identifiers are not reachable in the public
repository. Each rebased commit carries the same patch as its original (equal
`git patch-id --stable`, compared in the checkout that still holds the
originals):

| pre-rebase | cited in | rebased |
|---|---|---|
| `d30ff46` | `pass2/plan.json`, `prior_artifact_commit` | `445c553` |
| `d16ecab` | `pass2/SOURCE-REVIEW.md`, the plan-freeze commit | `b45edae` |
| `2537705` | `pass2/FINAL-REVIEW.md`, the preserved source assessment | `0c39808` |
| `b8a4c9b` | not cited | `de7d4bc` |
| `43c29ef` | `pass2/delivery.json`, `input_commit` | `c5602ef` |
| `07cc9ad` | not cited | `87ec469` |

The rebased identifiers are those of the branch as pushed. They stay reachable
from `main` only if the branch was merged with a merge commit. A squash or a
rebase-merge replaces them, and the commit ordering the pass-2 report appeals
to (plan frozen, then source assessment, then draft) is then not inspectable
in `main`'s history.

## 5. Limits a reader should know

- **The reviewer is not named; the records describe an agent session.**
  Pass 2 calls its reviewer "fresh" and "independent" and names it only by a
  path-style label, in `pass2/SOURCE-REVIEW.md` and `pass2/FINAL-REVIEW.md`.
  The reviewer's own exposure statement in `SOURCE-REVIEW.md` says it read
  "global doctrine and repository AGENTS.md" and "the announcement through
  the web tool", and it cites a "web-tool line". The two files call themselves
  a "parent-recorded" and a "parent-preserved" transcript. Read together,
  these describe a tool-using agent session started by the session that
  produced the pass, not a second person or organisation. No pinned file says
  so in those words, and this note has no source beyond the tree. The
  independence claimed is the exposure ordering of `pass2/PROTOCOL.md` stage
  5, that the reviewer assessed the sources before seeing the analyst's
  findings, and nothing more. It is not specialist peer review.
- **The evidence archive is not published.** The archive named in
  `pass2/REPRODUCE.md` and `pass2/delivery.json` is a file on the machine that
  produced it. From the public repository a reader can read the receipts but
  cannot repeat the restore test. `pass2/verify_pass.py` exits 1 on a plain
  checkout, because it expects the pinned upstream source under the gitignored
  `repo/` and the cached source files. `pass2/test_pass.py` is not part of CI.
- **Machine-local paths.** Several pinned files contain filesystem paths from
  the producing machine. They are provenance strings, not locations a reader
  can use.
