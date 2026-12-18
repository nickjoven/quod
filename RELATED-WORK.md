# Related work

This section places quod alongside work on evaluating Lean 4 theorem provers. It builds on `PRIOR-ART.md`, which already covers Lean Comparator, claimcheck, Formal Conjectures, and Ground False / ProofNet-Verified. Those sources are not repeated here.

Every entry below was checked against the primary source at the URL given beside it, on 2026-12-18. Numbers are quoted with the conditions the source states. Where a source leaves out a condition (sample budget, Lean version), the entry says so. Items that could not be checked against a primary source are listed under "Unverified" at the end.

## 1. Benchmarks for formal theorem proving

**Zheng, K., Han, J. M., Polu, S. "MiniF2F: a cross-system benchmark for formal Olympiad-level mathematics." ICLR 2022. arXiv:2109.00110.** Verified at https://arxiv.org/abs/2109.00110.
The benchmark has 488 Olympiad and course-level problem statements drawn from AIME, AMC and the IMO. It targets Metamath and Lean fully, and Isabelle and HOL Light partially, with GPT-f baselines. It is still the main headline benchmark for open provers. Its Lean 4 ports are community-maintained; one widely used port, https://github.com/yangky11/miniF2F-lean4, warns in its README that it "is NOT maintained regularly."
*Relation to quod:* quod does not evaluate on miniF2F directly. The planned standard-benchmark anchor would reproduce a published miniF2F number through quod's harness, so the ported statement set and its pin have to be recorded exactly.

**Azerbayev, Z., Piotrowski, B., Schoelkopf, H., Ayers, E. W., Radev, D., Avigad, J. "ProofNet: Autoformalizing and Formally Proving Undergraduate-Level Mathematics." arXiv:2302.12433, 2023.** Verified at https://arxiv.org/abs/2302.12433.
ProofNet has 371 examples, each pairing a Lean 3 formal statement with a natural-language statement and proof, drawn mainly from undergraduate textbooks in analysis, algebra and topology. It was built for autoformalization as well as proving.
*Relation to quod:* ProofNet is the source of the Ground False / ProofNet-Verified correction work already in `PRIOR-ART.md`. Here it matters as an example of a benchmark whose statements had to be repaired after release.

**Tsoukalas, G., Lee, J., Jennings, J., Xin, J., Ding, M., Jennings, M., Thakur, A., Chaudhuri, S. "PutnamBench: Evaluating Neural Theorem-Provers on the Putnam Mathematical Competition." NeurIPS 2024 Datasets and Benchmarks Track. arXiv:2407.11214.** Verified at https://arxiv.org/abs/2407.11214, with the live leaderboard at https://trishullab.github.io/PutnamBench/leaderboard.html and its data at https://raw.githubusercontent.com/trishullab/PutnamBench/main/docs/results.json.
The paper reports 1,692 hand-built formalizations of 640 Putnam problems in Lean 4 and Isabelle, with a Coq subset, and says that existing provers solve "only a handful." The leaderboard now lists 672 Lean problems, 346 of which contain an answer placeholder. Entries record budget, commit and sometimes the Lean version. For example, Goedel-Prover-V2 (32B) is listed at 86 solved, "pass@184, version 4.9.0, commit 0a59dcd". Goedel-Prover-V3 (27B, added 2026-12-08) is listed at 665 of 672 at "pass@4, up to 2M generated tokens per attempt."
*Relation to quod:* PutnamBench's leaderboard is the closest existing practice to quod's sealed records, since it ties each number to a commit and a budget. Unlike quod, it does not freeze pass thresholds before a test, and it has no negated-statement control. The leaderboard has no entry for Goedel-Prover-V2-8B.

**Yu, Z., Peng, R., Ding, K., Li, Y., Peng, Z., Liu, M., Zhang, Y., Yuan, Z., Xin, H., Huang, W., Wen, Y., Zhang, G., Liu, W. "FormalMATH: Benchmarking Formal Mathematical Reasoning of Large Language Models." arXiv:2505.02735, 2025 (technical report).** Verified at https://arxiv.org/abs/2505.02735.
FormalMATH has 5,560 Lean 4 problems. Statements are autoformalized, checked by multi-LLM semantic verification, filtered by "negation-based disproof," and then reviewed by humans; about 72.09% survive the automated filtering. The strongest provers reach 16.46% "under practical sampling budgets."
*Relation to quod:* FormalMATH filters out statements whose negation can be proved, which is close to quod's ¬T control. The difference is that quod runs ¬T as a halt-on-accept soundness control on every test theorem, not as a one-time dataset filter.

**Ospanov, A., Farnia, F., Yousefzadeh, R. "miniF2F-Lean Revisited: Reviewing Limitations and Charting a Path Forward." arXiv:2511.03108, 2025.** Verified at https://arxiv.org/abs/2511.03108, with the dataset at https://github.com/roozbeh-yz/miniF2F_v2.
The authors find discrepancies between formal and informal statements in "more than half of the problems in miniF2F" and release miniF2F-v2 in two variants, v2c (competition) and v2s (simplified). Full-pipeline accuracy is "about 36%" on the original and "70%" on the corrected set.
*Relation to quod:* This shows that miniF2F scores depend on which version of the statements is used. quod's anchor has to name the statement set (the original Lean 4 port, Kimina-fixed, or v2) along with the score.

**Poiroux, A., Weiss, G., Kunčak, V., Bosselut, A. "Reliable Evaluation and Benchmarks for Statement Autoformalization." EMNLP 2025, pp. 17947–17969.** Verified at https://aclanthology.org/2025.emnlp-main.907/.
The paper introduces the BEq+ metric, the ProofNetVerif dataset (3,752 annotated examples), ProofNet# (a corrected ProofNet), and RLM25 (619 research-level pairs from six formalization projects).
*Relation to quod:* BEq+ checks statement equivalence with Lean, which is the same question as quod's lock-equality and equivalence-probe machinery. quod settles exact identity by hash at a pin, and leaves non-identical equivalence to a checked proof.

**Letson, A., Sarra, L., Poiroux, A., Dressler, O., Lezeau, P., Aranha, D., Pu, F., Hill, A., Corredera Hidalgo, M., Berman, J., Tsoukalas, G., Taelman, L. "SorryDB: Can AI Provers Complete Real-World Lean Theorems?" arXiv:2603.02668, 2026.** Verified at https://arxiv.org/abs/2603.02668.
SorryDB is a "dynamically-updating benchmark of open Lean tasks" drawn from 78 GitHub formalization projects, evaluated on a 1,000-task snapshot. The abstract says the continuously updated stream mitigates contamination but gives no contamination measurement. An agentic Gemini Flash approach did best but was not strictly better than specialized provers or a curated tactic list.
*Relation to quod:* SorryDB's open-task stream is a time split of a different kind. quod's planned time split uses Mathlib theorems added after training cutoffs, which come with known proofs and so give a ground-truth positive set.

**Gehrunger, T., Dekoninck, J., Vechev, M. "ArXivLean." MathArena (ETH Zurich SRI Lab and INSAIT), published 2026-04-21.** Verified at https://matharena.ai/arxivlean/.
The benchmark formalizes statements from recent arXiv abstracts; the first release has 41 problems from March 2026 papers, refreshed quarterly. A proof counts only if it checks at Lean v4.29.0 with the original statement substituted, added axioms rejected, and Comparator run. The best results on the March set are 7 of 41 (GPT-5.4 and Aristotle).
*Relation to quod:* ArXivLean's checking (statement substitution, axiom rejection, Comparator) does the same job as quod's lock and axiom gates. Its freshness guarantee is the time-split idea applied to research statements. quod's version applies it to Mathlib, where proofs exist.

**Ammanamanchi, P. S., Bhat, S., Biderman, S. "Faults in Our Formal Benchmarking: Dataset Defects and Evaluation Failures in Lean Theorem Proving." ICML 2026. arXiv:2606.29493.** Verified at https://arxiv.org/abs/2606.29493.
The authors audit five widely used Lean benchmarks and their forks. Static checkers produce 4,833 findings, including 398 "mechanically certified issues such as counterexamples, vacuous theorems, and unsound axioms." They show that defects can both inflate and deflate reported scores, and they propose a fault taxonomy and release standards.
*Relation to quod:* This is the closest existing work to quod's gate philosophy. Their vacuous-theorem and unsound-axiom findings correspond to quod's `reduces_to_True` descriptor and axiom gate. quod should report which of their fault classes its gates catch by construction and which they do not.

## 2. Open LLM provers and their reported results

**Xin, H., Guo, D., Shao, Z., Ren, Z., Zhu, Q., Liu, B., Ruan, C., Li, W., Liang, X. "DeepSeek-Prover: Advancing Theorem Proving in LLMs through Large-Scale Synthetic Data." arXiv:2405.14333, 2024.** Verified at https://arxiv.org/abs/2405.14333.
A 7B DeepSeekMath model trained on 8 million synthetic formal statements with proofs reaches 46.3% whole-proof accuracy on Lean 4 miniF2F-test "with 64 samples" and 52% cumulatively. It also solves 5 of 148 FIMO problems.
*Relation to quod:* This is the start of the synthetic-data lineage behind tier L. Because the training data is autoformalized competition-style mathematics, Mathlib theorems are partly out of distribution for these models, and that domain gap is something quod measures.

**Xin, H., Ren, Z. Z., Song, J., Shao, Z., Zhao, W., Wang, H., Liu, B., Zhang, L., Lu, X., Du, Q., Gao, W., Zhu, Q., Yang, D., Gou, Z., Wu, Z. F., Luo, F., Ruan, C. "DeepSeek-Prover-V1.5: Harnessing Proof Assistant Feedback for Reinforcement Learning and Monte-Carlo Tree Search." arXiv:2408.08152, 2024.** Verified at https://arxiv.org/abs/2408.08152 and https://arxiv.org/html/2408.08152.
The paper reports 63.5% on miniF2F-test at a sample budget of 32 × 6400 with RMaxTS (Table 1), 50.0% ± 0.5% at budget 32 for single-pass whole-proof generation, and 25.3% on ProofNet. miniF2F was "manually converted to Lean 4.9.0"; no Mathlib commit is given in the text.
*Relation to quod:* Goedel-Prover-V2 says it follows this paper's Lean 4.9 setup, so this is where the environment of quod's anchor reproduction comes from.

**Ren, Z. Z., Shao, Z., Song, J., Xin, H., Wang, H., Zhao, W., Zhang, L., Fu, Z., Zhu, Q., Yang, D., Wu, Z. F., Gou, Z., Ma, S., Tang, H., Liu, Y., Gao, W., Guo, D., Ruan, C. "DeepSeek-Prover-V2: Advancing Formal Mathematical Reasoning via Reinforcement Learning for Subgoal Decomposition." arXiv:2504.21801, 2025.** Verified at https://arxiv.org/abs/2504.21801 and https://arxiv.org/html/2504.21801.
The 671B model reaches 88.9% on miniF2F-test at Pass@8192. The 7B model reaches 75.6% ± 0.5% at Pass@32 and 82.0% at Pass@8192 in CoT mode. On PutnamBench, "our initial run solved 49 problems using a sample budget of 1024 per problem," revised to 47 after excluding two misformulated problems. The paper introduces ProverBench, "a collection of 325 formalized problems" that includes 15 AIME 2024–25 problems. All results are "conducted with Lean 4.9.0-rc2."
*Relation to quod:* The 7B model is a tier L candidate in `LOCAL.md`. The revision from 49 to 47 shows that statement defects change headline numbers even for the authors who reported them.

**Lin, Y., Tang, S., Lyu, B., Wu, J., Lin, H., Yang, K., Li, J., Xia, M., Chen, D., Arora, S., Jin, C. "Goedel-Prover: A Frontier Model for Open-Source Automated Theorem Proving." arXiv:2502.07640, 2025.** Verified at https://arxiv.org/abs/2502.07640.
Goedel-Prover-SFT reaches 57.6% on miniF2F at Pass@32, rising to "over 60%" with RL, and solves 7 PutnamBench problems at Pass@512. The authors release proofs for 29.7K Lean Workbook problems.
*Relation to quod:* This is the predecessor of quod's tier L model. Its proofs of Lean Workbook problems are likely in the V2 training data, which matters for any contamination argument.

**Lin, Y., Tang, S., Lyu, B., Yang, Z., Chung, J.-H., Zhao, H., Jiang, L., Geng, Y., Ge, J., Sun, J., Wu, J., Gesi, J., Lu, X., Acuna, D., Yang, K., Lin, H., Choi, Y., Chen, D., Arora, S., Jin, C. "Goedel-Prover-V2: Scaling Formal Theorem Proving with Scaffolded Data Synthesis and Self-Correction." arXiv:2508.03613, 2025.** Verified at https://arxiv.org/abs/2508.03613, https://arxiv.org/html/2508.03613, https://huggingface.co/Goedel-LM/Goedel-Prover-V2-8B, and https://github.com/Goedel-LM/Goedel-Prover-V2.
For Goedel-Prover-V2-8B, the paper reports:
- miniF2F-test: 84.6% at pass@32 (Table 2 gives "84.6% ±0.6%"), 87.9% at pass@1024, 90.2% at pass@8192.
- Self-correction mode: 86.7% ± 0.2% at pass@32, 89.3% at pass@1024.
- First-round generation is capped at 30,000 tokens, and self-correction at 40,000 tokens in total. The paper states "the evaluations are done under Lean 4.9.0-rc1."
- The repository pins "mathlib4 @ 2f65ba7" and says the project follows "DeepSeek-Prover-V1.5, which uses Lean 4 version 4.9 and the corresponding Mathlib."
- The Hugging Face model card states a different 8B figure, "83.0% on MiniF2F test set at Pass@32," while the paper abstract and the GitHub README both say 84.6%.
- The model is Apache-2.0, built from Qwen3-8B-Base by way of Qwen3-8B.
- Neither the paper text, the model card, the README, nor the PutnamBench leaderboard gives a PutnamBench number for the 8B model. The PutnamBench figures are for 32B: 86 at pass@184 in the abstract and leaderboard (the model card says Pass@192), 57 at Pass@32 with self-correction, and 43 at Pass@32 standard.

*Relation to quod:* This is quod's tier L model, run quantized at Q4_K_M under llama.cpp. The planned anchor would reproduce the 84.6% pass@32 figure through quod's harness at Lean 4.9.0-rc1 and mathlib4 2f65ba7. quod's own Mathlib numbers (test 0.095 / 0.135 / 0.17 at 1 / 4 / 8 rounds) come from a newer pin, with a different prompt and quantization, so the gap between the two is what the anchor is meant to break down.

**Wang, H., Unsal, M., Lin, X., Baksys, M., Liu, J., Dos Santos, M., Sung, F., Vinyes, M., Ying, Z., Zhu, Z., Lu, J., de Saxcé, H., Bailey, B., Song, C., Xiao, C., Zhang, D., Zhang, E., Pu, F., Zhu, H., Liu, J., Bayer, J., Michel, J., Yu, L., Dreyfus-Schmidt, L., Tunstall, L., Pagani, L., Machado, M., Bourigault, P., Wang, R., Polu, S., Barroyer, T., Li, W.-D., Niu, Y., Fleureau, Y., Hu, Y., Yu, Z., Wang, Z., Yang, Z., Liu, Z., Li, J. "Kimina-Prover Preview: Towards Large Formal Reasoning Models with Reinforcement Learning." arXiv:2504.11354, 2025.** Verified at https://arxiv.org/abs/2504.11354.
An RL-trained model built on Qwen2.5-72B reaches 80.7% on miniF2F "with pass@8192." The authors release 1.5B and 7B distilled versions.
*Relation to quod:* The Kimina distills are tier L candidates in `LOCAL.md`, and PutnamBench lists Kimina-Prover-7B-Distill at 10 solved at pass@192. Pass@8192 is far beyond the 1 / 4 / 8 round ladder quod can afford on a consumer GPU, which is why quod needs compute-matched curves.

**Chen, J. and 21 co-authors (ByteDance Seed). "Seed-Prover 1.5: Mastering Undergraduate-Level Theorem Proving via Learning from Experience." arXiv:2512.17260, 2025.** Verified at https://arxiv.org/abs/2512.17260.
The abstract reports 88% of PutnamBench, 80% of Fate-H, 33% of Fate-X, and 11 of 12 Putnam 2025 problems within 9 hours. The PutnamBench leaderboard lists 581 solved at "10 H20 days per problem," Lean "version: 4.22," with no open data.
*Relation to quod:* Closed systems like this report per-problem compute in GPU-days, not in joules or dollars per verified proof. quod's planned cost metric would put such systems and consumer-GPU provers on the same axis.

**Hubert, T. and 37 co-authors (Google DeepMind). "Olympiad-level formal mathematical reasoning with reinforcement learning." Nature, 2025. DOI 10.1038/s41586-025-09833-y.** Verified at https://research.google/pubs/olympiad-level-formal-mathematical-reasoning-with-reinforcement-learning/.
AlphaProof is an AlphaZero-style RL agent for Lean, trained on millions of autoformalized problems and using test-time RL on generated problem variants. With AlphaGeometry 2 it reached silver-medal level at IMO 2024, solving three of five non-geometry problems. The result "required multi-day computation."
*Relation to quod:* Test-time RL generates problem variants at inference time, which is the generative counterpart of quod's restatement probes. It also means the compute behind a headline result can be very large, which is why quod reports cost per verified proof.

**Park, S., Ortega, T., Porto, R., Chung, J.-H., Lee, Y., Wu, Y., Yin, Q., Khaitan, A., Kontorovich, A., Arora, S., Chen, D., Fowl, L. "Goedel-Prover-V3." Project page, 2026; the page says "Paper forthcoming."** Verified at https://princeton-pli.github.io/Goedel-Prover-V3/.
The page describes a 27B open-weights model (with an FP8 version for one H100) that reports 665/672 on PutnamBench at pass@4, 95/100 on FATE-H and 59/100 on FATE-X at pass@1, and 17/46 on ArXivLean 0626 at pass@1.
*Relation to quod:* PutnamBench is now close to saturated. Benchmarks that cannot be saturated by memorization alone, such as quod's name-hidden Mathlib sample with time splits, become more useful as a result.

## 3. Tooling for proof search and interaction

**Yang, K., Swope, A. M., Gu, A., Chalamala, R., Song, P., Yu, S., Godil, S., Prenger, R., Anandkumar, A. "LeanDojo: Theorem Proving with Retrieval-Augmented Language Models." NeurIPS 2023 Datasets and Benchmarks Track (oral). arXiv:2306.15626.** Verified at https://arxiv.org/abs/2306.15626.
LeanDojo extracts a benchmark of 98,734 theorems and proofs from Lean's math library and includes a "novel premises" split, which tests generalization to theorems that rely on premises never seen in training. The ReProver retrieval-augmented prover trains in about one GPU-week.
*Relation to quod:* quod also samples theorems from Mathlib and hides their names, so LeanDojo is the nearest prior benchmark in design. Its novel-premises split addresses premise leakage, and quod's planned time split and restatement probes address statement memorization. quod defers LeanDojo-style search (tier C in `ATTEMPTS.md`) and draws its Clay registry from lean-dojo.

**Song, P., Yang, K., Anandkumar, A. "Lean Copilot: Large Language Models as Copilots for Theorem Proving in Lean." NeuS 2025. arXiv:2404.12534.** Verified at https://arxiv.org/abs/2404.12534.
LLM tactic suggestion runs natively in Lean. On Mathematics in Lean, it needs an average of 2.08 manually entered steps versus 3.86 for aesop, and automates 74.2% of proof steps versus 40.1% for aesop.
*Relation to quod:* quod's tier A ladder includes aesop and `exact?`, and Lean Copilot is the in-editor alternative. quod's self-proof gate would apply equally to tactics it suggests.

**Aniva, L., Sun, C., Miranda, B., Barrett, C., Koyejo, S. "Pantograph: A Machine-to-Machine Interaction Interface for Advanced Theorem Proving, High Level Reasoning, and Data Extraction in Lean 4." arXiv:2410.16429, 2024.** Verified at https://arxiv.org/abs/2410.16429.
Pantograph is an interface to Lean 4 designed for search algorithms such as Monte Carlo Tree Search, and for proving theorems from sketches.
*Relation to quod:* quod's `AttemptWalk.lean` runs its own single-process search and records each step as a transition. Pantograph is the general-purpose interface quod could adopt for tier S.

**Kumarappan, A., Tiwari, M., Song, P., George, R. J., Xiao, C., Anandkumar, A. "LeanAgent: Lifelong Learning for Formal Theorem Proving." arXiv:2410.06209, 2024.** Verified at https://arxiv.org/abs/2410.06209.
A curriculum-ordered lifelong learner generates proofs for 155 previously unproven theorems across 23 Lean repositories.
*Relation to quod:* The distillation loop in `LOCAL.md` (L4) is a lifelong-learning setup. LeanAgent's stability and backward-transfer metrics are the comparison quod's leakage rule ("no control-set theorem in the training set") would need.

**leanprover-community. "repl: A simple REPL for Lean 4, returning information about errors and sorries."** Verified at https://github.com/leanprover-community/repl.
The REPL speaks JSON over stdin/stdout. It has command mode with environment reuse, an experimental tactic mode on proof states, and pickling of environments and proof states to `.olean`.
*Relation to quod:* The Goedel-Prover-V2 evaluation runs through a REPL scheduler (`lean_compiler/repl_scheduler.py`). quod verifies with whole-module builds plus gates instead. If anchor numbers differ, a REPL-versus-build difference in what counts as accepted is one candidate explanation.

**Dos Santos, M., de Saxcé, H., Wang, H., Wang, R., Baksys, M., Unsal, M., Liu, J., Liu, Z., Li, J. "Kimina Lean Server: A High-Performance Lean Server for Large-Scale Verification." 5th MATH-AI Workshop at NeurIPS 2025. arXiv:2504.21230.** Verified at https://arxiv.org/abs/2504.21230.
The server is a REST server over parallel Lean REPLs with import caching. It reports "a 1.5 to 2 times speedup in verification time" over earlier tools and is used for RL training of Kimina-Prover.
*Relation to quod:* Verification throughput is the bottleneck in RL pipelines, and pipelines built for throughput tend to skip slow checks such as module replay. quod keeps those checks and pays for them in wall-clock time, which a cost-per-verified-proof figure should report.

**Hu, J., Zhu, T., Welleck, S. "miniCTX: Neural Theorem Proving with (Long-)Contexts." arXiv:2408.03350, 2024.** Verified at https://arxiv.org/abs/2408.03350.
miniCTX tests proving theorems from real Lean projects that depend on context "not seen during training." Its ntp-toolkit lets new projects be added to keep contexts unseen.
*Relation to quod:* quod's planned post-cutoff Mathlib split is the same idea applied to one library and dated by commit. ntp-toolkit is a candidate extraction tool for it.

## 4. Contamination and memorization

**Jain, N., Han, K., Gu, A., Li, W.-D., Yan, F., Zhang, T., Wang, S., Solar-Lezama, A., Sen, K., Stoica, I. "LiveCodeBench: Holistic and Contamination Free Evaluation of Large Language Models for Code." arXiv:2403.07974, 2024.** Verified at https://arxiv.org/abs/2403.07974.
LiveCodeBench "continuously collects new problems over time" from LeetCode, AtCoder and CodeForces. Each problem has a release date, so a model can be scored only on problems published after its training cutoff.
*Relation to quod:* quod's planned time split adapts this method to Mathlib, using the commit that added each theorem as the release date.

**Zhang, H., Da, J., Lee, D., Robinson, V., Wu, C., Song, W., Zhao, T., Raja, P., Zhuang, C., Slack, D., Lyu, Q., Hendryx, S., Kaplan, R., Lunati, M., Yue, S. "A Careful Examination of Large Language Model Performance on Grade School Arithmetic." NeurIPS 2024 Datasets and Benchmarks Track. arXiv:2405.00332.** Verified at https://arxiv.org/abs/2405.00332.
GSM1k is a newly written counterpart of GSM8k. Leading models show "accuracy drops of up to 8%" on it, and the gap correlates with each model's probability of generating GSM8k examples (Spearman's r² = 0.36).
*Relation to quod:* quod's restatement probe works on the same principle as GSM1k, a fresh set from the same distribution. The difference is that quod's restatements come with a Lean-checked equivalence, so equal difficulty does not have to be assumed.

**Zhao, H., Geng, Y., Tang, S., Lin, Y., Lyu, B., Lin, H., Jin, C., Arora, S. "Ineq-Comp: Benchmarking Human-Intuitive Compositional Reasoning in Automated Theorem Proving on Inequalities." NeurIPS 2025 Datasets and Benchmarks Track. arXiv:2505.12680.** Verified at https://arxiv.org/abs/2505.12680.
Provers lose accuracy on simple compositions of inequalities they can prove individually. DeepSeek-Prover-V2-7B shows a "20% performance drop (pass@32)," and the gap persists at 671B.
*Relation to quod:* This comes from the Goedel group and shows that close variants of solvable problems are not equally solvable. The variants are compositions rather than equivalences, so they change difficulty by design, while quod's probes try to hold the mathematical content fixed.

**Olejniczak, K., Dimitrov, R., Huang, X., Cuenca Grau, B., Kim, J., Ceylan, İ. İ. "What are the Right Symmetries for Formal Theorem Proving?" arXiv:2605.22257, 2026.** Verified at https://arxiv.org/abs/2605.22257 and https://arxiv.org/html/2605.22257.
The paper defines proof equivariance and success invariance for LLM provers and finds that current provers satisfy neither. It builds miniF2F-rw, in which each of the 488 problems "is paired with 5-15 rewrites, each with a Lean certificate of semantic equivalence," about 5,700 statements in all. At PASS@8, DeepSeek-Prover-V2-7B scores 78.4 on seeds versus 71.1 on random rewrites (validation) and 61.7 versus 59.7 (test). Per-statement success varies from 63/64 to 3/64 across equivalent forms.
*Relation to quod:* This is the most direct prior work for quod's restatement probes. Equivalence-preserving rewrites with a Lean certificate already exist for miniF2F, so quod cannot claim machine-checked restatement as new in itself. What quod adds is applying it to name-hidden Mathlib theorems, pairing it with a time split, and reading the gap as a contamination signal under frozen thresholds and a negated control. The paper frames the gap as a robustness problem, not as contamination.

**Zhou, X., Li, Z., Wang, X., He, Y., Wu, Y., Cheng, Y., Xu, Y., Zhao, J., Gu, J. "RePro: Proof-Verified Benchmark Rewriting for Reliable Evaluation of LLM Mathematical Problem Solving." EMNLP 2026 Main Conference. arXiv:2609.00062.** Verified at https://arxiv.org/abs/2609.00062.
RePro uses Lean-oriented provers to rewrite GSM8K and MATH problems and regenerate their answers, with correctness "ensured by Lean-verified proofs." Retained rewrites reach 100% well-definedness, feasibility and answer correctness, and several models lose accuracy on them, which the authors suggest may partly reflect memorization.
*Relation to quod:* RePro uses Lean proofs to certify rewrites of natural-language benchmarks for contamination detection, which is the same goal pointed at informal math. quod's probes target formal provers, and the equivalence itself is the Lean theorem.

**Li, Z., Li, Z., Yang, K., Ma, X., Su, Z. "Learning to Disprove: Formal Counterexample Generation with Large Language Models." arXiv:2603.19514, 2026.** Verified at https://arxiv.org/abs/2603.19514.
The authors train LLMs to produce Lean-verifiable counterexamples, using a "symbolic mutation strategy" that drops hypotheses from existing theorems to create false variants.
*Relation to quod:* quod's mutant walker uses the same move: binder-level hypothesis deletion plus connective and constant swaps. quod uses mutants to label prover-relative verdicts and to test whether a hypothesis is used at all, not to train a disprover.

## 5. Verifying the verifier

**leanprover. "lean4checker: Recheck a compiled Lean olean file using the Lean kernel."** Verified at https://github.com/leanprover/lean4checker.
The tool replays a module's environment so that the kernel rechecks every declaration, which detects "environment hacking." The README states plainly: "This is not an external verifier, as it uses the Lean kernel itself." The repository is deprecated; its function now ships as `leanchecker` from Lean v4.28.0, and the repo was archived on 2026-03-25.
*Relation to quod:* quod's README called lean4checker an "External kernel" and its replay "independent." Upstream says it is the same kernel run again on a replayed environment; the README now says so (EVAL-V2.md, E0). quod's pins older than v4.28 use lean4checker builds, and newer pins would use `leanchecker`.

**GasStationManager. "SafeVerify."** Verified at https://github.com/GasStationManager/SafeVerify.
SafeVerify compares a target `.olean` with a submission. It replays both through `Environment.replay`, requires matching names, kinds and types, restricts axioms to `propext`, `Quot.sound` and `Classical.choice`, and rejects `partial` and `unsafe` definitions. It warns that `implemented_by` and `extern` are hard to detect at the olean level and that compilation should be sandboxed.
*Relation to quod:* quod's lock equality, axiom-triple gate and replay combine the same checks. SafeVerify matches by name and type, while quod matches by lock and also screens for self-proof. Its documented gaps and the exploit below make it the natural reference point when stating what quod's gates do and do not add. Q-35 lists it as an open prior-art item.

**Hanson, J. E. and others. "SafeVerify-passing kernel soundness exploit." Lean Zulip, #lean4, 2026-01-04 to 2026-01-05.** Verified at https://leanprover-community.github.io/archive/stream/270676-lean4/topic/SafeVerify-passing.20kernel.20soundness.20exploit.html.
A file used `unsafeCast` and `addDecl` to inject a malformed `Nat` and then proved `FermatLastTheorem` by `decide`. It printed only `propext` as an axiom and passed both lean4checker and SafeVerify. Comparator rejected it, because exporting through lean4export normalizes the value. Henrik Böving argued that "the only mean to defend against this type of attack consistently is to not load olean files." SafeVerify was then patched.
*Relation to quod:* quod's gates read `#print axioms` and replay oleans, which is the attack surface shown here. quod needs an N-control based on this exploit, or a Comparator/lean4export path, before it can describe its replay as adversarially robust.

**Brossard, J. (advisory), discovered by @kiranandcode. "Lean 4 kernel: missing projection validation in nested inductives." oss-security, 2026-08-02.** Verified at https://openwall.com/lists/oss-security/2026/08/02/1.
All Lean 4 versions up to v4.31.0, and nightlies through 2026-07-27, accept a proof of `0 = 1` that "does not depend on any axioms"; "leanchecker also accepts the proof," and a forged Collatz proof "also passed the independently implemented Nanoda checker" (https://github.com/ammkrn/nanoda_lib). The fix is in nightly-2026-07-29, with no stable release at the time of the advisory.
*Relation to quod:* quod's Millennium pin is Lean v4.31.0, inside the affected range, and by ancestry no stable tag before v4.34.0 contains the fix (lean4 PR 14577). An axiom-clean result plus checker replay does not rule out a kernel bug at that pin. Any `proven` status at an affected pin should carry this caveat, or be re-checked on a fixed kernel.

**Carneiro, M. "Lean4Lean: Verifying a Typechecker for Lean, in Lean." arXiv:2403.14064, 2024 (v3 2025; submitted to CPP 2026).** Verified at https://arxiv.org/abs/2403.14064.
Lean4Lean is an external typechecker for Lean written in Lean, described as the first complete alternative to the C++ kernel. It runs about 20% to 50% slower and can check Mathlib, and the verification work found one soundness bug.
*Relation to quod:* This is the kind of independent kernel quod's README implies it has. Adding a Lean4Lean or nanoda replay would make the "independent" claim true.

**Vamshi, B. K., Yang, H. "Reward-Oracle MCTS for Formal Theorem Proving: Sample-Efficient Search and the Need for Kernel-Level Proof Auditing." arXiv:2608.28639, 2026.** Verified at https://arxiv.org/abs/2608.28639.
The paper reports 87.1% on miniF2F with Goedel-Prover-V2-8B at PAB@256. It finds DeepSeek-Prover-V2-7B PutnamBench proofs that "pass compilation and the standard sorry-token scan while depending on sorryAx," and removes 4 and 8 such proofs at PAB@32 and PAB@128 for whole-proof sampling, and 11 and 19 for MCTS.
*Relation to quod:* This independently confirms that compile-and-grep checking overcounts, which is the failure quod's axiom gate is built to catch (`sorryAx` is graded "incomplete"). It is also a third-party Goedel-Prover-V2-8B miniF2F figure that quod's anchor can be compared against.

**Lin, H., Belkin, M. "Proof or Hack? Hacks are Contagious, Intelligence is Less So." arXiv:2612.15466, 2026.** Verified at https://arxiv.org/abs/2612.15466.
A single hacked "proof" shown as a demonstration lets weaker models fool the verifier on problems they cannot solve, while correct-proof demonstrations do not transfer as easily. The abstract reports no quantitative rates.
*Relation to quod:* Tier B and tier L both see Lean error feedback across rounds. If an accepted hack ever entered quod's distillation set (LOCAL.md L4), this paper suggests it would spread, so the gates have to run before any proof becomes training data.

## 6. Evaluation methodology

**Chen, M. and 57 co-authors. "Evaluating Large Language Models Trained on Code." arXiv:2107.03374, 2021.** Verified at https://arxiv.org/abs/2107.03374 and https://ar5iv.labs.arxiv.org/html/2107.03374.
Section 2.1 defines the unbiased pass@k estimator: generate n ≥ k samples (the paper uses "n=200 and k≤100"), count the c correct ones, and average 1 − C(n−c, k)/C(n, k) over problems. It notes that the plug-in 1 − (1 − p̂)^k "is biased" (Appendix A).
*Relation to quod:* quod reports success at 1 / 4 / 8 (or 16) rounds with error feedback, which is sequential refinement, not independent sampling, so the estimator does not apply directly. EVAL-V2.md (E5) therefore reports acceptance by round and by cumulative output tokens with Wilson intervals, and uses the estimator only where samples are independent (E2's pass@k).

**Bowyer, S., Aitchison, L., Ivanova, D. R. "Position: Don't Use the CLT in LLM Evals With Fewer Than a Few Hundred Datapoints." ICML 2025 (spotlight position paper). arXiv:2503.01747.** Verified at https://arxiv.org/abs/2503.01747.
CLT-based error bars "dramatically" underestimate uncertainty on small benchmarks. The authors recommend alternative frequentist and Bayesian intervals and provide the `bayes_evals` library.
*Relation to quod:* quod's pilot has 50 theorems and its test has 200, which is the regime this paper warns about. quod's use of Wilson intervals, and of the 80% Wilson lower bound as the frozen threshold (amendment A1), follows its advice.

**Hariri, M., Samandar, A., Hinczewski, M., Chaudhary, V. "Don't Pass@k: A Bayesian Framework for Large Language Model Evaluation." ICLR 2026. arXiv:2510.04265.** Verified at https://arxiv.org/abs/2510.04265.
The authors argue that pass@k "produces unstable and potentially misleading rankings" with few trials, and propose Dirichlet-posterior estimates with credible intervals, checked on AIME, HMMT and BrUMO.
*Relation to quod:* This is an alternative to the Wilson intervals quod uses. quod could report both, especially when comparing tiers across hardware with small per-tier samples.

**Brown, B., Juravsky, J., Ehrlich, R., Clark, R., Le, Q. V., Ré, C., Mirhoseini, A. "Large Language Monkeys: Scaling Inference Compute with Repeated Sampling." arXiv:2407.21787, 2024.** Verified at https://arxiv.org/abs/2407.21787.
Coverage grows with sample count "over four orders of magnitude." On SWE-bench Lite, DeepSeek-Coder-V2-Instruct goes from 15.9% with one sample to 56% with 250. Without automatic verifiers, majority voting plateaus.
*Relation to quod:* Lean is an automatic verifier, so coverage keeps rising with budget. That makes it misleading to compare provers at different budgets (pass@8192 versus quod's 1 / 4 / 8 rounds), and quod's compute-matched curves are meant to avoid this.

**Snell, C., Lee, J., Xu, K., Kumar, A. "Scaling LLM Test-Time Compute Optimally can be More Effective than Scaling Model Parameters." arXiv:2408.03314, 2024.** Verified at https://arxiv.org/abs/2408.03314.
In a FLOPs-matched evaluation, a smaller model with well-allocated test-time compute can beat a 14x larger model on problems where it has non-trivial success.
*Relation to quod:* This is the basis for comparing tier L (8B, local) and tier B (frontier API) at matched compute or cost rather than at matched sample counts. quod's measure of compute is energy and dollars, not FLOPs.

**Bertinetto, L., Henriques, J., Albanie, S., Paganini, M., Varol, G. (organizers). "The pre-registration experiment: an alternative publication model for machine learning research." NeurIPS 2020 Workshop.** Verified at https://neurips.cc/virtual/2020/workshop/16158.
In this model a paper is "submitted for peer-review without any experimental results," and reviewers judge the protocol, so that negative results become publishable.
*Relation to quod:* quod freezes P from a pilot and seals budgets and caps before the test, which is a lightweight form of pre-registration. quod's test results that fall below the frozen P (tier A, tier B) are reported as failures, as pre-registration intends.

**Hofman, J. M., Chatzimparmpas, A., Sharma, A., Watts, D. J., Hullman, J. "Pre-registration for Predictive Modeling." arXiv:2311.18807, 2023.** Verified at https://arxiv.org/abs/2311.18807.
The authors adapt pre-registration from explanatory to predictive modeling, offer a lightweight template, and report a qualitative study with ML researchers, noting its limits.
*Relation to quod:* quod's sealed pre-manifest (P, budget, cap in cents, runner hashes) is close to such a template. The paper's discussion of limits supports quod's amendment A1, which changed the pilot frame after the fact and recorded the change.

## 7. Inference cost, energy and quantization

**Luccioni, A. S., Jernite, Y., Strubell, E. "Power Hungry Processing: Watts Driving the Cost of AI Deployment?" ACM FAccT 2024. arXiv:2311.16863.** Verified at https://arxiv.org/abs/2311.16863.
The paper measures the energy and carbon of 1,000 inferences per task and finds multi-purpose generative models "orders of magnitude more expensive" than task-specific systems.
*Relation to quod:* It sets the per-inference convention. quod's planned metric divides energy by verified proofs instead of by inferences, so failed attempts and gate rejections count against the prover.

**Chung, J.-W., Ma, J. J., Wu, R., Liu, J., Kweon, O. J., Xia, Y., Wu, Z., Chowdhury, M. "The ML.ENERGY Benchmark: Toward Automated Inference Energy Measurement and Optimization." NeurIPS 2025 Datasets and Benchmarks (spotlight). arXiv:2505.06371.** Verified at https://arxiv.org/abs/2505.06371.
The benchmark measures energy for 40 model architectures across 6 tasks and reports savings of "sometimes more than 40%" from automated configuration changes that leave outputs unchanged.
*Relation to quod:* This is the methodological reference for measured, not estimated, inference energy. It targets datacenter serving, while quod measures single consumer GPUs (RTX 4070, RX 9070 XT) against an API whose energy cannot be observed.

**Zähl, P. M., Dalipaj, E., Hennig, A., Bayer, T. "Energy Efficiency of Locally Deployed LLMs: A Preliminary Quantitative GPU Power Benchmark on Consumer Hardware." arXiv:2608.00008, 2026.** Verified at https://arxiv.org/abs/2608.00008.
The authors measure 18 models from 0.5B to 7B on one RTX 4060 Ti 16GB under Ollama, with `nvidia-smi` sampled at 2 Hz. They report J/tok from 0.2747 (qwen2.5:0.5b) up to 8.6x higher for a 7B Mistral, and unusually high per-prompt energy for a reasoning model.
*Relation to quod:* This is the closest existing measurement setup to quod's (consumer NVIDIA card, board-power sampling). It stops at energy per token, and quod would carry it through to energy per verified proof.

**Liu, R., Sun, Y., Zhang, M., Bai, H., Yu, X., Yu, T., Yuan, C., Hou, L. "Quantization Hurts Reasoning? An Empirical Study on Quantized Reasoning Models." COLM 2025. arXiv:2504.04823.** Verified at https://arxiv.org/abs/2504.04823.
The study covers reasoning models from 1.5B to 70B on AIME, MATH-500, GPQA and LiveCodeBench, and finds "lossless quantization can be achieved with W8A8 or W4A16," with lower bit widths introducing "significant accuracy risks."
*Relation to quod:* This is the nearest evidence on how quod's Q4_K_M weights might affect its prover. It covers informal reasoning, not formal proving, so quod's planned Q4_K_M against Q8_0 comparison on a Lean prover (EVAL-V2.md, E3; bf16 does not fit the 16 GB card) has no direct precedent.

**Kurtic, E., Marques, A., Pandit, S., Kurtz, M., Alistarh, D. "'Give Me BF16 or Give Me Death'? Accuracy-Performance Trade-Offs in LLM Quantization." ACL 2025. arXiv:2411.02355.** Verified at https://arxiv.org/abs/2411.02355.
Over 500,000 evaluations on Llama-3.1 show FP8 "effectively lossless," INT8 with about 1–3% degradation, and INT4 weight-only competitive with 8-bit.
*Relation to quod:* It gives a prior for the Q8 versus bf16 comparison. Its formats (vLLM-style W8A8, W4A16) differ from llama.cpp K-quants, so the result does not transfer directly to quod's setup.

**Kurt, U. "Which Quantization Should I Use? A Unified Evaluation of llama.cpp Quantization on Llama-3.1-8B-Instruct." arXiv:2601.14277, 2026.** Verified at https://arxiv.org/abs/2601.14277.
The paper evaluates 3- to 8-bit K-quant and legacy GGUF formats against FP16 on reasoning, knowledge, instruction-following and truthfulness benchmarks, plus perplexity and CPU throughput. The abstract gives no numbers.
*Relation to quod:* This is the only systematic study found for the exact format quod uses (GGUF K-quants under llama.cpp), but its tasks are informal, and the Lean-prover case is still open.

**ggml-org/llama.cpp contributors. "Performance of llama.cpp on AMD ROCm (HIP)." GitHub Discussion #15021, opened 2025-08-01.** Verified at https://github.com/ggml-org/llama.cpp/discussions/15021.
This is a crowd-sourced `llama-bench` scoreboard (Llama 2 7B Q4_0, full offload) across AMD GPUs. The RX 9070 XT entry reports pp512 5055.19 t/s and tg128 101.27 t/s without flash attention.
*Relation to quod:* No peer-reviewed comparison of ROCm and CUDA inference on consumer cards was found, and this thread is the best-documented public data. It measures throughput, not energy or task accuracy, so quod's RTX 4070 versus RX 9070 XT comparison per verified proof would be new.

## Gaps quod could fill

**Where the literature leaves room.**

1. *Contamination probes on library theorems under a pre-registered protocol.* Lean-certified equivalent rewrites now exist for miniF2F (Olejniczak et al. 2026), and Lean-verified rewrites exist for informal benchmarks (RePro). No work found applies certified restatement to Mathlib theorems with the theorem's name hidden. None combines it with a time split, frozen pass thresholds, and a negated-statement control, and none reads the gap explicitly as a contamination estimate per prover.
2. *A Mathlib time split dated by commit.* LiveCodeBench-style dating has been applied to research statements (ArXivLean), open `sorry`s (SorryDB) and unseen project contexts (miniCTX). No work found evaluates provers on Mathlib theorems added after each model's cutoff, which would give known-true targets with real proofs and dated provenance.
3. *Energy and dollars per verified proof.* Energy studies stop at joules per token or per inference (Luccioni et al., ML.ENERGY, Zähl et al.). Prover papers report sample counts or GPU-days (Seed-Prover 1.5's "10 H20 days per problem"). No work found reports energy per gate-accepted proof, across NVIDIA, AMD and an API, with failed attempts counted.
4. *Quantization effects on a formal prover.* Quantization studies cover informal reasoning (Liu et al., Kurtic et al., Kurt). No work found measures how quantization (Q4, Q8, bf16) changes pass rates of a Lean prover, where a single wrong token makes the proof fail to check.
5. *A published score reproduced through an independent harness.* Published prover scores are reported by their own authors in their own environments (for example Lean 4.9.0-rc1 and mathlib4 2f65ba7 for Goedel-Prover-V2). Even the 8B miniF2F figure differs between Goedel's sources (84.6% in the paper and README, 83.0% on the model card), and a third party reports 87.1% at PAB@256 under a different search. Reproducing 84.6% pass@32 through quod's gates would show how much of the number survives an axiom audit and replay.
6. *Calibrated gates with both polarities.* The benchmark-fault literature (Ammanamanchi et al.) audits datasets after the fact. quod's gate suite is calibrated in advance on positive and negative controls, with reasons attached, and that design is not reported elsewhere for prover evaluation.

**Where quod's claims would overlap existing work, and should be scoped.**

- *Machine-checked restatement is not new by itself.* miniF2F-rw provides Lean equivalence certificates for 5 to 15 rewrites per problem. quod's novelty is the application (Mathlib, name hidden, time split, contamination framing), not the mechanism.
- *Axiom and `sorry` auditing are established practice.* SafeVerify, ArXivLean's checker, Comparator and the Reward-Oracle MCTS audit all reject `sorryAx` and non-standard axioms. quod's axiom gate is standard practice. Its distinctive pieces are lock equality and the self-proof screen.
- *"Independent replay" needs correcting.* lean4checker "is not an external verifier, as it uses the Lean kernel itself." A crafted olean passed lean4checker and SafeVerify in January 2026, and a kernel bug (advisory: releases through v4.31.0; by ancestry no stable tag before v4.34.0 has the fix) let an axiom-free false proof pass `leanchecker` (and a forged Collatz proof pass nanoda). quod now describes its replay as kernel re-checking (README, EVAL-V2.md E0); a Comparator, nanoda or Lean4Lean path would be needed for independence, and `proven` statuses at affected pins should be flagged.
- *Negation and mutation controls have precedents.* FormalMATH filters by negation-based disproof, and Learning to Disprove generates false variants by dropping hypotheses, as quod's mutant walker does. quod's contribution is using ¬T as a per-test, halt-on-accept soundness control.
- *Statement-defect findings are well covered.* Ammanamanchi et al., Ospanov et al., Poiroux et al. and the DeepSeek-Prover-V2 PutnamBench revision (49 to 47) document how defects move scores. quod's `reduces_to_True` and hypothesis descriptors should be mapped onto the Ammanamanchi taxonomy, not presented as a new taxonomy.
- *Interval and pre-registration practice.* Wilson intervals at n = 50 and 200 follow Bowyer et al., and freezing P is a form of pre-registration (NeurIPS 2020 workshop; Hofman et al.). quod applies these practices consistently but does not invent them.

## Unverified

These items came up in research but could not be checked against a primary source. They are not cited in the main text.

- **AlphaProof benchmark numbers.** A search snippet attributed to Nature Table 1 gives 99.6% on miniF2F-test, 58.3% on formal-IMO and 56.1% on PutnamBench "with TTRL at 500 TPU days." The Nature page redirected to a login wall and the table could not be read, so these numbers are not used.
- **A Hugging Face community report of 23 miniF2F Lean 4 statements with "confirmed faithfulness defects"** (https://huggingface.co/datasets/cat-searcher/minif2f-lean4/discussions/2). Not fetched, and not peer-reviewed.
- **Kimina-Prover's fixes to 5 unprovable miniF2F statements.** Attributed to the Kimina-Prover paper in a search summary of Ospanov et al. Not checked in the Kimina paper itself.
- **Post-cutoff selection in LeanSearch v2's Mathlib benchmark (arXiv:2605.13137) and in RLM25.** Search snippets said the theorems or projects postdate model cutoffs. Neither abstract confirms this, so neither is cited as a time-split precedent.
- **A PutnamBench score for Goedel-Prover-V2-8B.** None was found in the paper text read, the model card, the GitHub README, or the PutnamBench leaderboard data. The arXiv HTML was read only through its first 100,000 characters, so an appendix table cannot be ruled out.
- **A peer-reviewed ROCm versus CUDA inference comparison on consumer GPUs.** None was found. Only vendor blogs, community threads and personal benchmark repos turned up.
- **A study of quantization effects on a Lean theorem prover.** None was found.
- **SafeVerify, comparator and Lean4Lean being used together in published LLM-prover evaluations, beyond those named above.** Not surveyed.
