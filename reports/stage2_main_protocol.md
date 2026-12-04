# Stage 2 Main Experimental Protocol — Preregistration Proposal

**Version:** 1.0.0
**Status:** Proposed; not launched
**Audit date:** 2026-11-27
**Machine-readable companion:** `config/stage2/main_protocol.yaml`

## 1. Scope and launch rule

This document preregisters the main offline simulation design. It does not authorize execution. No paid LLM/API call is permitted. Stage 1 decisions and exported policies are frozen inputs.

The objective is to determine whether and how role-only, context-aware, model, and prompt conditions alter information diffusion under controlled networks. This design is not an inference of real-world predictive accuracy because no real diffusion ground truth is used.

## 2. Primary network design

### Sizes

Use 200 and 1,000 nodes. The 200-node condition detects short-scale effects and is computationally cheap enough for repeated uncertainty estimation. The 1,000-node condition tests aggregation behavior and large-component effects. Larger networks are excluded from the primary design because they would multiply run time without an identified primary inference need.

### Topologies

Use three directed synthetic graph families:

1. Erdős–Rényi (ER): mean out-degree 6.
2. Watts–Strogatz (WS): nearest-neighbor parameter `k=6` and rewiring probability `0.10`, with bidirectional initial edges interpreted as directed edges.
3. Barabási–Albert (BA): `m=3` preferential attachment edges per new node, retained as outgoing/incoming directed edges.

These parameters are fixed before outcome inspection. Directed ER uses independent probability

`p = mean_degree / (N - 1)`.

WS uses a directed ring lattice with `k=6` directed successors plus reverse directions from the undirected lattice. BA uses `m=3` directed attachments. The exact construction functions must be versioned and tests must verify that each graph is directed, connected where designed, and has no self-loops.

### Independent realizations and repetitions

Use 20 independently generated graph realizations per topology × size and 10 independent diffusion repetitions per realization, post, and arm. This gives 200 paired diffusion repetitions per graph-topology-size-post category. The design is intended to separate graph variability from repeated stochastic draws.

## 3. Seeds and posts

### Seeds

Primary seed fraction is 2% of nodes, rounded up, with a minimum of 3 nodes. Select 50% of seeds by descending degree and 50% uniformly from the remaining nodes, with the remaining seeds chosen uniformly if either stratum is exhausted. Degree is graph out-degree. The ordered seed set is sorted by node ID for reproducible execution.

A single seed set is frozen per realization and reused across all posts, arms, repetitions, and sensitivity checks. Sensitivity seed fractions are 1%, 2%, and 5% and use the same procedure; they are not primary outcomes.

### Posts

Use all 10 existing Stage 1 posts and the matched profile/post definitions. Context-aware relevance is high when the profile focal interest equals the post topic and low for the configured replacement interest. The two relevance conditions are separate context-aware arms.

## 4. Behavioral policy matrix

The primary homogeneous arm uses the pooled raw Stage 1 frequencies:

- IGNORE = 4591 / 14400
- ENGAGE = 6667 / 14400
- RESHARE = 3142 / 14400

Raw empirical probabilities are primary. Smoothed probabilities are excluded from the primary launch and appear only in one sensitivity grid.

### Arm definitions

1. Homogeneous: one fixed pooled multinomial for every agent.
2. Role-only LLM policy: for each model × prompt pair, every node uses baseline probabilities by its role.
3. Context-aware LLM policy: for each model × prompt × relevance condition, every node uses high or low probabilities by role.
4. Conventional IC: equal edge probability `p=0.05` in the primary run.
5. Conventional LT: node thresholds fixed independently by uniform distribution over `[0.20,0.50]`; equal incoming-edge weights.

The role-only arm has 3 models × 2 prompts = 6 variants. The context-aware arm has 3 models × 2 prompts × 2 relevance conditions = 12 variants. Together with homogeneous, IC, and LT, the primary comparison has 21 arm variants.

## 5. Primary run-count estimate

Let:

- 3 topologies
- 2 sizes
- 20 realizations
- 10 repetitions
- 10 posts
- 21 primary arm variants

Then:

`3 × 2 × 20 × 10 × 10 × 21 = 252,000`

cascade simulations.

There are also 120 network seeds/realizations before arm expansion:

`3 × 2 × 20 = 120`

One graph is generated once per realization and reused across all repetitions, posts, and arms.

This primary design is feasible for offline execution: it is 252,000 small simulations, not an API experiment. With 200–1,000 nodes and synchronous rounds bounded at 50, an estimated Python runtime range is 2–8 hours on a modern workstation, excluding debugging and statistical output. The upper bound is likely sufficient for scheduling. No network or paid LLM call occurs during execution.

Sensitivity runs are separately capped at:

- homogeneous role-stratified baseline: 4 variants × 120 graph realizations × 10 posts × 10 repetitions = 48,000;
- smoothed policy sensitivity: 18 model/prompt/context variants × 120 × 10 × 10 = 216,000;
- IC sensitivity at 0.02/0.05/0.10: 3 × 120 × 10 × 10 = 36,000;
- LT sensitivity: 3 fixed thresholds + uniform-range condition = 4 × 120 × 10 × 10 = 48,000;
- seed-fraction sensitivity 1%/2%/5%: 3 × 21 arm variants × 120 × 10 × 10 = 720,000.

Sensitivity totals can be run only after primary analysis. The seed-fraction sensitivity is the largest and can be deferred or run for selected topologies/sizes.

## 6. Primary comparisons

A. Homogeneous pooled empirical baseline versus 6 role-only model/prompt variants.

B. Role-only versus context-aware policies, paired by model × prompt × post × graph × repetition. Context high and low are analyzed separately and also pooled as a preregistered sensitivity comparison.

C. Llama versus Ministral versus Qwen, paired within prompt, relevance, post, graph, and repetition. Primary contrasts: all 3 pairwise model differences.

D. Concise versus detailed prompting, paired within model, relevance, post, graph, and repetition.

E. LLM policies versus conventional IC and LT, paired within graph realization, seed set, post-indexed scenario, and repetition. IC/LT edge/threshold mechanisms are not presented as equivalent numerical tuning.

## 7. Stopping and update semantics

A synchronous run stops at the first of:

- no newly propagating node;
- 50 completed rounds;
- no unprocessed exposed nodes.

Seeds are exposed and propagating at round zero with depth zero. IGNORED/ENGAGED nodes become exposed but do not propagate. Only RESHARE creates outgoing exposures in the LLM policy arms.

IC exposes each target of an edge attempt, records a failed attempt as non-activated, and activates on the edge success. LT exposes nodes with at least one active incoming neighbor and activates when the active incoming fraction reaches the threshold.

## 8. Fair comparison rules

Within each comparison cell:

- one archived graph realization;
- one ordered seed-node set;
- one role assignment generated once per graph;
- one post and relevance condition;
- one repetition index;
- one maximum round count;
- separate but deterministic arm-specific random streams.

The network, seed set, agent assignment, post, and repetition seed are constructed before arm execution. Each arm receives a model-independent random stream namespace derived from a fixed seed schedule. This is common randomness where meaningful, not an assumption that equal random draws imply equal mechanisms.

## 9. Baseline calibration

The primary homogeneous baseline is pooled raw Stage 1 data, not a fitted or outcome-selected distribution. Its three probabilities sum to 1 and are derived from 4591 IGNORE, 6667 ENGAGE, and 3142 RESHARE decisions.

Prespecified homogeneous sensitivity:

- role-pooled: each role × all model/prompt/post decisions;
- model-stratified pooled by role;
- Wilson interval edge grids are uncertainty sensitivity, not outcome-selected calibrations.

IC primary `p=0.05`. Prespecified sensitivity `p ∈ {0.02,0.05,0.10}`. LT primary uniform threshold `U[0.20,0.50]`; sensitivity fixed thresholds `0.20`, `0.35`, `0.50` plus the uniform case.

No parameter is chosen to maximize an observed LLM-IC/LT difference.

## 10. Outcomes and inference

### Primary outcome

Cascade reach is the unique exposed-node count, including seeds.

### Secondary outcomes

- cascade size / unique active or propagating nodes, including seeds;
- new resharing or activation events excluding seeds;
- maximum cascade depth;
- mean propagation depth;
- rounds to stopping;
- diffusion variability across graph realizations and repetitions.

### Paired effect estimates

Report paired differences rather than independent-arm averages:

`effect = metric(arm A) - metric(arm B)`

For each contrast, report the sample mean paired difference, paired standard deviation, median paired difference, and bootstrap 95% percentile confidence interval.

Uncertainty must be hierarchical: graph realization is the cluster, repetition is nested within realization, and post is clustered across the same post index. Use cluster bootstrap resampling of graph realizations, retaining all repetitions and posts within each selected realization. A post-clustered paired permutation/bootstrap check is a sensitivity analysis.

For bounded ratios or count outcomes, report both mean differences and ratios with 95% intervals where the denominator is positive. Avoid ratio claims for sparse zero cascades.

### Multiplicity

Primary model, prompt, and context contrasts receive Holm or Benjamini–Hochberg false-discovery control across the prespecified family. Role attribution and exploratory subgroup results are secondary. No post-hoc contrast selection is converted into confirmatory inference.

### Zero-frequency policies

Empirical action probabilities containing zero counts remain exactly zero in the primary raw analysis. Zero counts are reported with observation counts and Wilson intervals. Smoothed policies are sensitivity-only. Missing/invalid Stage 1 policies invalidate the relevant arm and stop the run before execution rather than silently substituting another policy.

## 11. Q1 and conventional model relationship

The preferred methodological reference is *Heterogeneous update processes shape information cascades in social networks* (Scientific Reports, 2025). Q1 describes populations mixing eager/simple spreaders and threshold/complex spreaders and examines placement and threshold effects.

Implemented relationships:

- **Direct reproduction:** none of the Q1 paper's full spreading model, placement rule, threshold equation, network construction, or cascade process is directly reproduced as a complete system.
- **Adapted mechanism:** the LT arm is a conventional threshold diffusion adaptation that captures one broad property of threshold-based spreaders.
- **Conventional comparator:** IC is an independent edge-transmission comparator and LT is a conventional threshold comparator. Neither is labeled a Q1 reproduction.
- **Original contribution:** role-only and context-aware arms use frozen raw Stage 1 empirical action distributions in an explicitly new network exposure process.

A valid paper-to-paper comparison would require implementing Q1's exact graph ensembles, state variables, update equations, placement designs, and stopping conventions from the full methods. Until those are available and verified, any Q1 comparison must remain methodological context rather than a quantitative reproduction or claimed advantage.

RoleSimLLM remains related work only.

## 12. Statistical software and reproducibility

The execution configuration must persist:

- protocol version and SHA-256 configuration hash;
- graph seed and graph realization ID;
- seed-node set;
- role assignment;
- post and relevance condition;
- arm and arm parameter;
- repetition and draw-stream seed;
- complete action counts or scalar results;
- engine commit/version.

No output may overwrite Stage 1 data or policy exports.

## 13. Launch-readiness checklist

- [ ] Protocol YAML validated and hash recorded.
- [ ] ER, WS, and BA generators implemented and unit tested.
- [ ] Graph invariants and directedness tests pass.
- [ ] Seed procedure and role assignment are reproducible and archived.
- [ ] Policy lookup includes all model × role × prompt × condition keys.
- [ ] Raw policy source is enforced as primary.
- [ ] IC exposure accounting is checked for failed and successful edges.
- [ ] LT exposure accounting is checked for threshold-failing nodes.
- [ ] Paired comparison output includes graph and repetition identifiers.
- [ ] Bootstrap or permutation hierarchy is preregistered.
- [ ] Multiplicity family is fixed.
- [ ] No paid API credentials are used or needed.
- [ ] Main launch command requires explicit authorization and reports the estimated run count before execution.
