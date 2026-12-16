# NS second pass: what the published wording warrants

The announcement substantiates that it shares a manuscript and a Lean
formalization. The repository's description leaves the breadth of “results”
open. Neither text explicitly promises certification of every intermediate
argument as written. Two selected paper statements differ from the cited Lean
declarations, so those declarations should not be presented as direct
certificates for those exact passages. This is an assessment of reporting and
evidence coverage, not a verdict on the final theorem.

## Exact attribution before assessment

The [frozen claim list](plan.json) preserves the exact wording and context;
its hash and [protocol](PROTOCOL.md) were committed before drafting this report.
The analyst had prior exposure to the sources and previous review. This is a
disciplined additional pass, not prospective preregistration.

| Claim | Literal scope | Assessment within this pass |
| --- | --- | --- |
| C1: announcement's sentence about sharing the writeup and formalization | Availability of two linked artifacts | Supported. Both artifacts are present. A reader's stronger certification inference is recorded separately, not attributed to the publisher. |
| C2: pinned README's description of formalizing the papers' results | Breadth of “results” is unspecified; later bullets describe headline outcomes | Ambiguous as to intermediate coverage. The selected differences qualify a broad reading, without establishing a failure of headline coverage. |
| C3: critique's disclaimer about what it assesses | Correspondence between prose and formalization | Supported in the inspected introduction and NS examples. Reporting the critique as a theorem refutation would add an inference absent from that material. |

Primary publications: [announcement](https://openai.com/index/navier-stokes-solution/),
[pinned repository README](https://github.com/openai/NavierStokesAndEuler/blob/f9e8bc5b38b6e212696e8a30e3e91517af887bbd/README.md),
[critique v1](https://arxiv.org/html/2610.08144v1).
The announcement quotation is a transcription of rendered web text, independently
consulted by the source reviewer; we do not possess a hashed original HTML page.
Its excerpt hash authenticates our saved transcription only.

## Selected comparisons, with boundaries

The detailed [assessment record](assessment.json) lists inputs, outputs,
hypotheses, norms, quantifiers, constants and inspected uses for M1 and M2.

**M1: the inverse estimate.** Manuscript equation (8.19), printed p.95,
displays four additional input derivatives. The selected
[`norm_derivativeWord_inverse_le`](https://github.com/openai/NavierStokesAndEuler/blob/f9e8bc5b38b6e212696e8a30e3e91517af887bbd/NavierStokes/SmoothFamilyTorusInverse.lean#L1059)
uses five. Its output is a pointwise derivative-word bound, rather than the
paper's bundled torus norm. Combining derivative words requires further norm
bookkeeping. The bound also does not assume zero mean; the paper's claim about
solving the inverse equation requires a separate zero-mean condition and identity.
This declaration alone is not the full paper lemma.

The immediate parameter-jet application retains the extra derivative. In the
separately inspected `GaugeAliasDecay` branch, a five-order inverse estimate
feeds a six-order iteration budget. These are bounded source observations.
They neither certify every downstream use nor show that the sharper paper
estimate is false or absent elsewhere.

**M2: the pressure-flux estimate.** Manuscript equation (10.19), printed
p.123, has a velocity-norm envelope. The selected
[`exists_uniform_actual_pressure_flux_bound`](https://github.com/openai/NavierStokesAndEuler/blob/f9e8bc5b38b6e212696e8a30e3e91517af887bbd/NavierStokes/R3/PressureFlux.lean#L576)
also has a localized gradient term. Its bound holds at every interior time;
the manuscript's preceding pressure identities are stated almost everywhere.
The explicit uniform auxiliary bounds and the order of the constant's
quantifiers matter. The inspected caller derives those bounds and passes the
result to an energy argument with a matching envelope.

The cutoff powers and localized quantities support a comparison, but this pass
does not prove full norm equivalence or a global ordering of the inequalities.
Calling the entire Lean statement simply weaker would overstate the analysis.

The practical diagnostic is a **coverage limit**: successful checking of these
declarations is not direct certification of the two selected prose formulas
and their accompanying arguments as written. No conclusion about publisher
intent or misconduct follows.

## Review and corrections

A fresh reviewer received the frozen claims and source locations, without the
old report, old review, or this draft. Their [source assessment](SOURCE-REVIEW.md)
was preserved before the draft was supplied. Locations were selected in advance,
so the review is neither a random sample nor independent discovery.

The [reconciliation record](assessment.json) resolves the previous five objections:
the theorem-validity framing is removed; exact attribution replaces a universal
claim nobody had quoted; downstream coverage is branch-specific; comparison
dimensions and unproved translations are explicit; restoration is executable.
Source-only reviewer and analyst assessments agree on C1–C3. Agreement is not a
certificate of mathematical or editorial truth. The final-draft review is
retained in [FINAL-REVIEW.md](FINAL-REVIEW.md).

## What the toolchain did, and did not demonstrate

The dependency check found that native export/import of the old Catbus node
restored none of the nine referenced artifacts enumerated by its audit record.
The [recorded check](native-transfer-check.json) is limited to that node and tool
version; it is not a general statement about every ket bundle.

This pass uses an explicit manifest of evidence blobs and an empty-store restore
test instead. It also checks the frozen plan hash, attribution structure, required
comparison dimensions and archived source bytes. These controls can reject
specific record and transfer errors. They cannot determine whether an
interpretation is fair or whether a mathematical comparison is sound.

No evidence here measures a general improvement in epistemic accuracy. The
demonstrated benefit is inspectability: exact claims, analyst interpretations,
selected evidence, boundaries, independent review and corrections are separately
recoverable. Unrelated ket scheduling work and Lemma training were not dependencies.

See [REPRODUCE.md](REPRODUCE.md) for the archive, its receipt, offline restoration
and executable checks. The previous report and historical proof checks remain
unchanged. No kernel replay was needed to answer this pass's reporting question.
