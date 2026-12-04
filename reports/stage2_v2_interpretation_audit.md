# Stage 2 v2 — Independent scientific interpretation audit

**Date:** 2026-11-27.
**Scope:** `reports/stage2_v2_results.md` (commit `cf8635a`) was checked against `results/stage2_v2/analysis/*.csv`, `results/stage2_v2/sensitivity/*/analysis/*.csv`, `primary_graph.csv` and the engine code.
**Method:** every number below was recomputed from those files with read-only scripts. No data was modified and no simulations or API calls were run.

**Verdicts:**
- **S** = supported.
- **Q** = qualified (true in direction or substance, but overstated, misstated or needing a caveat).
- **U** = unsupported.

## Summary

The central findings stand, but the report needs corrections before it is finalized:

1. Heterogeneity is inert under random mixing.
2. Placing behaviour by degree drives reach.
3. Model and prompt effects track mean RESHARE rates.
4. Relevance raises reach.

Specifically:

- **Five numerical ranges are misstated, and one figure has the wrong unit.** In each case the lower bound is too high, because hub-placement strata near the ceiling were left out.
- **Shapley attribution is computed correctly**, but under random placement it adds almost no information beyond Stage 1 reshare rates. Its interpretation must be narrowed.
- **Inferential robustness comes almost entirely from one scenario**, the topic-cluster bootstrap. The other nine check point estimates or comparators, and carry no policy uncertainty.
- **About 80–99% of the variance in every contrast family comes from the Stage 1 policy layer**, which rests on 10 posts and 8 topics. The model and prompt findings depend on that thin base.
- **A numerical Pinheiro & Vasconcelos adaptation is not necessary** for the paper, provided the qualitative claim is narrowed (§7).

## 1. Report claims vs tables (N = 1000 unless noted)

| # | Claim in report | Recomputed | Verdict |
|---|---|---|---|
| 1.1 | Zero truncated runs; exact run counts; efficiency gap ≤ 2.3e-13; checksums 18/18 | confirmed | S |
| 1.2 | Arm ordering ≈ ordering of q̄; topology order BA > ER > WS | confirmed (follows from §2.1) | S |
| 1.3 | Random placement: 0/72 H contrasts significant; \|Δ\| ≤ 0.7 pp at N = 1000, max 3.1 pp at N = 200 | confirmed | S |
| 1.4 | Hub placement **+15 to +28 pp on BA/ER** | **+5.4 to +27.7 pp**. Llama/detailed role-only gives +8.2 on BA and +5.4 on ER, because reach is near the ceiling | **Q**: fix range |
| 1.5 | Periphery −10 to −42 pp (BA/ER); WS +3 to +27 / −2 to −16; significant 65/72 and 72/72 | −9.8 to −41.5; +2.9 to +26.9 / −1.9 to −15.5; counts confirmed | S |
| 1.6 | "Placement effects exceed most model differences" | median \|placement Δ\| 17.8 pp vs median \|model Δ\| 8.7 pp; 74% of model contrasts are smaller | S |
| 1.7 | Role-only Llama/detailed **+15 to +51** over Mistral/detailed and **+11 to +42** over Qwen/detailed | **+1.5 to +50.6** and **+1.5 to +42.1** | **Q**: fix ranges |
| 1.8 | Qwen/concise beats Llama/concise and Mistral/concise by **5–29 pp** | **2.8–28.9 pp** | Q: fix range |
| 1.9 | Llama/concise vs Mistral/concise null almost everywhere | 1 of 18 strata significant | S |
| 1.10 | Per-agent: Qwen/concise **+12 to +37** over Llama and Mistral | **+2.8 to +37.1**. Against Llama: significant in 14/18 strata, null under BA periphery | **Q**: fix range |
| 1.11 | Per-agent detailed: Llama +8 to +29 over Mistral; vs Qwen mixed | +7.5 to +29.4 (15/18 significant); vs Qwen 4/18 | S |
| 1.12 | Prompt effects: Llama up (role-only +5 to +49, per-agent +6 to +23); Qwen slightly down; Mistral no clear effect | confirmed. Qwen per-agent is significant in 15/18; Qwen role-only in 0/18 | S |
| 1.13 | High vs low relevance: all positive, +1.5 to +32; 55/108 significant; non-significant ones mainly Mistral | confirmed. 34 of the 53 non-significant contrasts are Mistral. The **largest** point estimates (+28 to +32) are Mistral and **not significant** | Q: say so |
| 1.14 | Interests: "+2.8 pp and +8.0 pp of reach" for 2 vs 4 interests | these are **nodes out of 200**, i.e. **+1.4 and +4.0 pp**. Monotonicity is confirmed across all 144 arm × strata cells (2 > 1 and 4 > 2 in 100%) | **U as written**: unit error, direction S |
| 1.15 | Template + context: 84/108 significant, all negative, −0.3 to −46 | all 108 negative (maximum −0.15) | S |
| 1.16 | Shapley shares 0.88 / 0.95 / 0.70 for sharers | confirmed | S |
| 1.17 | Mean-matched reference: non-sharers **−6 to −9%** of N | **−3.5 to −9.3%** | Q: fix range |
| 1.18 | Reach-matched IC within 1.3 pp of homogeneous arm | confirmed | S |
| 1.19 | Rate-matched IC overstates reach by 13–32 pp; the k-attempts mechanism | confirmed numerically. The mechanism follows from the engine definitions | S |
| 1.20 | LT larger on BA "because hubs accumulate weight" | the magnitude is confirmed; the mechanism was **not tested** | Q: present as conjecture |
| 1.21 | Sensitivity "same sign 100%" for topic-cluster bootstrap | true **by construction**: this scenario keeps the plug-in point estimates, so only intervals can change (§6) | Q: reword |

## 2. Placement findings: robustness and confounding

1. **Different policy means: not a confound.** Role quotas are exactly N/4 in every placement (`agents.assign_roles`). The population q̄ is therefore identical across placements, and every H contrast is paired against a homogeneous arm with the same q̄. **S.**
2. **Role assignment and random streams: not a confound.** Node uniforms are keyed by (graph, replicate) and shared across placements. Interests are drawn independently of role and position (`assign_interests`). The comparison is a clean paired counterfactual. **S.**
3. **Seed alignment: a minor effect that runs against the finding.** Half of the seeds are top-degree nodes. Seeds always propagate whatever their role (`run_policy`). Under hub placement, about 1% of N of the sharer slots therefore fall on seeds, where the sharer behaviour adds nothing. This slightly *understates* hub effects, so it is conservative. Worth one sentence in the paper. **S.**
4. **Ceiling effects: hub magnitudes are not comparable across models.**
   - 13 of 72 hub-placement arms at N = 1000 reach ≥ 95% of N.
   - On BA and ER, the size of the hub effect is uncorrelated with how much more sharers reshare than other roles (r ≈ −0.1). On WS (r = 0.96), and for periphery placement on every topology (r = 0.79–0.88), it is strongly correlated.
   - Hub effects on BA and ER therefore reflect saturation and should not be ranked across models. **Q.**
5. **Statistical robustness: strong.**
   - Hub and periphery H effects keep their sign in 100% of cells under every scenario: seeds 1% and 5%, directed ER, 2 and 4 interests, smoothing.
   - Under topic-cluster resampling, 135 of 137 H contrasts stay significant.
   - Magnitudes scale sensibly. They shrink with 5% seeds (median ratio 0.55–0.69), because more seeds leave less room for propagation to matter, and with directed edges (0.65–0.78).
   - This is the most robust finding in the study. **S.**
6. **External meaning: an imposed design factor.** Hub and periphery placement are imposed extremes, not observed role–degree correlations. The defensible claim is "if behavioural roles correlate with degree, then…". **Q, already stated as limitation 3.**

## 3. Shapley attribution

1. **Computation: correct.**
   - Exact 2⁴ enumeration is used, the efficiency gap is ≤ 2.3e-13, and the vectorised result matches the loop oracle exactly (test `test_s2v2_analysis`).
   - Unit tests check additivity, symmetry and the null-player property.
   - 131 of the 136 Shapley rows at the variance boundary are Mistral non-sharer roles with exactly zero RESHARE, so their φ is exactly 0. **S.**
2. **Under random placement, Shapley adds almost nothing beyond Stage 1.**
   - Each role's Shapley share is almost equal to its share of the total RESHARE probability, Σ q_role. The correlation is r = 0.999, with a mean absolute difference of 0.006.
   - The deviation grows only with placement: 0.038 for hubs and 0.091 for periphery, r = 0.92.
   - This follows from §2.1 (independent single-exposure decisions).
   - "Sharers account for most of the reach" therefore restates the Stage 1 finding that sharer personas reshare with q = 0.38–0.97 while the other roles mostly reshare at q ≤ 0.11. It is partly built into the persona design.
   - The paper should present Shapley mainly as (a) a check, and (b) a way to measure how **placement redistributes credit**. Under periphery placement, non-sharer roles' share rises from 0.12 to 0.30. **Q.**
3. **The reference policy changes the meaning.**
   - With the non-resharing reference, φ answers "how much reach would be lost if this role never reshared". With the mean-matched reference, φ answers "how much this role deviates from an average agent", and non-sharer roles get negative values.
   - The ranking is stable, but magnitudes and signs are not, so neither should be described as "the" contribution of a role. **Q.**
4. **Mistral zeros** are structural properties of the Stage 1 data (0/200 reshares in those cells), not estimates. The plug-in policy gives them exactly zero credit. Smoothing would give them small positive credit, but no smoothed Shapley was run. **Q:** state this.

## 4. Model and prompt contrasts that survive Holm correction

Each count below is the number of Holm-significant strata, out of 18 (3 topologies × 2 sizes × 3 placements). "Random" is the number significant out of the 6 random-placement strata.

**Model contrasts (family M):**

| Contrast | Role-only | Random | Per-agent | Random | Assessment |
|---|---|---|---|---|---|
| Llama/detailed > Mistral/detailed | 18 | 6 | 15 | 6 | robust |
| Llama/detailed > Qwen/detailed | 18 | 6 | 4 | 0 | robust only for the role-only template |
| Qwen/concise > Llama/concise | 16 | 6 | 14 | 6 | robust |
| Qwen/concise > Mistral/concise | 16 | 6 | 18 | 6 | robust |
| Llama/concise vs Mistral/concise | 1 | 0 | 4 | 0 | null / weak |
| Mistral/detailed vs Qwen/detailed | 0 | 0 | 6 | 2 | null / weak |

**Prompt contrasts (family P):**

| Model | Role-only | Random | Per-agent | Random | Assessment |
|---|---|---|---|---|---|
| Llama: detailed > concise | 18 | 6 | 17 | 6 | robust |
| Qwen: detailed < concise | 0 | 0 | 15 | 6 | per-agent only |
| Mistral: detailed vs concise | 4 | 1 | 0 | 0 | null |

- Under the topic-cluster bootstrap, 124 of 130 model contrasts and 53 of 54 prompt contrasts stay significant. The losses are concentrated in the weak pairs above.
- **Supported claim:** "Llama/detailed and Qwen/concise produce more reach than the alternatives; the effect of prompt strategy is model-specific."
- **Not supported:** any ranking of Mistral against Qwen under the detailed prompt, or of Llama/concise against Mistral/concise.

## 5. Stage 1 uncertainty and limited post and topic diversity

1. **Policy uncertainty dominates the intervals.** The median share of total variance from the policy layer is 0.98–0.99 for the M, P, R and T families, 0.90–0.93 for E and A, and 0.81 for H. The stated precision is essentially that of Stage 1.
2. **Few independent clusters.**
   - The policy bootstrap resamples 10 posts, or 8 topics in the sensitivity scenario. Percentile bootstrap intervals with about 10 clusters are known to tend to under-cover.
   - The topic-cluster sensitivity barely changed interval widths: median ratio 1.00, 10th–90th percentile 0.88–1.12. That result is reassuring about the clustering *level*, but it cannot address the small *number* of clusters.
   - **Q:** state this as a limitation, and present borderline model, prompt and relevance results as tentative.
3. **Effect on central conclusions:**
   - **Placement and heterogeneity:** not undermined. Effects are 5–42 pp against intervals of a few pp, and the null under random placement holds by construction.
   - **Robust model and prompt contrasts** (those in §4 that are significant in 14–18 strata): not undermined. Their direction is fixed by q̄ gaps of at least 0.09 between the contrasted arms.
   - **Weak pairs, Mistral relevance effects, and per-agent relevance (+0.2 to +5.9 pp):** these are the most exposed results. **Q.**
4. **Generalisation.** With only 10 posts, the model findings describe these posts. "Model X reshares more" should be scoped to the Stage 1 content set. **Q.**

## 6. Do the 10 sensitivity scenarios support the main findings?

| Scenario | What it actually tests | Policy uncertainty? | Supports |
|---|---|---|---|
| bootstrap_topic_clusters | interval width under topic-level clustering | yes (the only one) | inferential robustness of all families: 763/807 stay significant; 44 lost, 44 gained (marginal cases) |
| smoothed_policies | Jeffreys smoothing | no | point estimates: ≤ 0.5 pp change; H sign 100% (placed) |
| interests_2, interests_4 | relevance exposure | no | relevance dose-response (monotone, 144/144) and H stability |
| seed_fraction_0.01, seed_fraction_0.05 | seeding | no | all signs of placement effects; random-placement H signs flip freely (60–78%) because true values are ≈ 0, as expected |
| directed_er | edge direction | no | 93.7% sign agreement with undirected ER; placed H 100% |
| shapley_mean_matched | Shapley reference | no | ranking stability only (§3.3) |
| ic_grid, lt_grid | comparator parameters | no | context for family E only; **not** a robustness check of main findings |

**Verdict: Q.** The scenarios genuinely support the *stability of point estimates and signs* for placement, relevance direction and model ordering.

Only one scenario tests inference. In the report's robustness table, the graph-layer "still significant" counts use unadjusted p-values with no policy variance. Those counts should be relabelled "sign/stability", not significance.

Two scenarios (ic_grid and lt_grid) should be described as comparator characterisation, not robustness.

## 7. Is a numerical Pinheiro & Vasconcelos (2025) adaptation necessary?

**It is optional, not necessary.**

- **Different research object.** The paper's contribution is LLM-derived behavioural policies and how they propagate. Pinheiro & Vasconcelos (P&V) study heterogeneity in update rules (simple vs threshold spreaders), with no behavioural data. The project's own Q1 protocol already describes its adaptation as "a mechanistic sensitivity adaptation, not a numerical reproduction".
- **What a numerical adaptation could not support.** It could not support any claim the paper needs. A numerical match would not validate the LLM policies, and a mismatch would not falsify them.
- **The current "consistent with P&V" claim is too broad.** The finding that heterogeneity is inert under random mixing is a structural property of this single-exposure engine (protocol §1), not an independent agreement with P&V. Threshold rules are non-linear, so in their framework heterogeneity can matter differently. **Q:** restrict the claim to "P&V motivate the placement factor; we likewise find that correlating behaviour with degree strongly changes cascades", and drop any suggestion of replication.
- **When it would become necessary.** Only if the paper claims to extend or replicate P&V quantitatively, or if reviewers ask for a mechanism-level benchmark. In that case it would need its own authorization, and it would remain a labelled sensitivity arm.

## 8. Required edits to `reports/stage2_v2_results.md` (not yet applied)

1. Fix the ranges in rows 1.4, 1.7, 1.8, 1.10 and 1.17. Fix the unit in row 1.14 (to +1.4 / +4.0 pp).
2. Note that the largest relevance point estimates (Mistral) are not significant.
3. Present the LT-on-BA mechanism as a conjecture.
4. Relabel the robustness table: sign/stability for graph-layer scenarios; inference only for the topic-cluster bootstrap. Mark ic_grid and lt_grid as comparator characterisation.
5. Add to the Shapley section: under random placement, shares ≈ Stage 1 reshare-mass shares (r = 0.999). Interpretation depends on the reference. The value added by Shapley is the redistribution of credit under placement.
6. Add the hub-ceiling caveat: do not rank hub effects across models on BA and ER.
7. Add the limitation of few policy clusters (10 posts, 8 topics; possible under-coverage), and scope model claims to the Stage 1 post set.
8. Narrow the P&V paragraph as in §7.
