"""Stage 2 v2 network generators (protocol §4.1; decision D2).

Primary topologies are undirected (stored as reciprocal arcs) with mean degree ~6:
  - ER: G(n, p), p = mean_degree / (n - 1)                      (Erdos & Renyi 1959; Gilbert 1959)
  - WS: ring lattice k=6, each lattice edge rewired w.p. beta     (Watts & Strogatz 1998)
  - BA: complete seed graph on m+1 nodes, m=3 degree-proportional attachments
        per new node                                              (Barabasi & Albert 1999)
Sensitivity: directed ER with mean out-degree 6.

Graphs are returned as a Graph with CSR-ordered out-neighbor tuples, in-neighbor
tuples, and degree arrays. Generation is deterministic given the rng.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Graph:
    topology: str
    size: int
    directed: bool
    out_neighbors: tuple   # tuple of sorted tuples
    in_neighbors: tuple    # tuple of sorted tuples
    arc_offsets: tuple     # CSR offsets into the flattened out-neighbor list

    @property
    def arc_count(self):
        return self.arc_offsets[-1]

    def degree(self, node):
        """Out-degree (= degree for undirected graphs); used for seeds and placement."""
        return len(self.out_neighbors[node])

    def largest_component_size(self):
        """Largest weakly connected component."""
        seen = [False] * self.size
        best = 0
        for start in range(self.size):
            if seen[start]:
                continue
            seen[start] = True
            stack, count = [start], 0
            while stack:
                node = stack.pop()
                count += 1
                for nxt in self.out_neighbors[node] + self.in_neighbors[node]:
                    if not seen[nxt]:
                        seen[nxt] = True
                        stack.append(nxt)
            best = max(best, count)
        return best


def _freeze(topology, size, adjacency, directed):
    out_neighbors = tuple(tuple(sorted(adjacency[node])) for node in range(size))
    incoming = [[] for _ in range(size)]
    for source, targets in enumerate(out_neighbors):
        for target in targets:
            incoming[target].append(source)
    offsets = [0]
    for targets in out_neighbors:
        offsets.append(offsets[-1] + len(targets))
    graph = Graph(topology, size, directed, out_neighbors,
                  tuple(tuple(sorted(x)) for x in incoming), tuple(offsets))
    validate_graph(graph)
    return graph


def validate_graph(graph):
    for source, targets in enumerate(graph.out_neighbors):
        if len(set(targets)) != len(targets):
            raise ValueError("Duplicate arc")
        for target in targets:
            if target == source:
                raise ValueError("Self-loop")
            if not 0 <= target < graph.size:
                raise ValueError("Arc target outside graph")
            if not graph.directed and source not in graph.out_neighbors[target]:
                raise ValueError("Undirected graph is not reciprocal")
    return graph.arc_count


def erdos_renyi(size, mean_degree, rng, directed=False):
    if size < 2:
        raise ValueError("ER size must be at least 2")
    probability = mean_degree / (size - 1)
    if not 0 <= probability <= 1:
        raise ValueError("mean_degree incompatible with size")
    adjacency = [set() for _ in range(size)]
    if directed:
        for source in range(size):
            for target in range(size):
                if source != target and rng.random() < probability:
                    adjacency[source].add(target)
    else:
        for source in range(size):
            for target in range(source + 1, size):
                if rng.random() < probability:
                    adjacency[source].add(target)
                    adjacency[target].add(source)
    return _freeze("er_directed" if directed else "er", size, adjacency, directed)


def watts_strogatz(size, degree, beta, rng):
    if degree % 2 or not 2 <= degree < size:
        raise ValueError("WS degree must be even and in [2, size)")
    if not 0 <= beta <= 1:
        raise ValueError("beta must be in [0, 1]")
    half = degree // 2
    adjacency = [set() for _ in range(size)]
    for node in range(size):
        for offset in range(1, half + 1):
            target = (node + offset) % size
            adjacency[node].add(target)
            adjacency[target].add(node)
    # Watts & Strogatz (1998): visit lattice edges (i, i+j) offset-major; with probability
    # beta move the far endpoint to a uniform node that is neither i nor a current neighbor.
    for offset in range(1, half + 1):
        for node in range(size):
            target = (node + offset) % size
            if target not in adjacency[node] or rng.random() >= beta:
                continue
            candidates = [c for c in range(size) if c != node and c not in adjacency[node]]
            if not candidates:
                continue
            new_target = rng.choice(candidates)
            adjacency[node].discard(target)
            adjacency[target].discard(node)
            adjacency[node].add(new_target)
            adjacency[new_target].add(node)
    return _freeze("ws", size, adjacency, False)


def barabasi_albert(size, attachments, rng):
    m = attachments
    if m < 1 or size <= m:
        raise ValueError("BA requires 1 <= m < size")
    adjacency = [set() for _ in range(size)]
    core = m + 1
    endpoints = []  # each node appears once per incident edge: degree-proportional sampling
    for a in range(core):
        for b in range(a + 1, core):
            adjacency[a].add(b)
            adjacency[b].add(a)
            endpoints.extend((a, b))
    for new in range(core, size):
        chosen = set()
        while len(chosen) < m:
            chosen.add(endpoints[int(rng.random() * len(endpoints))])
        for old in sorted(chosen):
            adjacency[new].add(old)
            adjacency[old].add(new)
            endpoints.extend((new, old))
    return _freeze("ba", size, adjacency, False)


def generate(topology, size, rng, parameters):
    if topology == "er":
        return erdos_renyi(size, parameters["mean_degree"], rng)
    if topology == "ws":
        return watts_strogatz(size, parameters["degree"], parameters["rewiring_probability"], rng)
    if topology == "ba":
        return barabasi_albert(size, parameters["attachments"], rng)
    if topology == "er_directed":
        return erdos_renyi(size, parameters["mean_out_degree"], rng, directed=True)
    raise ValueError(f"Unknown topology: {topology}")
