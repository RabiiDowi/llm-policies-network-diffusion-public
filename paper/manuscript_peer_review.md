# Critical peer review of the manuscript draft (read-only audit)

**Manuscript:** `paper/final_research_paper.docx` (source `paper/manuscript_source.md`), commit `f99aa0a`.
**Reviewer stance:** a skeptical external reviewer for a methods-oriented social-simulation journal, and for a Research Methods final paper.
**Audit date:** 3 December 2026.
**What was checked:** the manuscript against the raw outputs (`data/raw/stage1_main_v1/`, `results/stage2_v2/analysis/`, `analysis/stage1_main_v1_supplement/`), the protocol (`reports/stage2_main_protocol_v2_PROPOSED.md`), the analysis code (`src/stage2v2/analysis.py`), the corrected report and the cited literature. Nothing was modified, rerun or recomputed beyond read-only checks, and no API calls were made.

**Severity scale**
- **Critical:** invalidates a main conclusion, or is a factual error in a headline claim.
- **Major:** must be fixed before submission. The conclusions survive, but the reporting is misleading, incomplete or not reproducible.
- **Minor:** improves accuracy, clarity or presentation.

## Overall verdict

**No critical issues were found.** Every headline number traces to the outputs; 46 of 46 automated checks pass and the spot checks in this audit also matched. The main conclusions are supported and appropriately hedged: the placement effects, the design-null framing, selective model and prompt effects, the reference-dependence of Shapley values, and no accuracy claim against IC or LT.

There are **9 major issues**. Three of them matter most for a methods paper:
- the novelty claim does not acknowledge the closest precedent (M1);
- preregistered outcomes and analyses are omitted without disclosure (M2, M3);
- the Shapley value is misdefined in words (M5).

The paper is close to submission quality once the major issues are addressed. None of the fixes requires new simulations or API calls.

---

## Major issues

### M1. The novelty claim does not acknowledge the closest precedent (questions 1, 2, 9)

- **Where:** §1 paragraphs 3 and 6 (contributions); §2.3 last paragraph; §2.4 and Table 1.
- **Problem:** The paper frames "measure LLM behaviour once, then use it as explicit parameters in a diffusion simulation" as its distinctive route. However, Feng et al. (ref. [22], arXiv:2502.21037) already elicit adoption thresholds from LLM agents in choice experiments and then run "simulations of diffusion calibrated with the experimental findings" (their abstract). That is a direct precedent for the two-stage measure-then-simulate design. Li et al. (HySID, [11]) also convert LLM judgments into a diffusion-compatible seed. The paper cites Feng et al. only as a caution about human realism, and Table 1 has no row for "LLM-elicited parameters plus a conventional diffusion model". A reviewer would read the gap statement ("We first *measure* … then *freeze* …") as overstated.
- **Recommended correction:**
  1. In §2.3 and §2.4, add a sentence and a Table 1 row naming Feng et al. as an existing two-stage, LLM-calibrated diffusion approach.
  2. Restate the contribution as the *combination*: a factorial multi-model, multi-prompt policy elicitation; propagation of Stage 1 cluster uncertainty into every network contrast; a controlled, preregistered placement factor; and exact, reference-dependent role attribution.
  3. Keep "to our knowledge", and state that the literature search was not systematic. If time allows, run and report a structured search (databases, query, date) to support the gap.

### M2. Preregistered secondary outcomes are not reported, and the omission is not disclosed (questions 4, 5, 9)

- **Where:** §3.6 ("Outcome"), §4.2, §5.
- **Problem:** The protocol lists secondary outcomes: cascade size, new propagation events, maximum and mean depth, and rounds. `contrasts.csv` contains a full `cascade_size` contrast set (1,404 rows). The paper reports only reach and never mentions the secondary outcomes. In a paper that stresses preregistration, an undisclosed omission of preregistered outcomes looks like selective reporting, even though reach is the declared primary outcome.
- **Recommended correction:**
  1. State in §3.6 or §4.2 that reach is the preregistered primary outcome and list the secondary outcomes.
  2. Either report them briefly (for example, a supplementary table of family-level significance counts for `cascade_size`) or say explicitly that they are not reported and where they are available.

### M3. Preregistered analyses that were not run or not reported are not disclosed (questions 4, 9)

- **Where:** §4.4 (multiple testing), §4.7 (preregistration).
- **Problem:** Protocol §7 specifies Benjamini–Hochberg as a multiple-testing sensitivity analysis. I found no BH computation in `src/stage2v2/analysis.py`, the report or the tables. Protocol §7 also lists Stage 1 reporting additions (post-cluster intervals for every policy cell; RESHARE high−low effects with Holm correction). These exist in `analysis/stage1_main_v1_supplement/` but are not reported in the paper; see M4. The Monte Carlo stability check (Amendment A2: intervals recomputed from 500 draws) exists in the CSV columns (`stability_ci_*`) but is not reported. Section 4.7 says "No parameter was changed after launch" and implies full adherence.
- **Recommended correction:** Add a short "Deviations from the preregistration" paragraph to §4.7 covering:
  1. that the BH sensitivity analysis was not run (or run it from existing outputs; this is an analysis of committed p-values, not a new simulation, so it needs your approval as a post hoc addition);
  2. the variance-estimator correction (C4);
  3. which preregistered outputs are reported only in supplementary files.

### M4. The Stage 1 relevance effect is presented without its inferential weakness (questions 5, 9)

- **Where:** §5.1, the sentence "Relevance shifted behavior in the expected direction overall: the share of RESHARE was 23.9% in the high-relevance and 15.5% in the low-relevance condition …"
- **Problem:** These are pooled proportions with no uncertainty. The committed Stage 1 cell-level analysis (`analysis/stage1_main_v1_supplement/reshare_high_low.csv`, `summary.json`) shows that of the 24 model × role × prompt RESHARE high−low contrasts:
  - 17 are positive, 7 are exactly zero and none are negative;
  - only 1 is significant after Holm correction (Llama/detailed viewer, +22 pp);
  - the analysis is labelled "exploratory, not preregistered".

  The 7 zero cells are mentioned only in §7. A reader of §5.1 would overestimate how firmly Stage 1 established a relevance effect. Stage 2's family R partly compensates, but the Stage 1 evidence itself is weak.
- **Recommended correction:** In §5.1, report the cell-level result (17 positive, 7 zero, 1 of 24 Holm-significant; exploratory). Describe the pooled shift as descriptive. Link this to the Mistral finding in §5.5.

### M5. The Shapley value is described incorrectly in words (question 6)

- **Where:** §3.8, "so φ_r answers how much simulated reach would be lost if role r stopped resharing". The same reading appears implicitly in §5.6.
- **Problem:** The loss from role r alone stopping is v(R) − v(R∖{r}), the marginal contribution to the full coalition. The Shapley value is the *average* marginal contribution of r over all coalitions, or orderings, of the other roles. With concave reach curves the two differ. This wording was inherited from the corrected report (§5), but it is still an incorrect definition in a methods paper.
- **Recommended correction:** Replace the sentence with: "φ_r is the average, over all orders in which roles could be switched from non-resharing to their own policies, of the reach added when role r is switched; the values sum to v(R) − v(∅)." If the single-role-removal quantity is wanted, define it separately (it can be computed from the existing coalition values without new simulations).

### M6. The comparison of placement and model effect sizes is not like-for-like (questions 5, 9)

- **Where:**
  - §5.3 "Size relative to other effects";
  - §6 "Placement, not heterogeneity per se" ("an effect about twice as large as the typical difference between LLMs"; "*where* behavioral types sit matters far more than *that* they differ");
  - §8 first paragraph;
  - Abstract (implicitly, by emphasis).
- **Problem:**
  - **The size ratio.** The placement contrasts compare imposed extremes (sharers on the top or bottom 25% by degree) with a mean-matched homogeneous arm. The model contrasts compare two empirically elicited policies. The "about twice" ratio therefore depends on how extreme the manipulation is; a 10% hub definition would change it. Without that caveat it reads as a general ranking of factors.
  - **"Far more than that they differ".** Under random placement the effect of difference is zero *by construction* of the engine, so this contrast is guaranteed by design, not an empirical finding.
- **Recommended correction:**
  - Present the median comparison as a descriptive scale reference, conditional on the imposed 25% extremes.
  - Rephrase the §6 sentence to something like: "in this single-exposure engine, heterogeneity can affect reach only through its correlation with network position, and that correlation, imposed at the extremes we tested, shifts reach by up to …"

### M7. The methods are not fully reproducible from the text (question 3)

- **Where:** §3.2–§3.7, §4.1, Declarations.
- **Missing items:**
  1. **Verbatim materials.** The exact prompt templates (baseline concise and detailed, contextual concise and detailed), the four role descriptions, the 10 post texts, the focal, replacement and background interests, and the social-context sentence. These are in `config/` but should be in an appendix. Note that the baseline and contextual detailed prompts are worded *differently*; §3.2 paraphrases them as one.
  2. **Collection details.** All Stage 1 requests were made on 23 November 2026 (09:39–11:13 UTC, `request_metadata.jsonl`) through OpenRouter. Provider routing and model snapshot drift on OpenRouter should be acknowledged as a reproducibility limit.
  3. **Stage 2 details:**
     - the panel graphs are realizations 0–4 per stratum;
     - the policy layer runs per-agent arms at a single topic (the replicate-0 topic), and the Shapley stage samples one topic per graph and replicate;
     - IC calibration uses held-out realizations 1000–1019 with 5 replicates;
     - the mean-matched q̄ for per-agent arms is (high + 7 × low)/8, averaged over roles (prevalence-weighted). This is never stated.
  4. **Software and availability.** Software versions and the code/data URL; the URL is currently a placeholder.
- **Recommended correction:** Add an appendix (or supplementary file) with the verbatim materials and the missing parameters. Add the collection date and API route to §3.2.

### M8. One citation does not support its statement, and two are slightly over-attributed (question 7)

- **M8a, [4] Romero et al. 2011, §1 paragraph 1:** "whether a post matches a user's interests changes what that user does with it [4]". Romero et al. show that adoption-versus-exposure curves differ across *topics* (hashtag categories). They do not study whether a post matches a user's interests. **Fix:** cite Romero et al. for "spreading dynamics differ across topics" and either cite a source that actually studies personal relevance or interest match, or present the claim as this study's premise (Stage 1 tests it).
- **M8b, [2] Kempe et al. 2003, §3.6 "Reference models":** the citation closes a sentence that includes our own exposure convention ("a node counts as exposed once it has at least one active neighbor"). Kempe et al. define LT activation with neighbour weights and uniform thresholds; the exposure definition and the fraction-of-neighbours weighting (b = 1/deg) are this study's choices. **Fix:** move the citation to the LT rule and state that the exposure bookkeeping is ours.
- **M8c, [24] Erdős & Rényi 1959, §3.4:** that paper defines G(n, M), a fixed number of edges, not G(n, p). **Fix:** cite Gilbert [25] for G(n, p) and Erdős–Rényi for random graphs generally.

(The other 29 citations were checked against the statements attached to them; see the table at the end.)

### M9. The robustness figure and text could be read as evidence of significance robustness (questions 4, 8)

- **Where:** §5.8 paragraph 2 and Fig. 9a.
- **Problem:** Fig. 9a shows 93.7–100% sign retention next to Fig. 9b's significance retention. The caption says "direction only, no policy uncertainty", but the side-by-side layout and the 100% bars invite readers to treat sign retention as statistical robustness. The relevant point, that the graph-layer scenarios have much narrower intervals (median width ratio 0.12–0.23 in the tables) because they ignore policy uncertainty, is not stated.
- **Recommended correction:** In §5.8, state that these scenarios omit the dominant (81–99%) policy-uncertainty component, so they show only stability of point estimates. Consider moving Fig. 9a to a supplement or retitling it "Stability of point-estimate signs".

---

## Minor issues

| # | Location | Issue | Recommended correction |
|---|---|---|---|
| m1 | Fig. 3 and caption | The intervals were recomputed in `make_figures.py` (4,000 draws, seed 20261201). The committed Stage 1 supplementary analysis already provides post-cluster bootstrap intervals (`policy_cell_uncertainty.csv`); they differ by at most 0.005. | Plot the committed intervals and cite the file, or label Fig. 3's intervals as a post hoc descriptive recomputation. |
| m2 | §4.3 | "the two-sided p-value is the bootstrap tail probability of zero" is vague. | State the rule used in `analysis.py`: p = 2·min{Pr(T ≤ 0), Pr(T ≥ 0)} over 20,000 combined bootstrap draws, floored at 1/20,000. |
| m3 | §4.3 | The three preregistered interval types (corrected, corrected_upper, conservative) are only partly described. | Add one sentence on corrected_upper, or state that only corrected and conservative intervals are reported. |
| m4 | §4.4, §5 | Counts such as "65 of 72 significant" pool non-independent strata (the same arms across sizes and topologies). | Note once that strata counts are descriptive tallies of per-stratum tests, not a single test. |
| m5 | §5.2 | The Spearman 0.988–0.996 between q̄ and reach includes the mean-matched homogeneous arms, for which the relation partly holds by construction. | Mention which arms are included, or report it for the heterogeneous arms only (from existing outputs). |
| m6 | §1 contribution (i); §8 | "We describe and release …" — nothing has been released yet. | Change to "will release upon publication". |
| m7 | §6 "Methodological lessons" | "Three practices proved essential" is an untested self-assessment. | Soften to "In our experience, three practices were useful …". |
| m8 | §2.1 | "IC, which maps to bond percolation [19]": Newman maps SIR-type epidemics to bond percolation; the IC equivalence is an inference. | "IC, which corresponds to SIR-type spreading and hence to bond percolation [19]". |
| m9 | §2.3 | "Both are evaluated against real platform data": verified for HiSim (three real social-movement datasets); for HySID it is inferred from the abstract ("historical interaction structures"). | Check the HySID full text, or reword to "HiSim is evaluated against real social-movement data". |
| m10 | §4.3, §7 | Cameron et al. [30] concern Wald inference with few clusters in regression. The paper uses them for percentile-bootstrap under-coverage. | Reword to "inference with few clusters is unreliable [30]". |
| m11 | Table 1 | The cells for other approaches ("Rarely", "Usually not") are the authors' judgments; the note says so, but Table 1 is the main novelty evidence. | Add citations per row, and the Feng et al. row (see M1). |
| m12 | Abstract, §3.2 | "three open LLMs": licences differ (Llama 3.1 Community License vs Apache-2.0 models). | Use "open-weight". |
| m13 | §5.1 | Fig. 3 shows only the baseline condition, while the per-agent and uniform-relevance arms use the contextual conditions. | Add the high and low conditions as extra panels or a supplementary figure, from existing data. |
| m14 | Fig. 7 | Panel (a) averages over both sizes and all topologies; panel (b) is N = 1,000 only. The caption states this, but the bases differ. | Use N = 1,000 in both panels, or state the difference in the text. |
| m15 | Figs. 1, 2 and Tables 2, 3 | Some redundancy: Fig. 1 repeats the counts in Tables 2–3, and Fig. 2 is illustrative. | Acceptable for a course paper. If a page limit applies, move Fig. 2 and Table 5 to a supplement. |
| m16 | §5.6 | "sharers received 0.881 of the attributable reach" is a mean of per-arm shares, which weights arms with small v(full) − v(∅) equally. | Say "on average across arms and strata". |
| m17 | §3.5 | "Sharers are the role with the highest RESHARE probability in every model and condition." Verified true; the minimum margin over the next role is 0.345. | No change needed; optionally add the margin. |
| m18 | §1, §2 | The Stage 1 protocol states that Stage 1 findings are exploratory unless confirmatory contrasts were named in advance. The paper calls Stage 2 preregistered but does not say Stage 1 was exploratory. | One sentence in §3.2. |
| m19 | Declarations | The data/code URL, competing interests and funding are placeholders. The AI-use declaration is drafted and needs your confirmation. | Complete before submission. |
| m20 | Front matter | Author, affiliation and "Received" placeholders remain. | Complete. |

---

## Answers to the ten review questions

| # | Question | Assessment |
|---|---|---|
| 1 | Novelty justified? | **Partly.** The specific combination is defensible, but the closest precedent (Feng et al., LLM-elicited thresholds plus calibrated diffusion) is not acknowledged as such, and the search was not systematic (M1, m11). |
| 2 | Defensible gap in the introduction? | **Mostly.** The "behaviour implicit in the loop" gap is supported by the cited simulators. "Uncertainty is rarely carried into population-level results" is asserted without evidence (M1). |
| 3 | Methodology reproducible? | **Not yet.** The core design is accurate, but verbatim prompts and materials, collection date and route, panel and topic details and the per-agent q̄ definition are missing (M7). |
| 4 | Statistics correctly explained? | **Largely correct.** Holm scope verified (within family, reach only). Uncertainty propagation is faithful to Amendments A2/B2/C/C4. Fixes needed: the p-value definition (m2), undisclosed BH and secondary outcomes (M2, M3), and the robustness framing (M9). |
| 5 | Results match outputs? | **Yes**, numerically: 46/46 automated checks, plus the spot checks in this audit. Interpretive issues: Stage 1 relevance overstated (M4); effect-size comparison (M6). |
| 6 | Shapley interpreted appropriately? | **Mostly.** Reference dependence, the restatement of Stage 1 and the structural Mistral zeros are handled well. The verbal definition is wrong (M5), and the mean-of-shares weighting is unstated (m16). |
| 7 | Citations support their statements? | 29 of 32 do. Romero et al. is mismatched (M8a); Kempe et al. (M8b) and Erdős–Rényi (M8c) are over-attributed; Newman, Cameron and Li/HySID need slight rewording (m8–m10). |
| 8 | Figures and tables necessary and consistent? | All 9 figures and 6 tables are referenced in the text, numbered consistently and drawn from the outputs. Issues: Fig. 3 interval provenance (m1), Fig. 9a framing (M9), different averaging bases in Fig. 7 (m14), mild redundancy (m15). |
| 9 | Exaggeration? | **Low overall.** No accuracy or superiority claim against IC/LT; no human-validity claim; the null is framed correctly. Remaining overreach: the "about twice / far more" framing (M6), the release claim (m6) and "proved essential" (m7). |
| 10 | Template compliance and suitability? | **Good.** It is built on the professor's file with the page size, margins, section breaks, title block, abstract/keywords table and heading and body typography preserved. It has the components expected of a Research Methods paper (RQs, methodology, evaluation, threats to validity). Open points: the reference style (the template has no sample list) and length (21 pages, about 9,000 words). Confirm any page or word limit with the professor. |

---

## Citation-support check (all 32)

| Ref | Statement in paper | Verdict |
|---|---|---|
| [1] Goldenberg 2001 | Origin of IC | Supports |
| [2] Kempe 2003 | IC/LT formalisation; general models; synchronous LT | Supports (see M8b for the exposure clause) |
| [3] Granovetter 1978 | Threshold models | Supports |
| [4] Romero 2011 | "interest match changes what the user does" | **Does not support** (M8a); supports topic differences in §2.1 |
| [5] Park 2023 | Generative agents in a sandbox | Supports |
| [6] Gao 2023 | S³ simulates emotion, attitude, interaction | Supports (preprint) |
| [7] Törnberg 2023 | LLM + ABM to compare news-feed algorithms | Supports (preprint) |
| [8] Yang 2024 | OASIS, up to 1 M agents, recommender systems | Supports (preprint) |
| [9] Chuang 2024 | Opinion dynamics with networks of LLM agents | Supports |
| [10] Mou 2024 | HiSim: LLM core users plus ABM ordinary users; real datasets | Supports |
| [11] Li 2025 | HySID hybrid; "evaluated against real platform data" | Supports the design; evaluation claim not fully verified (m9) |
| [12] Pinheiro 2025 | Degree placement of heterogeneous update processes shapes cascades | Supports (checked against the abstract and arXiv version) |
| [13] Watts 2002 | Global cascades, threshold model, random networks | Supports |
| [14] Dodds 2004 | Generalised contagion with memory; interpolates between model classes | Supports |
| [15] Centola & Macy 2007 | Complex contagion; redundant clustered ties | Supports |
| [16] Centola 2010 | Experimental evidence | Supports |
| [17] Ugander 2012 | Structural diversity predicts adoption | Supports |
| [18] Callaway 2000 | Site percolation; degree-dependent occupation; analogy | Supports (used as an explicit analogy) |
| [19] Newman 2002 | Bond-percolation mapping | Supports for SIR; IC link inferred (m8) |
| [20] Pastor-Satorras 2001 | Hubs; vanishing threshold on scale-free networks | Supports |
| [21] Kitsak 2010 | k-shell location predicts spreading | Supports |
| [22] Feng 2025 | Lower LLM adoption thresholds; amplification | Supports (preprint); also a precedent (M1) |
| [23] Argyle 2023 | LLMs as simulated human samples | Supports |
| [24] Erdős & Rényi 1959 | G(n, p) | Over-attributed (M8c) |
| [25] Gilbert 1959 | G(n, p) | Supports |
| [26] Watts & Strogatz 1998 | Small-world model | Supports |
| [27] Barabási & Albert 1999 | Preferential attachment | Supports |
| [28] Shapley 1953 | Shapley value | Supports |
| [29] Owen 2007 | Bootstrap for crossed random factors ("in the spirit of") | Supports, appropriately hedged |
| [30] Cameron 2008 | Few-cluster inference problems | Supports in general; reword (m10) |
| [31] Holm 1979 | Holm procedure | Supports |
| [32] Nosek 2018 | Preregistration | Supports |

---

## Suggested order of corrections (for your approval)

1. **Wording only, no new analysis:** M1, M5, M6, M8, M9, m2–m4, m6–m12, m16, m18. The conclusions do not change.
2. **Reporting from existing committed outputs** (read-only; no simulations, no API calls): M2 (secondary outcomes from `contrasts.csv`), M4 (Stage 1 high−low from `reshare_high_low.csv`), M7 (materials from `config/`, dates from metadata), m1, m13, m14.
3. **Needs your decision:** M3. Either disclose that the preregistered Benjamini–Hochberg sensitivity analysis was not run, or compute it post hoc from the committed p-values and label it as a deviation.
4. **Authors only:** m19 and m20.
