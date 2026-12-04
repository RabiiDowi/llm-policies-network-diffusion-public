"""IC calibration (Amendment A1, investigator safeguard S1).

Why p = P(RESHARE) is NOT an equivalence: in the policy arms a node decides once, at first
exposure, and reshares with probability q. In IC a node with j active in-neighbours is
activated with probability 1 - (1 - p)^j > p for j > 1, i.e. IC gives repeated chances.
Equal per-node/per-arc rates therefore imply equal mean offspring per active node only in
locally tree-like regions and IC spreads further wherever exposures overlap.

Primary calibration: choose p* per topology x size so that IC mean reach equals the mean
reach of the pooled homogeneous policy arm (plug-in Stage 1 policy) on HELD-OUT calibration
graphs (realization indices disjoint from the primary 0-19). With common arc uniforms, IC
reach is non-decreasing in p for every run, so the mean is monotone and bisection is valid.
The rate-matched value p = 0.2182 and a fixed grid are retained as sensitivity arms, and
the calibration gap is reported. The comparison is then between mechanisms at equal average
spreading power on the primary outcome, not a claim that the mechanisms are equivalent.
"""

import statistics

from .arms import node_probabilities
from .context import build_context
from .mechanisms import run_independent_cascade, run_policy
from .streams import edge_uniforms, node_uniforms


def _calibration_units(config, topology, size, topics):
    ic = config["comparators"]["independent_cascade"]["reach_matched"]
    for realization in ic["calibration_realizations"]:
        if realization < config["network"]["realizations_per_topology_size"]:
            raise ValueError("Calibration graphs must be disjoint from primary realizations")
        context = build_context(config, topology, size, realization, topics)
        for replicate in range(ic["calibration_replicates"]):
            yield context, replicate


def calibrate_ic(config, topology, size, topics, policy):
    max_rounds = config["execution"]["max_rounds"]
    ic = config["comparators"]["independent_cascade"]["reach_matched"]
    units = list(_calibration_units(config, topology, size, topics))
    arm = {"id": "homogeneous_pooled", "family": "homogeneous_pooled"}
    target_runs = []
    arc_draws = []
    for context, replicate in units:
        reshare, engage = node_probabilities(arm, policy, context.roles["random"], None)
        u = node_uniforms(context.key, replicate, size)
        target_runs.append(run_policy(context.graph, context.seeds, reshare, engage, u, max_rounds).reach)
        arc_draws.append(edge_uniforms(context.key, replicate, context.graph.arc_count))

    def mean_ic_reach(p):
        return statistics.mean(
            run_independent_cascade(context.graph, context.seeds, p, arcs, max_rounds).reach
            for (context, _), arcs in zip(units, arc_draws))

    target = statistics.mean(target_runs)
    low, high = 0.0, 1.0
    for _ in range(ic["bisection_iterations"]):
        middle = (low + high) / 2
        if mean_ic_reach(middle) < target:
            low = middle
        else:
            high = middle
    probability = high
    rate = config["comparators"]["independent_cascade"]["rate_matched_probability"]
    return {
        "topology": topology,
        "size": size,
        "target_arm": "homogeneous_pooled",
        "target_mean_reach": target,
        "reach_matched_probability": probability,
        "achieved_mean_reach": mean_ic_reach(probability),
        "rate_matched_probability": rate,
        "rate_matched_mean_reach": mean_ic_reach(rate),
        "calibration_runs_per_evaluation": len(units),
    }
