# Feasibility assessment: the preregistered Benjamini–Hochberg sensitivity analysis

**Status:** assessment written before the analysis. **BH has since been completed:** see `paper/bh_sensitivity_summary.md` (original p-values) and `paper/boundary_correction/summary.md` (boundary-corrected p-values, which the paper reports). No data, configuration or analysis outputs were modified.
**Date:** 3 December 2026.

## 1. What was preregistered

Protocol §7 (`reports/stage2_main_protocol_v2_PROPOSED.md`) says: "Holm correction within each family across strata; **Benjamini–Hochberg as a sensitivity analysis**." No amendment (A–C) changes this.

The primary analysis implements Holm (`src/stage2v2/analysis.py::holm`), applied per family and separately per outcome metric. The string "benjamini" does not occur in the analysis code, and BH results appear in neither the results report nor the generated tables. The BH sensitivity analysis was therefore **specified but never run**. The paper now discloses this in §4.4, §4.7 and §7.

## 2. Available inputs (all committed, read-only)

| Source | Rows | p-value column | Hypothesis families |
|---|---|---|---|
| `results/stage2_v2/analysis/contrasts.csv`, `metric == "reach"` (primary outcome) | 1,404 | `p_value` (unadjusted), `p_holm` | A 108, E 432, H 216, M 216, P 108, R 216, T 108 |
| Same file, `metric == "cascade_size"` (secondary outcome) | 1,404 | `p_value`, `p_holm` | same 7 families |
| `results/stage2_v2/sensitivity/bootstrap_topic_clusters/analysis/contrasts.csv` | 1,404 + 1,404 | `p_value`, `p_holm` | same 7 families |
| `results/stage2_v2/analysis/shapley.csv` | 864 | `p_value` (no Holm column) | not a preregistered test family |
| Graph-layer sensitivity scenarios (seed fractions, directed ER, interests, smoothing) | various | `p_value` present, but `policy_draws = 0` | not suitable: no policy uncertainty |
| `analysis/stage1_main_v1_supplement/reshare_high_low.csv` | 24 | `p_value`, `p_holm_24` | exploratory Stage 1 family, not part of the Stage 2 preregistration |

There are no missing p-values in the primary contrast files.

## 3. Properties of the p-values that matter for BH

1. **Resolution and floor.**
   - Each p-value is p = 2·min{Pr(T ≤ 0), Pr(T ≥ 0)} over 20,000 combined bootstrap draws, floored at 1/20,000 = 5 × 10⁻⁵.
   - The smallest attainable value is therefore 5 × 10⁻⁵, and values move in steps of 5 × 10⁻⁵.
   - Many p-values sit at the floor. For reach: A 68 of 108, E 233 of 432, H 132 of 216, M 126 of 216, P 52 of 108, R 82 of 216, T 67 of 108.
   - BH ranks p-values, so ties at the floor are harmless for rejection decisions at q = 0.05 (all floor values are far below any BH threshold). They do make adjusted values at the floor uninformative.
2. **Dependence.** The contrasts within a family share graphs, common random numbers and the same Stage 1 bootstrap vector, and the same arms appear in several strata. They are therefore positively dependent, not independent.
   - BH controls FDR under independence and under positive regression dependence (PRDS). PRDS is plausible here but not proven.
   - The Benjamini–Yekutieli variant, valid under arbitrary dependence, would be a conservative companion. It was not preregistered and should be labelled as additional if used.
3. **Approximate p-values.** All p-values inherit the few-cluster limitation (10 post clusters) and the additive two-layer approximation. Any BH result is subject to the same caveat as the Holm results.
4. **Scope of the family.** To mirror the preregistered Holm analysis exactly, BH should be applied within each family, across all 18 strata, separately for each outcome metric. Applying BH across families or across metrics would be a different, non-preregistered analysis.

## 4. Proposed late-completed analysis (for approval, not yet run)

- **Inputs:** `p_value` from `contrasts.csv` (reach first, then cascade size) and, as a secondary check, from the topic-cluster scenario.
- **Procedure:** the standard BH step-up (q = 0.05) within each of the 7 families, separately per metric. Report, per family:
  - the number of BH discoveries;
  - the overlap with Holm (Holm rejections are a subset of BH rejections at the same nominal level when applied to the same family);
  - the contrasts that become significant only under BH.
- **Implementation:** a new read-only script, for example `paper/scripts/bh_sensitivity.py`, that reads the committed CSVs and writes a new file such as `paper/bh_sensitivity_results.csv`. Existing outputs, the Holm results and the paper's primary conclusions are not modified.
- **Reporting:** label it in the paper as "late-completed preregistered sensitivity analysis (run after the main report; specified in protocol §7)". Report it in §4.7 or §5.8 without changing which results are called significant (Holm remains primary).
- **Effort and risk:** low. It needs no simulation, no API call and no new random numbers, and runs in seconds. The only judgment calls are the family scope (§3.4) and whether to add Benjamini–Yekutieli (§3.2). Both should be fixed before the script is run.
