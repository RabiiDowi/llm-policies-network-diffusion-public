# Paper sources: mapping reported findings to research outputs

This file maps each finding in `paper/final_research_paper.docx` (text source: `paper/manuscript_source.md`) to the output it comes from. All outputs were read, never modified. Where two sources disagree, the **corrected report** (`reports/stage2_v2_results.md`, commit `7e45955`) and the analysis CSVs take precedence over older summaries.

**Conventions**
- *Reach contrasts* are `results/stage2_v2/analysis/contrasts.csv` rows with `metric == "reach"`, converted to percentage points as `estimate / size × 100`.
- *Significant* means `p_holm < 0.05`. Holm is applied within each family over its reach contrasts in all strata; this was verified against `src/stage2v2/analysis.py`.
- *Intervals* use the `reported_ci_low` / `reported_ci_high` columns: the preregistered reporting rule takes the corrected interval, or the conservative interval when the policy variance is at its zero boundary.

## Stage 1 (Sections 3.2, 3.3, 5.1; Table 2; Fig. 3)

| Finding | Source | Recomputed by |
|---|---|---|
| 14,400 valid decisions; 14,431 attempts, 31 invalid | `data/raw/stage1_main_v1/decisions.csv`, `attempts.csv` | `paper/scripts/verify_numbers.py` |
| Design (3 models, 2 prompts, 4 roles, 10 posts / 8 topics, 3 conditions, 20 repetitions, temperature 0.7, ≤ 300 tokens, ≤ 5 attempts, Qwen reasoning off) | `docs/stage1_main_v1_protocol.md`, `config/stage1_main.yaml`, `inference_parameters` column | — |
| Prompt wording, role descriptions, posts, social-context sentence | `config/prompts.yaml`, `config/prompts_contextual.yaml`, `config/roles.yaml`, `config/contextual_posts.yaml`, `src/contextual_pilot.py` | — |
| Model identifiers | `model_id` column of `decisions.csv` | — |
| Action shares 31.9 / 46.3 / 21.8%; pooled RESHARE 3,142 / 14,400 = 0.218 | `decisions.csv`; report Amendment B3 | `verify_numbers.py` |
| Baseline sharer RESHARE 70.0–96.5%; other cells ≤ 10.5% except Llama/detailed viewer 34.5% and socializer 25.5%; Mistral non-sharers 0/200 | `decisions.csv` | `verify_numbers.py`; `paper/figures/data/fig3_stage1_reshare_by_condition.csv` (baseline rows) |
| RESHARE 23.9% (high) vs 15.5% (low); ENGAGE 60.4% vs 31.8% | `decisions.csv` | `verify_numbers.py` |
| q̄ per policy (0.19–0.40 role-only; 0.095–0.24 per-agent) | `reports/stage2_v2_results_tables.md` §1; report §1 | — |
| Fig. 3 intervals (all 3 conditions) | `analysis/stage1_main_v1_supplement/policy_cell_uncertainty.csv` (committed; 10,000 draws, seed 20261127) | point estimates asserted against `decisions.csv` in `make_figures.py` |
| Collection window 23 Nov 2026 09:39–11:13 UTC; OpenRouter | `request_metadata.jsonl`; `src/model_clients/openrouter_client.py` | `verify_numbers.py` |
| Design effect 3.8; effective n ≈ 53; 86 of 179 cells with SE > 2× naive | `analysis/stage1_main_v1_supplement/summary.json` | `verify_numbers.py` |
| High − low cells: 17 / 7 / 0; 1 Holm-significant (+22.0 pp [14.5, 29.5]); Mistral sharers +28.5, +40.0; Table B1 | `analysis/stage1_main_v1_supplement/reshare_high_low.csv` | `verify_numbers.py`; Table B1 is generated from the file |
| Sharer highest in every cell (margin 0.345); sharer policy range 0.381–0.965 | `decisions.csv` | `verify_numbers.py` |
| Per-agent q̄ = mean over roles of (P_high + 7 P_low)/8 | `src/stage2v2/arms.py::matched_probabilities`; tables §1 | `verify_numbers.py` |
| Appendix A prompts, roles, posts, interest pairs | `config/prompts.yaml`, `config/prompts_contextual.yaml`, `config/roles.yaml`, `config/contextual_posts.yaml`, `config/agent_profiles_contextual.yaml` | generated verbatim by `build_paper.py` |

## Stage 2 design (Sections 3.4–3.8, 4.1–4.7; Tables 3–5; Figs. 1–2)

| Item | Source |
|---|---|
| Networks, agents, interests, placement, mechanisms, random streams | `reports/stage2_main_protocol_v2_PROPOSED.md` §4; `src/stage2v2/networks.py`, `agents.py`, `mechanisms.py`, `streams.py` |
| Seeding: 2% (minimum 3), half by top degree | `config/stage2/main_protocol_v2.yaml` (`seeds`); `src/stage2v2/agents.py::select_seeds` |
| 39 arms, 213 runs per graph and replicate | protocol §3, §6; Amendment A5 |
| Run counts (255,600; 7,650,000; 648,000; 9,720,000; 18,273,600; 9,558,360; 27,831,960) | protocol Amendments A5 and C2; report §0 |
| Uncertainty model (two layers, 1,000 post-cluster draws, 5 panel graphs × 3 replicates, variance-components correction, reporting rule) | protocol Amendments A2, B2, C1, C3, C4; `src/stage2v2/analysis.py` |
| 20,000 bootstrap samples; p-value = bootstrap tail probability | `src/stage2v2/analysis.py` (`BOOTSTRAP_SAMPLES`, `combined_interval`) |
| Holm within family | `src/stage2v2/analysis.py`; checked against `contrasts.csv` |
| IC reach-matched p* = 0.101–0.177, held-out calibration graphs | `results/stage2_v2/ic_calibration.json`; protocol Amendment A1 |
| Sensitivity scenarios | protocol Amendment B1; report §8 |
| Integrity (18/18 checksums, 0 truncated, no parameter changes, efficiency gap 2.3e-13) | report §0; `results/stage2_v2/analysis/summary.json`; `shapley.csv` |
| Fig. 2 example graphs | the project's generators in `src/stage2v2/networks.py` (N = 100, illustration only) |

## Results (Section 5; Table 6; Figs. 4–9)

| Finding | Source | Check |
|---|---|---|
| Arm mean reach (Table 6), BA > ER > WS, Spearman 0.988–0.996 | tables §2 and §6 ("Reach vs mean reshare propensity"); report §1 | — |
| H random: 0/72; −0.7 to +0.6 pp (N = 1,000); max \|Δ\| 3.1 pp at N = 200; 45/72 conservative | `contrasts.csv` (H family) | `verify_numbers.py` |
| H hub: +5.4 to +27.7 (BA/ER), +2.9 to +26.9 (WS); 65/72, all 36 at N = 1,000 | `contrasts.csv` | `verify_numbers.py` |
| H periphery: −9.8 to −41.5 (BA/ER), −1.9 to −15.5 (WS); 72/72 | `contrasts.csv` | `verify_numbers.py` |
| Median \|Δ\| 17.8 (placement) vs 8.7 (models), 74%, all at N = 1,000 | `contrasts.csv` | `verify_numbers.py` |
| Qwen/concise ER: 34 / 77 / 91% | tables §2 (arm means) | `presentation/deck_data.json` |
| Ceiling 12/24 BA, 1/24 ER; r ≈ −0.1, 0.96, 0.79–0.88; Llama/det +8.2 / +5.4 | tables §6 ("Hub-placement ceiling"); report §2 | — |
| Model and prompt contrasts (130/216, 54/108; per-pair ranges and strata) | tables §6 ("Holm significance per model/prompt pair", "Ranges"); report §3 | family counts in `verify_numbers.py` |
| Relevance: +1.5 to +32.1 (N = 1,000); 55/108; Mistral 2/36 (0/18 at N = 1,000); Llama 24/36; Qwen 29/36; +20.4 pp; mix +0.2 to +5.9, 33/108 | `contrasts.csv` | `verify_numbers.py` |
| Interests 2 and 4 (+0.19 to +5.5, median +1.4; +0.57 to +14.5, median +4.2) | tables §5 ("Interests per agent") | — |
| Template: 108 negative, −45.8 to −0.3 (N = 1,000), 84 significant; q̄ 0.40 → 0.22 | `contrasts.csv`; tables §1 | `verify_numbers.py` |
| Shapley shares 0.881/0.060/0.040/0.020 (random); 0.954 (hub); 0.697 (periphery) | `shapley.csv`; tables §4 | asserted in `make_figures.py` (`fig_shapley`) |
| Correlation with reshare-mass shares (0.999 / 0.989 / 0.918); non-sharer shares 0.119 / 0.046 / 0.303 | tables §4 ("Shapley share vs Stage 1 reshare-mass share") | — |
| Mean-matched reference (non-sharers −3.5 to −9.3%; sharers +6.9 to +29.8%) | `sensitivity/shapley_mean_matched/analysis/shapley.csv`; tables §4 | asserted in `make_figures.py` |
| Qwen/concise ER Shapley example with intervals; Llama/det periphery viewers 23.6%, socializers 16.4% | `shapley.csv`; report §5 | sharer value in `verify_numbers.py` |
| E: within 1.4 pp; +57 / −42 pp; 244/432 | report §6; `contrasts.csv` | `verify_numbers.py` |
| IC grid (21% → 99% on ER); IC at p = 0.218 (98.4 / 93.6 / 43.6%); LT values | tables §6 (`ic_grid`, `lt_grid`), §2; report §6 | `paper/figures/data/fig8_ic_reference.csv` |
| Robustness: 763/807; 135/137; 75/88; width ratio 1.00 (0.88–1.12); sign shares 100 / 100 / 100 / 98.4 / 96.2 / 93.7%; magnitude ratios; 60–94% | tables §5; report §8; `sensitivity/bootstrap_topic_clusters/analysis/contrasts.csv` | retention counts asserted in `make_figures.py` (`fig_robustness`) |

## Secondary outcome: cascade size (Section 5.9; Table 7)

| Finding | Source | Check |
|---|---|---|
| Family significance counts for cascade size; sign agreement 94.0%; 708 / 99 / 113 | `results/stage2_v2/analysis/contrasts.csv` (`metric == "cascade_size"`) | `verify_numbers.py`; Table 7 is generated from the file |
| Placement ranges (+2.6 to +7.4; +0.4 to +8.2; −1.6 to −14.7; −0.4 to −6.8), 61/72 and 62/72; random 1 of 72 (+0.24 [0.19, 0.82], Holm p 0.037); medians 4.5 vs 5.8 | same | `verify_numbers.py` |
| Depth and rounds recorded but not analysed | header of `results/stage2_v2/primary_graph.csv`; `src/stage2v2/analysis.py` analyses only `reach` and `cascade_size` | — |
| Policy-layer topic sampling (one topic per graph and draw); Shapley topic per graph and replicate | `src/stage2v2/scenarios.py::cells`; `config/stage2/main_protocol_v2.yaml` | — |
| Pre-launch residual of about 1% from N/4 balancing | protocol §1 | — |

## Limitations (Section 7)

| Statement | Source |
|---|---|
| Policy uncertainty supplies 81–99% of contrast variance; design effect 3.8 (effective n ≈ 53 per 200); 7 of 24 high − low cells exactly zero | report §9, limitation 4 |
| 54 boundary H contrasts (45 under random placement); 136/864 boundary Shapley rows (131 Mistral) | report §9, limitation 5; `contrasts.csv`, `shapley.csv` (`verify_numbers.py`) |
| The Q1 adaptation was not run | report §7 |

## Figures

Every data figure is generated by `paper/scripts/make_figures.py` from the files above. The exact plotted values are written to `paper/figures/data/*.csv`.

| Figure | Input |
|---|---|
| Fig. 1 workflow | design counts from the protocol (programmatic diagram, no data) |
| Fig. 2 topologies | `src/stage2v2/networks.py` generators |
| Fig. 3 | `decisions.csv` |
| Figs. 4–6 | `contrasts.csv` (H, M/P, R families) |
| Fig. 7 | `shapley.csv`; mean-matched sensitivity `shapley.csv` |
| Fig. 8 | tables §6 `ic_grid`, tables §2, `ic_calibration.json` |
| Fig. 9 | tables §5; topic-cluster `contrasts.csv` |

## Revision 2: boundary correction, multiple testing, held-out prediction

| Finding | Source | Check |
|---|---|---|
| 125 boundary contrasts (54 reach, 71 cascade size; all H); 6 → 0 p/interval disagreements | `paper/boundary_correction/contrasts_boundary_corrected.csv` (from `paper/scripts/boundary_correction.py`) | `verify_numbers.py` |
| Corrected Holm: reach 806 (H 136; random 0, hub 65, periphery 71); cascade 820 (periphery 61); changed contrasts and their intervals | same; `paper/boundary_correction/summary.md`, `changed_contrasts.csv` | `verify_numbers.py` |
| BH / BY (corrected): reach 1,039 / 895; R 196 / 117; M 160 / 147; hub 71 / 67; periphery 72 / 71; Mistral uniform 31 / 4 of 36; random-placement BH 2 → 0 | same | `verify_numbers.py`; Table 8 is generated from the file |
| Topic-cluster retention (corrected) 762/806; H 134/136; R 75/88 | same (primary and topic_cluster rows) | `verify_numbers.py`; Fig. 9b |
| Reach vs cascade overlap (corrected) 707 / 99 / 113 | same | `verify_numbers.py` |
| Held-out log-loss LOPO 1.061 / 0.730 / 0.679 / 0.582; LOTO 1.069 / 0.745 / 0.696 / 0.596; full-cell range 0.479–0.839; 30 zero-probability decisions unsmoothed; 10/10 posts | `paper/prediction_analysis/heldout_summary.csv`, `heldout_paired.csv` (from `paper/scripts/heldout_prediction.py`, reading `decisions.csv`) | `verify_numbers.py`; Table 9 is generated from the files |
