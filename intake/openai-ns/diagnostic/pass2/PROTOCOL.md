# Claim-to-evidence assessment protocol, version 1

This pass assesses attribution and evidence coverage in reporting about NS.
It does not attempt to prove or disprove the final mathematical theorem.
The analyst has seen the previous report, sources and review. The plan is frozen
before writing this revision, but is not a prospective preregistration or a
blind first encounter with the evidence.

| Stage | Input | Required output and exit condition |
| --- | --- | --- |
| 0. Dependency check | Installed ket/Catbus and prior evidence | Actually retrieve, hash, transfer and restore the required blobs into an empty store. A node alone is insufficient. Lemma and GPU runs are unnecessary. |
| 1. Attribution | Primary publications | Freeze exact quotations or explicitly marked excerpts, context locations, source versions and separately labelled reader interpretations. Never attribute an interpretation to the publisher. |
| 2. Evidence requirements | Frozen claims | For each claim state the evidence required, the observations that could count against it, coverage boundary and permitted outcome vocabulary before drafting findings. |
| 3. Collection | Public sources and September records | Record URLs, hashes/CIDs and availability. Distinguish an archived original from an analyst-transcribed excerpt. Preserve missing evidence as a gap. |
| 4. Comparison | Two selected mathematical passages | Record inputs, outputs, hypotheses, norm conventions, quantifiers, constants and inspected downstream use. Mark unproved implications explicitly. Source inspection is not kernel replay. |
| 5. Independent assessment | Claims, protocol and source references only | A fresh reviewer first assesses the sources without the analyst's findings or previous reviewer conclusions. Freeze that response before exposing the draft. This reduces report-induced anchoring; it does not guarantee statistical independence. |
| 6. Reconciliation | Analyst draft and frozen reviewer response | Record each disagreement, disposition and unresolved issue. A reviewer then checks the actual final draft. Do not equate agreement with proof. |
| 7. Packaging | Report, records and source bytes | Supply explicit restore instructions and test on an empty store without network or access to the source store. Verify hashes, reference completeness and the reproducible mechanical checks. |

The analyst must not skip a failed stage. A deterministic packaging limitation
may be addressed by an explicit manifest of required blobs; this is a scoped
workaround, not evidence that all ket reference relationships are understood.
No existing fleet installation, runner or scientific result is changed.

## Record contract

The JSON records in this directory use `schema_version: 1`. The frozen plan
contains `scope`, `prior_exposure`, `sources`, `claims`, and `comparison_dimensions`.
Each claim contains a unique `id`, `source_id`, `quote`, `quote_kind`, `locator`,
`reader_interpretation`, `evidence_required`, `evidence_against`, and `boundary`.
Each assessment must name a frozen claim ID, an outcome, bounded supporting
observations, limitations and evidence references. Outcomes are `supported_in_scope`,
`contradicted_in_scope`, `ambiguous`, or `not_assessed`. These are editorial
assessments, not Quod's computed mathematical claim statuses.

Mechanical validation checks attribution fields, IDs, source hashes, artifact
availability and the presence of required comparison dimensions. It cannot
establish that an interpretation is fair, that a norm translation is correct,
or that a selected sample represents the entire development. Those remain
explicit review obligations.

Changes to the frozen plan require a new version, a reason and another review;
never silently rewrite the conditions after looking at the draft's outcome.
Retain the first report and independent objections by reference. Seal tooling
is absent on this host: only public material and non-sensitive audit records
are stored, and no encrypted mutation log is claimed.

## Definition of done for this pass

The exact claims have bounded assessments; both selected source comparisons
cover all listed dimensions or explicitly identify missing checks; an independent
source assessment and final-draft review are preserved; prior reviewer objections
have explicit dispositions; required evidence restores from a self-contained
bundle; the final report links these records and separates limitations from
findings. No theorem-correctness or exhaustive manuscript-fidelity claim follows.

Archive the prior report unchanged. Implement revisions only in this pass directory
and update the intake index. Commit locally; publication or pushing is separate.
