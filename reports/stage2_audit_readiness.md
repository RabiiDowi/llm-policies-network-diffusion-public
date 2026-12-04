# Stage 2 Audit Readiness Report

**Date:** 2026-11-27
**Status:** Implementation complete for offline review; full experiment not launched.

## Matrix audit result

The audited primary matrix contains 21 variants:

| Variant IDs | Family | Count |
|---|---|---:|
| 1 | Homogeneous pooled empirical baseline | 1 |
| 2–7 | Role-only LLM: llama/ministral/qwen × concise/detailed | 6 |
| 8–19 | Context-aware LLM: llama/ministral/qwen × concise/detailed × high/low | 12 |
| 20 | Independent Cascade, p=0.05 | 1 |
| 21 | Linear Threshold, uniform threshold 0.20–0.50 | 1 |

No duplicate condition or omitted model/prompt/relevance combination was found. Context-aware relevance remains high or low according to the Stage 1 profile/post pairing.

The run count is:

`3 topologies × 2 sizes × 20 graph realizations × 10 repetitions × 10 posts × 21 variants = 252,000`.

The previous 240,000 estimate and the old 20-arm statement are superseded.

## Network implementation

Implemented directed generators:

- Erdős–Rényi: independent directed edge probability `mean_out_degree/(N-1)`, with mean out-degree 6.
- Watts–Strogatz: directed ring lattice of even degree 6, rewiring probability 0.10, with reverse directions produced as outgoing edges.
- Barabási–Albert: start from one node; add `m=3` directed preferential-attachment edges per node.

Each generator disallows self-loops. Graph connectivity is not assumed or enforced: ER, WS, and BA preserve the original topology-generation process and may contain disconnected components. Tests verify reproducibility, node-key integrity, and no self-loops.

## Q1 relationship

Available Q1 text establishes:

- inactive Simple Spreaders copy a random neighbor;
- inactive Threshold-based Spreaders activate if the fraction of active neighbors is at or above a threshold;
- updates are asynchronous/randomly ordered;
- active nodes can spread/influence peers;
- seed placement, threshold distribution, and network construction are reported by parameter sweeps.

A separately labeled adaptation is implemented in `src/stage2_q1_adaptation.py`. It includes:

- random placement of simple/threshold learning profiles;
- simple-spreader random-neighbor copying;
- threshold-fraction activation;
- optional threshold-prefer-high-degree and simple-prefer-high-degree placement;
- random asynchronous update order.

It is not a reproduction. Missing or not independently implemented in the adapter are the complete original network ensembles, original placement algorithms, exact threshold sweep, original seed schedule, stopping process, and output calibration. It should not be reported numerically as Q1-reproduced.

## Fair comparison and runner state

The runner architecture preserves graph and seed objects within each paired cell and provides deterministic variant enumeration, seed selection, policy lookup, checkpoint utilities, and plan-gating. Full execution remains intentionally blocked. `run_stage2_main.py --plan-only` reports hashes and 252,000 run count without running simulations.

## Metrics

All arms distinguish:

- reach/exposed count;
- cascade size/propagating count;
- new propagation events excluding seeds;
- propagation depth;
- synchronous rounds.

IC failed edge attempts count as exposure but not activation. LT threshold-failing nodes count as exposed after active-neighbor exposure.

## Validation

Before this audit handoff:

- 17 Stage 2 tests passed;
- ER, WS, and BA tests passed;
- matrix tests passed for 21 unique variants;
- Q1 adaptation tests passed;
- no Stage 1 file was modified;
- no paid API call was made;
- no full experiment was run.

## Remaining launch blockers

1. Independent review of ER/WS/BA degree conventions and WS direction assignment.
2. Complete streaming paired-run implementation beyond the plan-only shell.
3. Finalize checkpoint schema and interruption recovery test.
4. Add 200/1000-node integration performance benchmark.
5. Add a deterministic end-to-end paired smoke test for all 21 variants.
6. Preregister graph, seed, role, repetition, and draw-stream metadata output.
7. Decide whether the Q1 adaptation is sensitivity-only or included in an expanded optional arm matrix.

## Independent-audit recommendation

The implementation is ready for an independent code and methodology review, but not for main-experiment authorization.