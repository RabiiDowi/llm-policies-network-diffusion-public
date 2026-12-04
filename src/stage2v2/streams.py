"""Collision-free random-stream derivation and common random numbers (protocol §4.5).

Every stream is seeded by SHA-256 over a canonical tuple, so distinct design cells
can never share a seed by arithmetic overlap (audit finding: v1 arm-stream formula).
Node uniforms, arc uniforms, and LT thresholds are keyed by (graph, replicate) only.
They are identical across arms, topics, placements, and Stage 1 policy draws: this is
the common-random-number coupling (policy-layer deviations then isolate the policy).
"""

import hashlib
import json
import random

from . import PROTOCOL_VERSION

PURPOSES = frozenset({
    "graph", "seeds", "roles", "interests", "node_uniforms", "edge_uniforms",
    "thresholds", "policy_bootstrap", "sampled_topic",
})


def stream_seed(purpose, **key):
    """Return a 64-bit integer seed for a purpose and a keyword key.

    Keys are serialized with sorted names, so argument order is irrelevant and
    (purpose, key) pairs map to distinct seeds except with probability ~2^-64.
    """
    if purpose not in PURPOSES:
        raise ValueError(f"Unknown stream purpose: {purpose}")
    payload = json.dumps([PROTOCOL_VERSION, purpose, key], sort_keys=True, separators=(",", ":"))
    return int.from_bytes(hashlib.sha256(payload.encode("utf-8")).digest()[:8], "big")


def stream(purpose, **key):
    return random.Random(stream_seed(purpose, **key))


def graph_key(topology, size, realization):
    return {"topology": topology, "size": int(size), "realization": int(realization)}


def node_uniforms(graph, replicate, size):
    """One U(0,1) per node for a (graph, replicate); shared by every arm and draw (CRN)."""
    rng = stream("node_uniforms", replicate=int(replicate), **graph)
    return [rng.random() for _ in range(size)]


def edge_uniforms(graph, replicate, arc_count):
    """One U(0,1) per directed arc (CSR order) for IC; shared by every IC arm."""
    rng = stream("edge_uniforms", replicate=int(replicate), **graph)
    return [rng.random() for _ in range(arc_count)]


def thresholds(graph, replicate, size, low=0.0, high=1.0):
    """LT thresholds: drawn once per (graph, replicate) before the simulation and fixed
    throughout it; they differ across replicates (fixes v1 identical repetitions)."""
    rng = stream("thresholds", replicate=int(replicate), low=low, high=high, **graph)
    return [rng.uniform(low, high) for _ in range(size)]
