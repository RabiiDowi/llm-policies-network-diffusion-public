# Compliance report: Information Processing & Management, special issue VSI: AINet

**Manuscript:** `paper/final_research_paper.docx` (source `paper/manuscript_source.md`). This is the revised draft after audit Steps 1–2; it is not yet committed.
**Target:**
- **Journal:** *Information Processing & Management* (IP&M, Elsevier).
- **Special issue:** "Explainable AI and Network Science for Social Systems and Collective Intelligence", submission category **VSI: AINet**.
- **Selected CFP topic:** "LLM-based social simulation for behavior prediction".

**Date:** 3 December 2026.
**Mode:** report only. The manuscript, the research results, figures, protocols and earlier scientific corrections were **not** changed. The one new analysis is the read-only Benjamini–Hochberg check (§8).

---

## 0. Sources and what could not be verified

| Source | Status | What it provided |
|---|---|---|
| Official IP&M Guide for Authors (sciencedirect.com / elsevier.com) | **Not readable.** HTTP 403 to automated fetches and an empty bot-check page in the built-in browser. I did not try to bypass the bot check | — |
| Search-engine snippets of the official guide pages | Partial, quoted text | Abstract "does not exceed 250 words"; abstract should give "numbers, metrics, specifics"; keywords "1 to 7" (ScienceDirect guide) **vs** "a maximum of 6" (Elsevier page); highlights "3 to 5 bullet points (maximum 85 characters, including spaces, per bullet point)"; "Manuscripts must not contain identifying information"; AI tools cannot be authors |
| Official VSI: AINet page (sciencedirect.com/special-issue/332020/…) | **Not readable** (HTTP 403) | — |
| Third-party mirror of the call (myhuiban.com/journal/113, last updated 2026-05-11) | Readable | 12 topics verbatim, keywords, guest editors, submission instruction, deadline 2027-03-31 |

**Treat as unverified until checked on the official pages:** IP&M reference style, any length limit, review model (double-anonymized or single), whether highlights are mandatory, graphical abstract, CRediT and data-statement wording, line numbering or spacing rules, and the official CFP text and dates. Please open the official Guide for Authors and the VSI page in your own browser and confirm the items marked ⚠ below.

**CFP topic 8, verbatim (mirror):** "LLM-based social simulation for behavior prediction: Study how LLM-driven agents interact in social systems to explain and predict diffusion, coordination, and collective behaviors."

**CFP keywords (mirror):** Explainable AI, LLM social simulation, Network science, Complex systems, Decision-making, Collective intelligence.

**Submission instruction (mirror):** "Submit your manuscript to the Special Issue category (VSI: AINet) … All the submissions should follow the general author guidelines of Information Processing & Management."

---

## 1. Summary

| Area | Verdict |
|---|---|
| Scientific content | Sound and unchanged. All numbers verified (63/63) |
| Fit to the special issue overall (network science + social systems + LLM simulation) | **Good.** Diffusion on ER/WS/BA networks, degree-based placement, information cascades, LLM-derived agents |
| Fit to topic 8, "explain **and predict**" | **Partial, and a real desk-rejection risk.** The paper explains *simulated* diffusion; it makes no empirical prediction claim and explicitly disclaims predictive accuracy. This must be framed honestly, not inflated (F1) |
| "LLM-driven agents interact" | **Partial.** Agents are frozen LLM-derived policies that interact only through exposure on the network; there are no LLM-to-LLM interactions (F2) |
| Explainable-AI framing | **Missing in the text.** Shapley role attribution is an interpretable analysis, but the paper never relates it to XAI and never states that it does not explain LLM internal reasoning (F3) |
| IP&M formal requirements | **Several must-fix items:** keywords 8 (> 6 or 7); no highlights; no CRediT statement; anonymization; reference style unconfirmed (§3) |
| Professor's template vs IP&M | Fine as a course deliverable. An IP&M submission version will probably need an anonymized single-column manuscript plus a separate title page and highlights (§4) |
| Benjamini–Hochberg check | Done (read-only). Holm-based conclusions on placement are unchanged. BH is much more permissive for relevance. A boundary p-value subtlety was found (§8) |
| Journal inconsistency elsewhere | The final presentation (slide 12) and speaking script still name **JASSS** as the target (§7) |

---

## 2. Fit to the CFP topic: section-by-section check

| Element | Current content | Supports topic 8? | Finding |
|---|---|---|---|
| **Title** | "Who Spreads It, and Where They Sit: LLM-Derived Behavioral Policies in a Preregistered Network Diffusion Experiment" | Partly: LLM, network diffusion | Accurate. Does not mention explanation or prediction, which is correct for the current evidence. Optional, accurate retitle in R5 |
| **Abstract** | LLM simulation, network placement, uncertainty, Shapley; explicit "neither human realism nor greater predictive accuracy" | Partly | Honest. The phrase "behavior prediction" is absent, correctly. No XAI or network-science vocabulary (F3, F5) |
| **Keywords** | 8 keywords | Partly | Too many (§3). Could use accurate CFP vocabulary ("LLM-based social simulation", "Network science", "Information diffusion") without adding claims |
| **Research gap (§1–2)** | Implicit LLM behaviour; Feng et al. precedent; combination of four elements | Yes for "LLM social simulation"; no for "prediction" | Gap is correctly limited. No statement of why role-level attribution matters for *explaining* collective outcomes (F3) |
| **Methodology (§3–4)** | Two-stage pipeline; networks; placement; uncertainty; Shapley | Yes (simulation, network science) | Accurate. Interaction is via diffusion only (F2) |
| **Results (§5)** | Placement effects; design null; model/prompt; relevance; Shapley; IC/LT; robustness; cascade size | Explains simulated diffusion | No real-world prediction or validation (F1) |
| **Discussion (§6–8)** | Placement conditional; Shapley reference-dependent; IC/LT reference points | Explanation-oriented | Should state explicitly what "prediction" means here, if the topic label is used (F1) |

### F1 (major): "behavior prediction"

The CFP asks for work that explains **and predicts** diffusion and collective behaviour. The paper predicts nothing empirically:
- no real cascades;
- no out-of-sample forecast;
- an explicit disclaimer of predictive accuracy.

What it does provide is **counterfactual, simulation-based explanation**: controlled estimates of how simulated reach responds to model, prompt, relevance and role placement, with uncertainty. Within the simulated system, these are predictions of outcomes under interventions (placement) at a given network structure. They are not forecasts of real behaviour.

**Recommendation:** Do **not** add prediction claims. If topic 8 is kept as the selected topic, add one accurate positioning sentence to the Introduction and Discussion, for example: "In the terms of this special issue, our contribution is explanatory: it quantifies how LLM-derived behaviour and network position jointly determine simulated diffusion; empirical prediction of real cascades is outside its scope and is future work." Say the same in the cover letter.

Alternatively, consider whether a different CFP topic fits better *without* changing the paper. The closest mirror topics are 8 (as chosen) and, to a lesser degree, 5 ("LLMs participate as autonomous agents") and 1 (influential users in networks). None is a perfect fit; topic 8 remains the most defensible if the explanatory framing is stated openly. **This is your decision; I have not changed it.**

### F2 (minor–major): "LLM-driven agents interact"

The agents are LLM-*derived* policies frozen before simulation; they interact only through exposure and resharing on the network. The paper already says this accurately (§1, §3.6). Keep it accurate: describe agents as "LLM-derived" and do not call them "LLM-driven agents" in the abstract or cover letter.

### F3 (major for this special issue): explainability framing, and the limits of Shapley

**Item 3 of your request.** I checked every Shapley passage:
- §3.8 defines Shapley as attribution of simulated reach to roles within a specified cooperative game, with an explicit reference policy.
- §5.6 and §6 stress reference dependence, the restatement of Stage 1 rates, and that φ is not the loss from removing one role.
- The paper **never** claims that Shapley explains LLM internal reasoning. ✔
- It also **never says the opposite explicitly**, and never connects the analysis to explainable AI, which is the special issue's first keyword.

**Recommendation:** add two accurate sentences, for example in §3.8:
1. "Shapley attribution here is an interpretable, role-level account of a simulated network outcome given frozen policies; it does not explain how or why the LLMs produced their decisions, which we do not observe."
2. "It is thus explanation of the diffusion system, not of the language models' internals."

Optionally relate it to the use of Shapley values in model explanation, citing a verified source (for example Lundberg & Lee, 2017, NeurIPS). **This citation has not been verified yet**; check it before adding.

### F4 (minor): collective intelligence and decision-making

The paper does not address collective intelligence or group decision-making, and it should not claim to. No change is recommended beyond, optionally, one Discussion sentence noting that resharing cascades are a minimal form of collective information processing. **Only add this if you agree it is accurate**; it is not required.

### F5 (minor): network-science contribution not named as such

The network-science content is real:
- three canonical topologies;
- degree-based placement;
- a percolation analogy;
- comparisons with IC and LT;
- topology-dependent ceilings.

It is never labelled "network science". Recommend making it explicit in the contribution paragraph, as one accurate phrase.

---

## 3. IP&M Guide for Authors: compliance checklist

| Requirement | Source status | Current manuscript | Status | Action |
|---|---|---|---|---|
| Abstract ≤ 250 words, concise, with numbers and metrics | snippet | 247 words; contains figures | ✔ | — |
| Keywords: 1–7 (ScienceDirect) **or** max 6 (Elsevier page); English; avoid "and"/"of" compounds | snippet (conflicting) | **8** | ✗ | Reduce to ≤ 6, the safe choice under both versions. Example of accurate terms: *LLM-based social simulation; Information diffusion; Network science; Behavioral heterogeneity; Shapley attribution; Uncertainty propagation* |
| Highlights: 3–5 bullets, ≤ 85 characters each including spaces | snippet (Elsevier page) | **none** | ✗ | Add as a separate file. Accurate drafts, all ≤ 85 characters, are in §3a |
| Graphical abstract | ⚠ unverified | none | ⚠ | Usually optional at Elsevier; confirm |
| Reference style | ⚠ unverified | Numbered [n] (Elsevier numbered style from the template) | ⚠ | IP&M articles appear to use author–year citations; **confirm on the official guide**. The build script can switch styles from `REFS` without touching the content |
| Identifying information ("Manuscripts must not contain identifying information") | snippet | Placeholders for author and affiliation in the template's front matter; the data-availability text mentions a repository URL (placeholder) | ⚠ | If the review is double-anonymized, submit an **anonymized manuscript** (no author block, an anonymized repository link) plus a **separate title page**. Confirm the review model |
| AI tools not listed or cited as authors; generative-AI declaration | snippet plus standard Elsevier policy | Declaration present (placeholder) with the standard Elsevier heading | ✔/⚠ | Confirm wording; authors must complete it |
| Declaration of competing interest | standard Elsevier | placeholder | ⚠ | Complete |
| CRediT author statement | ⚠ unverified for IP&M (standard at Elsevier) | **missing** | ✗ | Add a CRediT section once authors are known |
| Funding | standard | placeholder | ⚠ | Complete |
| Data availability | standard Elsevier research-data policy | placeholder | ⚠ | Provide the repository (anonymized for review if required) |
| Ethics statement | — | none | ✔ (n/a) | No human participants; optionally state this |
| Editable source file (Word or LaTeX); editable tables | general | Word; tables are Word tables | ✔ | — |
| Figures: sufficient resolution, standard formats | general | PNG at 300 dpi plus vector PDF | ✔ | — |
| Length limit | ⚠ unverified | 28 pages; about 11,300 words main text plus about 1,500 in appendices | ⚠ | Confirm; appendices A–C could move to supplementary material |
| Article type at submission | mirror | — | — | Select "VSI: AINet" in Editorial Manager |
| Preprints cited (5) | — | marked "[preprint]" | ⚠ | Check for published versions |

### 3a. Draft highlights (≤ 85 characters each; not yet added to any file)

1. Frozen LLM-derived role policies drive a preregistered network diffusion experiment (83)
2. Sharers on hubs or periphery shift reach by up to +27.7 and −41.5 points of N (77)
3. Random role mixing leaves reach unchanged, as the single-exposure design implies (80)
4. Model and prompt effects on reach largely follow the mean reshare probability (77)
5. Shapley role credit depends on network placement and on the reference policy (76)

These restate verified results only. Note that highlight 2 refers to reach on BA/ER at N = 1,000.

---

## 4. Professor's template vs IP&M requirements

| Template feature | IP&M implication |
|---|---|
| Elsevier production-style layout (thick rule, ARTICLE INFO / ABSTRACT table, `Els_*` styles), A4, single-column body | Acceptable for the course. IP&M does not require typeset layout at submission; a plain single-column manuscript is normal |
| Author names and affiliations on page 1 | Conflicts with a no-identifying-information rule if review is double-anonymized ⚠. Needs an anonymized variant plus a separate title page |
| "Article history: Received" block | A production element; leave blank, or remove in the submission variant |
| No highlights or CRediT sections | Must be added (separately) for IP&M |
| Numbered references (`Els_References`) | Fine for the course; IP&M style to be confirmed ⚠ |
| Header page numbers on even pages only | Fine; some journals request continuous page or line numbers ⚠ |

**Recommendation:** keep `final_research_paper.docx` on the professor's template as the course deliverable. Produce a separate IP&M submission variant later (anonymized manuscript, title page, highlights, ≤ 6 keywords, confirmed reference style) from the same `manuscript_source.md`. The build script can generate both without duplicating content.

---

## 5. Preservation check

- **Research outputs:** no research outputs, figures, protocols or results were changed. Stage 1 checksums are 18/18 OK, and there are no tracked changes outside `paper/`.
- **Scientific corrections retained:**
  - the placement-first framing and the design-null wording;
  - the Shapley definition;
  - the descriptive placement-versus-model comparison;
  - the Stage 1 exploratory statistics;
  - the cascade-size reporting;
  - the reproducibility appendices;
  - the citation fixes.
- **New addition:** the read-only BH outputs, `paper/bh_sensitivity_results.csv` and `paper/bh_sensitivity_summary.md`.

---

## 6. Recommended revisions (for your approval; none applied)

| # | Change | Type | Changes results? |
|---|---|---|---|
| R1 | Keywords → ≤ 6 accurate terms | compliance | No |
| R2 | Add a highlights file (§3a) | compliance | No |
| R3 | Add a CRediT section and complete the declarations (authors) | compliance | No |
| R4 | Add the Shapley-scope sentence and the network-science phrasing (F3, F5) | accuracy / fit | No |
| R5 | Add the topic-8 positioning sentence (explanatory, not empirical prediction) to §1, §6 and the cover letter (F1); optionally a more accurate title, e.g. "… : Explaining Simulated Diffusion with LLM-Derived Behavioral Policies and Network Placement" | fit, honest | No |
| R6 | Report BH as a late-completed preregistered sensitivity analysis in §4.7 and §5.8 (Holm stays primary), including the boundary p-value note (§8) | transparency | No (adds a sensitivity result) |
| R7 | Generate an anonymized IP&M submission variant (title page separate) once the review model and reference style are confirmed | compliance | No |
| R8 | Update the presentation's slide 12 and the speaking script to IP&M VSI: AINet, if the deck will be reused | consistency | No |

---

## 7. Inconsistency outside the paper

The final presentation still names **JASSS** as the primary target (with EPJ Data Science as the alternative and an IEEE TCSS scan):
- `presentation/build_deck.js` and the `.pptx`, slide 12;
- `presentation/final_speaking_script.md`, slide 12.

If the presentation is delivered or reused, this contradicts the approved target. I have not changed it; this is R8, and it needs your go-ahead.

---

## 8. Benjamini–Hochberg sensitivity analysis (completed, read-only)

**Method.** `paper/scripts/bh_sensitivity.py` applies the BH step-up (q = 0.05) to the committed unadjusted p-values:
- within each family, across all 18 strata, separately per outcome, exactly the scope of the primary Holm analysis;
- for the primary analysis and for the topic-cluster scenario;
- re-deriving Holm from `p_value` reproduces the committed `p_holm` exactly;
- Benjamini–Yekutieli (BY), valid under arbitrary dependence, is shown as an additional, non-preregistered check.

Outputs: `paper/bh_sensitivity_results.csv` (per contrast) and `paper/bh_sensitivity_summary.md`.

**Results (primary analysis, reach):**

| Family | Contrasts | Holm | BH | BY |
|---|---|---|---|---|
| H heterogeneity | 216 | 137 | 145 | 139 |
| M models | 216 | 130 | 160 | 147 |
| P prompts | 108 | 54 | 62 | 58 |
| R relevance | 216 | 88 | **196** | 117 |
| T template + context | 108 | 84 | 103 | 93 |
| E reference models | 432 | 244 | 296 | 268 |
| A legacy | 108 | 70 | 79 | 74 |
| **All** | 1,404 | **807** | **1,041** | **896** |

The topic-cluster scenario is very similar: 807 / 1,039 / 917. Cascade size: 821 / 1,035 / 907.

**What changes and what does not:**
- **Placement conclusions are unchanged and slightly strengthened.** Hub contrasts are significant in 65/72 (Holm), 71/72 (BH) and 67/72 (BY); periphery contrasts in 72/72 under all three.
- **Random placement.** Holm 0/72, BH **2/72**, BY 0/72. The two BH discoveries are tiny: per-agent Llama/concise ER N = 200, +2.19 pp; per-agent Mistral/concise WS N = 1,000, −0.12 pp. Both sit at the variance boundary, and their reported (conservative) intervals include zero ([−1.06, 5.51] and [−1.10, 0.11]). They do not alter the design-null interpretation, but they must be reported if BH is reported.
- **Relevance is the largest change.** R goes from 88 to 196 significant contrasts under BH. In particular, Mistral relevance contrasts become BH-significant: uniform 2 → 31 of 36, per-agent 2 → 30 of 36. Under BY they stay at 4. The paper's current statement that the large Mistral relevance effects are "descriptive" is correct under the preregistered primary Holm procedure, but it is **procedure-dependent**. The BH-only discoveries have raw p up to 0.045, so this reflects the permissiveness of FDR control with many moderate p-values.
- **Model contrasts** gain 30 BH-only discoveries (15 at N = 200, 15 at N = 1,000).

**New methodological finding (boundary p-values).** For contrasts whose corrected policy variance is at the zero boundary (54 reach and 71 cascade-size contrasts), the committed p-value is computed from the corrected, zero-policy-variance draws (`src/stage2v2/analysis.py::combined_interval`), whereas the preregistered rule reports the wider conservative interval. The two are therefore not on the same basis for these contrasts.
- **Effect on Holm:** none. No Holm-significant boundary contrast has a reported interval containing zero.
- **Effect on BH:** six boundary contrasts (both outcomes) have p < 0.05 while their reported interval contains zero, including the two random-placement BH discoveries above. The summary file adds a post hoc "CI-consistent" BH count (reach 1,039 instead of 1,041) alongside, not instead of, plain BH.
- **Recommendation:** disclose this in §4.3 or §7. It is a limitation of the analysis code; changing the code is not proposed.

**Proposed manuscript text (R6, not applied):** "As a late-completed preregistered sensitivity analysis, BH control at q = 0.05 within the same families yielded 1,041 significant reach contrasts (Holm: 807); placement conclusions were unchanged (hub 71/72, periphery 72/72), two random-placement contrasts with boundary variance and intervals containing zero became nominally significant, and relevance contrasts were most affected (196 vs 88), including most Mistral relevance contrasts. Holm remains the primary procedure."

---

## 9. Questions only you can answer

1. Should topic 8 stay the selected topic, given that the paper is explanatory rather than predictive (F1), or would you prefer another listed topic? I have not changed it.
2. Approve R1–R7 (manuscript compliance and fit wording) and R8 (presentation)?
3. Please open the official IP&M Guide for Authors and the VSI page and confirm the ⚠ items: reference style, review model, length, highlights, CRediT, and the deadline (the mirror says 31 March 2027).
