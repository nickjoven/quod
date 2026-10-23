# Independent source assessment, before exposure to the analyst draft

Received from reviewer `/root/ns_source_review_pass2`, read-only, after the
plan-freeze commit `d16ecab`. The following is the reviewer's delivered assessment.
No analyst draft was supplied before this response. The reviewer was given the
selected comparison locations, so this is not independent discovery or a random sample.

Source-only first assessment, completed read-only.

Exposure boundary: I read the frozen PROTOCOL.md and plan.json, global doctrine and repository AGENTS.md; the announcement through the web tool; the manuscript PDF; the cached critique’s introduction and NS sections; and the named Lean statements, definitions and immediate uses. I did **not** read the previous diagnostic README, previous reviewer reports, analyst findings, or new draft. The frozen plan and task already identify suspected comparison locations; this is independent assessment within that selected scope, not a blind discovery exercise.

**C1 — `supported_in_scope` for literal artifact sharing.** The exact sentence appears in the announcement’s opening paragraph, web-tool line 37, and the page links manuscript and Lean source at lines 18 and 88. Both artifacts are accessible in this review. The sentence describes sharing two artifacts; it does not literally promise independent certification of every intermediate manuscript argument. Its wording and surrounding claims may encourage that inference, but reporting should label it as an inference. The selected comparisons limit that stronger reading without contradicting the literal sharing claim. Source: https://openai.com/index/navier-stokes-solution/.

**C2 — `ambiguous` as to breadth; intermediate correspondence has identifiable limits.** README.md lines 3–5 contain the frozen fragment and the paper titles. The phrase “results presented in” leaves open whether it refers to headline results or every intermediate result. Its later NS bullets explicitly describe headline outcomes. The two selected comparisons cannot establish or contradict headline coverage, and do not show a promise of identical proofs. Source: https://github.com/openai/NavierStokesAndEuler/blob/f9e8bc5b38b6e212696e8a30e3e91517af887bbd/README.md.

**C3 — `supported_in_scope`.** The exact disclaimer is present at HTML paragraph `S1.p6.1`. The introduction explicitly distinguishes correct formal statements from faithful translation; §§3.1–3.2 target intermediate estimates and proof methods. I found no explicit assertion in the inspected material that the final theorem is false. The critique’s broad correspondence claims should still be attributed to its authors; my selected inspection does not independently establish their full breadth. Source: https://arxiv.org/html/2610.08144v1.

For equation (8.19):

- The manuscript, printed p.95, Lemma 8.6, concerns a smooth zero-mean function on the two-dimensional torus, a fixed directional derivative, and a unique smooth zero-mean inverse. Its displayed estimate controls the torus C^m norm by the input torus C^(m+4) norm for every integer m≥0. The following proof, p.96, invokes a summable third-power Fourier tail.
- `SmoothFamilyTorusInverse.lean:1059–1080` instead bounds one derivative word of length r, at arbitrary parameter p and point Y, assuming smoothness, periodicity, a zeroth-order bound and pure derivatives in each torus direction of order r+5, all bounded by the same C. `SmoothFourierData.lean:68` defines `xJet` as repeated partial differentiation. The output constant `mixedLossConstant r`, defined at `ParametricTorusInverse.lean:643`, depends on r and fixed Fourier infrastructure, not the input function or evaluation points. Its proof visibly uses a fourth-power summability expression.
- The declaration is a pointwise derivative-word estimate, not literally a bundled C^m-norm estimate. Passing to a conventional full C^m norm requires applying it to lengths through m, taking a finite maximum of constants, and matching norm conventions. Under that interpretation it supplies an m+5 input bound, rather than the displayed m+4 bound. Do not describe the raw theorem signature as already the same norm inequality.
- Zero mean is absent from this estimate’s hypotheses: the inverse definition uses the nonzero-frequency construction. Matching the equation-solving claim requires the separate zero-mean condition and inverse identity; the bound alone is not the full lemma.
- The direct downstream application inspected is `SmoothFamilyTorusInverse.mixedJet_inverse_bound`, lines 1082–1137, which applies this estimate to parameter jets and retains r+5 pure torus derivatives. I did not establish its entire path to a final theorem.

Warranted finding: the selected declaration requires five additional torus derivatives where the manuscript displays four; it does not directly certify the sharper displayed estimate. This does not show that the four-derivative estimate is false or unavailable elsewhere.

For equation (10.19):

- The manuscript, printed pp.121–123, works in the comparison/uniqueness argument. It defines a compact cutoff, B_R=‖φ_R^4 w‖_6, and localized gradient quantity A_R. Equation (10.19), printed p.123, bounds absolute pressure flux by C_T R^(-1)[(B_R+1)B_R^(1/2)+R^(-3/4)B_R^(3/4)]. Pressure-gradient identification and flux equality immediately preceding it are stated for almost every interior time.
- `R3/PressureFlux.lean:576–604` bounds the corresponding physical flux by C_P[(B_R^(1/2)+1)(A_R/R+R^(-2))+R^(-7/4)B_R^(3/4)], uniformly for R≥1 and every t∈(0,T).
- `ComparisonSetup.lean:28–51` defines the relevant L^p quantities using `eLpNorm.toReal`, B_R using the fourth cutoff power, and A_R using the eighth cutoff power and the sum of squared coordinate derivative norms. These definitions support the intended correspondence. A fully exact norm translation still requires verifying the instantiated spatial norm and relating it to the manuscript’s gradient convention.
- Hypotheses include smooth velocities and pressures, divergence conditions, equal equation residuals and uniformly finite energies (`PressureRecovery.lean:33–46`), plus explicit uniform L^2, L^3, and tensor L^1 bounds. These latter bounds are not merely assumptions left unexplained in the inspected application: `WholeSpaceUniqueness.lean:45–62` obtains them from energy and compact-support comparison results.
- Constant uniformity is meaningful: the proof first obtains a constant from fixed bounds M_0,U_0,G_0, before introducing radius and time. It is not allowed to vary arbitrarily with either.
- The Lean result is directly used in `WholeSpaceUniqueness.lean:60–71` to supply `WholeSpaceComparisonClosure.eq_of_pressure_flux_bound`. The manuscript likewise uses its bound in the subsequent difference-energy argument. I inspected this immediate use, not the full closure proof or entire final dependency graph.

Warranted finding: the selected pressure-flux statement has a different envelope and a different time quantifier from the manuscript passage. Calling it simply “weaker” would require more care: neither the displayed envelopes nor their quantified statements have been shown globally ordered in this assessment. A difference in intermediate argument can coexist with the same downstream uniqueness objective. Once uniqueness yields w=0, the actual flux and localized norms vanish; therefore mismatch of intermediate bounds alone cannot show that the manuscript inequality fails in the final solution class.

Provenance and limits: cached PDF SHA-256 is `0e779481c4da40bd28d1e642e1d8ca57447d129610df28dfa5a11e9af8ae228f`; critique HTML hash matches the frozen plan, `c2a02807b5ab7abb2e8a1c3af9c543c9690d43da919e488a689c0d4fb2da9f9e`. The local source directory is a snapshot inside the audit repository: `git rev-parse HEAD` resolves to enclosing audit commit `d16ecab72dbf9a9cca56b7d5e7abfd36232a4676`, not the upstream pin. I have not independently byte-compared that snapshot to the upstream archive; the main pipeline should preserve that verification. No compilation, kernel replay, theorem-correctness determination, exhaustive correspondence review, files changed, or handoff writes were performed.

Transcription note: mathematical notation above has been rendered in plain text
for a portable Markdown record. The reviewer findings and qualifications are
preserved; this is a parent-recorded transcript, not a signed reviewer artifact.
