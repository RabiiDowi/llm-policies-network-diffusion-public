# Revision change log: audit Steps 1 and 2

**Scope:** response to `paper/manuscript_peer_review.md` (9 major, 20 minor issues). Steps 1 (wording) and 2 (reporting from existing committed outputs) are applied.
**Base:** commit `f99aa0a`. The revision is **not committed**.
**Safeguards:** no experimental data, configuration or analysis outputs were modified. No simulations were run and no API calls were made. The Benjamini–Hochberg analysis was **not** computed; see `paper/bh_feasibility_assessment.md`.

## Files changed

| File | Change |
|---|---|
| `paper/manuscript_source.md` | Revised text, new §5.9, new Appendices A–C |
| `paper/final_research_paper.docx` | Rebuilt: 28 pages, 9 figures, 7 main tables plus appendix tables A1–A3, B1, C1 |
| `paper/final_research_paper_preview.pdf` | Re-rendered by Microsoft Word |
| `paper/scripts/make_figures.py` | Fig. 3 now uses the committed Stage 1 intervals and shows all three conditions; Fig. 9 relabelled, with interval-width ratios |
| `paper/scripts/build_paper.py` | New `{{VERBATIM}}` and `{{GENTABLE}}` directives: appendix prompts and tables are generated from `config/*.yaml` and the analysis CSVs at build time; caption numbering supports A1 etc.; runs with the project venv (PyYAML) |
| `paper/scripts/verify_numbers.py` | 17 new checks (63 in total, all OK) |
| `paper/figures/*` | Fig. 3 and Fig. 9 regenerated; `figures/data/fig3_stage1_reshare_by_condition.csv` replaces `fig3_stage1_baseline_reshare.csv`; Fig. 9 data gains a `ci_width_ratio` column |
| `paper/paper_validation.md`, `paper/paper_sources.md`, `paper/README.md` | Updated |
| New: `paper/revision_changelog.md`, `paper/bh_feasibility_assessment.md` | — |

## Major issues

| Issue | Resolution | Where |
|---|---|---|
| **M1 Novelty vs Feng et al.** | Feng et al. (2025) are named as the closest precedent of the measure-then-simulate design. HySID is noted as converting LLM judgments into a diffusion seed. The text states explicitly that "deriving behavior from LLMs and then simulating diffusion is therefore not new in itself". The contribution is restated as the *combination* of explicit factorial LLM policies, controlled placement, two-source uncertainty and role-level Shapley attribution. Table 1 gains a row "LLM-elicited parameters + diffusion model [Feng]"; cells we did not assess are now "—" instead of "Rarely" / "Usually not". The unsupported abstract claim "uncertainty is rarely carried into population-level results" was removed. | Abstract; §1 ¶3 and ¶6; §2.3 new ¶3; §2.4, Table 1; §8 |
| **M2 Secondary outcomes** | §3.6 lists the primary outcome (reach) and the preregistered secondary outcomes. New §5.9 and Table 7 report cascade size from the existing `contrasts.csv`: family counts, sign agreement 94.0%, 708 / 99 / 113 overlaps, placement ranges, 1 of 72 random-placement contrasts significant (+0.24 pp), and the median placement vs model effect 4.5 vs 5.8 pp. New propagation events are covered because the paired differences are identical to cascade size (shared seeds). Depth and rounds are **explicitly not reported**: they are recorded in the raw run files, but no preregistered contrast analysis exists, and producing one would need a new analysis (not done). | §3.6; §4.2; §4.7 (3); §5.9; Table 7; §7; §8 |
| **M3 Undisclosed deviations** | New "Deviations and incomplete items" paragraph covering: the C4 estimator correction; BH not run; secondary outcomes only partly analysed; the Monte Carlo stability check computed but not reported; the Stage 1 reporting additions, now reported. BH is also flagged in §4.4, §7 and §8. A separate BH feasibility assessment was prepared. | §4.4; §4.7; §7; §8; `bh_feasibility_assessment.md` |
| **M4 Stage 1 relevance overstated** | §5.1 is split into "Descriptive rates" (pooled 23.9% vs 15.5%, labelled descriptive with no uncertainty) and "Exploratory cell-level statistics": design effect 3.8, effective n ≈ 53, 86 of 179 cells with cluster SE > 2× naive; high − low in 24 cells shows 17 positive, 7 zero, 0 negative, and 1 Holm-significant (Llama/det viewer +22.0 pp [14.5, 29.5]). Full Table B1 is generated from `reshare_high_low.csv`. §3.2 states that Stage 1 tests are exploratory. §5.5 and §6 link Mistral's imprecision to Table B1. | §3.2; §5.1; §5.5; §6; §8; Appendix B |
| **M5 Shapley definition** | §3.8 now defines φ as the weighted average of marginal contributions v(S ∪ {r}) − v(S) over all coalitions (equivalently, the average over switch-on orders), and states that it is not in general v(R) − v(R∖{r}). The primary-reference sentence no longer says "reach lost if role r stopped resharing". §6 repeats the caution. | §3.8; §6 |
| **M6 Placement vs model comparison** | §5.3 is retitled "Scale relative to model effects (descriptive)" and states that the comparison is not like-for-like (placement deliberately set to the 25% extremes), that the ratio depends on the manipulation, and that it reverses on cascade size. "Far more than that they differ" and "about twice" were removed from §6 and §8. §7 adds that relative size depends on manipulation extremity and outcome. | §5.3; §5.9; §6 ¶1; §7; §8 |
| **M7 Reproducibility** | Collection date and time (23 Nov 2026, 09:39–11:13 UTC), the OpenRouter route and a snapshot/routing caveat (§3.2, §7). The baseline and contextual templates are described separately. Appendix A reproduces all four prompts verbatim from `config/`, plus the role descriptions (Table A1), posts (A2), interest pairs (A3), the personal-description and social-context sentences, and the interest-list format. q̄ is defined explicitly, including the per-agent formula (P_high + 7 P_low)/8 (§3.3; verified against the tables). Also added: panel realizations 0–4, replicates 0–2, the policy-layer topic sampling (one topic per graph and draw), Shapley topic sampling, calibration realizations 1000–1019, and software versions (§4.1, Table C1). | §3.2; §3.3; §4.1; §4.5; §7; Appendices A, C |
| **M8 Citations** | (a) Romero et al. now support only "the mechanics of spreading differ across topics"; the interest-match premise is stated as tested by Stage 1, not as prior literature. (b) Kempe et al. are cited for the IC and LT rules only; equal neighbour weights, per-graph thresholds and the exposure convention are labelled as our choices. The single-exposure rule is labelled a modelling assumption. (c) G(n, p) is attributed to Gilbert; Erdős–Rényi are cited for the closely related fixed-edge model, and "ER" is noted as common usage. | §1 ¶1; §3.4; §3.6 |
| **M9 Robustness framing** | Fig. 9 panel (a) is retitled "Stability of point-estimate signs (graph layer only; no policy uncertainty)" and each bar shows the interval-width ratio (0.12–0.23). Panel (b) is retitled "Statistical significance re-estimated". The caption is rewritten as "Two different robustness questions". §5.8 states that these scenarios omit the 81–99% policy-variance component and say nothing about significance. | §5.8; Fig. 9 |

## Minor issues

| Issue | Status | Resolution |
|---|---|---|
| m1 Fig. 3 interval provenance | Fixed | Fig. 3 plots the committed intervals from `policy_cell_uncertainty.csv`; the point estimates are re-derived from `decisions.csv` and asserted equal |
| m2 p-value definition | Fixed | §4.3: p = 2·min{Pr(T ≤ 0), Pr(T ≥ 0)}, 20,000 draws, floor 1/20,000 |
| m3 Interval types | Fixed | §4.3 defines the corrected, corrected-upper and conservative intervals and the reporting rule |
| m4 Strata tallies | Fixed | §4.4: counts are descriptive tallies, not tests |
| m5 Spearman arm set | Fixed | §5.2 names the 25 arms and notes that the relation holds by construction for homogeneous arms. Not recomputed for heterogeneous arms only (that would be a new analysis) |
| m6 "Release" | Fixed | §1: "will be released with the paper" |
| m7 "Proved essential" | Fixed | §6: "In our experience, three practices were useful" |
| m8 Newman wording | Fixed | §2.1: "corresponds to SIR-type spreading and hence to bond percolation" |
| m9 HySID evaluation claim | Fixed | §2.3: only HiSim is described as evaluated on real datasets; HySID is described from its abstract |
| m10 Cameron wording | Fixed | §4.3 and §7: "inference with so few clusters is unreliable" |
| m11 Table 1 | Fixed | Feng row added; unassessed cells marked "—"; caption says "authors' reading" |
| m12 "Open" | Fixed | "open-weight" in the abstract and §3.2 |
| m13 Contextual conditions in Fig. 3 | Fixed | Fig. 3 now has baseline, high and low panels |
| m14 Fig. 7 bases | Fixed | Stated in the §5.6 text and both captions |
| m15 Figure/table redundancy | Not changed | Kept for the course submission; can move to a supplement if a page limit applies |
| m16 Mean-of-shares weighting | Fixed | §5.6: "each arm × stratum counts equally" |
| m17 Sharer ordering margin | Fixed | §3.5: margin 0.345 stated (verified) |
| m18 Stage 1 exploratory | Fixed | §3.2 last sentence |
| m19 Declarations | **Unresolved (authors)** | Placeholders remain |
| m20 Author block | **Unresolved (authors)** | Placeholders remain |

## Additional correction found during revision

- **Sharer reshare range (§5.6).** The text said "0.38–0.97 across conditions", inherited from the report. Recomputation showed that this is the range over the role-only and per-agent *policies* (minimum 0.381, maximum 0.965), not over raw conditions; the smallest raw cell is 0.345. The text now reads "In the role-only and per-agent policies, sharers have an average reshare probability of 0.381–0.965", and the claim is added to the checks.
- **Policy-layer topic sampling (§4.1, Table C1).** An early draft of this revision described the per-agent topic as "the matching replicate's topic". The code (`src/stage2v2/scenarios.py`) samples one topic per graph and bootstrap draw. The text was corrected before the build.

## Remaining unresolved items

1. **Benjamini–Hochberg sensitivity analysis:** not run. Disclosed in the paper; feasibility and plan in `bh_feasibility_assessment.md`; needs your approval.
2. **Depth and rounds (secondary outcomes):** not analysed. Disclosed in §5.9, §4.7, §7 and §8. Reporting them would need a new read-only analysis of the raw run files (no simulation); needs your approval.
3. **Spearman for heterogeneous arms only (m5):** not recomputed; disclosed qualitatively.
4. **Author block, declarations and repository URL (m19, m20):** for the authors.
5. **Length:** the paper grew from 21 to 28 pages, mostly from the appendices (about 1,500 words) and the new §5.9. Confirm any page limit with the professor; Appendices A–C and Fig. 2 can move to supplementary material without loss.
6. **Five arXiv preprints** (unchanged since the earlier review): check for published versions before submission.

---

# Revision 2: boundary correction, BH completion, held-out prediction, IP&M framing (3 December 2026)

**Base:** the uncommitted Steps 1–2 revision above.
**Authorization:** the user approved Priority 1 (boundary correction), Priority 2 (held-out prediction) and Priority 3 (manuscript revisions).
**Safeguards:**
- No experimental data, configuration or original analysis outputs were modified.
- No simulations were run and no API calls were made.
- All new analyses write only under `paper/`.

## New analyses (read-only, separated from the preregistered outputs)

| Analysis | Script | Outputs | Validation |
|---|---|---|---|
| Boundary p-value correction (post-analysis) | `paper/scripts/boundary_correction.py`, `boundary_correction_summary.py` | `paper/boundary_correction/contrasts_boundary_corrected.csv`, `summary.md`, `changed_contrasts.csv` | Every H-family estimate, corrected p-value, corrected interval, conservative interval and boundary flag reproduced **exactly** from the stored run files with the analysis module's own functions, for both the primary and topic-cluster analyses. Committed Holm was re-derived exactly. Disagreements between p < 0.05 and "reported interval excludes 0" went from 6 to 0 |
| BH / BY sensitivity (late-completed preregistered BH; BY additional) | `paper/scripts/bh_sensitivity.py` (original p) and the boundary-correction scripts (corrected p) | `paper/bh_sensitivity_*`, `paper/boundary_correction/*` | Holm rejections are a subset of BH rejections (asserted) |
| Held-out prediction of LLM-agent decisions (post hoc, exploratory) | `paper/scripts/heldout_prediction.py` | `paper/prediction_analysis/heldout_folds.csv`, `heldout_summary.csv`, `heldout_paired.csv`, `summary.md` | Same held-out decisions for all predictors; smoothing fixed a priori (Jeffreys primary; Laplace and raw reported); posts as units |

### Why the boundary correction method was chosen

The preregistered reporting rule (Amendment C5) reports the conservative interval whenever the policy-variance estimate is at the zero boundary, because a zero estimate is not evidence of zero uncertainty. The p-value was computed from the corrected, zero-variance draws. The only correction consistent with that rule is to compute the p-value from the same draws that define the reported interval. That is what the script does: `combined_interval(graph_means, uncorrected_deltas)`, with the same seed and 20,000 samples. The p-value and the reported interval then agree by construction, as they already did for all non-boundary contrasts. The corrected-upper interval was not used, because it is not the reported interval. The choice follows from consistency with the preregistered rule, not from the significance counts. (A normal approximation computed beforehand suggested periphery 70/72; the exact recomputation gives 71/72.)

### Changed conclusions (Holm, primary)

- **Reach, periphery:** 72/72 → **71/72**. The contrast that changed is per-agent Mistral/concise, WS, N = 200: −1.6 pp, reported interval [−2.6, −0.5] pp, corrected p = 0.0056, which does not survive Holm across 216 contrasts.
- **Cascade size, periphery:** 62/72 → 61/72 (per-agent Qwen/detailed, WS, N = 200, −1.2 pp).
- **Reach, random placement:** 0/72 under every procedure after correction. BH previously gave 2/72; both had intervals containing 0 and are now not significant.
- **Hub placement:** unchanged (65/72 Holm).
- **Totals:** reach 807 → 806 and cascade size 821 → 820 (Holm). Topic-cluster retention 763/807 → 762/806; H retention 135/137 → 134/136.
- **Relevance:** unaffected by the correction (no boundary contrasts). Under BH, R = 196 (Holm 88, BY 117); Mistral uniform relevance: BH 31/36, BY 4/36. The manuscript wording changed from "descriptive" to "not significant under the preregistered Holm correction; significant under BH, not under BY".

## Manuscript changes

| Area | Change | Where |
|---|---|---|
| Abstract | Periphery 71 of 72; held-out prediction sentence (log-loss 0.582 vs 1.061); "simulated LLM-agent behavior"; 247 words | Abstract |
| Keywords | Six: LLM-based social simulation; Information diffusion; Network science; Behavioral heterogeneity; Shapley attribution; Uncertainty propagation | Front matter |
| Highlights | Five bullets, all ≤ 85 characters | `paper/highlights.md` (separate file, as IP&M requires) |
| Contribution and Topic 8 framing | Contributions reordered (placement first, named as network science); new paragraph stating exactly which predictions the study supports (counterfactual within the model; held-out LLM-agent decisions) and which it does not (human behaviour, real cascades) | §1 |
| Persona manipulation check | Role differences framed as partly reflecting the persona definitions; §5.1 retitled "persona compliance and model differences" | §3.2, §5.1, §7 |
| Shapley scope | Explicit: an interpretable role-level account of the simulated outcome, not of LLM internal reasoning | §1, §3.8, §6 |
| Boundary correction | New methods paragraph documenting it as a post-analysis correction; deviations list updated | §4.3, §4.7 (2), Appendix C |
| BH / BY | §4.4 updated (late-completed BH, additional BY; Holm primary); new §5.10 with Table 8 (original Holm, corrected Holm, BH, BY per family) | §4.4, §5.10 |
| Corrected counts | Table 4 (H 136), §5.3 periphery, §5.8 retention, §5.9 cascade size and overlaps (707 / 99 / 113), Table 7 and Fig. 9b now use corrected p-values; original values stated alongside | §5 |
| Held-out prediction | New §5.11 with Table 9 and three caveats (persona, template, per-post variability); Discussion paragraph "What kind of prediction the study supports" | §5.11, §6 |
| AI-assisted audit | "independent audit" → "separate, read-only audit, conducted with the AI assistant used in this project rather than by an external reviewer" | §4.7, §6 |
| Limitations | Persona manipulation check; prediction scope; boundary correction; BH status | §7 |
| CRediT | Skeleton with proposed roles, marked for author confirmation | Declarations |
| Template | Professor's template preserved. Captions are now left-aligned and kept together (fixes a page-split and stretched-justification defect) | build script |

## Figures

- **Fig. 4:** significance markers now come from the boundary-corrected Holm p-values. They are identical at N = 1,000 (asserted).
- **Fig. 9b:** corrected retention counts (762/806, 134/136, 75/88).
- **Other figures:** unchanged.

## Validation

- `verify_numbers.py`: **81 of 81** checks OK (18 new for the correction and prediction).
- Number cross-check: every number in the manuscript traces to a source output.
- OOXML validation: PASSED against the template.
- Rendering: Word → PDF, 31 pages, inspected.
- Stage 1 checksums: 18/18 OK. No tracked changes outside `paper/`.

## Still open

- Author names, affiliation, declarations and repository URL; confirmation of the CRediT roles.
- Depth and rounds outcomes, which are not analyzed.
- Unverified IP&M guide items (see `ipm_ainet_compliance_report.md` §0).
- The presentation still names JASSS on slide 12 (R8).
