# Paper validation report

**Document:** `paper/final_research_paper.docx`, built from `paper/manuscript_source.md` by `paper/scripts/build_paper.py`.
**Template:** the course Word template supplied by the professor, kept unmodified in `paper/template/` (third-party material, not distributed in the public repository).
**Checked:** 3 December 2026, after revision 2 (boundary correction, late-completed BH/BY, held-out prediction, IP&M framing); see `paper/revision_changelog.md`. Experimental data, configuration, analysis code and results were not modified. No simulations were run and no LLM or API calls were made. No images were generated with AI tools.

## Summary

| Area | Result |
|---|---|
| Numerical claims (automated) | 81 of 81 key claims recomputed from the raw outputs. This includes 18 checks for the boundary correction, BH/BY and the held-out prediction. Full table: `paper/verify_numbers_output.md` |
| Numerical claims (cross-check) | Every number in the manuscript appears in the corrected report, the generated tables, the protocol, the Stage 1 supplementary outputs, the boundary-correction and prediction summaries, the plotted-data CSVs or the verification output |
| Generated content | Appendix A prompts, roles, posts and interest pairs, Table B1, Table 7 (corrected), Table 8 (multiple testing) and Table 9 (held-out prediction) are generated at build time from `config/*.yaml`, `reshare_high_low.csv`, `paper/boundary_correction/` and `paper/prediction_analysis/`, so they cannot drift from the sources |
| Figure data | Built-in assertions in `make_figures.py` reproduce the Shapley share table, the mean-matched Shapley table, the topic-cluster retention counts with boundary-corrected p-values (762/806, 134/136, 75/88), Fig. 4 significance markers (corrected; identical at N = 1,000) and the Stage 1 point estimates behind Fig. 3 |
| Citations | 34 cited, 34 verified against Crossref, arXiv or JSTOR records; all 34 DOI/URL links are clickable and resolved on 8 December 2026. Four are arXiv preprints and are marked as such. The three support problems from the audit (M8a–c) are fixed |
| Word validation | The skill's OOXML validator passes against the template baseline |
| Rendering | Microsoft Word → PDF: 31 pages, A4. Visual inspection found no clipping, overflow or broken figures. Captions are left-aligned and kept together after a split Table 8 caption was found and fixed |
| Word counts | Abstract 247. Main text, Introduction to Conclusion, including captions and tables: about 13,200. Appendices about 1,500. Whole document: about 15,900 |
| New analyses | Boundary correction validated by exact reproduction of all committed H-family values; p-value/interval disagreements 6 → 0. Held-out prediction: fixed a priori smoothing, identical evaluation sets, posts as units. Both are labelled post hoc in the paper |
| Keywords / highlights / CRediT | 6 keywords; 5 highlights ≤ 85 characters (`paper/highlights.md`); CRediT skeleton for author confirmation |

## 1. Numerical claims

`paper/scripts/verify_numbers.py` recomputes the key claims from `decisions.csv`, `attempts.csv`, `contrasts.csv`, `shapley.csv`, `ic_calibration.json` and `summary.json`. All 81 checks are OK; see `paper/verify_numbers_output.md`. Original (committed) values are checked alongside the boundary-corrected values the paper now reports.

Two definitions were checked and made explicit in the text while validating:
- **Median placement vs model effect.** "17.8 vs 8.7 pp" and "74%" hold at **N = 1,000** (hub and periphery H contrasts against all M contrasts). Pooling both sizes gives 18.8 vs 8.9 pp. The paper now says "At N = 1,000".
- **Uniform-relevance range.** "+1.5 to +32.1 pp" is the N = 1,000 range; over both sizes the maximum is 32.3. All estimates are positive in every stratum. The paper now states the size.

Rounding note: the corrected report rounds the periphery debater Shapley share to 0.06, but the generated table gives 0.055. The paper reports three-decimal shares taken from the table (0.881 / 0.060 / 0.040 / 0.020, and so on), so it never shows a value rounded twice.

Values quoted from the generated tables or the report rather than recomputed:
- the per-pair model and prompt ranges;
- the r values for the ceiling analysis;
- the Shapley correlations;
- the sensitivity sign-retention shares and magnitude ratios;
- the interests-scenario ranges;
- the IC and LT grids;
- the limitation statistics (81–99%, design effect 3.8, 7 of 24 zero cells).

`reports/stage2_v2_results_tables.md` was produced by `src/report_stage2_v2_results.py` from the analysis outputs, and the independent interpretation audit (`reports/stage2_v2_interpretation_audit.md`) recomputed them.

## 2. Citations

Each reference was checked for authors, year, title, venue and DOI against an authoritative record, and each was checked to support the statement it is cited for.

| # | Key | Verified via | DOI / identifier | Cited for | Supports? |
|---|---|---|---|---|---|
| 1 | goldenberg2001 | Crossref | 10.1023/A:1011122126881 | Origin of IC in word-of-mouth research | Yes |
| 2 | kempe2003 | Crossref | 10.1145/956750.956769 | IC/LT formalisation; general threshold and cascade models; IC and LT activation rules. The exposure convention and equal weights are now labelled as ours (M8b) | Yes |
| 3 | granovetter1978 | Crossref | 10.1086/226707 | Threshold models (LT origin) | Yes |
| 4 | romero2011 | Crossref | 10.1145/1963405.1963503 | Exposure curves and spreading mechanics differ across topics on Twitter. The interest-match statement is no longer attributed to it (M8a) | Yes |
| 5 | park2023 | Crossref | 10.1145/3586183.3606763 | Generative agents | Yes |
| 6 | gao2023 | arXiv API | arXiv:2307.14984 | S³ LLM social-network simulator | Yes (preprint) |
| 7 | tornberg2023 | arXiv API | arXiv:2310.05984 | LLM + ABM to compare news-feed algorithms | Yes (preprint) |
| 8 | yang2024 | arXiv API | arXiv:2411.11581 | OASIS, up to one million agents, recommender systems | Yes (preprint) |
| 9 | chuang2024 | Crossref | 10.18653/v1/2024.findings-naacl.211 | Opinion dynamics with networks of LLM agents | Yes |
| 10 | mou2024 | Crossref | 10.18653/v1/2024.findings-acl.285 | HiSim: LLM core users plus ABM ordinary users | Yes |
| 11 | li2025 | arXiv API | arXiv:2510.16366 | HySID hybrid, converting LLM judgments into a diffusion seed (described from the v2 abstract; the evaluation claim was removed) | Yes (preprint) |
| 12 | pinheiro2025 | Crossref | 10.1038/s41598-025-97809-3 | Heterogeneous update processes; degree placement shapes cascades | Yes. Cited as motivation only, no replication claim |
| 13 | watts2002 | Crossref | 10.1073/pnas.082090499 | Global cascades in threshold models | Yes |
| 14 | dodds2004 | Crossref | 10.1103/PhysRevLett.92.218701 | Generalized contagion with memory | Yes |
| 15 | centola2007 | Crossref | 10.1086/521848 | Complex contagion; weakness of long ties | Yes |
| 16 | centola2010 | Crossref | 10.1126/science.1185231 | Experimental evidence on behaviour spread | Yes |
| 17 | ugander2012 | Crossref | 10.1073/pnas.1116502109 | Structural diversity predicts adoption | Yes |
| 18 | callaway2000 | Crossref | 10.1103/PhysRevLett.85.5468 | Site percolation, degree-dependent occupation | Yes. Used as an analogy, stated explicitly |
| 19 | newman2002 | Crossref | 10.1103/PhysRevE.66.016128 | SIR/IC-type spreading maps to bond percolation | Yes |
| 20 | pastor2001 | Crossref | 10.1103/PhysRevLett.86.3200 | Hubs and vanishing epidemic threshold on scale-free networks | Yes |
| 21 | kitsak2010 | Crossref | 10.1038/nphys1746 | k-shell location predicts spreading influence | Yes |
| 22 | feng2026 | Crossref | 10.1038/s44260-026-00101-2 (npj Complexity, published 6 Nov 2026; earlier preprint arXiv:2502.21037) | Closest measure-then-simulate precedent; LLM agents have lower adoption thresholds than humans; calibrated diffusion simulations | Yes (checked against the abstract) |
| 23 | argyle2023 | Crossref | 10.1017/pan.2023.2 | LLMs as simulated human samples | Yes |
| 24 | erdos1959 | Crossref | 10.5486/PMD.1959.6.3-4.12 | The closely related fixed-edge random-graph model (M8c) | Yes |
| 25 | gilbert1959 | Crossref | 10.1214/aoms/1177706098 | G(n, p) model | Yes |
| 26 | watts1998 | Crossref | 10.1038/30918 | Small-world model | Yes |
| 27 | barabasi1999 | Crossref | 10.1126/science.286.5439.509 | Preferential attachment | Yes |
| 28 | shapley1953 | Crossref | 10.1515/9781400881970-018 | Shapley value | Yes |
| 29 | owen2007 | Crossref | 10.1214/07-AOAS122 | Bootstrap for crossed random factors | Yes. Cited as "in the spirit of"; our combination is an additive approximation |
| 30 | cameron2008 | Crossref | 10.1162/rest.90.3.414 | Inference problems with few clusters | Yes |
| 31 | holm1979 | JSTOR record (not in Crossref) | JSTOR 4615733 | Holm procedure | Yes |
| 32 | benjamini1995 | Crossref | 10.1111/j.2517-6161.1995.tb02031.x | Benjamini–Hochberg FDR procedure | Yes |
| 33 | benjamini2001 | Crossref | 10.1214/aos/1013699998 | Benjamini–Yekutieli FDR under dependence | Yes |
| 34 | nosek2018 | Crossref | 10.1073/pnas.1708274114 | Preregistration | Yes |

**Items flagged for review**
- **Preprints.** Four references are preprints, not peer-reviewed: gao2023, tornberg2023, yang2024 and li2025 (no published versions found on Crossref, 8 December 2026). Feng et al. is now cited in its published version (npj Complexity, 2026).
- **OASIS author list.** It has 23 authors and is abbreviated to eight plus "et al." Confirm that the target journal allows this.
- **Crossref quirk.** The Erdős–Rényi DOI was registered retrospectively (issue date 2022 in Crossref); the article itself is from 1959.
- **Reference style.** The template contains no sample reference list, so the Elsevier numbered style [n] was used. Its style list includes "Els_References" and "Els_ReferencesHeading", which supports a numbered list. Confirm that this matches the professor's expectations.

## 3. Formatting against the template

- **Preserved from the template:**
  - A4 page size (11,906 × 16,838 twips) and both section breaks, with their margins unchanged: front matter top 1,440, left 851, right 680; body top 964, left 680, right 851.
  - The single-column layout and the header with the page number on even pages.
  - The title, author and affiliation styles, the ARTICLE INFO / ABSTRACT / Keywords table, and the thick rule above the title.
  - Heading 1 formatting (16 pt bold, Times via the majorBidi theme font, as in the sample "1. Introduction").
  - Body text at 12 pt Times, justified, as in the sample paragraph.
- **Choices where the template has no example:**
  - Second-level headings use the template's Heading 2 style (bold italic), switched to the Times theme font so they match.
  - Figure and table captions use the template's Els_FigureCaption and Els_TableCaption styles at 9 pt.
  - References use Els_References at 9 pt, with manual [n] labels so the style's bullet numbering does not apply.
  - Tables use a simple three-line layout like the front-matter table.
  - The Shapley formula is a native Word equation.
- **Replaced:** the template's sample title, authors, affiliation, abstract, keywords and body text.
- **Placeholders left for the authors:** author names, affiliation, the "Received" date, and the declaration sections (data availability, generative-AI use, competing interests, funding).
- **Document metadata:** "last modified by" was changed from the template author to "[Author]", and the paper title was added.

## 4. Figures

| Figure | Generated by | Data | Intervals | Notes |
|---|---|---|---|---|
| 1 Workflow | matplotlib (programmatic boxes) | design counts | — | not a data plot |
| 2 Topologies | project generators plus matplotlib | generated graphs (N = 100) | — | labelled as an illustration |
| 3 Stage 1 P(RESHARE), 3 conditions | matplotlib | `decisions.csv` plus the committed `policy_cell_uncertainty.csv` | 95% post-cluster bootstrap (committed Stage 1 analysis) | zero bars explained in the caption |
| 4 Placement (H) | matplotlib | `contrasts.csv` | reported 95% | Holm significance encoded by filled markers |
| 5 Models/prompts | matplotlib | `contrasts.csv` | reported 95% | same encoding |
| 6 Relevance | matplotlib | `contrasts.csv` | reported 95% | same encoding |
| 7 Shapley | matplotlib | `shapley.csv` (primary and mean-matched) | — | shares are averages; per-cell intervals are in the tables |
| 8 IC reference | matplotlib | `ic_grid`, arm means, calibration | — | descriptive; markers only, so no interpolation is implied |
| 9 Robustness | matplotlib | tables §5; topic-cluster `contrasts.csv` | — | panels relabelled as "point-estimate sign stability" vs "statistical significance"; interval-width ratios shown |

- No AI-generated images were used.
- Axes start at zero where magnitudes are compared. Forest plots use symmetric, unexaggerated ranges with a zero reference line.
- Every figure is referenced in the text, and every caption gives units.
- Scripts: `paper/scripts/make_figures.py` (requires matplotlib, numpy and pandas). Plotted values are in `paper/figures/data/`. Vector PDF versions are next to the PNGs.

## 5. Scientific accuracy checklist (interpretation audit)

| Requirement | Where addressed |
|---|---|
| Placement presented as the strongest result | Abstract; §1; §5.3 title and text; §6; §8 |
| Random-placement null framed as a design property | Abstract; §1; §5.3; §6; §7 |
| Significant vs descriptive distinguished | §4.4 definition; descriptive labels in §5.2, §5.5 (Mistral), §5.7 |
| Correct multiple-testing scope (Holm within family, none across families) | §4.4; §7 |
| No accuracy or superiority claim against IC/LT | Abstract; §1; §4.5; §5.7; §6; §7 |
| No claim that LLM agents reproduce human behaviour | Abstract; §1; §2.3; §7 |
| Stage 1's 10 posts and 8 topics explained | §3.2; §3.5; §5.4; §7 |
| Policy-uncertainty propagation explained | §4.3; §7 |
| Individual reshare probabilities vs network reach distinguished | §3.3 (explicit paragraph); §5.1; §5.6 |
| Shapley's dependence on the reference policy | §3.8; §5.6; §6 |
| No numerical replication of Pinheiro & Vasconcelos | §1; §2.2; §7 (Scope) |
| Conservative contribution statement | §1 (contributions plus explicit non-claims); §2.4 ("to our knowledge … not unprecedented") |
| Untested mechanisms not asserted | §5.7 (IC gap, LT on BA); §5.2 (topology ordering descriptive) |
| Ceiling and imposed-placement caveats | §5.3; §7 |

## 5a. Audit issues (`manuscript_peer_review.md`)

All 9 major issues and 17 of 20 minor issues are resolved; see `paper/revision_changelog.md`.
- **Unresolved, for the authors:** m19 and m20.
- **Deliberately unchanged:** m15 (figure and table redundancy).
- **Disclosed but not yet run (needs approval):** the Benjamini–Hochberg sensitivity analysis and the depth and rounds outcomes.

## 6. Items requiring the authors' review

1. Fill in the author names, affiliation, "Received" date and the four declaration sections. The generative-AI declaration is drafted and needs confirming.
2. Confirm the reference style and whether published versions exist for the five preprints.
3. The research questions RQ1–RQ4 follow the final presentation. Align them with the proposal's wording if it differs.
4. The data and code availability statement needs a repository URL before submission.
5. The paper is single-column, following the template's sample section, which has no column setting. If the professor expects two columns, that change is one line in the body section break.
