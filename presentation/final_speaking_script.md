# Final presentation: speaking script (recording version)

**Deck:** `presentation/LLM_Diffusion_Final_Presentation.pptx` (11 slides). The speaker notes in the deck are generated from this script, so the two always match.

**Length:** about 12:00 of speaking at a relaxed pace of about 130 words per minute, followed by 5 minutes of Q&A. Slides 1–2, the title and the one-slide proposal recap, take about 2 minutes.

**How to read this script:**
- Normal text is what you say aloud.
- *[Italic brackets]* are stage directions; don't read them out.
- The clock at each heading is the cumulative time when you finish that slide.

| Slide | Topic | Time | Ends at |
|---|---|---|---|
| 1 | Title | 0:30 | 0:30 |
| 2 | Recap: problem, prior work, gap, questions, contribution | 1:20 | 1:50 |
| 3 | What I built | 0:50 | 2:40 |
| 4 | Stage 1 | 1:05 | 3:45 |
| 5 | Stage 2 | 0:55 | 4:40 |
| 6 | Evaluation design | 1:10 | 5:50 |
| 7 | **Result 1: placement (strongest)** | 1:45 | 7:35 |
| 8 | Result 2: models, prompts, context | 1:05 | 8:40 |
| 9 | Result 3: Shapley | 1:20 | 10:00 |
| 10 | Robustness, limitations, conclusions | 1:00 | 11:00 |
| 11 | Publication and future work | 1:00 | 12:00 |

---

## Slide 1: Title (0:30, ends 0:30)

Good morning, everyone. My name is Rabih Eldawi, and this is the final presentation of my project, *Who Spreads It, and Where They Sit*.

The question is simple. If large language models play social-media users, what does their behaviour mean for how information spreads through a network?

In short, I collected 14,400 decisions from three language models and used them in about 27.8 million network simulations.

---

## Slide 2: Recap: problem, prior work, gap, questions and contribution (1:20, ends 1:50)

You've seen the proposal, so I'll keep this recap short.

*[Point to the top row.]* The problem: classic spreading models, Independent Cascade and Linear Threshold, give everyone the same rule. But real users differ. Some share almost everything, others mostly read, and interest in the topic matters.

Researchers now use language models as simulated users, but the behaviour usually stays hidden inside the model. Feng and colleagues already fed measured LLM behaviour into diffusion simulations, so that idea is not new. What's missing is the combination: carrying the uncertainty of that behaviour into network results, and testing which roles drive the spread when their position is controlled.

*[Point to the research questions.]* So I ask four questions. Do the model and prompt change behaviour and spread? Does mixing roles matter beyond the average sharing rate, and does it matter where roles sit? Does interest in the topic matter? And which roles get the credit, compared with IC and LT?

*[Point to "Contribution".]* My contribution: frozen, explicit behaviour rules, a controlled placement test, uncertainty carried through, and exact credit for each role.

Here's what I built.

---

## Slide 3: What I built (0:50, ends 2:40)

The project has four steps.

First, three language models acted as social-media users and chose *ignore*, *engage* or *reshare* for each post. That gave 14,400 decisions.

Second, I turned those decisions into probability tables, called *behavioural policies*, and froze them. The simulation never calls a language model again, so every result traces back to measured behaviour.

Third, the policies drive the spreading simulations: 120 networks and 27.8 million runs.

Fourth, I compare conditions in pairs and give credit to roles with Shapley values.

*[Point to the bottom band.]* The protocol was fixed before the main run, the inputs were checksummed, and an AI-assisted audit checked the interpretation.

---

## Slide 4: Stage 1 (1:05, ends 3:45)

Stage 1 measures the behaviour.

I used three open-weight models of similar size: Llama 3.1 8B, Ministral 8B and Qwen 3.5 9B. Each played four user roles, with two prompt styles and three relevance conditions. Every scenario was repeated 20 times, which turns single answers into probabilities. All 14,400 answers were valid.

*[Point to the chart.]* Sharers reshare 70 to 97 percent of posts. Almost every other role stays at or below about 10 percent. That's mostly a manipulation check: the sharer persona is defined as someone who likes keeping their network informed. The interesting part is how strongly each model follows the personas.

Two exceptions matter later. With the detailed prompt, Llama's viewers and socializers share much more. And Mistral's non-sharers never reshared at all.

One caveat: all of this comes from ten posts on eight topics.

---

## Slide 5: Stage 2 (0:55, ends 4:40)

Stage 2 puts those probabilities into networks.

I used three classic network types: random, small-world, and scale-free, where a few hubs have very many connections. That's 120 graphs.

*[Point to "Decision rule".]* The rule is deliberately simple. When a node first sees a post, it draws once from its role's probabilities. If it reshares, all its neighbours see the post. Later exposures are ignored. This is called simple contagion, and it matters for the results.

*[Point to the right panel.]* The key factor is placement. Roles are placed randomly, or sharers go on the best-connected nodes, the hubs, or on the least-connected nodes, the periphery. In our placement comparisons, we preserved the role proportions and average reshare probability, changing only where the roles were positioned.

---

## Slide 6: Evaluation design (1:10, ends 5:50)

How did I evaluate this?

Every question is a paired comparison of reach, the share of the network that saw the post. Paired means both conditions run on the same graphs with the same random numbers. So differences come from the condition, not from luck.

*[Point to the table.]* These are the preregistered test families. The key one is the first row. Each role mix is compared with a uniform population that has exactly the same average sharing rate. So any difference comes from mixing and placement, not from the average.

Uncertainty has two layers: randomness in the networks, and uncertainty in the Stage 1 estimates, which I resample post by post.

We used Holm correction as our primary statistical method, supported by additional sensitivity checks. We also corrected a statistical inconsistency and documented it transparently.

*[Point to the "Baselines" box.]* IC and LT are reference points from the literature, not benchmarks to beat. I make no accuracy claim.

---

## Slide 7: Result 1: placement, the strongest result (1:45, ends 7:35)

*[Slow down here. This is the key slide.]*

Now the main result: where the sharers sit.

*[Point to the chart.]* This is one policy, Qwen with the short prompt, on 1,000-node networks. The average sharing rate is the same in every bar; only placement changes. On the random network, reach is about 34 percent with sharers on the periphery, about 77 percent with random placement, and about 91 percent with sharers on the hubs. Same users, same average behaviour, very different spread.

*[Point to the cards.]* This holds across conditions. Hub placement produced significant increases in 65 of 72 comparisons, of up to 27.7 points. Peripheral placement produced statistically significant decreases in 71 out of 72 comparisons, following a documented statistical correction, of up to 41.5 points.

As a rough scale, placement effects are about twice the typical model difference. But that's not a like-for-like comparison: placement was pushed to the extremes, and on cascade size the ordering reverses.

*[Point to the grey card.]* With random placement, 0 of 72 are significant. That's not a discovery. Each node decides once and independently, so a random mix behaves like a uniform population with the same average.

Two caveats. First, hub and periphery placements are extremes I imposed, not observed. So the claim is conditional: if roles are linked to how connected people are, placement matters a lot. Second, on scale-free networks, half the hub conditions reach over 95 percent of the network, so those effects hit a ceiling.

---

## Slide 8: Result 2: models, prompts, context (1:05, ends 8:40)

Next: models, prompts and relevance.

*[Point to the chart.]* These are reach differences in one setting, with 95 percent intervals. Blue bars are significant; grey bars are not.

Model differences are real but selective. Llama with the detailed prompt beats the other detailed policies, and Qwen with the short prompt beats the other short ones. Some pairs can't be ranked. The prompt effect depends on the model; the detailed prompt strongly helps Llama.

Why? Reach follows the average sharing rate almost perfectly, with a rank correlation of at least 0.988. So model effects mostly work through how much each policy shares.

For relevance, reach was always higher when everyone found the post relevant, but a realistic mix gave only small gains. Mistral's large relevance effects aren't significant under Holm, though a more lenient correction would call most of them significant. So I treat them as uncertain.

---

## Slide 9: Result 3: Shapley attribution (1:20, ends 10:00)

Third: who gets the credit?

Shapley values come from game theory. A role's value is its average extra contribution to reach, weighted over all the groups of other roles it could join. It's not just what we lose by removing it. The baseline is a population that never reshares, and with four roles there are only 16 combinations, so the values are exact.

*[Point to the top bar.]* With random placement, sharers get about 88 percent of the credit. But that almost exactly matches their share of the Stage 1 sharing probabilities, with a correlation of 0.999. So here, Shapley mostly restates Stage 1. And it explains the simulated diffusion, not how the language models reason.

*[Point to the lower bars.]* What the network adds is redistribution. With sharers on the hubs, the other roles' combined credit falls from 12 percent to 5. With sharers on the periphery, it rises to 30 percent.

Credit also depends on the reference. Against a population with the same average, non-sharers get negative values. So there's no single true contribution of a role.

---

## Slide 10: Robustness, limitations, conclusions (1:00, ends 11:00)

How robust is this?

*[Point to the chart.]* Across six sensitivity checks, about 94 to 100 percent of effects keep their direction, and every hub and periphery effect keeps its sign. When I resample by topic instead of by post, 762 of 806 significant results stay significant, including 134 of 136 placement results.

*[Point to "Limitations".]* Now the limitations.

First, the evidence is synthetic: simulated spread, not real human behaviour.

Second, the single-exposure rule makes the random-placement result zero by design.

Third, hub and periphery placements are imposed extremes.

Fourth, Stage 1 covers only ten posts, so borderline results are tentative. And IC and LT are reference points, not an accuracy ranking.

*[Point to the dark band.]* So, three conclusions. With the average held fixed, placement shifts reach strongly. Model effects work through the sharing rate. And Shapley credit depends on its reference.

---

## Slide 11: Publication plan (1:00, ends 12:00)

Finally, publication. My target is *Information Processing & Management*, published by Elsevier. Specifically, the special issue on Explainable AI and Network Science for Social Systems and Collective Intelligence, category VSI: AINet, under Topic 8: LLM-based social simulation for behavior prediction.

We also performed an exploratory prediction analysis using previously collected decisions. Our behavioral policies predicted LLM-agent decisions on unseen posts better than a pooled baseline, but this does not establish prediction of real human behavior.

With the paper, I'll release the code, the frozen policies and the preregistration.

*[Point to "Future work".]* One future direction is a model where the chance of sharing depends on how many neighbours already shared. That needs new data, because all my decisions were made after a single exposure.

Thank you. I'm happy to take your questions.

---

## Delivery notes

- **If you're running long:** shorten slide 8 to the "Why" sentence and slide 5 to the decision rule and placement. Never cut the slide 7 caveats or the slide 10 limitations.
- **Phrases to avoid in Q&A:**
  - "better than IC/LT" and "more accurate";
  - "real users behave like this";
  - "we discovered no effect of heterogeneity";
  - "placement matters more than the model";
  - "independent audit".
- **Use instead:**
  - "reference baselines" and "simulated reach";
  - "design null";
  - "shifts reach strongly with the average held fixed";
  - "AI-assisted audit".
- **If asked about the statistical correction:** see the defense Q&A in `presentation/README.md`. For the full details, see paper §4.3 and §5.10.

---

## Accuracy check (updated 4 December 2026, recording version)

Every number and claim was checked against the rebuilt 11-slide deck, `presentation/deck_data.json`, and the corrected paper (commit `e6d36ca`: `paper/manuscript_source.md`, `paper/boundary_correction/`, `paper/prediction_analysis/`, `paper/verify_numbers_output.md`).

| Claim in script | Source |
|---|---|
| 14,400 valid decisions; 3 models, 4 roles, 2 prompts, 3 conditions, 10 posts / 8 topics, 20 repetitions | Slides 1, 3, 4; Stage 1 data |
| 27.8 million runs (27,831,960); 120 graphs | Slides 1, 3, 5 |
| Sharers 70–97%; others ≤ 10.5% except Llama/detailed viewers and socializers; Mistral non-sharers 0 of 200; manipulation-check framing | Slide 4; paper §5.1 |
| Role proportions and average reshare probability preserved within placement comparisons | Slide 5; paper §3.5, §5.3 |
| Holm primary; sensitivity checks (BH, BY); a statistical inconsistency (boundary p-values) corrected and documented | Slide 6; paper §4.3, §4.4, §5.10 |
| ER reach about 34 / 77 / 91% (Qwen/concise, N = 1,000) | Slide 7 chart |
| Hubs 65/72, up to +27.7 pp; periphery 71/72 after the documented correction, up to −41.5 pp; random 0/72 | Slide 7; `paper/boundary_correction/summary.md` |
| Placement about twice the model difference (median 17.8 vs 8.7 pp at N = 1,000); descriptive; reverses on cascade size | Slide 7; paper §5.3, §5.9 |
| Rank correlation ≥ 0.988 between average sharing rate and reach | Slide 8; paper §5.2 |
| Mistral relevance: not significant under Holm (2/36); most significant under BH (31/36) | Slide 8; paper §5.5, §5.10 |
| Shapley: weighted average of marginal contributions over 16 coalitions; sharers about 88%; r = 0.999; non-sharers 12 → 5 / 30%; explains the simulated outcome, not LLM reasoning | Slide 9; paper §3.8, §5.6 |
| About 94–100% sign retention; topic-cluster 762/806, placement 134/136 | Slide 10; paper §5.8 |
| Exploratory held-out prediction of LLM-agent decisions, better than a pooled baseline (log-loss 0.582 vs 1.061, on the slide) | Slide 11; paper §5.11 |
| Target: Information Processing & Management (Elsevier); special issue Explainable AI and Network Science for Social Systems and Collective Intelligence; VSI: AINet; Topic 8 | Slide 11 |

**Deliberate simplifications:**
- "At or below about 10 percent" stands for the slide's ≤ 10.5%.
- "About 94" is rounded from 93.7.
- "Up to 27.7 / 41.5 points" refers to the BA and ER networks.
- The 125-contrast boundary correction is summarised as "a statistical inconsistency corrected and documented"; the details are in the paper and in the defense Q&A.
