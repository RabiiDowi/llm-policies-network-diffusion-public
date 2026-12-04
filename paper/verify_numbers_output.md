| Claim | In paper | Recomputed | Status |
|---|---|---|---|
| Valid Stage 1 decisions | 14,400 | 14400 (all valid: True) | OK |
| Attempts / invalid attempts | 14,431 / 31 | 14431 / 31 | OK |
| Action shares IGNORE/ENGAGE/RESHARE | 31.9 / 46.3 / 21.8% | 0.319 / 0.463 / 0.218 | OK |
| Pooled RESHARE count | 3,142 of 14,400 (0.218) | 3142 | OK |
| Baseline sharer P(RESHARE) range | 70.0–96.5% | 0.700–0.965 | OK |
| Other baseline cells max (excl. Llama/det viewer, socializer) | ≤ 10.5% | 0.105 | OK |
| Llama/det viewer, socializer | 34.5%, 25.5% | 0.345, 0.255 | OK |
| Mistral non-sharer baseline reshares | 0 of 200 per cell | max 0.000 | OK |
| RESHARE high / low relevance | 23.9% / 15.5% | 0.239 / 0.155 | OK |
| ENGAGE low → high relevance | 31.8% → 60.4% | 0.318 → 0.604 | OK |
| Reach contrasts | 1,404 | 1404 | OK |
| Family H_heterogeneity: contrasts / significant | 216 / 137 | 216 / 137 | OK |
| Family M_models: contrasts / significant | 216 / 130 | 216 / 130 | OK |
| Family P_prompts: contrasts / significant | 108 / 54 | 108 / 54 | OK |
| Family R_relevance: contrasts / significant | 216 / 88 | 216 / 88 | OK |
| Family T_template_plus_context: contrasts / significant | 108 / 84 | 108 / 84 | OK |
| Family E_conventional: contrasts / significant | 432 / 244 | 432 / 244 | OK |
| Family A_legacy_pooled: contrasts / significant | 108 / 70 | 108 / 70 | OK |
| Total significant | 807 | 807 | OK |
| H random: significant | 0 of 72 | 0 of 72 | OK |
| H random N=1000 range | −0.7 to +0.6 pp | -0.7 to 0.6 | OK |
| H random N=200 max |Δ| | 3.1 pp | 3.1 | OK |
| H random conservative intervals | 45 of 72 | 45 | OK |
| H conservative intervals (all) | 54 | 54 | OK |
| H sharer_hub BA/ER N=1000 range | 5.4 to 27.7 pp | 5.4 to 27.7 | OK |
| H sharer_hub WS N=1000 range | 2.9 to 26.9 pp | 2.9 to 26.9 | OK |
| H sharer_periphery BA/ER N=1000 range | -41.5 to -9.8 pp | -41.5 to -9.8 | OK |
| H sharer_periphery WS N=1000 range | -15.5 to -1.9 pp | -15.5 to -1.9 | OK |
| H hub significant (all; N=1000) | 65 of 72; 36 of 36 | 65 of 72; 36 | OK |
| H periphery significant | 72 of 72 | 72 of 72 | OK |
| Median |Δ| placement (hub+periphery) vs models, N=1000 | 17.8 vs 8.7 pp | 17.8 vs 8.7 | OK |
| Model contrasts below median placement effect, N=1000 | 74% | 0.74 | OK |
| R uniform high−low: all positive; N=1000 range; significant | all > 0; +1.5 to +32.1; 55 of 108 | True; 1.5 to 32.1; 55 of 108 | OK |
| R uniform mistral significant | 2 of 36 | 2 of 36 | OK |
| R uniform llama significant | 24 of 36 | 24 of 36 | OK |
| R uniform qwen significant | 29 of 36 | 29 of 36 | OK |
| R uniform Mistral significant at N=1000 | 0 of 18 | 0 of 18 | OK |
| R Llama/det ER random N=1000 | +20.4 pp | 20.4 | OK |
| R mix vs low range; significant | +0.2 to +5.9; 33 of 108 | 0.2 to 5.9; 33 of 108 | OK |
| T all negative; N=1000 range; significant | 108 negative; −45.8 to −0.3; 84 | 108 negative; -45.8 to -0.3; 84 | OK |
| E vs reach-matched IC range | up to +57 / down to −42 pp | 56.8 / -41.9 | OK |
| IC p* range | 0.101–0.177 | 0.101–0.177 | OK |
| Shapley max efficiency gap | 2.3 × 10⁻¹³ | 2.27e-13 | OK |
| Shapley rows at boundary / of which Mistral | 136 of 864 / 131 | 136 of 864 / 131 | OK |
| Shapley Qwen/con ER sharer [CI] | 51.1 [48.1, 53.6] | 51.1 [48.1, 53.6] | OK |
| Truncated runs (primary analysis) | 0 | 0 | OK |
| Stage 1 collection window (UTC) | 23 Nov 2026, 09:39–11:13 | 2026-11-23T09:39 – 11:13 | OK |
| Sharer highest in every cell; min margin | all; 0.345 | True; 0.345 | OK |
| Per-agent q̄ = mean over roles of (P_high + 7 P_low)/8 (vs tables §1) | definition | llama/concise 0.1341, llama/detailed 0.2183, mistral/concise 0.0952, mistral/detailed 0.1075, qwen/concise 0.2397, qwen/detailed 0.1964 | OK |
| Sharer reshare probability in role-only and per-agent policies | 0.381–0.965 | 0.381–0.965 | OK |
| Stage 1 design effect / effective n / SE>2x naive of non-degenerate | 3.8 / ≈53 / 86 of 179 | 3.78 / 52.9 / 86 of 179 | OK |
| Stage 1 high−low cells: +/0/−; Holm-significant | 17 / 7 / 0; 1 (Llama/det viewer +22.0 [14.5, 29.5]) | 17 / 7 / 0; 1 (llama/detailed viewer +22.0 [14.5, 29.5]) | OK |
| Zero cells: 6 Mistral non-sharer + Llama/concise socializer (6.0%) | as stated | 6 Mistral; others: llama/concise socializer 0.060 | OK |
| Mistral sharer high−low | +28.5, +40.0 | [28.5, 40.0] | OK |
| Cascade size: significant per family | {'H_heterogeneity': 124, 'M_models': 140, 'P_prompts': 55, 'R_relevance': 125, 'T_template_plus_context': 85, 'E_conventional': 233, 'A_legacy_pooled': 59} | {'A_legacy_pooled': 59, 'E_conventional': 233, 'H_heterogeneity': 124, 'M_models': 140, 'P_prompts': 55, 'R_relevance': 125, 'T_template_plus_context': 85} | OK |
| Reach vs cascade: sign agreement; both / reach only / cascade only | 94.0%; 708 / 99 / 113 | 94.0%; 708 / 99 / 113 | OK |
| Cascade H sharer_hub BA/ER N=1000 range | 2.6 to 7.4 pp | 2.6 to 7.4 | OK |
| Cascade H sharer_hub WS N=1000 range | 0.4 to 8.2 pp | 0.4 to 8.2 | OK |
| Cascade H sharer_periphery BA/ER N=1000 range | -14.7 to -1.6 pp | -14.7 to -1.6 | OK |
| Cascade H sharer_periphery WS N=1000 range | -6.8 to -0.4 pp | -6.8 to -0.4 | OK |
| Cascade H hub / periphery significant | 61 of 72 / 62 of 72 | 61 / 62 | OK |
| Cascade H random significant | 1 of 72: RO Llama/det ER N=1000 +0.24 [0.19, 0.82], Holm p 0.037 | 1: role_only:llama:detailed er 1000 +0.24 [0.19, 0.82] p_holm 0.037 | OK |
| Cascade median |Δ| placement vs models, N=1000 | 4.5 vs 5.8 pp | 4.5 vs 5.8 | OK |
| Boundary contrasts (reach / cascade size), all in H | 54 / 71 | 54 / 71; families ['H_heterogeneity'] | OK |
| p<0.05 vs reported CI excludes 0: disagreements before / after | 6 / 0 | 6 / 0 | OK |
| Corrected Holm reach: total; H; H random/hub/periphery | 806; 136; 0/65/71 | 806; 136; 0/65/71 | OK |
| Corrected Holm cascade: total; periphery; hub; random | 820; 61; 61; 1 | 820; 61; 61; 1 | OK |
| Changed periphery contrast (reach) | per-agent Mistral/con WS N=200, −1.6 pp, CI [−2.6, −0.5], p corr 0.0056 | per_agent:mistral:concise ws 200 -1.60 [-2.63, -0.45] p 0.0056 | OK |
| Changed cascade contrast | per-agent Qwen/det WS N=200, −1.2 pp, CI [−2.3, −0.2] | per_agent:qwen:detailed ws 200 -1.24 [-2.25, -0.24] | OK |
| BH random-placement reach removed by correction | 2: +2.2 (Llama/con ER 200), −0.1 (Mistral/con WS 1000) | per_agent:llama:concise er 200 +2.19; per_agent:mistral:concise ws 1000 -0.12 | OK |
| Reach (corrected): Holm / BH / BY totals | 806 / 1,039 / 895 | 806 / 1039 / 895 | OK |
| R: Holm / BH / BY; M: Holm / BH / BY | 88/196/117; 130/160/147 | 88/196/117; 130/160/147 | OK |
| H hub BH/BY; periphery BH/BY (corrected) | 71/67; 72/71 | 71/67; 72/71 | OK |
| Mistral uniform relevance: BH / BY | 31 / 4 of 36 | 31 / 4 of 36 | OK |
| Reach vs cascade overlap (corrected): both / reach only / cascade only | 707 / 99 / 113 | 707 / 99 / 113 | OK |
| Topic-cluster retention (corrected): all; H | 762/806; 134/136 | 762/806; 134/136 | OK |
| LOPO log-loss pooled/role/mpr/full | 1.061/0.730/0.679/0.582 | 1.061/0.730/0.679/0.582 | OK |
| LOTO log-loss pooled/role/mpr/full | 1.069/0.745/0.696/0.596 | 1.069/0.745/0.696/0.596 | OK |
| Full-cell per-post log-loss range | 0.479–0.839 | 0.479–0.839 | OK |
| Unsmoothed full cell: held-out decisions with p = 0 | 30 | 30 | OK |
| Each richer predictor better on all held-out posts | 10/10 each | role − pooled: 10/10, model+prompt+role − role: 10/10, full cell − model+prompt+role: 10/10 | OK |

81 of 81 checks OK
