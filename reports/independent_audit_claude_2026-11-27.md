# Independent Academic Research Audit — Stage 1 and Stage 2

**Auditor:** Claude Code (Claude Opus 5.5), independent review
**Date:** 2026-11-27
**Scope:** `llm_social_simulation` Stage 1 behavioral-policy generation and Stage 2 information diffusion
**Mode:** read-only. No project file was modified during the audit, no paid API call was made, `.env` was not read. Probe scripts ran from a scratchpad directory; Stage 1 data, policy exports, and integration outputs were checksum-verified unchanged afterwards. Pre-remediation snapshot: Git commit `fb192f1`.

---

## 0. Verdict

**The project is NOT ready to run the full Stage 2 experiment.**

- **Stage 1** is internally consistent and exactly reproducible from its raw data. It is usable as a policy *input*, provided its statistical precision is reported honestly (effective sample sizes are far below the nominal 200 per cell) and its prompt-design limitations are disclosed.
- **Stage 2** has design-level defects that would make ~90% of the proposed 252,000 runs exact duplicates, mislabel the "context-aware" manipulation, confound topology with density and node age, and produce uncertainty intervals that ignore the dominant (Stage 1) source of uncertainty. Four-role Shapley attribution is not implemented anywhere.

Classification used below:
- **Confirmed** — reproduced by code execution or unambiguous from source.
- **Suspected** — plausible methodological risk, not a code bug.
- **Improvement** — recommended for rigor; not a defect.

---

## 1. Stage 1 — overall assessment

### 1.1 Independently confirmed (all pass)

| Check | Result |
|---|---|
| Row counts | 14,400 decisions, 14,431 attempts, 14,400 manifest rows |
| Key correspondence | decisions ↔ manifest keys identical; 0 duplicates |
| Balance | 3 models × 4 roles × 2 prompts × 10 posts × 3 conditions × 20 reps; 720 exact scenarios × 20 |
| Prompt integrity | all 14,400 prompts re-rendered from current config; 0 hash mismatches vs decisions and manifest |
| Action recording | `raw_response == action` for all 14,400 rows (no case/whitespace normalization used) |
| Policy export | 72 raw and 72 Jeffreys (α=0.5) policies recomputed from `decisions.csv`; max abs error < 1e-12 |
| Zero cells | 31 zero-frequency action cells at model × role × prompt × condition level (matches report) |
| Config hash | recomputed today: `43e174…` = hash on all collected rows; provenance snapshot byte-identical to current sources |

Reproduction: `scratchpad/s1_verify.py` logic — load the three CSVs, rebuild keys `(model, role, prompt, profile_id, post_id, arm, repetition)`, re-render via `contextual_pilot.render_scenario_prompt`, recount cells.

### 1.2 Stage 1 findings

**S1-H1 (Confirmed, High): nominal n=200 per policy cell overstates precision.**
Each cell = 10 posts × 20 repetitions of the *same prompt* at temperature 0.7. Repetitions are within-prompt resamples, not independent participants; the scientifically relevant replication unit is the post (10, or 8 distinct topics since posts 1/7 and 2/10 share topics).
- 270/720 exact scenarios are fully deterministic (20/20 identical): Mistral 171/240, Qwen 68/240, Llama 31/240.
- One-way ANOVA ICC by post: median design effect 3.8, max 20 → median effective n ≈ 53, minimum 10.
- In 86/179 non-degenerate cells, the post-cluster SE exceeds 2× the naive SE (e.g., Mistral/sharer/detailed/baseline RESHARE: naive 0.021 vs cluster 0.100).
- Consequence: Wilson intervals in `action_probabilities.csv` / `policies_raw.json` (`src/export_stage1_policies.py:45-52`, used at 160, 184-189) are too narrow, frequently by 2–4.5×.

**S1-M1 (Confirmed, Medium): relevance effects reported on the wrong outcome for diffusion.**
`high_low_effects.csv` uses "interaction" = ENGAGE ∪ RESHARE (`export_stage1_policies.py:68-69`). Stage 2 propagation depends only on RESHARE. Post-paired RESHARE high−low differences are exactly 0 in 7/24 cells (all six Mistral non-sharer cells, where P(RESHARE)=0 in both conditions, and one Llama cell, socializer/concise, where it nets out); only a minority of cells reach |t₉| > 2.26. *Erratum (2026-11-27): the first version of this report said 8/24 cells with two Llama cells; recomputation in `analysis/stage1_main_v1_supplement/reshare_high_low.csv` gives 7/24. After Holm correction across the 24 cells, only Llama/viewer/detailed (+22.0 pp, Holm p ≈ 0.011) remains below 0.05.*

**S1-M2 (Confirmed, Medium): weak inference for contextual sensitivity.**
Percentile bootstrap over 10 post clusters (`export_stage1_policies.py:72-97`) under-covers; no multiplicity control across 24 cells; no preregistered confirmatory contrast (the protocol itself says findings are exploratory, `docs/stage1_main_v1_protocol.md:31`). Conclusions about contextual sensitivity are justified only as *descriptive/exploratory*, and should be restated on RESHARE.

**S1-M3 (Confirmed, Medium): invalid-response retry discards clear intent.**
`validate_output.py:19-24` rejects `'ENGAGE.'`/`'IGNORE.'`; the retry is a fresh sample. 31 invalid attempts (29 Llama); 4 of 31 retries ended in a different action than the obvious intent. Magnitude negligible (31/14,400), but it is a selection mechanism and should be disclosed.

**S1-M4 (Suspected, Medium): instruction-driven prompt effect.**
`config/prompts.yaml:36-41` (detailed baseline) adds "Do not assume that a user must always behave the same way…", which pushes away from IGNORE. Llama viewer IGNORE: 95% (concise) → 46.5% (detailed). The "prompt strategy" contrast is partly a demand-characteristic contrast, not a pure verbosity contrast.

**S1-M5 (Suspected, Medium): baseline vs contextual arms differ in template, not only context.**
Baseline uses `config/prompts.yaml`; contextual uses `config/prompts_contextual.yaml`, which adds persona, interests list, social context, and different instructions. Baseline is therefore not a "no-relevance" control for high/low; only high vs low is a clean relevance contrast.

**S1-L1 (Suspected, Low): unbalanced presentation order / lexical manipulation.**
Actions always listed IGNORE→ENGAGE→RESHARE; focal interest always last in the interest list (`src/contextual_pilot.py:157`) — balanced across high/low, but not counterbalanced. The high-relevance profile contains the post's literal topic label (e.g., "local food businesses" for a café post): the manipulation is close to lexical matching.

**S1-L2 (Confirmed, Low): reporting hygiene.**
`reports/stage1_final_validation.md` is a hard-coded string in `export_stage1_policies.py:328-381` (numbers not computed from data) and is self-contradictory ("current implementation source hashes … differ" while printing current = collected).

### 1.3 Configuration-hash provenance discrepancy

Mechanism (confirmed): `src/run_stage1_main.py:43-59` — when a manifest exists, its hashes differ, and no results exist yet, `persist_manifest` *silently keeps* the stale manifest. Sources were then edited, and collection ran under the new hash.

Evidence is stronger than the existing reports state: collection refuses to mix hashes (`src/run_contextual_pilot.py:190`), every collected row carries `43e174…`, and the current sources hash to `43e174…`. Therefore **the exact code that executed collection is recoverable (it is the current snapshot)**. What is unrecoverable is only the source state behind the stale `83dedb…` manifest; since all prompt hashes match, this does not affect the data. Recommended wording: "stale pre-execution manifest hash; collection-time source recoverable and archived."

### 1.4 Reproducibility of Stage 1

- **Re-analysis:** fully reproducible (confirmed).
- **Re-collection:** not reproducible in the strict sense: temperature 0.7, no request seed, no OpenRouter provider/quantization pin, no response IDs or served-model version logged (`src/model_clients/openrouter_client.py:27-76`; `request_metadata.jsonl` contains timestamp, model id, parameters only). This should be stated as a limitation.

### 1.5 Zero-frequency probabilities and smoothing

Raw zeros are correctly preserved in the primary export; Jeffreys smoothing (`(n_a+0.5)/(n+1.5)`) is correctly computed and separately labeled. Methodologically, a raw zero with effective n≈10–50 is weak evidence of a structural zero. In Stage 2, raw zeros make Mistral viewer/socializer/debater *exactly* non-propagating, which directly drives role attribution (see C5). Smoothing sensitivity is therefore not optional for any Shapley claim.

---

## 2. Stage 2 — overall assessment

The diffusion kernels are mostly implemented as written. The defects are in the experimental design and its supporting machinery, and none is detectable by the 19 existing tests (all pass; they test toy graphs and do not exercise design properties).

### 2.1 Critical findings (all Confirmed)

**C1. Posts have no effect; ~90% of the 252,000 runs are exact duplicates.**
- Policy key is `(model, role, prompt, relevance)` with no post (`src/stage2_diffusion.py:68, 73-78`).
- Arm random-stream formula has no post index (`config/stage2/main_protocol_v1.yaml:97`); line 98 states streams are shared across posts.
- Reproduced: same stream, "post 1" vs "post 7" → identical `CascadeResult`.
- Effective primary design = 25,200 distinct runs; any analysis treating posts as replicates or as a clustering dimension (protocol §10) inflates n tenfold with zero information.

**C2. "Context-aware" relevance is a global arm switch, not derived from profile/post pairing.**
- Documentation claims otherwise: `reports/independent_claude_audit_handoff.md:63`; `reports/stage2_main_protocol.md:48`.
- Implementation: Stage 2 agents carry no interests; `src/run_stage2_integration.py:66-70` sets every node to `relevance="high"` (or `"low"`).
- What is actually tested: "everyone finds every post relevant" vs "nobody does" — a valid bounding counterfactual, but not context-aware heterogeneity.

**C3. "Role-only vs context-aware" confounds two prompt templates.**
Role-only arms use Stage 1 *baseline* policies (`stage2_diffusion.py:201`), estimated with `config/prompts.yaml`; context arms use policies from `config/prompts_contextual.yaml`. Evidence (ER, n=1000, 20 reps, Llama/detailed): reach 893 (baseline) vs 773 (high) vs 571 (low) — the "high relevance" context *reduces* reach relative to no context, which is a template effect, not a relevance effect.

**C4. Stage 1 estimation uncertainty is not propagated into Stage 2.**
Policies are point estimates with effective n ≈ 10–50 (S1-H1). The planned graph-cluster bootstrap (protocol §10) captures simulation and graph variability only; with ≥25,000 runs, any difference between point estimates will appear "significant". This is false precision.

**C5. Four-role Shapley attribution is not implemented and is not yet well-posed.**
No code exists; `reports/stage2_benchmark_feasibility.md:112,129` acknowledges the value function and reference policy are undefined. Design obstacles: roles fixed at 25% each; Mistral P(RESHARE)=0 for viewer, socializer, debater in every condition, so attribution goes to sharers by construction; sharers dominate in all models (P(RESHARE|sharer) 0.35–0.96 vs ≤ 0.18 for every other role).

### 2.2 High-severity findings (all Confirmed)

**H1. Deterministic role assignment `node % 4`** (`stage2_diffusion.py:158`). WS ring neighbors at offsets 1–3 always have different roles (only ~3% same-role edges). In BA, index = age, so role correlates with hub status. Protocol's "role assignment generated once per graph" (`reports/stage2_main_protocol.md:135`) is false — the assignment is identical for every graph.

**H2. BA is a DAG with half the density of ER/WS** (`src/stage2_networks.py:63-81`; `stage2_runner.py:70`). All edges old→new (verified acyclic); mean out-degree 3.0 vs ~6 for ER/WS; in-degree ∈ {1,2,3}; 357/1000 nodes have out-degree 0; LT reaches all 1,000 nodes in every BA probe. Topology is confounded with density and with a strict age-ordered flow.

**H3. "Directed" WS is undirected** (`stage2_networks.py:55-59`): reciprocity 1.00. Rewired targets can collide with later lattice targets, silently dropping edges.

**H4. LT is sequential, not synchronous; rounds and depth depend on node labeling** (`stage2_diffusion.py:284-300`). Activations within a sweep are visible immediately. Relabeling nodes on 30 WS graphs: final size invariant, `rounds`/`max_depth` changed in 30/30 (e.g., 4 rounds/depth 13 → 9 rounds/depth 8).

**H5. LT is deterministic within a realization.** Thresholds drawn once per agent assignment; all 10 reps × 10 posts identical (confirmed in integration CSV and probes) — 100 copies per realization.

**H6. Baselines are not calibrated.** Branching factor R ≈ 6 × population-mean P(RESHARE):

| Arm | P(RESHARE) | R |
|---|---|---|
| IC p=0.05 | — | 0.30 (deeply subcritical; reach ≈ seeds' first-hop exposure) |
| Homogeneous pooled | 0.218 | 1.31 |
| LLM arms | 0.086–0.404 | 0.52–2.42 |

The pooled homogeneous arm (`src/run_stage2_main.py:57`) mixes all models, prompts, and conditions and matches no LLM arm, so "homogeneous vs role-only" confounds heterogeneity with mean propensity. IC p=0.05 and LT U[0.20,0.50] have no stated justification (canonical LT uses U[0,1]).

**H7. Q1 adaptation logic bugs** (`src/stage2_q1_adaptation.py`).
- Premature stopping (71-72): stops after the first sweep with no activation, although simple spreaders are stochastic. Probe: node with 1/10 active in-neighbors activated in 10.1% of 2,000 runs; absorbing-state answer is 100%.
- `>=` instead of `>` (59): at θ=0, nodes with zero active neighbors activate spontaneously (confirmed). Paper: fraction "above θ"; θ=0 means one active neighbor suffices. `reports/stage2_q1_separate_protocol.md:12` misquotes the rule as "at or above".

**H8. Full-scale runner not implemented** (`src/run_stage2_main.py:95` raises). `run_variant` never sets agent model/prompt/relevance; no checkpoint or deduplication; `append_csv` (42-51) does not fsync. `tests/test_stage2_checkpoint.py` exercises only a toy key-set function.

### 2.3 Medium-severity findings

Confirmed:
- **Seed-stream collisions:** formula maps 25,200 (topology, size, realization, rep, arm) tuples to 12,066 seeds; e.g., (rep 0, arm 11) ≡ (rep 1, arm 1), because `rep*10 + arm_index` overflows with 21 arms; `realization*100 + 111` overflows into the next realization. Within one arm, streams are unique.
- **Inconsistent `rounds`:** one productive step → IC 2, LT 2, LLM 3; isolated seed → LLM 2 (`stage2_diffusion.py:187-213`).
- **`exposure_count`/`action_counts` always 0 for IC/LT** (`stage2_diffusion.py:233`; IC/LT never append `action_history`).
- **Q1 adaptation metrics:** reach ≡ cascade size (exposure recorded only on activation, line 65); falls back to out-neighbors when no in-neighbors (line 51), mixing edge directions; degree placement is top-k rank, not degree-proportional.
- **Integration smoke differs from protocol:** 10% seeds (protocol 2%), `max_rounds=12` (protocol 50), ER only; IC arm consumes the RNG via a throwaway homogeneous run (`run_stage2_integration.py:73-78`); `METADATA` path is hard-coded regardless of `output` (line 124).

### 2.4 Low-severity findings

- Protocol references nonexistent `config/stage2/main_protocol.yaml` (`reports/stage2_main_protocol.md:6`).
- Stale flag `network_generators_not_yet_implemented: true` (`main_protocol_v1.yaml:157`).
- Seed count "rounded up" in protocol (`stage2_main_protocol.md:42`) vs banker's `round()` in code (`stage2_runner.py:34`); irrelevant at primary sizes.
- No connectivity check despite protocol line 32.
- Latent LT stale-`depth` path if a threshold of 0 is ever allowed (`stage2_diffusion.py:292-297`).
- `reports/stage2_benchmark_feasibility.md:47` says Kempe et al. (2003) "introduced" IC and LT. Kempe, Kleinberg & Tardos formalized and generalized them for influence maximization; IC traces to Goldenberg, Libai & Muller (2001), LT to Granovetter (1978) (and Schelling).

### 2.5 Items verified correct

- IGNORE/ENGAGE do not propagate; RESHARE exposes all out-neighbors once; each exposed node decides once.
- IC: each newly active node attempts each out-neighbor once; failed attempts expose without activating.
- LT: equal incoming weights 1/in-degree; final activated set is order-invariant.
- Policy lookup uses `mistral` exactly; `ministral` alias maps correctly.
- `reach ≥ cascade_size ≥ |seeds|` holds in all probes.
- Integration smoke reproduces byte-for-byte (re-run redirected to scratchpad; `cmp` identical).

### 2.6 Computational feasibility

Measured ≈ 8 ms per LLM-policy run at n=1000 (pure Python, single thread). 252,000 runs ≈ < 1 h; a corrected design several times larger (including 16-coalition Shapley) ≈ 1–3 h. Feasibility is not a constraint; the protocol's 2–8 h estimate is conservative.

---

## 3. Q1 paper comparison

Reference: Pinheiro, F. L. & Vasconcelos, V. V. (2025). Heterogeneous update processes shape information cascades in social networks. *Scientific Reports* 15, 13999. DOI 10.1038/s41598-025-97809-3 (PMC12015441).

| Element | Paper | Implementation | Status |
|---|---|---|---|
| Simple spreader | inactive node copies the state of one random neighbor | same | faithful |
| Threshold spreader | active-neighbor fraction **above** θ; θ fixed per run, swept | `>=` | **mismatch (H7)** |
| Activation | progressive (permanent) | permanent | faithful |
| Update scheme | asynchronous, one random node per iteration | random-order sweeps | acceptable adaptation |
| Stopping | max iterations, all active, or no change over a window | stop after one quiet sweep | **mismatch (H7)** |
| Networks | undirected ER, exponential, BA scale-free, (dis)assortative SF variants; N=1000 | directed ER/WS/BA-DAG, in→out fallback | adaptation, partly invalid |
| Seeding | single random seed; up to 5% random as sensitivity | 2%, half by degree | adaptation |
| Placement | random, or proportional to degree | random or top-k by degree | partial |
| Real-world data | none (flagged by the authors as a limitation) | none | — |

Assessment:
- A **quantitative** comparison with the paper is not academically fair: the paper is a mechanism study without behavioral data; this project uses empirically estimated behavioral policies on different networks and seeding.
- A **qualitative** comparison ("does heterogeneity in update processes change cascades in our setting, and is the direction consistent with Pinheiro & Vasconcelos?") is legitimate after H7 is fixed and the adaptation is labeled as such.
- IC/LT attribution must be corrected (§2.4).
- Without real cascade data, only **internal counterfactual** claims are supportable ("under these assumptions, policy X yields larger simulated reach than Y"). Claims of realism or predictive superiority over IC, LT, or Q1 are not.

---

## 4. Statistical and methodological weaknesses (summary)

1. Repetitions treated as independent in Stage 1 intervals (S1-H1).
2. Stage 1 relevance effects measured on ENGAGE ∪ RESHARE instead of RESHARE (S1-M1).
3. No multiplicity control in Stage 1; percentile bootstrap with 10 clusters (S1-M2).
4. Stage 2 post dimension is pure duplication (C1); LT repetitions are duplicates (H5).
5. Stage 2 intervals would ignore policy-estimation uncertainty (C4).
6. Uncalibrated comparators (H6); topology confounded with density/direction (H2, H3).
7. Role placement confounded with structure (H1).
8. Shapley undefined (C5).

---

## 5. Prioritized remediation plan

**Tier 0 — blockers (design; require protocol approval)**
1. Make the post matter or remove it as a factor (per-agent interest profiles with per-agent relevance, or drop posts and reallocate runs to graph realizations).
2. Restrict the relevance claim to high-vs-low; relabel role-only vs context as a template contrast.
3. Propagate Stage 1 uncertainty (post-cluster bootstrap of policies, crossed with graph realizations).
4. Randomize balanced role assignment per realization.
5. Fix networks: density-matched BA, decide on DAG vs reciprocal, label WS honestly, deduplicate rewiring.
6. Calibrate comparators: mean-matched homogeneous per LLM variant; IC/LT parameters justified and swept.
7. Define Shapley formally (value function, reference policy, 2⁴ coalitions, common random numbers, Monte Carlo SEs).

**Tier 1 — correctness**
Collision-free stream derivation including post; consistent `rounds`; synchronous LT with per-repetition thresholds; Q1 strict `>` and windowed stopping; remove in→out fallback; record Q1 exposures.

**Tier 2 — statistics and reporting**
Cluster-robust Stage 1 intervals; RESHARE-specific high−low with Holm correction; data-generated reports; fix citations and the Q1 rule quotation.

**Tier 3 — runner**
fsync'd append-only results, unique run keys, resume test with real mid-run interruption, configuration-hash check, plan-only default.

---

## 6. Reproduction notes

All probes are offline and deterministic; they import project modules read-only and write only to a scratchpad. Key checks:
- Stage 1: recount cells from `data/raw/stage1_main_v1/decisions.csv`; compare with `analysis/stage1_main_v1/policies_*.json`; ICC by post per cell.
- C1: call `run_llm_policy` twice with identical stream and arguments for two post IDs → equal results.
- Stream collisions: enumerate `arm_stream_formula` over the 25,200-tuple grid; count distinct values.
- H2: `generate_directed_ba(1000, 3, …)` → check `all(t > s)`; mean out-degree; in-degree set.
- H4: permute node labels (rebuilding the agent dict in sorted new-label order) and compare `rounds`/`max_depth`.
- H7: star graph with 10 in-neighbors, one active seed, `simple_fraction=1.0`, 2,000 runs.

Pre-remediation snapshot of every file: Git commit `fb192f1`. Frozen Stage 1 checksums: `provenance/stage1_frozen_inputs.sha256`.
