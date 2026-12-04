# Presentation audit against the corrected research results (read-only)

**Date:** 3 December 2026.
**Audited files:**
- `presentation/LLM_Diffusion_Final_Presentation.pptx` (slide text and speaker notes), built by `presentation/build_deck.js`;
- `presentation/final_speaking_script.md`;
- `presentation/README.md` (defense Q&A).

**Reference:** the corrected manuscript, commit `e6d36ca`:
- `paper/manuscript_source.md`;
- `paper/boundary_correction/`;
- `paper/prediction_analysis/`;
- `paper/verify_numbers_output.md` (81/81 checks).

**Mode:** the audit itself was read-only.

**Status (later on 3 December 2026):** all critical and recommended changes were **applied** at the user's request, plus the optional reorder-free items noted below. The deck was rebuilt from `build_deck.js`, `extract_deck_data.py` now uses boundary-corrected significance and full-precision Shapley shares, and the speaking script, speaker-note timings and README were updated. Not applied: the optional sixth limitation on Slide 11 (space) and reordering of the Slide 3 contribution list.

**Severity:**
- **Critical:** a number or claim that is now wrong, or the wrong journal.
- **Recommended:** accurate but inconsistent with the corrected paper's framing or qualifications.
- **Optional:** polish.

## Summary

| Slide | Status | Highest severity |
|---|---|---|
| 1 Title | Accurate | — |
| 2 Recap: problem, research, gap | Gap wording stronger than the corrected paper; Feng et al. precedent missing | Recommended |
| 3 RQs and contribution | "independently audited" overstated; contribution order differs from the paper | Recommended |
| 4 What we built | "independent interpretation audit" overstated | Recommended |
| 5 Stage 1 | Numbers correct; "role-specific resharing" framed as a discovery, not a persona manipulation check | Recommended |
| 6 Stage 2 | Accurate | — |
| 7 Evaluation design | Correct, but omits the boundary p-value correction and the BH/BY sensitivity analysis | Recommended |
| 8 Placement | **Periphery 72/72 is now 71/72**; "about twice / matters more" needs qualification | **Critical** |
| 9 Models, prompts, relevance | Numbers correct; the Mistral relevance "descriptive" label and "Mistral n.s." need qualification | Recommended |
| 10 Shapley | Numbers correct except one rounding (0.06 should be 0.05); definition and explainability scope not stated | Recommended |
| 11 Robustness, limitations, conclusions | **763/807 and 135/137 are now 762/806 and 134/136**; conclusion (1) overstated | **Critical** |
| 12 Publication plan | **Wrong journal** (JASSS / EPJ / IEEE TCSS) | **Critical** |
| Speaking script | Same outdated numbers, journal and audit wording; outdated accuracy table | **Critical** |
| README (defense Q&A) | 763/807; "independent audit"; no mention of the boundary correction | Recommended |

All other numbers on the slides were checked against the corrected outputs and are unchanged by the correction: 14,400; 27,831,960; 120 graphs; 39 arms; 1,404 contrasts; the Stage 1 chart values; the Slide 8 chart (34 / 77 / 91 on ER); hub 65/72; the ranges +5.4 to +27.7 and −9.8 to −41.5; random 0/72; Slide 9 forest values; 130/216; 54/108; 55/108; 84/108; Shapley shares and correlations; sign-retention shares; and the IC/LT values. The M, P, R, T, E and A families have no boundary contrasts, so their Holm counts are unchanged.

---

## Slide-by-slide audit

### Slide 1: Title
- **Current:** title; "14,400 valid LLM decisions"; "27,831,960 diffusion simulations"; "0 truncated runs · 0 paid API calls in Stage 2"; subtitle "From 14,400 LLM decisions to 27.8 million preregistered diffusion simulations and exact Shapley role attribution".
- **Accurate?** Yes.
- **Change:** none. Optional: fill the presenter and course placeholders.
- **Script:** no change.

### Slide 2: Recap (problem, existing research, gap)
- **Current gap bullets:**
  - "LLM social simulations rarely expose agent behaviour as explicit, measurable policies."
  - "Uncertainty in the LLM behaviour is seldom carried into the diffusion results."
  - "Little work attributes reach to behavioural roles under controlled network placement."
- **Accurate?** Partly. The corrected paper:
  - acknowledges Feng et al. (2025) as the closest precedent for measuring LLM behaviour and then simulating diffusion;
  - removed the unsupported "rarely carried" claim;
  - uses "to our knowledge", because the literature search was not systematic.
- **Change (recommended):**
  - Add to "Existing research": "LLM-elicited behaviour fed into diffusion models: Feng et al. (2025)".
  - Soften the gap bullets, for example: "Most LLM social simulations call the model inside the loop, so behaviour stays implicit"; "We found few studies that carry LLM sampling uncertainty into network-level results (search not systematic)"; keep bullet 3.
- **Script:** recommended. Replace "we rarely turn that behaviour into clear, measurable rules, we rarely carry its uncertainty…" with the softened version, and add one sentence: "A closely related study by Feng and colleagues already measured LLM behaviour and fed it into diffusion simulations; what we add is the combination of placement, uncertainty and role attribution."

### Slide 3: Research questions and contribution
- **Current contribution bullets:**
  - "A two-stage pipeline…";
  - "Stage 1 uncertainty carried into every diffusion contrast";
  - "Exact Shapley attribution…";
  - "Preregistered, checksummed and **independently audited**, so it is reproducible end to end".
- **Accurate?** "Independently audited" overstates it: the audit was AI-assisted, carried out with the same assistant used in the project. The paper now lists placement first.
- **Change (recommended):**
  - Bullet 4 → "Preregistered and checksummed; read-only AI-assisted audit; post-analysis corrections disclosed".
  - Optional: reorder to put "controlled network placement with the mean held fixed" first, matching the paper.
- **Script:** recommended. Slide 3 contribution sentence: keep "pipeline you can check at every step", but do not say "independently audited". The speaker notes need the same change.

### Slide 4: What we built
- **Current band:** "… no parameter changed after launch · **independent interpretation audit** applied before reporting". Step counts: 14,400 · 12 policies + pooled · 27.8 M · 1,404 reach contrasts.
- **Accurate?** The counts are correct. The audit wording is overstated.
- **Change (recommended):** band → "… · AI-assisted interpretation audit applied before reporting · post-analysis p-value correction disclosed".
- **Script:** recommended. Replace "had the interpretation independently audited" with "had the interpretation checked in a separate AI-assisted audit". The notes say "an independent audit corrected the interpretation" and need the same change.

### Slide 5: Stage 1
- **Current:**
  - Title: "Stage 1: LLM agents reveal sharply role-specific resharing".
  - Chart of baseline P(RESHARE) (values verified).
  - "IGNORE 32% · ENGAGE 46% · RESHARE 22%" (verified).
  - "Sharers reshare 70–97%…; ≤ 10.5% … except Llama/detailed viewers (34.5%) and socializers (25.5%) … Mistral 0 of 200" (verified).
- **Accurate?** The numbers are correct. The framing conflicts with the corrected paper, which treats role differences as largely a **persona manipulation check**: the sharer persona is described as someone who "likes keeping people in their network informed".
- **Change (recommended):**
  - Title → "Stage 1: personas are followed; models differ in how strongly".
  - Add a short line under the chart: "Role pattern largely reflects the persona wording (manipulation check)".
  - Optional: "open-weight models" in the notes.
- **Script:** recommended. After "the role dominates", add: "That is mostly a manipulation check: the sharer persona is defined as someone who likes keeping their network informed. The interesting part is how strongly each model follows the personas."

### Slide 6: Stage 2
- **Current:** networks, seeding, decision rule, placement panel.
- **Accurate?** Yes; all values verified.
- **Change:** none.
- **Script:** no change.

### Slide 7: Evaluation design
- **Current:**
  - Six families with test counts.
  - "Two-layer 95% CI: graph-cluster + Stage 1 post-cluster bootstrap (1,000 draws × 5 panel graphs × 3 replicates)".
  - "Boundary rule: conservative interval when policy variance hits 0".
  - "Holm correction within family".
  - The baselines box.
- **Accurate?** Correct as far as it goes, but incomplete relative to the corrected analysis:
  - the p-values of the 125 boundary contrasts were corrected after the analysis to match the conservative interval;
  - the preregistered BH sensitivity analysis was completed late, with BY added (not preregistered);
  - Holm remains primary.
- **Change (recommended):**
  - Boundary bullet → "Boundary rule: conservative interval when policy variance hits 0; p-values corrected post hoc to match (125 contrasts)".
  - Add one bullet: "Multiplicity: Holm within family (primary); BH (preregistered sensitivity, completed late) and BY reported".
- **Script:** recommended. After "I use the Holm correction", add: "Holm stays my primary correction. As a sensitivity check I also report Benjamini–Hochberg and Benjamini–Yekutieli. And for 125 contrasts where the estimated policy variance was zero, I corrected the p-values afterwards so they match the conservative intervals; that's documented as a post-analysis correction." Timing: about +12 seconds. Trim elsewhere on Slide 7 if needed.

### Slide 8: Placement (strongest result)
- **Current:**
  - Title: "Where sharers sit matters more than which LLM made them".
  - Cards: hubs "65/72"; periphery "**72/72** significant; BA/ER −9.8 to −41.5 pp, WS −1.9 to −15.5 pp"; random "0/72".
  - Box: "Median |placement Δ| 17.8 pp vs median |model Δ| 8.7 pp. Caveat: placement is an imposed extreme, and BA hub arms hit a ceiling".
- **Accurate?**
  - **Periphery 72/72 is outdated.** After the post-analysis boundary correction it is **71/72** under Holm. The contrast that changed is per-agent Mistral/concise, WS, N = 200, −1.6 pp, interval [−2.6, −0.5], corrected p 0.0056, which is not Holm-significant across 216 contrasts.
  - Hub 65/72 and random 0/72 are unchanged; random is 0/72 under Holm, BH and BY after the correction.
  - The 17.8 vs 8.7 comparison is correct at N = 1,000, but the paper now states it is descriptive and **not like-for-like** (placement deliberately set to extremes), and that it **reverses on cascade size** (4.5 vs 5.8 pp).
  - The title "matters more than which LLM made them" presents that ratio as a general ranking.
- **Change:**
  - **Critical:** periphery card "72/72" → "**71/72**", with a small footnote "(72/72 before the post-analysis p-value correction)".
  - **Recommended:** title → "Where sharers sit changes reach strongly, with the mean held fixed". Box → "Descriptive scale: median |placement Δ| 17.8 pp vs |model Δ| 8.7 pp at N = 1,000; not like-for-like (placement set to extremes); reverses on cascade size."
- **Script:** **critical.**
  - "Sharers on the periphery: all 72 are significant" → "71 of 72 are significant; it was 72 before I corrected the boundary p-values, and the one that changed is a small 1.6-point effect".
  - Notes: "(72 of 72 significant)" → "(71 of 72)".
  - Recommended: replace "The typical placement effect, 17.8 points, is about twice the typical difference between language models, 8.7 points" with "As a rough scale, the typical placement effect is about twice the typical model difference, but that's not a like-for-like comparison, because I pushed placement to the extremes, and on cascade size it actually reverses."
  - Notes sentence "Placement effects are about twice as large as model differences" → the same qualified wording.

### Slide 9: Models, prompts and context
- **Current:**
  - Forest chart (ER, N = 1,000, random placement; values verified; Holm markers unchanged because M and P have no boundary contrasts).
  - "130/216 model and 54/108 prompt contrasts significant … prompt effect is model-specific (Llama +, Qwen −, Mistral n.s.)".
  - "Spearman 0.988–0.996 between q̄ and reach in every stratum".
  - Relevance: "every estimate positive (+1.5 to +32.1 pp), 55/108 significant. Mistral's large effects are **descriptive** (2/36 significant)…".
  - Template: "all 108 estimates negative, 84 significant".
- **Accurate?** The numbers are correct. Qualifications needed:
  - **Mistral relevance:** not significant under Holm (2/36), but **31/36 under BH and 4/36 under BY**. The paper now says their status depends on the error rate controlled; "descriptive" is too categorical.
  - **"Mistral n.s." for prompts:** Mistral prompt contrasts are Holm-significant in 4 of 36 strata (role-only 4/18, per-agent 0/18), so "mostly n.s." is accurate.
  - **Spearman:** includes 12 mean-matched homogeneous arms whose relation to q̄ holds by construction.
  - **"+1.5 to +32.1 pp":** this is the N = 1,000 range (all strata are positive).
- **Change (recommended):**
  - Relevance → "All-high vs all-low: every estimate positive (+1.5 to +32.1 pp at N = 1,000); 55/108 significant (Holm). Mistral: 2/36 under Holm, 31/36 under BH, 4/36 under BY, so procedure-dependent."
  - "Mistral n.s." → "Mistral mostly n.s.".
  - Optional: Spearman note "(includes homogeneous arms)".
- **Script:** recommended.
  - Relevance bullet: add "For Mistral, the big relevance effects aren't significant under my primary Holm correction; a more lenient false-discovery-rate correction would call most of them significant, so I treat them as uncertain."
  - Notes: "Mistral's large effects are descriptive only" → the same wording.

### Slide 10: Shapley attribution
- **Current:**
  - Chart and table of mean Shapley shares.
  - Cards: "Largely restates Stage 1…"; "What the network adds…"; "Reference matters…"; "Exact & checked: 2⁴ coalitions; efficiency gap ≤ 2.3e-13…".
- **Accurate?**
  - All values match the outputs **except** the table cell "Sharers on periphery / Debater = **0.06**". The exact mean share is 0.0546, which is 0.05 at two decimals; 0.06 comes from double rounding (0.055 → 0.06), and the chart itself shows 0.055.
  - The slide never defines the Shapley value. The notes say "split the reach gained … among the four roles"; the script says "split a team's result fairly by checking every possible combination". Neither says it is a **weighted average of marginal contributions across all coalitions**, and nothing states that it explains the simulated outcome, **not** the LLMs' reasoning.
  - "Sharer dominance is built into the personas" is consistent with the paper.
- **Change:**
  - **Recommended:** table cell 0.06 → **0.05** (or show three decimals: 0.055).
  - **Recommended:** add to the "Exact & checked" card, or as a subtitle line: "φ = weighted average of a role's marginal contribution over all 16 coalitions; explains the simulated outcome, not LLM reasoning".
- **Script:** recommended. Replace "They split a team's result fairly by checking every possible combination of players" with "A role's Shapley value is its average extra contribution to reach, weighted over all the possible groups of other roles it could join; it is not simply what we lose by removing that role." After "not a new network finding" add: "And to be clear, this explains the simulated diffusion, not how the language models reason internally."

### Slide 11: Robustness, limitations, conclusions
- **Current:**
  - Direction chart (93.7–100%; verified; unaffected).
  - "Significance (topic-cluster bootstrap): **763 of 807** significant contrasts stay significant; placement **135/137**; all hub/periphery signs hold in every scenario."
  - Five limitations.
  - Conclusions: "(1) Strongest result: correlating roles with degree changes reach **far more than the choice of LLM**…".
- **Accurate?**
  - **763/807 and 135/137 are outdated.** With boundary-corrected p-values in both analyses they are **762/806** overall and **134/136** for placement; relevance is unchanged at 75/88. Sign statements are unaffected.
  - Conclusion (1) restates the like-for-like ranking that the paper removed.
- **Change:**
  - **Critical:** "763 of 807 … 135/137" → "**762 of 806** significant contrasts stay significant; placement **134/136**".
  - **Recommended:** conclusion (1) → "Strongest result: with the mean held fixed, placing sharers by degree shifts simulated reach strongly (up to +27.7 / −41.5 pp)".
  - **Optional:** add a sixth limitation, "Post-analysis p-value correction (125 boundary contrasts) and late BH; disclosed", if space allows. The box is near capacity.
- **Script:** **critical.** "763 of 807 … including 135 of 137" → "762 of 806 … including 134 of 136". Notes: same change. Recommended: closing sentence "Placement matters most" → "With the mean held fixed, placement shifts reach strongly".

### Slide 12: Publication plan
- **Current:** "Target: a Q1 social-simulation journal, regular track"; primary target **JASSS**; SJR note; fit; alternative **EPJ Data Science**; special-issue scan of **IEEE TCSS**; next steps (release; exposure-sensitive future work).
- **Accurate?** **No.** The approved target is *Information Processing & Management* (Elsevier), special issue "Explainable AI and Network Science for Social Systems and Collective Intelligence", category **VSI: AINet**, Topic 8 "LLM-based social simulation for behavior prediction".
- **Change (critical): replace the left and top-right panels.**
  - Title: "Target: Information Processing & Management, VSI: AINet".
  - Primary: "Information Processing & Management (Elsevier). Special issue: Explainable AI and Network Science for Social Systems and Collective Intelligence (VSI: AINet). Topic 8: LLM-based social simulation for behavior prediction."
  - **Fit, honestly stated:**
    - network science and the explanation of diffusion (strong);
    - "prediction" here means counterfactual prediction within the model plus an exploratory held-out prediction of LLM-agent decisions, **not** human or real-world prediction;
    - agents are LLM-derived, interacting only via the network.
  - Remove: JASSS, EPJ Data Science, the SJR Q1 note and the IEEE TCSS scan.
  - **Submission items:** highlights (5); ≤ 6 keywords; CRediT; review model and reference style to confirm on the official guide; deadline listed as 31 March 2027 by a third-party mirror (to confirm on the official page).
  - Keep "Next steps" (release; exposure-sensitive future work).
- **Script:** **critical.** Replace the JASSS and EPJ paragraph: "Our target is Information Processing & Management, in the special issue on Explainable AI and Network Science for Social Systems and Collective Intelligence, under the topic LLM-based social simulation for behavior prediction. Our fit is on explaining diffusion with network science; the prediction we can claim is counterfactual within the simulation, plus an exploratory test that the frozen policies predict the LLM agents' own decisions on unseen posts, not prediction of real people." Notes: same.

---

## Held-out prediction: does it need a mention? (item 8)

**Recommendation:** yes, but briefly, with no new slide. It is the most direct, honest bridge to Topic 8, and a reviewer or examiner will ask what "behavior prediction" means here. Suggested placement:
- **Slide 12** (fit panel), one line: "Exploratory held-out test: frozen policies predict LLM-agent decisions on unseen posts better than pooled rates (log-loss 0.582 vs 1.061); not human prediction."
- **Or Slide 11:** a small "Exploratory" line under the robustness box, if space allows.

**Script:** about 10 seconds on Slide 12, worded as above.

**Severity:** recommended. Not critical, because the presentation can stand without it, but it should not be described more strongly than "exploratory, post hoc, LLM-agent decisions".

## Consistency with the corrected paper (item 9)

| Aspect | Deck / script now | Corrected paper | Action |
|---|---|---|---|
| Novelty | Gap stated without precedent | Feng et al. acknowledged; "to our knowledge" | Slide 2 (recommended) |
| Strongest result | "matters more than which LLM"; "about twice" | Descriptive, not like-for-like; reverses on cascade size | Slides 8, 11 (recommended) |
| Significance | 72/72; 763/807; 135/137 | 71/72; 762/806; 134/136; BH/BY reported | Slides 8, 11 (critical); Slide 7 (recommended) |
| Relevance | Mistral "descriptive" | Procedure-dependent (Holm 2, BH 31, BY 4 of 36) | Slide 9 (recommended) |
| Shapley | No definition; no scope statement | Weighted marginal contributions; not LLM internals | Slide 10 (recommended) |
| Persona framing | "reveal role-specific resharing" | Manipulation check | Slide 5 (recommended) |
| Audit | "independent" | AI-assisted | Slides 3, 4 (recommended) |
| Reproducibility | Release plan | Same, plus verbatim appendices and collection date | No change needed |
| Limitations | Five bullets | Adds boundary correction and late BH | Slide 11 (optional) |
| Journal | JASSS | IP&M VSI: AINet, Topic 8 | Slide 12 (critical) |

## Speaking script: other outdated content (item 10)

- **Final "Accuracy check (completed 1 December 2026)" section:**
  - cites commit `7e45955`;
  - lists "periphery 72/72" and "763/807; 135/137" — **critical** to update;
  - should cite the corrected paper (`e6d36ca`) and the boundary-correction outputs.
- **Delivery notes:** add "Phrases to avoid: 'placement matters more than the model' (say 'shifts reach strongly with the mean held fixed'); 'independent audit' (say 'AI-assisted audit')". Recommended.
- **Timing:** the proposed additions (Slides 7, 8, 9, 10 and 12) add about 40–50 seconds. To stay within 12:00:
  - shorten Slide 6 (keep the decision rule and placement only; about −15 s);
  - shorten Slide 5 (drop the list of three conditions; about −10 s);
  - shorten Slide 9's prompt bullet (about −10 s);
  - shorten Slide 11's limitations to four items (about −10 s).

## README defense Q&A (not requested, but found)

- **"How precise are the intervals?"** — "keeps 763/807" → "762/806 (after the post-analysis boundary correction)". Recommended.
- **"Did you tune anything after seeing results?"** — "an independent audit corrected the interpretation" → "an AI-assisted audit corrected the interpretation; one post-analysis correction to boundary p-values (disclosed) changed periphery from 72/72 to 71/72". Recommended.
- **New Q&A row:** "What does 'behavior prediction' mean in your work?" → counterfactual within the simulation, plus exploratory held-out LLM-agent decisions; not human prediction. Recommended.

## Implementation notes (for when you approve)

- **Deck:** edit `presentation/build_deck.js` and rebuild, the same route as before. The text changes are on Slides 2, 3, 4, 5, 7, 8, 9, 10, 11 and 12, plus the speaker notes. The Slide 10 table value can be corrected in the script (`toFixed(2)` → `toFixed(3)`, or fix the input rounding).
- **Data:** `presentation/deck_data.json` and `extract_deck_data.py` need the corrected counts (71/72, 762/806, 134/136) from `paper/boundary_correction/` if the slide cards keep reading them from data.
- **Checks:** after rebuilding, re-run the deck number check against the corrected sources and re-render for visual QA.
