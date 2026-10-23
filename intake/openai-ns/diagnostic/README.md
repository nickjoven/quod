# Navier–Stokes: what the headline's evidence supports

Audit date: 2026-10-23. Source inspection and review of retained evidence;
no new Lean build or kernel replay. This report does not change claim statuses.

The September record supports the two pinned formal breakdown statements.
The October correspondence objections concern intermediate results and arguments.
They do not, by themselves, overturn those final formal statements. Conversely,
the September checks did not certify a faithful translation of every step in the
manuscript. Those two observations are compatible.

## The reporting question

Which parts of the announcement can a reader independently substantiate from
the released mathematics, and which need different evidence?

| Claim to assess | Evidence available | What this audit can say |
| --- | --- | --- |
| An accepted formal proof discharges the specified C/D statements | September lock, axiom, fidelity and replay records | Supported by retained records; available recorded file hashes match. No fresh replay claimed. |
| The forced formulation is relevant to the official problem | Fefferman's problem statement, p. 2, alternatives C/D | Both alternatives explicitly permit a smooth force. Forcing alone is not a disqualification. |
| The formal definitions faithfully express those alternatives | DeepMind correspondence record plus the actual definitions | September comparison supports agreement with the cited formal reference. Agreement between two formal files is not, alone, a complete mathematical review of their specification. |
| Every intermediate paper claim is machine-verified as written | Direct comparison of paper and source below | Not supported as a blanket reading: the selected intermediate formulas differ. |
| The final formal result is invalid because these formulas differ | No counterexample or failed final proof supplied by this inspection | Not established. Different intermediate estimates can support the same final conclusion. |
| AI autonomy, expenditure, priority, prize recognition | Would require process records, historical investigation, or institutional decisions | Not certified by these mathematical artifacts. |

OpenAI's [September announcement](https://openai.com/index/navier-stokes-solution/)
asserts a forced singularity construction and identifies alternatives C and D.
Its process claims are separately attributed assertions. The official
[Fefferman statement](https://www.claymath.org/wp-content/uploads/2022/06/navierstokes.pdf)
defines the admissible smoothness, decay, periodicity and energy conditions.
This report does not infer unforced breakdown from a forced construction.

## Version control matters

The inspected upstream commit is
`f9e8bc5b38b6e212696e8a30e3e91517af887bbd`. It is the commit in Quod's
September intake and the October critique. A fresh GitHub API response still
reports it as upstream `main`; the critique is not being compared with a
silently replaced source version.

The downloaded manuscript's SHA-256 is
`0e779481c4da40bd28d1e642e1d8ca57447d129610df28dfa5a11e9af8ae228f`.
Its publisher URL is mutable, so the hash identifies the actual inspected bytes.
The server reports a September 8 modification date; that metadata is not an
independent historical attestation. Equation labels, rather than page numbers
alone, locate the comparisons.

## Two concrete comparisons

The [October 6 critique, v1](https://arxiv.org/html/2610.08144v1), §§3.1–3.2,
identifies differences in the inverse and pressure-flux estimates. It explicitly
refrains from deciding whether the natural-language proof is correct. Its
examples therefore need examination as correspondence claims, not as an
announcement that the final theorem has been refuted. Its general discussion
of undecidability supplies no case-specific verdict here.

**Inverse estimate.** The manuscript's equation (8.19), PDF p. 95, bounds an
order-m output using order-(m+4) input. The pinned Lean declaration
[`norm_derivativeWord_inverse_le`](https://github.com/openai/NavierStokesAndEuler/blob/f9e8bc5b38b6e212696e8a30e3e91517af887bbd/NavierStokes/SmoothFamilyTorusInverse.lean#L1059)
explicitly requires order-(m+5) coordinate derivatives; `inverse_finiteJets`
also states a five-order loss. Direct source inspection confirms the numerical
difference. The full-jet bound and the paper's torus-only norm are not identical
norm conventions, so the finding is not a complete formal equivalence test.

Source inspection goes further than locating the discrepancy:
[`GaugeAliasDecay`](https://github.com/openai/NavierStokesAndEuler/blob/f9e8bc5b38b6e212696e8a30e3e91517af887bbd/NavierStokes/GaugeAliasDecay.lean#L28)
uses the five-order inverse estimate and explicitly budgets six jet orders per
iteration, including a derivative. Thus the formal source does not simply
write five and proceed everywhere as though it had paid four. This observation
does not certify every downstream parameter choice. It also does not show that
the paper's sharper four-order estimate is false. Smoothness alone supplies
derivatives, but quantitative uniformity still requires the recorded bounds.

**Pressure flux.** Equation (10.19), PDF p. 123, displays a bound in terms of
the localized velocity quantity B. The pinned
[`exists_uniform_actual_pressure_flux_bound`](https://github.com/openai/NavierStokesAndEuler/blob/f9e8bc5b38b6e212696e8a30e3e91517af887bbd/NavierStokes/R3/PressureFlux.lean#L576)
also contains the localized gradient quantity A, through `A/R + 1/R²`.
Direct inspection confirms distinct displayed bounds, without deciding their
equivalence under the full collection of hypotheses.

There is an explicit alternative route in the formal source:
[`classical_uniqueness_on_Icc`](https://github.com/openai/NavierStokesAndEuler/blob/f9e8bc5b38b6e212696e8a30e3e91517af887bbd/NavierStokes/R3/WholeSpaceUniqueness.lean#L60)
calls that pressure theorem and passes its bound to `eq_of_pressure_flux_bound`.
The latter uses a matching `pressureEnvelope`;
[`exists_uniform_rate_bound`](https://github.com/openai/NavierStokesAndEuler/blob/f9e8bc5b38b6e212696e8a30e3e91517af887bbd/NavierStokes/R3/ComparisonRateBound.lean)
absorbs that envelope into an energy estimate. The comparison and candidate
exclusion lemmas then feed the whole-space result. This is an inspected chain
of source calls, not a newly extracted kernel proof-term dependency graph.

The substantive question is whether the released formal development proves
the target through its own estimates, and whether the paper accurately explains
that development. A mismatch answers neither question automatically.

## What the September record actually checked

The [existing intake](../README.md) records final challenge/proof lock equality,
the standard classical axiom triple, replay of 610 non-Mathlib modules, and
agreement with 14 canonical forms of the ported DeepMind reference. These are
historical computations. The independent checker used a documented one-line
API patch; this audit does not conceal that qualification.

The retained checker module list includes both criticized source modules and
the whole-space uniqueness module. Module inclusion is not a declaration-level
proof dependency claim. In particular, Quod's `closure.py` deliberately follows
statement types and definition bodies while excluding theorem proof bodies:
its grounding descriptor did not audit correspondence between prose arguments
and proof terms. Independent replay addresses formal validity, not that
correspondence.

The new source inspection checks all locally present files named in the old
summary against their recorded SHA-256 values. The ported upstream Lean file
and build log are absent from this checkout. Their recorded CIDs remain in the
old summary; this audit has not resolved those blobs or pretended to recover
them. The fresh repository consistency check passes, but it is not a proof
replay and does not verify all historical blobs.

## Evidence index and reproduction

- [Source inspection](source-inspection.json): pinned source anchors, file
  hashes, historical-evidence availability, and explicit limits.
- [Source inventory](sources.json): public URLs, retrieval hashes, baseline
  commits, cache locations and retrieval gaps.
- [Inspection script](inspect_sources.py): regenerates source observations
  without executing upstream code.
- [Original results](../RESULTS.json): historical proof-verdict evidence.
- [Audit record](audit-record.json): content addresses for this report and its
  supporting records. Hashes cover the listed artifacts, not the record itself.

With the pinned public source extracted to `intake/openai-ns/repo/`, run:

```sh
python3 intake/openai-ns/diagnostic/inspect_sources.py --repo intake/openai-ns/repo --output /tmp/ns-source-inspection.json
cmp intake/openai-ns/diagnostic/source-inspection.json /tmp/ns-source-inspection.json
python3 scripts/verify_records.py
```

The extraction contains upstream source only, without the generated historical
port or build products. Upstream code was inspected, not executed. No GPU job,
Lean job, dependency installation or change to the running vacuum work occurred.
Rollback consists of removing this new diagnostic directory on its audit branch.

## Remaining questions, with a concrete next test

1. **Full statement correspondence:** compare each formal field against
   Fefferman's conditions and get a specialist review of that mapping. The old
   DeepMind correspondence is supporting evidence, not a substitute.
2. **Full proof correspondence:** produce a lemma-to-declaration map with
   assumptions, norms, quantifiers and alternative estimates made explicit.
   The two inspected examples are not an exhaustive census.
3. **Fresh executable replication:** recover the missing historical blobs and
   repeat the final gates at the original pin on a reserved CPU/Lean worker.
   Preserve the historical record and report a new run separately.

A defensible current account is: retained verification supports the pinned
formal C/D theorems; selected manuscript estimates are not identical to the
formal ones; the inspected formal source contains explicit handling of those
different estimates. This audit establishes no retraction of the formal result
and supplies no blanket certificate for the prose manuscript.
