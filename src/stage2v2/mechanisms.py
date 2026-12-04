"""Diffusion mechanisms for Stage 2 v2 (protocol §4.4; amendments S3, S4).

Shared conventions for every mechanism:
  * Seeds are exposed and propagating at round 0 with depth 0.
  * Synchronous rounds t = 1, 2, ...; a node's depth is the round in which it became
    propagating (seeds 0).
  * reach        = unique exposed nodes including seeds.
  * cascade_size = unique propagating/active nodes including seeds.
  * new_propagation_events = cascade_size - |seeds|.
  * rounds       = index of the last round in which >= 1 node was newly exposed (0 if none).
  * max_rounds is a hard safety limit; `truncated` is True when propagation was still
    possible at the limit. Truncated runs are counted and reported, never dropped.

LLM/homogeneous policy arms use common random numbers: node i reshares iff
u_i < P_i(RESHARE), engages iff P_i(RESHARE) <= u_i < P_i(RESHARE) + P_i(ENGAGE),
and ignores otherwise. Raising any node's P(RESHARE) can therefore only add resharers
(monotone coupling), which makes paired contrasts and Shapley coalitions comparable.
"""

from dataclasses import dataclass, asdict


@dataclass(frozen=True)
class Result:
    reach: int
    cascade_size: int
    new_propagation_events: int
    engage_count: int | None
    ignore_count: int | None
    max_depth: int
    mean_depth: float
    rounds: int
    truncated: bool

    def as_row(self):
        return asdict(self)


def _summarize(seeds, propagating_depths, exposed_count, last_exposure_round,
               truncated, engage, ignore):
    depths = list(propagating_depths.values())
    return Result(
        reach=exposed_count,
        cascade_size=len(depths),
        new_propagation_events=len(depths) - len(seeds),
        engage_count=engage,
        ignore_count=ignore,
        max_depth=max(depths) if depths else 0,
        mean_depth=sum(depths) / len(depths) if depths else 0.0,
        rounds=last_exposure_round,
        truncated=truncated,
    )


def run_policy(graph, seeds, reshare, engage, uniforms, max_rounds):
    """Single-exposure policy diffusion. `reshare`/`engage` are per-node probabilities."""
    size = graph.size
    exposed = [False] * size
    depth = {}
    for seed in seeds:
        exposed[seed] = True
        depth[seed] = 0
    exposed_count = len(seeds)
    frontier = sorted(seeds)
    engage_count = ignore_count = 0
    last = 0
    round_number = 0
    while frontier and round_number < max_rounds:
        round_number += 1
        newly_exposed = []
        for source in frontier:
            for target in graph.out_neighbors[source]:
                if not exposed[target]:
                    exposed[target] = True
                    newly_exposed.append(target)
        if not newly_exposed:
            frontier = []
            break
        last = round_number
        exposed_count += len(newly_exposed)
        next_frontier = []
        for node in newly_exposed:
            u = uniforms[node]
            if u < reshare[node]:
                depth[node] = round_number
                next_frontier.append(node)
            elif u < reshare[node] + engage[node]:
                engage_count += 1
            else:
                ignore_count += 1
        frontier = sorted(next_frontier)
    truncated = bool(frontier) and any(
        not exposed[t] for s in frontier for t in graph.out_neighbors[s])
    return _summarize(seeds, depth, exposed_count, last, truncated, engage_count, ignore_count)


def run_independent_cascade(graph, seeds, probability, arc_uniforms, max_rounds):
    """IC (Goldenberg, Libai & Muller 2001; Kempe, Kleinberg & Tardos 2003).

    Each newly active node makes exactly one attempt on each out-neighbor in the next round,
    succeeding iff the arc's pre-drawn uniform < probability. Failed attempts expose the target.
    Unlike the policy arms, a node exposed by several active neighbors gets several attempts.
    """
    size = graph.size
    exposed = [False] * size
    active = [False] * size
    depth = {}
    for seed in seeds:
        exposed[seed] = active[seed] = True
        depth[seed] = 0
    exposed_count = len(seeds)
    frontier = sorted(seeds)
    last = 0
    round_number = 0
    while frontier and round_number < max_rounds:
        round_number += 1
        newly_active = []
        any_exposure = False
        for source in frontier:
            offset = graph.arc_offsets[source]
            for index, target in enumerate(graph.out_neighbors[source]):
                if active[target]:
                    continue
                if not exposed[target]:
                    exposed[target] = True
                    exposed_count += 1
                    any_exposure = True
                if arc_uniforms[offset + index] < probability:
                    active[target] = True
                    depth[target] = round_number
                    newly_active.append(target)
        if any_exposure:
            last = round_number
        frontier = sorted(newly_active)
    truncated = bool(frontier) and any(
        not active[t] for s in frontier for t in graph.out_neighbors[s])
    return _summarize(seeds, depth, exposed_count, last, truncated, None, None)


def run_linear_threshold(graph, seeds, thresholds, max_rounds):
    """Synchronous progressive LT (Granovetter 1978; Kempe, Kleinberg & Tardos 2003).

    Equal incoming weights 1/in-degree. At round t every inactive node whose active
    in-neighbor fraction (activations up to t-1) is >= its threshold activates
    simultaneously. A node is exposed once it has >= 1 active in-neighbor.
    `thresholds` is an immutable per-node sequence fixed for the whole simulation.
    """
    thresholds = tuple(thresholds)
    size = graph.size
    exposed = [False] * size
    active = [False] * size
    active_in = [0] * size
    depth = {}
    for seed in seeds:
        exposed[seed] = active[seed] = True
        depth[seed] = 0
    exposed_count = len(seeds)
    frontier = sorted(seeds)
    last = 0
    round_number = 0
    while frontier and round_number < max_rounds:
        round_number += 1
        candidates = set()
        for source in frontier:
            for target in graph.out_neighbors[source]:
                active_in[target] += 1
                if not active[target]:
                    candidates.add(target)
        newly_exposed = [node for node in candidates if not exposed[node]]
        for node in newly_exposed:
            exposed[node] = True
        exposed_count += len(newly_exposed)
        if newly_exposed:
            last = round_number
        newly_active = sorted(
            node for node in candidates
            if active_in[node] / len(graph.in_neighbors[node]) >= thresholds[node])
        for node in newly_active:
            active[node] = True
            depth[node] = round_number
        frontier = newly_active
    truncated = bool(frontier)
    return _summarize(seeds, depth, exposed_count, last, truncated, None, None)
