# Evaluation v2: from ledger results to a publishable comparison

Status: **draft, not frozen**. Nothing here has run. Each experiment freezes
its own pre-manifest (set, prover config, any threshold, cap) before its first
request, as every run in `ATTEMPTS.md` did. Rates, intervals, overlaps and
self-proof counts below come from `attempts/eval-stats-v1.json` (CID
`31b7d67d…`, recomputed from the sealed test manifests by
`scripts/eval_stats.py`); other figures name their own record. Related work
is in `RELATED-WORK.md` (Q-35).

## What v1 established, and what a reviewer would reject

| v1 fact (record) | Why it does not yet support a published comparison |
|---|---|
| Tier B (claude-opus-5, effort high) 137/200 at 1 round (Wilson 95% 0.62–0.75), 166/200 at 4 rounds (`test200-B-r4`) | Fine as a rate. Below its own frozen P at both levels (Q-26), which must be reported. |
| Tier L (Goedel-Prover-V2-8B Q4_K_M, 3000 output tokens, no chain of thought) 19/200 at 1 round (0.06–0.14), 34/200 at 8 rounds (0.12–0.23) (`test200-L2`) | Fine as a rate for that config. Its first configuration scored 3/50 for reasons of the harness (Q-27, Q-28), and the config differs from the one Goedel's authors report (30,000 tokens, chain of thought, unquantized), so nothing yet shows the harness reproduces the model's published ability. |
| Tier B and tier L sets | Disjoint: tier B ran on `controls-1337` test, tier L on `controls-2026` test, overlap 0. Only an unpaired comparison is valid (B minus L at 1 round: 0.59, Newcombe 95% 0.51–0.66). A draft write-up outside this repository described them as "the same 200"; that is wrong. |
| Self-proof rejections | Tier L: 67 rejections on 13 statements, none of which it proved otherwise. In 26 of them, on 7 statements, the script's text outside comments contains the theorem's full or last-component name although the prompt hid it; the other 41 reach the theorem through elaboration (`inferInstance`, `simp`, `aesop`). Tier B: 6 rejections on 6 statements, 2 writing the name. Both provers were trained on Mathlib, so acceptance on Mathlib theorems mixes proving with recall. The written-name count measures recall only approximately (a last-component name can coincide with a lemma in another namespace), and elaboration-reached rejections say nothing either way. |
| 0 of 50 negated statements accepted, both tiers (`exit3-tierB.json`, `exit3-tierL2.json`) | Low power: tier B proposed only 10 scripts against the 50 negations (40 responses had none), tier L 88 over 200 attempts. A sanity check, not evidence of soundness. |
| "Independent replay" by lean4checker (README) | lean4checker re-runs the same Lean kernel on a replayed environment; it is not an independent kernel, and it is now deprecated in favour of the toolchain's `leanchecker` (v4.28+). A kernel soundness bug admits axiom-free proofs of false statements that `leanchecker` accepts (oss-security, 2026-08-02, which lists releases through v4.31.0). The fix, lean4 PR 14577 merged 2026-07-28, is by ancestry in no stable tag before v4.34.0 (not in v4.32.0, v4.33.0 or v4.33.1, and no backport is named in their release notes). The advisory's demonstration runs a metaprogram that adds a crafted nested inductive through `addDecl`; a tactic block could reach that through `run_tac` or `elab` without any declaration keyword. None of the 200 accepted tier B and tier L scripts, with comments removed and string and char literals emptied, contains a metaprogramming entry point or a declaration keyword; a second pass over the raw text finds three words, all inside comments (the record's `screen` section; tier A and S proofs are single library tactics). The screen is a lexical check on non-adversarial prover output, not a guarantee against a script written to evade it, and it covers the test runs only. The paper must say this, and the README wording has changed. |
| Budgets: B up to 4 rounds with extended thinking, L 8 rounds of sampling | Not matched in compute, so a ratio of acceptance rates has no fixed unit. |

## Claims v2 is built to test

- **C1 (harness fidelity).** Through quod's gates, Goedel-Prover-V2-8B
  reaches its published miniF2F pass@32 within sampling error when run at the
  authors' Lean environment, statement set and token budget (precision as E2
  states; a gap is attributed to precision only after the bf16 run, if any).
- **C2 (paired gap).** On the same statements, tier B accepts more than tier L
  at every matched budget, measured in rounds and in output tokens.
- **C3 (recall).** Acceptance on Mathlib theorems overstates proving ability:
  it drops on statements a prover cannot have memorized (restated with the
  original out of reach, or newer than its training data), and the drop is
  larger for the smaller model.
- **C4 (quantization).** Q4_K_M costs tier L a measurable share of its
  acceptance against Q8_0 from the same official weights.
- **C5 (cost).** Energy per accepted proof on consumer GPUs (RTX 4070, RX
  9070 XT), in kWh, and API spend per accepted proof, in dollars, each with
  its stated basis; the hardware effect separated from the software backend.

## Experiments

**E0. Soundness of acceptance.** (a) Record the screen above (metaprogramming
entry points and declaration keywords, on literal- and comment-stripped text,
with a raw-text backstop whose hits are inspected by hand) for every run,
pilots included. It is a lexical check on prover output; a hit in either pass, the raw-text
backstop included, stops the record until the script is read. (b) Replace "independent replay" with what is run. (c) New
v2 runs use a toolchain with the kernel fix (v4.34.0 or later), which E4c
needs anyway, except E2, which must run at its authors' pin (Lean
4.9.0-rc1, inside the affected range): there the screen is applied to every
accepted proof and the replay is lean4checker at a commit built for that
toolchain, since `leanchecker` ships only from v4.28. For v1, report the
screen and that no accepted proof contains the exploit's entry points. (d) Optional: an independently implemented checker (Lean4Lean or
nanoda) on the accepted proofs, noting nanoda was also fooled in one
disclosed case.

**E1. Paired measurement on tier B's set.** Tier L, the exact `test200-L2`
prover config (CID `06f70884…`), on `controls-1337` test, 8 rounds, zero
spend. **Ungated**: no threshold is frozen for it, because `controls-1337`
was not drawn by the A1 rule and a threshold from the `controls-2026` pilot
would repeat the Q-26 error. It is a paired measurement for C2 (exact
McNemar at 1 and 4 rounds, and by cumulative tokens). On the 4070 the L2 test
took 12,827 s (`manifest-test200-L2.json`). v1's tier L run stays as a second,
independent sample.

**E2. Standard-benchmark anchor.** Goedel's authors report 84.6% ±0.6% at
pass@32 on miniF2F-test for the 8B model (paper and README; the model card
says 83.0%), evaluated under Lean 4.9.0-rc1 with mathlib4 `2f65ba7`, 30,000
tokens for the first round. Run it as an intake at that pin (decision 3:
never compare locks across pins), with the statement set they name, the
gates applied there (axiom triple, self-proof, screen, replay as in E0).
Their reported config is unquantized at a 30,000-token budget. bf16 does not
fit the RX 9070 XT at that context (E3), so the nearest feasible run is
Q8_0 at their token budget on that card, reported as such; bf16 itself needs
a 24 GB card (rented, owner approval). Then tier L's config (3000 tokens, no
chain of thought, Q4_K_M) on the same statements, to measure what tier L's
own settings cost. Record dropped statements with reasons. Cost: 244
problems at 32 samples and 10,000 to 30,000 output tokens each is about 78M
to 234M tokens; at the 4070's observed aggregate rate under tier L
(2,227,707 output tokens in 12,827 s, about 174 tokens/s, measured with
Q4_K_M, 3000-token outputs and 4 slots) that is roughly 125 to 375 GPU-hours.
A 30,000-token Q8_0 run fits fewer parallel slots, so these hours are likely
underestimates. Goedel's authors publish no pass@8 for the 8B model, so E2
starts with the full pass@32 on a seeded random subset of 61 of the 244
problems (a quarter, about the cost of pass@8 on all; the seed and the problem list sealed in E2's pre-manifest), comparable with the
published figure within a wider interval, and extends to all 244 only if
that is ambiguous.

**E3. Quantization.** Q4_K_M and Q8_0 converted from
`Goedel-LM/Goedel-Prover-V2-8B@dfd02e6` with llama.cpp `930e2fa59` (the
commit that built the registered Q4_K_M), each with its weights CID, on the
E1 set and on E2. Q8_0 (about 8.7 GB) plus the 32K-context KV cache (about
4.8 GB) fits the RX 9070 XT's 16 GB; bf16 (about 16.4 GB of weights) does not
with all layers on the GPU, so it is left out unless a 24 GB card is
available. The rebuild also checks that the registered Q4_K_M is
reproducible byte for byte from the official source.

**E4. Recall probes.**
- *E4a, self-proof rates.* Per prover and run: rejections, statements,
  rejected scripts that write the theorem's name, and those reached by
  elaboration (as in `eval-stats-v1.json`).
- *E4b, equivalent restatements.* For each E1 statement, a restatement whose
  equivalence to the original is proved in Lean by a short fixed tactic
  (binder reordering, `↔` sides swapped, hypotheses curried or bundled,
  definitional unfolding). The self-proof gate is extended for these runs:
  a proof of a restatement is rejected if its term contains a constant with
  the original's lock, the original's name, or the equivalence lemma, so
  recall of the original cannot pass. Paired acceptance, original against
  restated, per prover. Prior art: Olejniczak et al. (arXiv:2605.22257) show
  that LLM provers vary strongly across semantically equivalent statements;
  E4b's contribution is the name-hidden Mathlib setting, the extended gate,
  and reading the gap alongside E4a and E4c. Feasibility first: a generator
  over the existing `MutantWalk.lean` machinery, reporting how many
  statements admit a restatement.
- *E4c, time split.* Theorems added to Mathlib after 2026-08-01 (after
  claude-opus-5's creation date in the tier B record and a year after
  Goedel-Prover-V2's release), at a pin with the kernel fix, drawn by the A1
  rule. Needs the harness at that pin, so it is the largest step and comes
  last.

**E5. Budget curves.** Acceptance by round and by cumulative output tokens
for every run (tier B's thinking tokens are in `usage`; tier L's tokens are in
its attempts). Rounds feed the previous Lean error back, so they are not
independent samples and the unbiased pass@k estimator does not apply; curves
are reported as observed, with Wilson intervals at each point.

**E6. Hardware and energy.** `rtx4070-bench` on both cards, with the CUDA,
ROCm and Vulkan builds of llama.cpp, gives joules per decoded token at 4
slots; a run's energy is its recorded tokens times that figure, reported in
kWh with the power source stated (vendor telemetry differs; a wall meter is
the comparable measure). E1 is repeated on the RX 9070 XT for its accepted
count (sampling is not bit-identical across backends, so the counts are
compared as paired outcomes, not expected to match).

## Statistics

Wilson 95% intervals for every rate; exact McNemar for paired differences;
Newcombe for differences between independent samples; no unbiased pass@k for
error-feedback rounds (E5). All comparisons are reported, with no selection.
Gated runs freeze their threshold in the pre-manifest from a pilot drawn by
the A1 rule (frame first, depth-stratified pilot, Wilson lower bound);
ungated measurements say so in their pre-manifest.

## Q-26

v1's tier A and tier B misses stand as reported findings. Every new gated
set is drawn by the A1 rule. E1 is ungated for the reason given there.

## Cost and order

| Step | Needs | Spend |
|---|---|---|
| E0 (a, b), E4a, E5 on v1 records | nothing | 0 |
| E3 rebuild and hash check | CPU, about 50 GB disk | 0 |
| E1 | a GPU, about 3.5 h on the 4070 | 0 |
| E2 | Lean 4.9.0-rc1 and Mathlib `2f65ba7` built as an intake; pass@32 on 61 problems, about 30 to 95 GPU-hours at the 4070's tier L rate (likely more at 30,000 tokens), up to about 375 for all 244 | 0, or a rented 24 GB card for bf16 (owner approval) |
| E6 | ROCm working on the RX 9070 XT (current Adrenalin driver, ROCm with the WSL bridge library), homeserv's GPU lock working on that box | 0 |
| E4b | generator work, then GPU hours, then tier B on the restated set | tier B: about $33 per 200 statements at 3 rounds (`test200-B`), owner approval |
| E4c | harness at a newer pin, then both tiers | as E4b |

Paid runs follow AGENTS.md: a cap sealed in the pre-manifest, batches reused
by id, spend recorded from `usage`.

## Write-up

An arXiv preprint (cs.LO or cs.LG) built on C1 to C5, with the ledger's
gates as the method, the recall measures as the central finding, and every
number linked to its record's CID; then a workshop submission.
