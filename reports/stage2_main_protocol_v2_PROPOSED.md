# Stage 2 Main Protocol v2 — PROPOSED (awaiting investigator approval)

**Status:** proposal only. Nothing in this document has been implemented. It supersedes `reports/stage2_main_protocol.md` (v1) only once approved.
**Basis:** `reports/independent_audit_claude_2026-11-27.md` (findings C1–C5, H1–H8 are referenced by ID).
**Pre-change snapshot:** Git commit `fb192f1`. Stage 1 checksums: `provenance/stage1_frozen_inputs.sha256`.

---

## 0. What does NOT change

- **Research objective:** LLM × prompt strategy → behavioral policies → diffusion → behavioral-role attribution.
- **Stage 1:** raw data, prompts, roles, posts, profiles, and the policy exports are untouched and read-only. Raw empirical probabilities remain primary; Jeffreys smoothing remains a labeled sensitivity analysis.
- **Action semantics:** IGNORE and ENGAGE do not propagate. RESHARE exposes all neighbors. Each node decides once, at first exposure.
- **Network sizes:** 200 and 1,000 nodes.
- **Topology families:** ER, WS, and BA.
- **Graph realizations:** 20 per topology × size, 120 graphs in total.
- **Seed protocol:** 2% of nodes (minimum 3); half chosen by top degree, half uniformly at random; one fixed seed set per graph, shared by all arms.
- **Primary outcome:** reach = unique exposed nodes, including seeds.
- **Secondary outcomes:** cascade size, new propagation events, maximum and mean depth, and rounds.
- **Retained comparison families from v1:**
  - (A) homogeneous vs role-based policies;
  - (B) role-only vs context;
  - (C) model contrasts;
  - (D) prompt contrasts;
  - (E) LLM policies vs IC/LT.
- **Q1 adaptation:** stays outside the primary matrix.

---

## 1. A finding that shapes the design (please read first)

In the v1 engine, a node's decision is a single independent draw from its role policy. It does not depend on how many neighbors reshared or on any social context. Under **random** role assignment, each node therefore reshares independently with probability q̄, the population-mean P(RESHARE).

The consequence is that every role-based arm is (almost) distributionally identical to a homogeneous arm with the same q̄. Under random placement, all model, prompt, and relevance differences in diffusion would be a one-dimensional function of q̄, which is already known from Stage 1.

Offline check: 15 graphs × 20 runs, n = 1000, random balanced roles, each arm compared with a mean-matched homogeneous arm.

| Topology | Arm | q̄ | Heterogeneous reach | Mean-matched homogeneous reach | Difference (SE) |
|---|---|---|---|---|---|
| ER | Llama/detailed | 0.404 | 902.7 | 900.1 | +2.6 (1.2) |
| ER | Mistral/concise | 0.196 | 570.7 | 561.9 | +8.8 (4.1) |
| BA | Llama/detailed | 0.404 | 840.7 | 838.3 | +2.3 (2.2) |
| BA | Mistral/concise | 0.196 | 620.2 | 616.0 | +4.1 (2.8) |

The residual is about 1% or less, and is consistent with the small effect of balanced (exactly N/4 per role) assignment.

Implications:
1. Under random placement, role heterogeneity can have almost no effect on diffusion. Role attribution (Shapley) then reduces to a decomposition of each role's RESHARE rate through a concave reach curve.
2. Role heterogeneity can matter only if behavior is **correlated with network position**. This is exactly the mechanism studied by Pinheiro & Vasconcelos (2025), whose central result concerns the *placement* of heterogeneous agents in degree-heterogeneous networks.
3. Without new Stage 1 data (for example, decisions conditioned on how many neighbors reshared), the project cannot study exposure-dependent (complex-contagion) behavior. That would need paid API calls, which are not authorized, so it is listed as future work only.

**Proposal:** keep random placement as the reference condition, used as an internal validity check against the mean-matched homogeneous arm. Add a prespecified **placement factor** (§4.3) so that the role-attribution question is non-trivial. This adds conditions; it does not remove any of the original comparisons.

---

## 2. Decisions requiring your approval

Each item has a recommendation (R). Approve, or name an alternative.

| # | Decision | Recommendation | Alternatives |
|---|---|---|---|
| D1 | Make posts matter | **R:** per-agent interest profiles; relevance per agent × post topic (§4.2) | (b) drop posts as a factor and reallocate runs to graph realizations |
| D2 | Network direction | **R:** all three primary topologies undirected (reciprocal arcs), mean degree 6; directed ER kept as a sensitivity analysis | (b) keep directed ER and WS, make BA reciprocal; (c) keep all directed, with BA as a directed Price model with reciprocity |
| D3 | Role placement factor | **R:** add three placements: random (reference), sharer-hub, sharer-periphery (§4.3) | (b) random only, accepting the near-null result in §1 |
| D4 | Policy-uncertainty propagation | **R:** post-cluster bootstrap of Stage 1 policies; B = 20 draws plus 1 plug-in draw (§5) | (b) B = 40 (about 2× runs); (c) plug-in only, labeled as conditional on point estimates |
| D5 | IC primary parameter | **R:** p = 3142/14400 = 0.218 (matches pooled per-node RESHARE rate); sweep {0.02, 0.05, 0.10, 0.218, 0.30} | (b) keep p = 0.05 primary |
| D6 | LT primary thresholds | **R:** θᵢ ~ U[0,1] redrawn per draw (canonical random-threshold LT); synchronous update; U[0.2,0.5] and fixed {0.2, 0.35, 0.5} as sensitivity | (b) keep U[0.2,0.5] primary |
| D7 | Shapley reference policy | **R:** a role outside the coalition is replaced by a **non-resharing** policy (P(RESHARE) = 0); value v(S) = expected reach | (b) replace with the variant's mean-matched homogeneous policy (attributes deviation from average) — offered as a sensitivity analysis under R |
| D8 | Round cap | **R:** remove the effective cap (max_rounds = N; the process always terminates); record a truncation flag | (b) keep 50 and report truncation |

---

## 3. Changes to the 21-arm matrix

| v1 arm (count) | v2 status | Reason |
|---|---|---|
| Homogeneous pooled (1) | **Kept, unchanged** (A0) | Preserves v1 comparison A |
| Role-only LLM (6) | **Kept**, relabeled "baseline-template role policy" (A1) | Uses baseline-prompt policies (C3) |
| Context high/low (12) | **Kept**, relabeled "uniform-relevance bounds" (A2): every agent high, or every agent low | They never used profile/post pairing (C2); still valid bounds |
| — | **New:** per-agent context (6) (A3): model × prompt; relevance per agent × topic | Implements the documented design (C2, C1) |
| — | **New:** mean-matched homogeneous for A1 (6) (A4) and A3 (6) (A5) | Isolates heterogeneity from mean propensity (H6, §1) |
| IC p = 0.05 (1) | **Kept**, primary p per D5 (A6); 0.05 moves to the sensitivity sweep | Calibration (H6) |
| LT U[0.2,0.5] (1) | **Kept**, primary per D6 (A7); old setting moves to sensitivity | Canonical form; fixes determinism (H5) |

**v2 primary arm count: 1 + 6 + 12 + 6 + 6 + 6 + 1 + 1 = 39** (previously 21). Role-based arms A1–A3 are crossed with 3 placements under D3.

---

## 4. Design specification

### 4.1 Networks (per D2-R)

All three primary topologies are generated in-house (no networkx), stored as reciprocal arcs, with no self-loops or duplicate edges.

- **ER:** G(n, p), p = 6/(n−1).
- **WS:** ring with k = 6. Each lattice edge is rewired with β = 0.10 to a uniformly chosen non-neighbor. This removes the v1 collision bug.
- **BA:** m = 3, starting from a complete graph on 4 nodes, with degree-proportional attachment. Mean degree ≈ 6, matching ER and WS (fixes H2: no DAG, no density mismatch).
- **Sensitivity:** directed ER with mean out-degree 6.

For every graph, record the size of the largest connected component. Connectivity is not forced; seeds are drawn from the whole graph.

### 4.2 Agents, interests, and relevance (per D1-R)

- **Roles:** exactly N/4 per role, assigned by a random permutation for each graph. The assignment is shared across all arms and draws for that graph (fixes H1).
- **Interests:** each agent holds exactly one in-taxonomy interest, drawn uniformly from the 8 distinct post topics. This mirrors Stage 1, where each contextual profile had one focal interest. Interests are drawn independently of role and position and are fixed per graph.
- **Relevance:** for a post with topic t, an agent is **high** if its interest is t, otherwise **low**. Primary prevalence of high relevance is 1/8.
- **Sensitivity:** 2 interests per agent (prevalence 2/8) and 4 interests (4/8).
- **Posts → topics:** posts 1 and 7 share a topic, as do posts 2 and 10, so they produce identical relevance maps. The post-dependent factor is therefore **8 topics**, not 10 posts (fixes C1).
- **Honest limitation:** policies do not depend on post text, so topics are statistically exchangeable. The topic factor varies *which* agents find content relevant; it does not test content effects.

### 4.3 Placement factor (per D3-R; applies to role-based arms A1–A3)

1. **Random** — reference.
2. **Sharer-hub** — sharers occupy the top 25% of nodes by degree (ties broken randomly); the other roles are assigned randomly to the rest.
3. **Sharer-periphery** — sharers occupy the bottom 25% by degree.

Sharers are the role with the highest RESHARE rate in every model and condition, so this is a single prespecified ordering. Placement is the same across models, so model contrasts stay paired. Effects are expected to be small on ER (narrow degree distribution) and large on BA, mirroring Pinheiro & Vasconcelos.

### 4.4 Mechanisms

- **LLM / homogeneous:** synchronous rounds.
  - Coupling: each node has a pre-drawn uniform uᵢ per (graph, draw, topic). The node reshares iff uᵢ < P(RESHARE); ENGAGE iff P(RESHARE) ≤ uᵢ < P(RESHARE) + P(ENGAGE); otherwise IGNORE.
  - This gives monotone common random numbers across arms: a node that reshares under a lower P(RESHARE) also reshares under a higher one. It makes paired contrasts and Shapley coalitions low-variance and exactly comparable.
- **IC:** each newly active node makes one attempt on each neighbor, with a pre-drawn edge uniform per (graph, draw). Failed attempts expose the target without activating it.
- **LT:** synchronous (Kempe et al. 2003): at round t, activate every inactive node whose active-neighbor fraction (from activations at t−1) is ≥ θᵢ. Thresholds are redrawn per (graph, draw) (fixes H4, H5). Exposed = at least one active neighbor.
- **Rounds:** defined identically for every mechanism as the index of the last round in which at least one new node was exposed. Seeds are at round 0.

### 4.5 Random streams (fixes the collision defect)

Every stream seed is derived by SHA-256 of a tuple: (protocol version, purpose, topology, size, realization, draw, topic, placement, arm). Purposes are graph, seeds, roles, interests, node-uniforms, edge-uniforms, and thresholds.

Node and edge uniforms do **not** depend on the arm, which is what makes the common random numbers work. A unit test enumerates the full grid and asserts there are no collisions.

---

## 5. Policy uncertainty (per D4-R)

- **Draw b = 0 (plug-in):** the exported raw policies, unchanged.
- **Draws b = 1..20 (bootstrap):**
  1. Sample 10 Stage 1 post indices with replacement. One vector is shared across all models, roles, prompts, and conditions, preserving the paired structure of Stage 1.
  2. Recompute every cell's raw proportions from `data/raw/stage1_main_v1/decisions.csv`, read-only.
  3. Persist all draws to `results/stage2_v2/policy_draws.json` with a hash.
- **Raw zeros:** they stay zero unless resampling changes them; no smoothing in the primary analysis.
- **Smoothed policies:** the Jeffreys sensitivity analysis repeats the plug-in draw with smoothed policies.
- **Known limitation:** a percentile bootstrap with 10 clusters under-covers. Intervals will be labeled approximate, and B can be increased at low cost.

---

## 6. Run count (per recommendations)

Per (graph, draw):

| Group | Arms | Topics | Placements | Runs |
|---|---|---|---|---|
| Placement-invariant (A0, A4, A5, IC, LT) | 15 | — | — | 15 |
| A1 role-only | 6 | — | 3 | 18 |
| A2 uniform bounds | 12 | — | 3 | 36 |
| A3 per-agent context | 6 | 8 | 3 | 144 |
| **Total per (graph, draw)** | | | | **213** |

- **Primary:** 213 × 120 graphs × 21 draws = **536,760 runs**. At about 5 ms per run on average (measured 8 ms at n = 1000 and less at n = 200), this is about 45 minutes single-threaded.
- **Shapley stage (after primary):**
  - 12 variants (A1, A3) × 14 non-trivial coalitions × 3 placements × 120 graphs × 21 draws = 1,270,080 runs, about 1.8 h.
  - A3 Shapley uses one randomly selected topic per (graph, draw); this is unbiased for the topic average because topics are exchangeable.
  - The empty coalition is deterministic (seeds plus their neighbors). The full coalition is the arm itself, under the same common random numbers.
- **Sensitivity grids** (smoothing, IC/LT sweeps, interest prevalence, seed fraction 1/2/5%, directed ER) run after the primary analysis, each with its count stated in the v2 YAML.

---

## 7. Analysis plan

- **Unit and pairing:** every contrast is a paired difference within (graph, draw, topic, placement).
- **Interval:** a crossed two-way bootstrap that resamples graph realizations (20 per stratum) and policy draws (1..20) independently (the Owen 2007 "pigeonhole" bootstrap). Percentile 95% intervals. The point estimate comes from the plug-in draw b = 0.
- **Strata:** topology × size × placement, reported separately. Pooling across strata is descriptive only.

**Primary contrast families.** Holm correction within each family across strata; Benjamini–Hochberg as a sensitivity analysis.

| Family | Contrasts |
|---|---|
| H — heterogeneity | A1 vs A4 and A3 vs A5 (6 + 6). Prediction under random placement: ≈ 0 (§1); this doubles as a validity check |
| R — relevance | A2 all-high vs all-low (6); A3 vs A2-low (6) |
| M — models | 3 pairs × 2 prompts × {A1, A3} |
| P — prompts | 3 models × {A1, A3} |
| E — conventional | A1 and A3 vs IC and LT. Descriptive: different mechanisms, no "accuracy" claim |
| A — legacy | A0 vs A1 (6), kept for continuity with v1 |

- **Relabeled contrast:** v1's "role-only vs context" becomes **A1 vs A3**, reported as a *combined template + context* contrast and **not** interpreted as a relevance effect.
- **Shapley:**
  - Exact over 2⁴ coalitions; value = mean reach.
  - Monte Carlo SE through the crossed bootstrap.
  - Efficiency check: the four Shapley values must sum to v(full) − v(∅).
  - Reported per stratum, with smoothed-policy and mean-matched-reference sensitivity analyses. Roles with structural zero RESHARE (Mistral non-sharers) receive exactly 0 under the primary reference, which is reported as such.
- **Stage 1 reporting additions** (new analysis files; raw data and exports untouched):
  - post-cluster-robust intervals for every policy cell;
  - RESHARE-specific high−low effects with Holm correction.

## 8. Claims policy

**Supportable:**
- Internal counterfactual statements, for example: "Under these synthetic networks and Stage 1 policies, model X yields larger simulated reach than Y, mediated by mean RESHARE propensity, and placement Z changes this by Δ."

**Not supportable:**
- human realism;
- predictive accuracy;
- superiority over IC, LT, or Pinheiro & Vasconcelos;
- causal effects of relevance beyond high-vs-low within the contextual template.

**Citations:** IC is attributed to Goldenberg, Libai & Muller (2001), LT to Granovetter (1978), and both as formalized by Kempe, Kleinberg & Tardos (2003).

## 9. Implementation plan after approval

Small steps, each with offline tests, run after every step. Each step lands as one Git commit.

1. **Streams:** tuple-hash stream derivation and per-node and per-edge uniforms. Test: no collisions; arm-independence of uniforms.
2. **Networks v2:** undirected ER, WS, and BA, plus directed ER for sensitivity. Tests: mean degree, reciprocity, no duplicates or self-loops, BA not a DAG, largest-component recording.
3. **Agents:** balanced random roles, interests, per-agent relevance, and the three placements. Tests: exact role counts, relevance prevalence 1/8, placement invariants.
4. **Mechanisms:** common-random-number LLM sampling; synchronous LT with per-draw thresholds; unified `rounds`; IC/LT action accounting. Tests: monotone coupling, LT invariance to node relabeling (rounds and depth), the §1 equivalence check as a regression test.
5. **Policy bootstrap:** reads `decisions.csv` only. Tests: b = 0 equals the exported policies exactly; Stage 1 checksums unchanged.
6. **Arm enumeration v2 and `config/stage2/main_protocol_v2.yaml`.** Tests: 39 arms, the run count matches §6, and the v1 YAML is preserved.
7. **Runner:** streaming append with fsync, unique run keys, resume and deduplication, and an interruption test using a real killed subprocess. Plan-only by default; the full run needs an explicit flag **and your separate authorization**.
8. **Shapley module.** Tests: efficiency, symmetry (identical roles get identical values), the null role gets 0.
9. **Analysis script:** crossed bootstrap and Holm correction, tested on synthetic data with known effects.
10. **Tier-1 Q1 fixes** (strict `>`, windowed stopping, no direction fallback, exposure recording): separate commit, outside the primary matrix.

v1 code paths stay in Git history. v1 result files (`results/stage2_integration`, `results/stage2_smoke`) are not overwritten; v2 writes only under `results/stage2_v2/`.

---

## Amendment A — investigator safeguards S1–S5 (approved 2026-11-27, during implementation)

Status: D1–D8 approved by the investigator. The safeguards below override the corresponding text above wherever they differ. Machine-readable form: `config/stage2/main_protocol_v2.yaml`.

**A1 — IC calibration (S1; replaces D5's primary value).**
- **Why p = P(RESHARE) is not an equivalence.** In a policy arm, a node decides once, at first exposure. In IC, a node with j active in-neighbours is activated with probability 1 − (1 − p)^j, so it gets repeated chances.
- **Primary IC:** *reach-matched*. p* is fitted per topology × size by bisection so that IC mean reach equals the pooled homogeneous arm's mean reach under the plug-in policy. The fit uses held-out calibration graphs (realizations 1000–1019, 5 replicates). Monotonicity in p holds run by run because the arc uniforms are shared (common random numbers).
- **Sensitivity arms:** rate-matched p = 0.2182 and the grid {0.02, 0.05, 0.10, 0.30}.
- **Reported:** the calibration gap (achieved minus target reach) and the reach under rate matching.
- **Claim limit:** IC-vs-LLM contrasts compare mechanisms at equal average spreading power; they are not an equivalence claim.
- **LT:** not calibrated (D6 unchanged); its sensitivity grid is retained.

**A2 — Policy uncertainty (S2; replaces the 20-draw crossed design in D4, §5, §7).**
- **Graph layer:** draw 0 (plug-in raw policies); all 120 graphs × 10 CRN replicates × all 8 topics. This gives the point estimate and a graph-cluster bootstrap, conditional on the policies. Its 10 replicates restore v1's 10 repetitions.
- **Policy layer:** 1,000 post-cluster bootstrap draws on a fixed panel of 5 graphs per topology × size (30 graphs), at replicate 0.
  - Node uniforms, arc uniforms and thresholds are keyed by (graph, replicate) only, so the panel runs share all random numbers with graph-layer replicate 0.
  - The policy deviation δ_b = mean over the panel of [D(g, 0, b) − D(g, 0, 0)] therefore isolates Stage 1 sampling variability.
  - IC and LT do not depend on the policies, so their δ_b ≡ 0 and they are not rerun.
- **Combined interval:** percentiles of θ̂ + (graph-bootstrap deviation) + δ_b, with b drawn uniformly from 1–1000. Graph-only, policy-only and combined SEs are all reported.
- **Approximations (stated):**
  - The two components are assumed additive.
  - δ_b is estimated on 5 panel graphs per stratum.
  - With only 10 Stage 1 post clusters, the percentile bootstrap under-covers no matter how many draws are used. Intervals are labelled approximate.
- **Monte Carlo stability check:** intervals are recomputed from the first 500 draws and the difference is reported.

**A3 — Safety limit (S3; replaces D8).** `max_rounds = 200` is a hard limit. This is well above the largest depth observed in probes (34). A run is flagged `truncated` when propagation was still possible at the limit. Truncated counts are reported per stratum and arm, and no run is dropped.

**A4 — LT thresholds (S4).** Thresholds are drawn once per (graph, replicate) before the simulation and passed as an immutable sequence. They are fixed within each simulation and differ across replicates. A test asserts that they are unchanged after a run.

**A5 — Programmatic verification (S5).** `stage2v2.arms.verify_plan` recomputes every count from the configuration and the cell enumeration, and refuses to run if any differs from `expected_counts` in the YAML.

| Quantity | Count |
|---|---|
| Primary arms | 39 |
| Graph-layer runs per (graph, replicate) | 213 |
| Graph-layer runs | 255,600 |
| Policy-layer runs per (panel graph, draw) | 85 |
| Policy-layer runs | 2,550,000 |
| Shapley graph layer (540 runs per unit) | 648,000 |
| Shapley policy layer (200 draws) | 3,240,000 |

**A6 — Self-contained Shapley stage.** The full coalition is rerun inside the Shapley stage (15 simulated coalitions instead of 14), so no cross-stage joins are needed. The empty coalition is deterministic (seeds plus their out-neighbours) and is written once per graph.
- Per-agent topics: one per (graph, replicate) in the graph layer. The policy layer reuses the replicate-0 topic, so every bootstrap draw has a draw-0 reference at the same topic.

---

## Amendment B — sensitivity scenarios and noise-corrected uncertainty (2026-11-27)

Requested by the investigator before launch. None of the items below were chosen by comparing outcomes.

**B1 — Sensitivity scenarios.**
- **Location:** each scenario writes only to `results/stage2_v2/sensitivity/<name>/` and analyzes into `…/<name>/analysis/`. Run keys carry the scenario name. None of these results is pooled with primary results.
- **Shared randomness:** apart from directed ER, scenarios reuse the primary graphs and common random numbers, so sensitivity − primary differences are paired.

| Scenario | Change from primary | Runs |
|---|---|---|
| smoothed_policies | Jeffreys policies for all policy-dependent arms | 253,200 |
| ic_grid | IC p ∈ {0.02, 0.05, 0.10, 0.2182, 0.30}, independently specified | 6,000 |
| lt_grid | LT U[0.2,0.5], plus fixed 0.20/0.35/0.50 (deterministic, so one replicate) | 1,560 |
| interests_2, interests_4 | 2 or 4 interests per agent; per-agent and matched arms | 180,000 each |
| seed_fraction_0.01, _0.05 | 1% or 5% seeds; all 39 arms; IC keeps the primary p* | 255,600 each |
| directed_er | directed ER, all 39 arms; IC with its own held-out calibration | 85,200 |
| shapley_mean_matched | mean-matched Shapley reference; empty coalition simulated (16 coalitions) | 691,200 |
| bootstrap_topic_clusters | policy layer with the 8-topic cluster bootstrap | 2,550,000 |

- **Sensitivity total: 4,458,360 runs.** Primary + Shapley: 6,693,600.

**B2 — No double counting of simulation noise (replaces the A2 combination step).**
- **What already carries the noise:** the graph-cluster bootstrap of the graph-layer estimator includes simulation noise once.
- **What contaminates the policy layer:** each panel deviation d[g, b] = μ_b + e[g, b] adds, beyond the policy effect μ_b, residual simulation noise and graph × policy interaction. Both are independent across panel graphs given b.
- **Correction:** Var(μ) is estimated as max(0, Var_b(δ_b) − mean_b(s_b²)/G_p), the random-effects ANOVA (method-of-moments) estimator. The deviations are shrunk by k = √(Var(μ)/Var_b(δ_b)) before combination.
- **Reported:** uncorrected (conservative) intervals and the noise fraction, alongside the corrected ones.

**B3 — Pooled arm definition.** The pooled arm is the unweighted mean of cell probabilities. For raw policies this equals the count-pooled 3142/14400 exactly, because every cell has n = 200. The same definition then also applies to smoothed and topic-cluster policies.

---

## Amendment C — three replicates per policy-panel graph (investigator decision R1-b, 2026-11-27)

**C1 — Design.** Every policy-panel layer runs three CRN replicates, r ∈ {0, 1, 2}, per panel graph and bootstrap draw. This covers the primary policy layer, the `bootstrap_topic_clusters` sensitivity, and the Shapley policy layer.
- **Previous design:** replicate 0 only.
- **Pairing within a replicate:** replicate r uses the node uniforms, arc uniforms and thresholds keyed by (graph, r). These are the same random numbers as graph-layer replicate r at draw 0, so every policy-layer run has an exactly paired draw-0 reference, at the same topic for per-agent arms.
- **Independence across replicates:** different replicates use different streams.
- **Pairing across policies:** within a replicate, all arms and draws share the random numbers (common random numbers).
- **Enforced invariant:** policy replicates must be a subset of the graph-layer replicates (Shapley: of the Shapley graph-layer replicates). `verify_all` refuses to run otherwise.
- **Scope note:** the cost quoted with option R1-b (+5.1M runs) covered the primary policy layer only. The amendment is applied to all three policy-panel layers so that noise handling is identical and comparable across them. Restricting it to the primary layer would be a one-line change to `shapley.policy_layer_replicates` and an override for the topic-cluster scenario.

**C2 — Run counts (enumerated and verified).**

| Layer | Before | After |
|---|---|---|
| primary/policy | 2,550,000 | 7,650,000 |
| shapley/policy | 3,240,000 | 9,720,000 |
| bootstrap_topic_clusters/policy | 2,550,000 | 7,650,000 |
| **Primary + Shapley total** | 6,693,600 | **18,273,600** |
| **Sensitivity total** | 4,458,360 | **9,558,360** |
| **All** | 11,151,960 | **27,831,960** |

**C3 — Uncertainty reporting.** Deviations are averaged over replicates before the variance-components correction (Amendment B2). The between-graph variance of replicate means estimates σ²_γ + σ²_ε/R. The within-(graph, draw) variance over replicates, σ²_ε, is reported separately. Every contrast reports three intervals:

| Interval | Policy variance used | Interpretation |
|---|---|---|
| corrected | method-of-moments point estimate of Var(μ) | best estimate; assumes the additive variance-components model |
| corrected_upper | 95% upper bound of Var(μ) from a bootstrap over draws of the estimator | guards against a boundary estimate of 0 being read as "no policy uncertainty" |
| conservative (uncorrected) | none removed | counts residual noise and panel interaction twice; wider than necessary |

**A zero corrected policy variance is a boundary estimate, not evidence of zero uncertainty.** It is flagged (`policy_var_at_boundary`), and the corrected_upper and conservative intervals must be reported with it.

**C4 — Correction to the variance-components estimator (supersedes the formula in B2).**
- **The flaw:** the B2 estimator subtracted mean_b(s_b²)/G_p, where s_b² is the within-draw variance across panel graphs. But d[b, g] = D(g, r, b) − D(g, r, 0) contains an offset c_g that is constant across draws for each graph: the draw-0 reference run's own noise, plus any graph-specific level. c_g inflates s_b² but cancels from Var_b(δ_b). B2 therefore over-corrected, producing spurious zero (boundary) estimates.
- **How it was found:** the bounded Amendment C diagnostic, where boundary estimates rose from 7 to 11 as noise fell, which is inconsistent with a correct estimator.
- **Corrected model:** a two-way random-effects layout, d[b, g] = μ_b + c_g + e[b, g], with Var(μ) = max(0, Var_b(δ_b) − MS_interaction/G_p).
- **Tests:** the estimator is checked on synthetic data with large graph offsets (recovers Var(μ) = 4.0 where B2 went negative) and on pure noise.
- **What this fix changes:** no simulation output, only the analysis.
