# Final presentation (Research Methods, 3 December 2026)

`LLM_Diffusion_Final_Presentation.pptx` is the **recording version** (4 December 2026): 11 slides, about 12 minutes. Slides 1–2, the title and one combined recap, take about 2 minutes. The rest covers what was built, how it was evaluated and what was found.

- **Script:** the spoken script is `final_speaking_script.md`, 1,536 spoken words at about 128 words per minute.
- **Speaker notes:** the deck's notes are generated from the script at build time (`NOTE()` in `build_deck.js`), so the notes and script always match.
- **Numbers:** they follow the corrected paper (commit `e6d36ca`); see `presentation_audit_2026-12-03.md`.

**Before presenting:**
- Slide 1 names the presenter (Rabih Eldawi, CSC689 Research Methods); add the university if required.
- Align the slide 2 citations and RQ wording (the combined recap) with your proposal.

## Scientific framing, revised 30 November 2026

- **Slide 7** (formerly 8). Controlled placement is presented as the strongest result. The random-placement 0/72 is labelled a design null of the single-exposure engine, not an empirical discovery.
- **Slides 2, 6 and 10** (formerly 3, 7 and 11). IC and LT are described as established literature baselines and reference points, with no accuracy or superiority claim. Family E is descriptive by design.
- **Slide 5** (formerly 6). The decision rule states the single-exposure assumption explicitly.
- **Slide 11** (formerly 12). The exposure-sensitive model appears as a clearly labelled future direction, not part of this study. It would need new, authorised LLM data.
- **Timing.** Speaker-note timings come from `final_speaking_script.md` and total 12:00. The recap (slide 2) takes 1:20.
- **Spoken statistics (slides 6–7).** The talk says that Holm is the primary method, with sensitivity checks, and that a statistical inconsistency was corrected and documented. The technical details are in the paper (§4.3, §5.10) and in the Q&A below.
- **Paper.** The related-work draft is in `reports/paper_related_work.md`.

## Where every number comes from

- `extract_deck_data.py` reads the committed outputs **read-only** and writes `deck_data.json`:
  - Stage 1: `data/raw/stage1_main_v1/decisions.csv`
  - Stage 2: `results/stage2_v2/analysis/{contrasts,shapley}.csv`
  - Tables: `reports/stage2_v2_results_tables.md`
- All charts and computed values are drawn from `deck_data.json`.
- Since 3 December 2026, H-family significance counts use the boundary-corrected Holm p-values from `paper/boundary_correction/contrasts_boundary_corrected.csv` (post-analysis correction), and Shapley shares are computed at full precision from `shapley.csv`.
- Every other number on the slides is quoted from the corrected report and the corrected paper (`paper/`, commit `e6d36ca`). An automated check on 4 December 2026 confirmed that every numeric token on the slides, in the script and in this README appears in those sources.
- `make_topology_figure.py` draws the ER/WS/BA illustration with the project's own generators (`src/stage2v2/networks.py`) at N = 100.

## Rebuild

```bash
.venv/bin/python presentation/extract_deck_data.py        # requirements-dev.txt environment
.venv/bin/python presentation/make_topology_figure.py
cd presentation && npm ci && node build_deck.js            # Node.js; versions pinned in package.json / package-lock.json
```

`build_deck.js` writes the deck's theme colours itself (pptxgenjs has no API for them); no other tool is needed.

The build adds the 95% error bars on slide 8 (models and prompts) by post-processing the chart XML. pptxgenjs has no API for error bars.

## Defense Q&A preparation (5 minutes)

| Likely question | Short, evidence-based answer |
|---|---|
| Why is there no effect of heterogeneity under random placement? | Each node decides once, independently. A randomly mixed population is therefore distributionally almost identical to a homogeneous one with the same q̄. This is a design property, confirmed numerically (0/72), not a discovery. |
| Is hub/periphery placement realistic? | No. It is an imposed counterfactual extreme. The claim is conditional: *if* roles correlate with degree, reach changes by up to ~28 pp (hubs) or ~42 pp (periphery). |
| Why not rank models on BA hub arms? | Ceiling: 12 of 24 BA hub arms exceed 95% of N, so hub effects there are capped. |
| Are the LLM policies "better" than IC/LT? | No accuracy claim is made. IC is reach-matched by design (within 1.4 pp). IC/LT reach is very sensitive to p and θ. Family E is descriptive. |
| Isn't the Shapley result trivial? | Under random placement, largely yes: it mirrors Stage 1 reshare shares (r = 0.999). What it adds is redistribution under placement: non-sharer credit 0.12 → 0.05 (hubs) / 0.30 (periphery). It is also reference-dependent. |
| How precise are the intervals? | Policy uncertainty supplies 81–99% of contrast variance. There are only 10 post clusters (8 topics), so borderline results are tentative. Re-clustering by topic keeps 762/806 significant contrasts (Holm, after the post-analysis boundary p-value correction). |
| Why are Mistral's Shapley values exactly zero? | Its non-sharer roles never reshared in Stage 1 (0/200 per cell). This is structural, not estimated. |
| Did you tune anything after seeing results? | No. The protocol was preregistered, no parameter changed after launch, and the Stage 1 checksums held 18/18. A separate AI-assisted audit corrected the interpretation. One post-analysis correction is disclosed: 125 boundary-variance p-values were recomputed to match the conservative intervals, which moved periphery from 72/72 to 71/72. It was chosen for consistency with the preregistered rule, not by its results. |
| What does "behavior prediction" mean in your work? | Two limited things: counterfactual prediction of simulated reach within the model (e.g. moving sharers to hubs), and an exploratory, post hoc held-out test showing that the frozen policies predict the LLM agents' decisions on unseen posts better than pooled rates (log-loss 0.582 vs 1.061). It is not prediction of human behaviour or of real cascades. |
| What was the statistical inconsistency you corrected? | For 125 contrasts (all heterogeneity/placement contrasts, family H), the estimated Stage 1 policy variance was exactly zero. By the preregistered rule, these report the wider conservative interval, because a zero estimate is not evidence of zero uncertainty. However, the original p-values were computed under zero variance. After the analysis, we recomputed those p-values from the same draws as the reported intervals, so a p-value below 0.05 now always means the interval excludes zero. The recomputation reproduced all committed values exactly before the correction was applied. Effect under Holm: periphery 72/72 → 71/72; the change is one contrast on WS at N = 200, −1.6 pp. Hub (65/72) and random (0/72) are unchanged. It is documented as a post-analysis correction, not a preregistered result. |
| Holm or Benjamini–Hochberg? | Holm is primary (preregistered, family-wise error). BH was specified as a sensitivity analysis and completed late; BY is an additional check. Placement holds under all three; Mistral relevance effects are significant only under BH. |
| Why only 10 posts? | A Stage 1 budget/design constraint, stated as limitation 4. Broadening the content needs new, paid, separately authorised data collection. |
| Relation to Pinheiro & Vasconcelos (2025)? | Methodological motivation for the placement factor only. It is not a replication or validation; the mechanisms differ. |
