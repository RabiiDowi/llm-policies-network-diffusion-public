"""Deterministic directed network generators for Stage 2."""

import random


def weighted_choice(items, weights, rng):
    total = sum(weights)
    draw = rng.random() * total
    for item, weight in zip(items, weights):
        draw -= weight
        if draw < 0:
            return item
    return items[-1]


def generate_directed_er(size, mean_out_degree, rng):
    if size < 1:
        raise ValueError("Network size must be positive")
    if mean_out_degree < 0:
        raise ValueError("mean_out_degree must be non-negative")
    probability = mean_out_degree / (size - 1) if size > 1 else 0.0
    adjacency = {node: set() for node in range(size)}
    for source in range(size):
        for target in range(size):
            if source != target and rng.random() < probability:
                adjacency[source].add(target)
    return adjacency


def generate_directed_ws(size, degree, rewiring_probability, rng):
    if size < 3:
        raise ValueError("Watts-Strogatz size must be at least 3")
    if degree % 2:
        raise ValueError("Watts-Strogatz degree must be even")
    if not 0 <= rewiring_probability <= 1:
        raise ValueError("rewiring_probability must be within [0,1]")
    if degree < 2 or degree >= size:
        raise ValueError("Watts-Strogatz degree must be in [2, size-1]")

    k = degree // 2
    successors = {node: set() for node in range(size)}
    for source in range(size):
        for offset in range(1, k + 1):
            target = (source + offset) % size
            if rng.random() < rewiring_probability:
                candidates = [candidate for candidate in range(size)
                              if candidate != source and candidate not in successors[source]]
                if candidates:
                    successors[source].add(rng.choice(candidates))
                else:
                    successors[source].add(target)
            else:
                successors[source].add(target)

    adjacency = {node: set() for node in range(size)}
    for source, targets in successors.items():
        for target in targets:
            adjacency[source].add(target)
            adjacency[target].add(source)
    return adjacency


def generate_directed_ba(size, attachments, rng):
    if size < 1:
        raise ValueError("Network size must be positive")
    if attachments < 1:
        raise ValueError("BA attachments must be positive")
    adjacency = {node: set() for node in range(size)}
    incoming_degree = [0] * size
    for target in range(1, size):
        eligible = list(range(target))
        weights = [incoming_degree[source] + 1 for source in eligible]
        selected = set()
        while len(selected) < min(attachments, target):
            source = weighted_choice(eligible, weights, rng)
            selected.add(source)
        for source in selected:
            adjacency[source].add(target)
            incoming_degree[target] += 1
            incoming_degree[source] += 1
    return adjacency


def validate_directed_network(adjacency, size):
    if set(adjacency) != set(range(size)):
        raise ValueError("Adjacency keys must exactly match node IDs")
    edge_count = 0
    for source, targets in adjacency.items():
        for target in targets:
            if source == target:
                raise ValueError("Self-loops are not allowed")
            if target not in range(size):
                raise ValueError("Edge target is outside the network")
            edge_count += 1
    return edge_count
