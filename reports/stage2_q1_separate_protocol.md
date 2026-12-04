# Stage 2 — Separately Preregistered Q1 Heterogeneous-Update Adaptation

**Status:** Optional sensitivity/comparison; not part of the 21-arm primary matrix.

## Published mechanisms represented

From the open Scientific Reports article's accessible methods text:

- individuals are inactive or active;
- active nodes can propagate;
- Simple Spreaders copy a random neighbor and activate if that neighbor is active;
- Threshold-based Spreaders activate when the fraction of active neighbors is strictly above a threshold θ (corrected 2026-11-27; the paper says "above", and θ = 0 requires one active neighbor);
- the process is asynchronous, with an individual selected to update at each step;
- role placement may be random or preferentially associated with degree.

## Adaptations and omissions

Adapted in `src/stage2_q1_adaptation.py`:

- random placement of Simple versus Threshold-based agents;
- threshold-prefer-high-degree placement;
- simple-prefer-high-degree placement;
- random update order;
- one-step discrete rounds replacing the paper's exact asynchronous iteration schedule;
- stopping at the absorbing state (no inactive node can activate), replacing the v1 rule that stopped after one quiet sweep (audit H7); a safety limit reports truncation;
- in-neighbours only as influencers (the v1 fallback to out-neighbours was removed);
- degree-proportional threshold placement (`threshold_proportional_to_degree`) in addition to the rank-based adaptations;

Not reproduced:

- original network-generation parameter sweeps;
- exact original seed schedule and stopping process;
- exact threshold distributions or placement equations;
- original network assortativity/disassortativity calculations;
- paper-specific ensemble count and cascade-size calibration;
- exact Q1 numerical experimental settings.

Therefore this arm is a mechanistic sensitivity adaptation, not a numerical reproduction.

## Parameters

- Simple-spreader fraction: 0.50 primary; sensitivity 0.00, 0.25, 0.50, 0.75, 1.00.
- Threshold: 0.50 primary; sensitivity 0.00, 0.25, 0.50, 0.75, 1.00.
- Placement: random primary; sensitivity threshold-prefer-high-degree and simple-prefer-high-degree.
- Maximum rounds: 50.
- Seeds: matched 2% fraction and ordered seed set used in the primary network comparison.
- Graphs: use separately matched ER/WS/BA realizations only after the primary graph protocol is frozen.

## Comparison outcomes

Shared outcomes with the primary matrix:

- reach/exposed nodes;
- cascade size/propagating nodes;
- new activation events excluding seeds;
- maximum/mean propagation depth;
- stopping rounds.

Comparison is exploratory and paired against IC, LT, and LLM arms on exactly the same graph realization, seed set, post index, repetition, and role assignment where applicable.

## Direct-comparison suitability

The adaptation is scientifically suitable for mechanistic heterogeneity sensitivity and for demonstrating placement effects. It is not suitable for a direct paper-to-paper claim until the exact Q1 graph construction, threshold equation, seed placement, iteration schedule, and ensemble settings are independently reimplemented and matched.

## Run count

The exploratory grid should not be silently added to 252,000 primary runs.

One proposed bounded grid is:

- 3 topologies × 2 sizes × 20 realizations × 10 posts × 10 repetitions × 5 simple fractions × 5 thresholds × 3 placement modes = 300,000 Q1-adaptation runs before reducing/screening.

This grid should remain disabled by default. A smaller preregistered screening grid should reduce it to selected 200-node ER/WS/BA realizations or three representative threshold values.
