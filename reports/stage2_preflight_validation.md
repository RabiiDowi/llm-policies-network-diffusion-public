# Stage 2 Preflight Validation

**Audit date:** 2026-11-27

## Decision

Main Experiment Status: **NOT READY until the remaining protocol review items are signed off**. The offline engine and smoke tests are complete, but calibration, network-realization design, and post-level paired inference still need a prespecified run.

## Metric definitions

Every arm uses the same public result fields:

- `reach` / `exposed_count`: unique nodes exposed at least once, including initial seeds.
- `cascade_size` / `propagating_count`: unique nodes in active or resharing state, including initial seeds.
- `resharing_count`: new propagation events after time zero. Initial seeds are excluded.
- `max_depth` / `mean_depth`: shortest propagation depth among propagating nodes, with seeds at depth zero.
- `rounds`: completed synchronous update rounds or stopping round.

LLM-policy arms: exposure means encountering a post from an outgoing RESHARE. IGNORE and ENGAGE remain exposed but not propagating.

IC: a directed edge target is exposed even when an edge attempt fails. Only successful target activation adds to cascade size and subsequent propagation events.

LT: a node is exposed when at least one incoming neighbor becomes active. It activates when the fraction of active incoming neighbors meets its threshold. Cascade size includes activation and initial seeds.

## Fair-comparison protocol

Within each repetition, all arms use:

- the same archived directed graph;
- the same ordered seed-node set;
- the same role assignment;
- the same network realization seed;
- the same post and relevance scenario where applicable;
- matched repetition index;
- separate deterministic arm draw streams derived from a fixed schedule;
- the same maximum round count and stopping condition.

Structural differences are not eliminated: IC uses binary edge transmission, LT uses threshold fractions, homogeneous/LLM arms use sampled action multinomials, ENGAGE is visible and non-propagating, and LT exposure is accumulated from active incoming neighbors.

## Baseline calibration

The homogeneous arm is calibrated from pooled raw Stage 1 decisions:

- IGNORE: 4591/14400 = 0.31881944444444443
- ENGAGE: 6667/14400 = 0.4629861111111111
- RESHARE: 3142/14400 = 0.21819444444444444

This pooled baseline is a smoke and primary sensitivity anchor, not a claim that a real population is homogeneous. Prespecified alternatives should include the 72 role/model/prompt marginal bins and Wilson 95% ranges for RESHARE and ENGAGE. Sensitivity results must remain labeled and separate from the primary comparison.

Conventional IC uses fixed edge probabilities and LT uses fixed or uniformly distributed thresholds. Primary and sensitivity values must be selected before examining outcomes. Suggested sensitivity families, not result-selected settings: IC 0.02, 0.05, 0.10; LT fixed thresholds 0.20, 0.35, 0.50 or the 0.20–0.50 uniform design already specified.

## Context-aware policy selection

The primary source is `policies_raw.json`. Keys are `(model, role, prompt, relevance_condition)`. Context-aware agents use baseline/high/low according to the existing Stage 1 profile/post pairing. Role-only agents use baseline for all exposures. Smoothed policies are sensitivity-only. Role assignments remain fixed for the whole run.

## Experimental protocol

Main defaults remain architecture-only:

- Network sizes: 100, 500, and 1000 nodes.
- Topologies: directed Erdős–Rényi, directed scale-free, and directed modular graphs.
- Network realizations: prespecify 100 or more only after topology parameter and sample-size review.
- Diffusion repetitions: 100 per network realization/arm/post, or another preregistered count justified by width targets.
- Initial seeds: fixed count of 10 and deterministic degree-stratified or random procedure, preregistered by topology.
- Posts: all 10 posts for policy arms; conventional arms run the same post-index and seed schedule.
- Model/prompt combinations: llama/ministral/qwen × concise/detailed.
- Roles: viewer/socializer/sharer/debater.
- Maximum rounds: 50.
- Stopping: no newly propagating node or maximum round reached.

Paired comparisons should report mean differences and bootstrap or permutation intervals over network realizations with post-cluster resampling. No parameter should be changed after inspecting cascade outcomes.

## Validation

The Stage 2 suite passed 9 tests after the fairness audit. A deterministic 20-repetition smoke test passed, exact output was reproducible, and no Stage 1 file or policy was altered. IC/LT now count exposure and activation consistently with the LLM-policy arms.

## Remaining comparability concerns

- Network topology generation parameters and degree distributions must be fixed and archived.
- Seed selection remains an architecture choice, not a validated empirical protocol.
- A fixed IC edge probability and fixed LT threshold are not numerically equivalent; results must be presented as sensitivity families.
- Post relevance is a policy-table condition, not a direct runtime LLM prompt in the offline engine.
- ENGAGE is non-propagating by design and should not be interpreted as IC activation.
- Reach, cascade size, and reshare count have different semantics; only matched comparisons should compare the same metric.

## Main launch recommendation

Do **not** launch the full experiment yet. Launch only after the topology parameters, seed procedure, calibration grid, network realization count, post repetitions, and paired statistical interval design are preregistered and signed off.
