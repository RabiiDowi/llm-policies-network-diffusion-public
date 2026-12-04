"""Explicitly labeled adaptation of the heterogeneous update processes of
Pinheiro & Vasconcelos (2025), Sci. Rep. 15:13999, doi:10.1038/s41598-025-97809-3.

Not a reproduction: the paper's graph ensembles (undirected ER/exponential/SF with
(dis)assortative rewiring), single-random-seed schedule, and parameter sweeps are not
reproduced here.

Rules (audit H7 corrections, 2026-11-27):
  * Simple Spreaders (SS): an inactive SS samples one uniformly random influencing
    neighbour and copies its state (activates iff that neighbour is active).
  * Threshold-based Spreaders (TBS): activate iff the active fraction of influencing
    neighbours is strictly ABOVE theta (paper: "above"); theta = 0 therefore requires at
    least one active neighbour and never activates a node spontaneously.
  * Influencing neighbours are in-neighbours only. Nodes without in-neighbours cannot be
    influenced (the v1 fallback to out-neighbours mixed edge directions and is removed).
  * Asynchronous updating in random-order sweeps; activation is permanent.
  * Stopping: the process stops when the state is absorbing, i.e. no inactive node can
    activate (no inactive SS has an active neighbour and no inactive TBS exceeds theta).
    This replaces the v1 rule that stopped after one sweep without activation, which
    terminated stochastic SS dynamics prematurely. `max_rounds` is a safety limit only;
    hitting it is reported as truncation when `report_truncation=True`.
  * Exposure: a node is exposed when it has at least one active influencing neighbour,
    so reach counts exposed-but-inactive nodes as in the other mechanisms.

Placement modes: "random"; "threshold_proportional_to_degree" (TBS sampled without
replacement with probability proportional to total degree, the paper's preferential
placement); and the rank-based adaptations "threshold_prefer_high_degree" /
"simple_prefer_high_degree" (deterministic top-k by degree, not in the paper).
"""

from stage2_diffusion import expose, summarize


def _total_degree(adjacency, incoming, node):
    return len(adjacency[node]) + len(incoming[node])


def _place_simple(ordered, adjacency, incoming, simple_fraction, threshold_preference, rng):
    simple_count = int(simple_fraction * len(ordered))
    if threshold_preference == "random":
        shuffled = list(ordered)
        rng.shuffle(shuffled)
        return set(shuffled[:simple_count])
    if threshold_preference == "threshold_prefer_high_degree":
        ranked = sorted(ordered, key=lambda node: -_total_degree(adjacency, incoming, node))
        return set(ranked[len(ordered) - simple_count:])
    if threshold_preference == "simple_prefer_high_degree":
        ranked = sorted(ordered, key=lambda node: -_total_degree(adjacency, incoming, node))
        return set(ranked[:simple_count])
    if threshold_preference == "threshold_proportional_to_degree":
        remaining = list(ordered)
        threshold_nodes = set()
        for _ in range(len(ordered) - simple_count):
            weights = [_total_degree(adjacency, incoming, node) + 1e-12 for node in remaining]
            draw = rng.random() * sum(weights)
            for index, weight in enumerate(weights):
                draw -= weight
                if draw < 0:
                    break
            threshold_nodes.add(remaining.pop(index))
        return set(ordered) - threshold_nodes
    raise ValueError("Unknown threshold_preference")


def run_q1_heterogeneous_adaptation(adjacency, agents, seeds, rng,
                                    simple_fraction=0.50, threshold=0.50,
                                    threshold_preference="random", max_rounds=100000,
                                    report_truncation=False):
    incoming = {node: set() for node in agents}
    for source, targets in adjacency.items():
        for target in targets:
            incoming[target].add(source)
    incoming = {node: sorted(sources) for node, sources in incoming.items()}

    for seed in seeds:
        expose(agents, seed, 0, 0)
        agents[seed].reshared = True
        agents[seed].propagation_depth = 0
    for seed in seeds:
        for target in sorted(adjacency[seed]):
            expose(agents, target, 0, 1)

    simple_ids = _place_simple(list(agents), adjacency, incoming, simple_fraction,
                               threshold_preference, rng)

    def active_fraction(node):
        neighbors = incoming[node]
        return sum(agents[n].reshared for n in neighbors) / len(neighbors)

    def can_activate(node):
        if not incoming[node]:
            return False
        if node in simple_ids:
            return any(agents[n].reshared for n in incoming[node])
        return active_fraction(node) > threshold

    resharing_count = 0
    action_counts = {"IGNORE": 0, "ENGAGE": 0, "RESHARE": 0}
    inactive = set(agents) - set(seeds)
    round_number = 0
    truncated = False

    while inactive and any(can_activate(node) for node in inactive):
        if round_number >= max_rounds:
            truncated = True
            break
        round_number += 1
        order = sorted(inactive)
        rng.shuffle(order)
        newly_active = set()
        for node in order:
            neighbors = incoming[node]
            if not neighbors:
                continue
            if node in simple_ids:
                activate = agents[rng.choice(neighbors)].reshared
            else:
                activate = active_fraction(node) > threshold
            if activate:
                depth = min((agents[n].propagation_depth or 0) + 1
                            for n in neighbors if agents[n].reshared)
                expose(agents, node, round_number, depth)
                agents[node].reshared = True
                agents[node].propagation_depth = depth
                for target in sorted(adjacency[node]):
                    expose(agents, target, round_number, depth + 1)
                newly_active.add(node)
                resharing_count += 1
                action_counts["RESHARE"] += 1
        inactive -= newly_active

    result = summarize(agents, resharing_count, action_counts, max_rounds, round_number)
    return (result, truncated) if report_truncation else result
