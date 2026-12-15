# Prior art for external claim intake and statement fidelity

Reviewed 2026-11-28 for Q-5, Q-33, and Q-35 (the earlier work order called the
sweep Q-24). This pass covers the sources needed for RH intake and the Formal
Conjectures screen. Q-35 also carries the broader literature work.

| Source | What it establishes | Apply to quod |
| --- | --- | --- |
| [Lean Comparator](https://github.com/leanprover/comparator) and [OpenAI's NS challenge](https://github.com/openai/NavierStokesAndEuler/blob/main/ComparatorChallenges/README.md) | A challenge binds a supplied proof to a challenge statement, constrains its trust boundary, and can export the result for replay by nanoda, an independently implemented kernel. The standalone Comparator README points to the Lean 4.35+ Lake commands for newer pins. | Preserve the intake's original toolchain. For Q-33, capture the specific challenge, tool identities, exit and complete logs with the optional independent kernel enabled. Record which checker ran alongside the existing Lean-kernel replay. |
| [claimcheck §3](https://arxiv.org/html/2610.17358v1#S3) | One model back-translates the artifact without seeing the requirement. Another compares that gloss to the requirement and names discrepancies. | For Q-5, freeze the source statement and generate a separate gloss from the canonical type and its relevant definitions. Use disagreements to prioritize human review. Keep the original sources and direction of mismatch in the review record. |
| [Formal Conjectures §§A.4–A.5](https://arxiv.org/html/2605.13171v1) | The authors distinguish translation errors (syntax, semantics, or misrepresentation), implicit conventions, and errors in the informal source (reporting or mathematical). The appendix points to concrete fixes. | Screen for `reduces_to_True`, unanchored custom constants, and hypotheses as review descriptors. Treat answer placeholders as source conventions and retain the original source with findings. Record which screen fired independently of the human taxonomy label. |
| [Ground False](https://openreview.net/forum?id=5c0RSYyIWW) and the authors' [ProofNet-Verified release](https://github.com/marcusm117/ProofNet-Verified) | The accompanying release has corrected statements, error labels, and original benchmark data. Its recommended checks include symbolic comparisons for candidate formalizations and Comparator for proofs. | Use labeled bad and fixed pairs to exercise the Q-5 review process. Keep ambiguous or wrong informal source rows separate from mismatched formalizations. Split examples by problem so revisions of one problem stay together. |

## First Formal Conjectures fixtures

For each fix, pin both source revisions, record the declaration and any changed
definitions it depends on, and run the descriptors under each revision's
recorded environment. A descriptor may stay unchanged across a correction.

| Upstream fix | Label from the source taxonomy | What to retain |
| --- | --- | --- |
| [#1338](https://github.com/google-deepmind/formal-conjectures/pull/1338) | Syntax | The scope change in Erdős 1054's limsup. |
| [#1259](https://github.com/google-deepmind/formal-conjectures/pull/1259) | Semantics | The positive-number condition in the polynomial-growth predicate. |
| [#1164](https://github.com/google-deepmind/formal-conjectures/pull/1164) | Misrepresentation | The composite-number condition in the Agoh–Giuga definition. |
| [#2136](https://github.com/google-deepmind/formal-conjectures/pull/2136) | Implicit convention | The asymptotic quantifier in Erdős 510. |

For RH exact dedup, compare locks within one toolchain and dependency pin,
with qualified declaration names and any reachable custom definitions retained.
For a comparison with Alpöge's other pin, compare the two statements through a
same-pin port or checked bridge, documenting which definitions moved. See
[pin policy](ARCHITECTURE.md) and the [NS trust map](intake/openai-ns/TRUST.md).

Q-35 still needs a focused canonicalization and dedup survey beyond these
sources, a Crouzeix audit search, and a proof-search world-model survey.
