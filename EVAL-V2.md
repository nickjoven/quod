# Evaluation v2: from ledger results to a publishable comparison

Status: **draft, not frozen**. Nothing here has run. Each experiment freezes
its own pre-manifest (set, prover config, thresholds, cap) before its first
request, as every run in `ATTEMPTS.md` did. Numbers cited from v1 come from
`attempts/eval-stats-v1.json` (CID `59292393…`), which recomputes them from
the sealed test manifests with `scripts/eval_stats.py`.

## What v1 established, and what a reviewer would reject

| v1 fact (record) | Why it does not yet support a published comparison |
|---|---|
| Tier B (claude-opus-5, effort high) 137/200 at 1 round (Wilson 95% 0.62–0.75), 166/200 at 4 rounds (`test200-B-r4`) | Fine as a rate. Below its own frozen P at both levels (Q-26), which must be reported, not smoothed over. |
| Tier L (Goedel-Prover-V2-8B Q4_K_M) 19/200 at 1 round (0.06–0.14), 34/200 at 8 rounds (0.12–0.23) (`test200-L2`) | Fine as a rate, at one quantization, through a harness whose first configuration scored 3/50 for reasons of the harness (Q-27, Q-28). Nothing yet shows the harness no longer handicaps the model. |
| Tier B and tier L "on the same 200" | **False.** Tier B ran on `controls-1337` test, tier L on `controls-2026` test; overlap 0. The two are independent samples from the same corpus, so only an unpaired comparison is valid (B minus L at 1 round: 0.59, Newcombe 95% 0.51–0.66). |
| Theorem names hidden, search tactics forbidden | Hiding the name does not hide the theorem. Tier L wrote proofs citing the hidden theorem by its exact name in 67 attempts on 13 statements, none of which it proved otherwise; tier B in 6 attempts on 6 statements. The self-proof gate rejected all of them. Both provers were trained on Mathlib, so acceptance on Mathlib theorems mixes proving with recall. |
| 0 of 50 negated statements accepted, both tiers | Low power: tier B proposed only 10 scripts against the 50 negations (40 responses had none), tier L 88 over 200 attempts. A sanity check, not evidence of soundness; soundness rests on the 12/12 calibration. |
| Budgets: B up to 4 rounds with extended thinking, L 8 rounds of sampling | Not matched in compute. "Four times better" has no fixed unit. |
| Prior art (Q-35, open) | No related-work section yet. |

## Claims v2 is built to test

- **C1 (harness fidelity).** Through quod's harness, Goedel-Prover-V2-8B
  reaches its published score on a standard benchmark within sampling error,
  at a matched sample budget.
- **C2 (paired gap).** On the same statements, tier B accepts more than tier L
  at every matched budget, measured in rounds, output tokens, and dollars or joules.
- **C3 (recall).** Acceptance on Mathlib theorems overstates proving ability:
  it drops on statements a prover cannot have memorized (restated or newer
  theorems), and the drop is larger for the smaller model.
- **C4 (quantization).** Q4_K_M costs tier L a measurable share of its
  acceptance against Q8_0 and bf16 from the same official weights.
- **C5 (cost).** Energy per accepted proof on consumer GPUs (RTX 4070, RX
  9070 XT) against API spend per accepted proof, with the hardware effect
  separated from the software backend.

## Experiments

**E1. Paired tier L run on tier B's set.** Tier L, the exact `test200-L2`
prover config (CID `06f70884…`), on `controls-1337` test, 8 rounds. Zero
spend. On the 4070 the L2 test took 12,827 s. Gives the paired table for C2
(exact McNemar at 1 and 4 rounds). The v1 tier L run stays as is: it is a
second independent sample.

**E2. Standard-benchmark anchor.** miniF2F-test (244), from a Lean 4 port,
through the same harness and gates, tier L at the sample budget Goedel's
authors report. First a feasibility step: count how many statements elaborate
at quod's pin (Lean v4.28.0, Mathlib `8f9d9cf`) and record the rest as
dropped, with reasons. If the drop is large, use the port's own pin as an
intake (decision 3: never compare locks across pins). Report the published
figure next to ours with its conditions.

**E3. Quantization.** Q4_K_M, Q8_0 and bf16 converted from
`Goedel-LM/Goedel-Prover-V2-8B@dfd02e6` by one llama.cpp commit, each with
its weights CID, on the E1 set and on E2. Q8_0 and bf16 need the RX 9070 XT
(16 GB) at the 32K context tier L uses. The rebuild also checks that the
registered Q4_K_M file is reproducible from the official source.

**E4. Recall probes.**
- *E4a, self-proof rate.* Already recorded per attempt; reported per prover
  per statement, as above, for every run.
- *E4b, equivalent restatements.* For each E1 statement, a restatement whose
  equivalence to the original is proved in Lean by a short fixed tactic
  (binder reordering, `↔` sides swapped, hypotheses curried or bundled,
  definitional unfolding), whose lock differs from every lock in the corpus.
  Paired acceptance, original against restated, per prover. Feasibility first:
  build the generator over the existing `MutantWalk.lean` machinery and
  report how many statements admit a restatement.
- *E4c, time split.* Theorems added to Mathlib after 2026-08-01 (after
  claude-opus-5's creation date in the tier B record and a year after
  Goedel-Prover-V2's release), at a newer pin, drawn by the A1 rule. Needs
  the harness at that pin, so it is the largest step and comes last.

**E5. Compute-matched curves.** For every run, acceptance against
cumulative output tokens and against dollars or joules, not only rounds.
Tier B's thinking tokens are recorded in `usage`; tier L's tokens are in
its attempts.

**E6. Hardware.** E1 on the RX 9070 XT, same weights and harness. Paired
with a 4070 run of E1 (accepted counts can differ, because sampling is not
bit-identical across backends), and bench runs on both cards with the CUDA,
ROCm and Vulkan builds so the hardware and the backend can be told apart
(`rtx4070-bench`).

## Statistics

Wilson 95% intervals for every rate; exact McNemar for paired differences;
Newcombe for differences between independent samples; pass@k from all
samples with the unbiased estimator where k is below the samples drawn. All
comparisons are reported, with no selection. Thresholds that gate a run are
frozen in its pre-manifest from a pilot drawn by the A1 rule (frame first,
depth-stratified pilot, Wilson lower bound), as for `controls-2026`.

## Q-26

v1's tier A and tier B misses stand as reported findings. Every v2 set is
drawn by the A1 rule. E1 reuses `controls-1337` only because tier B's
answers on it already exist; its threshold for tier L comes from the
`pilot-L2` freeze.

## Cost and order

| Step | Needs | Spend |
|---|---|---|
| E4a, E5 on v1 records | nothing | 0 |
| E3 rebuild and hash check | CPU, ~50 GB disk | 0 |
| E1 | a GPU, about 3.5 h on the 4070 | 0 |
| E2 feasibility, then E2 | Lean at the pin, then GPU hours | 0 |
| E6 | ROCm working on the RX 9070 XT (driver 26.2.2+, ROCm 7.2.1+ in WSL), homeserv's GPU lock working on that box | 0 |
| E4b | generator work, then GPU hours, then tier B on the restated set | tier B: about $33 per 200 statements at 3 rounds (`test200-B`), owner approval |
| E4c | harness at a newer pin, then both tiers | as E4b |

Paid runs follow AGENTS.md: a cap sealed in the pre-manifest, batches reused
by id, spend recorded from `usage`.

## Write-up

An arXiv preprint (cs.LO or cs.LG) built on C1 to C5, with the ledger's
gates as the method, the recall measures as the central finding, and every
number linked to its record's CID; then a workshop submission. The
related-work section closes Q-35.
