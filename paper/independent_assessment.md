# Independent assessment and recommendation (before R1–R7)

**Date:** 3 December 2026.
**Scope:** the manuscript (uncommitted revision), the results, the statistics, the peer review (`manuscript_peer_review.md`), the compliance report (`ipm_ainet_compliance_report.md`) and the BH outputs.
**What was done:** read-only checks only. Nothing in the manuscript, data, code, figures or analysis was modified. No simulations, no API calls.
**Labels:** **[F]** verified fact (with source or computation), **[I]** interpretation, **[A]** assumption, **[U]** unresolved.

---

## Bottom line

1. **The science is sound but narrower than Topic 8 implies.** The paper is a rigorous *explanatory, counterfactual* simulation study. Its strongest result (placement) is real within the model, but it depends on an imposed manipulation. The paper does not do behaviour prediction in the sense the CFP describes, and it should not pretend to.
2. **One genuine, cheap way to address "prediction" exists in your own data.** Out-of-sample prediction of LLM-agent decisions on held-out posts. A read-only feasibility check shows a clear, interpretable gradient. It predicts **LLM-agent** behaviour, not human behaviour, and must be labelled post hoc and exploratory.
3. **The boundary-variance inconsistency should be corrected, not only disclosed.** It is an implementation inconsistency of the same kind as the C4 estimator fix, and it slightly inflates two of the headline counts: periphery 72/72 is probably 70/72.
4. **Keep Holm as the primary procedure.** BH stays a reported sensitivity analysis. Once p-values are put on a consistent basis, the two random-placement BH discoveries for reach disappear.
5. **Some of your earlier decisions should change:**
   - the word "independent" for the audit;
   - the "role dominates" headline for Stage 1, which is largely a manipulation check;
   - R5's retitle;
   - R7's timing.

---

## 1. Scientific validity and fit with Topic 8

**What the evidence supports:**
- **[F]** Controlled placement changes simulated reach strongly with q̄ held fixed: hub +5.4 to +27.7 pp on BA/ER; periphery −9.8 to −41.5 pp; robust in sign across all six direction scenarios; 135/137 retained under the topic-cluster bootstrap.
- **[F]** Model and prompt effects on reach are selective and track q̄: Spearman 0.988–0.996, though partly by construction; see weakness W5.
- **[F]** Uncertainty is propagated with an explicit two-layer design; policy uncertainty supplies 81–99% of contrast variance.

**Serious weaknesses that are not yet adequately addressed:**
- **W1, "role dominates" is largely a manipulation check.** **[F]** The sharer description reads "likes keeping people in their network informed … often participate when they believe other people may benefit" (`config/roles.yaml`). **[I]** That sharers reshare 70–97% mainly shows that the LLMs follow the persona text, not a behavioural discovery. Every downstream result (placement, Shapley) inherits this: the "sharers" are high-resharers *by instruction*. The manuscript presents §5.1 as a finding ("role dominates individual-level behavior"). It should present it as a persona manipulation check that succeeded, with model differences in *how strongly* they follow it as the substantive part.
- **W2, imposed extremes drive the headline magnitude.** **[F]** Placement puts all sharers on the top or bottom 25% by degree. **[I]** The effect size is a property of that design choice. The paper now says this, but a reviewer will still ask what happens at realistic role–degree correlations; that needs new simulations, not available before 10 December.
- **W3, small synthetic networks.** **[F]** N ≤ 1,000, mean degree 6, no empirical network. **[I]** This limits external relevance for an IP&M audience. It is acknowledged but not mitigated.
- **W4, the single-exposure engine removes the most interesting question.** **[F]** Heterogeneity matters only through placement, by construction. The paper is honest about this, but it narrows the contribution.
- **W5, the Spearman 0.988–0.996 includes 12 mean-matched homogeneous arms** whose reach is monotone in q̄ by construction (`src/report_stage2_v2_results.py::reach_vs_qbar`). **[U]** The figure for heterogeneous arms only has not been computed (cheap, from existing outputs).
- **W6, "independent audit".** **[F]** The audit files are named `independent_audit_claude_2026-11-27.md` and `stage2_v2_interpretation_audit.md`; they were produced with an AI assistant within this project. **[I]** Calling it "independent" in the paper (§4.7, §6) overstates it. It should read "a separate, read-only, AI-assisted audit".

**Fit to Topic 8** ("Study how LLM-driven agents interact in social systems to explain and predict diffusion, coordination, and collective behaviors"; mirror text):

| CFP element | Our paper | Verdict |
|---|---|---|
| LLM-driven agents | LLM-*derived* frozen policies | partial |
| interact in social systems | interaction only through network exposure; no LLM-to-LLM interaction | partial |
| explain diffusion | yes: controlled, counterfactual, with uncertainty and role attribution | **good** |
| predict diffusion or behaviour | no empirical prediction; explicitly disclaimed | **weak** (see §7: a legitimate partial remedy exists) |
| network science (SI title) | topologies, degree placement, percolation analogy | good |
| explainable AI (SI title) | role-level Shapley of a simulated outcome | modest; must not be oversold |

**[I]** The paper belongs in this special issue on the explain-diffusion and network-science axes. It is a weak match on prediction. That is a real mismatch, but not a reason to change journals; it should be stated openly.

---

## 2. The 125 boundary-variance contrasts

**[F]** The facts:
- For contrasts whose method-of-moments policy variance is at 0 (54 reach, 71 cascade size), `p_value` is computed from the corrected draws, which have **zero** policy variance (`analysis.py::combined_interval(graph_means, deltas)`).
- The preregistered rule then reports the **conservative** interval for the same contrasts.
- For the 2,683 non-boundary contrasts, p < 0.05 and the reported interval excluding 0 agree exactly; for boundary contrasts they do not.

**[F] Read-only approximation** (normal approximation from the conservative interval width; *approximate*, not the exact bootstrap):

| Quantity | Current p-values | Boundary-consistent p (approx.) |
|---|---|---|
| Holm-significant reach contrasts | 807 | 805 |
| H periphery (reach) | 72/72 | **70/72** (lost: per-agent Llama/con and Mistral/con, WS, N = 200, about −1.9 and −1.6 pp) |
| BH reach: total; H random | 1,041; 2/72 | 1,039; **0/72** |
| BH cascade size: total; H random | 1,035; 5/72 | 1,032; 2/72 |

**Options and trade-offs:**

1. **Disclose only.** Cheapest; no new numbers. But the paper's reporting rule says a zero boundary "is not evidence of zero uncertainty", while the p-values treat it as exactly that. A careful reviewer will see that "72 of 72" rests partly on p-values the paper's own logic rejects.
2. **Recompute boundary p-values on the conservative basis from existing outputs** (recommended). Use the same `combined_interval` on the stored uncorrected (raw) policy deviations, then rerun Holm (and BH). This needs no simulation; the panel outputs already exist (`primary_policy.csv`, the topic-cluster policy file). Present it as a correction of an implementation inconsistency, analogous to the documented C4 fix, with old and new counts side by side.
   - **Effect:** placement conclusions unchanged; periphery becomes about 70/72; the random-placement null is cleaner under every procedure.
   - **Validation:** the recomputation must first reproduce the committed `p_value` exactly for non-boundary contrasts. **[U]** Runtime is unknown; the original analysis peaked at about 1 GB RAM.
3. **Use the corrected-upper interval for both interval and p.** Defensible, but it is a different rule from the preregistered one; it adds a third convention.
4. **Change the reporting rule to "always corrected".** Not recommended: it abandons the preregistered safeguard.

**Recommendation:** Option 2 for the paper's counts, plus a short disclosure paragraph. Until it is run, the 72/72 claim should be treated as provisional. **[A]** The exact bootstrap will agree with the normal approximation on the direction of the change; I would not quote "70/72" before the exact recomputation.

---

## 3. Holm vs BH

- **Keep Holm primary.** **[F]** It was preregistered. **[I]** FWER control matches the paper's confirmatory claims, and changing the primary procedure after seeing results would undermine the preregistration.
- **Report BH as the preregistered sensitivity analysis, late-completed.** Give per-family counts and the BY companion.
- **The two random-placement BH discoveries:**
  - **[F]** Both are boundary contrasts with reported intervals containing 0; magnitudes +2.19 and −0.12 pp; not significant under BY.
  - **[F]** Under boundary-consistent p (approximate) they disappear.
  - **[I]** They are artefacts of the boundary p-value basis plus BH's permissiveness, not evidence against the design null. Report them, explain them, and do not interpret them substantively.
- **Relevance under BH:** **[F]** 88 → 196 significant, Mistral 2 → about 30 of 36 per arm type; under BY Mistral stays at 4. **[I]** The paper's label "descriptive" for the Mistral relevance effects is correct only under the preregistered Holm procedure. Reword it to: "not significant under the preregistered Holm correction; significant under the more permissive BH (FDR) sensitivity analysis but not under BY". This is more informative and avoids an overly categorical claim.

---

## 4. Contribution vs Feng et al. (2025) and related work

**[F]** Feng et al. elicit adoption thresholds from LLM agents and run calibrated diffusion simulations; HySID converts LLM judgments into diffusion seeds.

**[I]** What is actually distinctive here:
1. **Placement as a controlled factor with the mean held fixed.** This is the only part that produces a new substantive result.
2. **Propagation of LLM sampling uncertainty into every network contrast.** A methodological contribution with practical bite: it changes the Mistral relevance conclusion.
3. **Transparency and auditability** (preregistration, frozen policies, checksums).
4. **Role-level Shapley attribution.** Weakest of the four: under random placement it mostly restates Stage 1. It adds information only under placement.

**Recommended positioning** (one sentence): "We contribute a controlled, uncertainty-aware test of how the network placement of LLM-derived behavioural roles shapes simulated diffusion, together with an auditable pipeline that propagates LLM sampling uncertainty into network-level conclusions."

Do **not** lead with Shapley or with "first". **[A]** No systematic review was done, so "to our knowledge" must remain.

---

## 5. Journal alignment

**[I]** The fit is genuine for the special issue as a whole: network science, diffusion, LLM social simulation and interpretable analysis. For Topic 8 specifically it is partial (see the table above). The honest framing is "explain, and predict *within the simulated system* (counterfactual)", plus the held-out prediction of LLM-agent behaviour if you approve §7.1.

The things reviewers are most likely to object to cannot be fixed by wording: no human or real-world validation, synthetic small networks, imposed placement. I agree with you that switching journals is not the answer. These are limitations to state, and some are future-work items for the journal version (deadline per mirror: 31 March 2027 **[U]**, unverified).

---

## 6. R1–R7: implement, modify or defer

| Item | Recommendation | Reason |
|---|---|---|
| R1 keywords ≤ 6 | **Implement now** | Compliance; harmless for the course |
| R2 highlights | **Implement now** as a separate file | Cheap; mandatory for IP&M per the official-page snippet |
| R3 CRediT and declarations | **Implement skeleton now**; authors fill in | Needs your information |
| R4 Shapley scope sentence and network-science phrasing | **Implement now**; **defer** the SHAP citation until verified | Accuracy |
| R5 topic positioning | **Modify:** add the explanatory/counterfactual positioning sentence; **do not retitle** with "Explaining…" unless you prefer it. Keep the current title, which is accurate | The current title is accurate; the retitle adds CFP vocabulary without adding substance |
| R6 report BH | **Modify:** run Option 2 (§2) first, then report Holm (primary) and BH/BY on the corrected basis, with the old basis documented | Avoids reporting BH discoveries that are known boundary artefacts |
| R7 anonymized IP&M variant | **Defer** to the journal stage; you must first verify the review model and reference style on the official guide | Course submission uses the professor's template; the requirements are unverified |
| R8 presentation JASSS → IP&M | **Implement** if the deck will be reused; low priority after 3 December | Consistency |

**Problems not captured in the earlier audits:**
1. W1: Stage 1 "role dominates" framing. Rewrite as a manipulation check plus model differences.
2. W6: "independent audit" wording.
3. W5: the Spearman arm set (already disclosed qualitatively; quantify if cheap).
4. Readability: §5 is dense, with many ranges. **[I]** For a course reader, a short summary table of the main claims and their evidence (claim → numbers → significance → caveat) would help more than more text.
5. Fig. 3 grew to six panels. Consider keeping the baseline panel in the main text and moving the contextual panels to the appendix.
6. Length (28 pages): acceptable for the course (**[U]** no limit known). For IP&M, move Appendices A–C to supplementary material.

---

## 7. Additional analyses (existing data only)

1. **Boundary-consistent p-values (necessary).** See §2. Read-only recomputation from stored outputs; corrects reported counts.
2. **Held-out prediction of LLM-agent decisions (recommended; directly serves Topic 8 honestly).** Leave-one-post-out over the 10 posts.
   - **[F] Feasibility check** (exploratory, not in the paper), mean over held-out posts:

     | Predictor | Log-loss | Accuracy | RESHARE Brier |
     |---|---|---|---|
     | pooled | 1.061 | 0.463 | 0.171 |
     | role | 0.730 | 0.719 | 0.086 |
     | model + prompt + role | 0.679 | 0.715 | 0.081 |
     | full cell (+ condition) | 0.584 | 0.766 | 0.076 |

     Per-post log-loss ranges from 0.48 to 0.86 for the full cell, so generalisation varies by post.
   - **[I]** This is a genuine out-of-sample *behaviour prediction* result for LLM agents. It also tests the 10-post limitation directly: are the frozen policies stable across content?
   - **Must be labelled:** post hoc, exploratory, about LLM-agent decisions (not humans), with post-cluster uncertainty (resample posts), and leave-one-topic-out as a stricter variant.
3. **Spearman for heterogeneous arms only** (cheap, optional). Needs the arm means from `primary_graph.csv`.
4. **Depth and rounds** (optional, preregistered completeness). Moderate effort over the raw files; low scientific value; can wait for the journal version.
5. **Not before 10 December (needs authorization and new simulations):** placement at realistic role–degree correlations; empirical network topologies; the exposure-sensitive Stage 1b. These are the most valuable additions for the journal version, but they are outside the course timeline and your constraints.

---

## 8. If I were an IP&M reviewer

**Most serious objections, in order:**
1. **No empirical anchoring.** No human or real-network data; "behaviour prediction" is not demonstrated. *(Journal: major. Course: acceptable if stated.)*
2. **The headline effect is design-induced.** Placement at the 25% extremes of synthetic graphs; what is the effect at realistic correlations? *(Journal: major.)*
3. **The Stage 1 "behaviour" is persona compliance.** Three small models, 10 neutral posts, roles defined by prompts. *(Journal: major. Course: acknowledge.)*
4. **Statistical presentation.** 1,404 contrasts per outcome; few clusters; boundary inconsistency; heavy reliance on significance tallies across non-independent strata. *(Fixable now: §2, plus a claims summary table.)*
5. **Shapley adds limited insight** beyond Stage 1 rates. *(Accept; already framed honestly.)*
6. **Novelty relative to Feng et al.** *(Handled, if positioned as in §4.)*

**For the CSC689 course submission:** what matters is methodological rigour, transparent limitations, correct statistics and a clear contribution. With the actions below, the paper meets that standard.

**For the IP&M journal submission:** the course actions are necessary but **not sufficient**. Objections 1–3 need new evidence: realistic placement, empirical topology, ideally human-anchored or exposure-varied data. Plus the formal items (anonymization, reference style, highlights, CRediT, length).

---

## 9. Action plan for 10 December

| Order | Action | Type | Est. effort |
|---|---|---|---|
| 1 | Decide: approve §2 Option 2 and the §7.2 held-out prediction analysis | your decision | — |
| 2 | Recompute boundary-consistent p-values from existing outputs (validate on non-boundary contrasts first); rerun Holm, BH, BY; update counts (Table 4, §5.3, Table 7, abstract if 72/72 changes) | read-only analysis | 0.5–1 day |
| 3 | Leave-one-post-out and leave-one-topic-out prediction of Stage 1 decisions with post-resampling uncertainty; one small table plus a §5 subsection labelled exploratory | read-only analysis | 0.5 day |
| 4 | Text revisions: W1 manipulation-check framing; W6 audit wording; R4; R5 (modified); R6 (on the corrected basis); BH relevance wording; claims summary table; R1 keywords; disclose the boundary correction in §4.7 | writing | 1 day |
| 5 | R2 highlights file; R3 CRediT skeleton; fill author fields (you) | writing | 1–2 h |
| 6 | Rebuild, re-verify (`verify_numbers.py` extended), render, re-run the peer-review checklist; commit | QA | 0.5 day |
| 7 | Optional if time remains: Spearman for heterogeneous arms only; move Fig. 3 contextual panels and Appendix A to supplementary material | polish | 2–3 h |
| 8 | After 10 December (journal track): verify the official guide items; anonymized variant (R7); propose authorized simulations for realistic placement and empirical networks; consider Stage 1b | planning | — |

**Unresolved questions for you:**
- Approve Option 2 (boundary-consistent p) and the held-out prediction analysis?
- Accept W1 and W6 reframings?
- Confirm that the course has no page limit.
