"""Seeds, balanced role placement, interests, and per-agent relevance (protocol §4.2-4.3).

All assignments are fixed per graph and shared by every arm and policy draw.
"""

import math
from pathlib import Path

import yaml

from .streams import stream

ROLES = ("viewer", "socializer", "sharer", "debater")
PLACEMENTS = ("random", "sharer_hub", "sharer_periphery")


def load_topics(path="config/contextual_posts.yaml"):
    """Distinct post topics in first-appearance order, plus the post -> topic map.

    Posts 1/7 and 2/10 share topics, so 10 posts yield 8 distinct relevance maps.
    """
    posts = yaml.safe_load(Path(path).read_text(encoding="utf-8"))["posts"]
    post_topic = {int(post["post_id"]): post["topic"] for post in posts}
    topics = []
    for post in posts:
        if post["topic"] not in topics:
            topics.append(post["topic"])
    return tuple(topics), post_topic


def seed_count(size, fraction, minimum):
    return min(size, max(minimum, math.ceil(size * fraction - 1e-9)))


def select_seeds(graph, graph_key, fraction=0.02, minimum=3, degree_fraction=0.5):
    """Half (floor) of the seeds by descending degree, random tie-breaks; rest uniform."""
    rng = stream("seeds", fraction=fraction, **graph_key)
    count = seed_count(graph.size, fraction, minimum)
    tiebreak = [rng.random() for _ in range(graph.size)]
    ranked = sorted(range(graph.size), key=lambda n: (-graph.degree(n), tiebreak[n]))
    by_degree = ranked[:int(count * degree_fraction)]
    chosen = set(by_degree)
    remaining = [n for n in range(graph.size) if n not in chosen]
    rng.shuffle(remaining)
    seeds = by_degree + remaining[:count - len(by_degree)]
    return tuple(sorted(seeds))


def assign_roles(graph, graph_key, placement):
    """Exactly size/4 nodes per role.

    random            : uniform random permutation.
    sharer_hub        : sharers on the top 25% of nodes by degree (random tie-breaks).
    sharer_periphery  : sharers on the bottom 25% by degree.
    Other roles are randomly permuted over the remaining nodes.
    """
    size = graph.size
    if size % len(ROLES):
        raise ValueError("Network size must be divisible by the number of roles")
    quota = size // len(ROLES)
    rng = stream("roles", placement=placement, **graph_key)
    if placement == "random":
        roles = [role for role in ROLES for _ in range(quota)]
        rng.shuffle(roles)
        return tuple(roles)
    if placement not in PLACEMENTS:
        raise ValueError(f"Unknown placement: {placement}")
    tiebreak = [rng.random() for _ in range(size)]
    sign = -1 if placement == "sharer_hub" else 1
    ranked = sorted(range(size), key=lambda n: (sign * graph.degree(n), tiebreak[n]))
    roles = [None] * size
    for node in ranked[:quota]:
        roles[node] = "sharer"
    others = [role for role in ROLES if role != "sharer" for _ in range(quota)]
    rng.shuffle(others)
    for node, role in zip(ranked[quota:], others):
        roles[node] = role
    return tuple(roles)


def assign_interests(graph_key, size, topics, interests_per_agent=1):
    """Each agent holds `interests_per_agent` distinct in-taxonomy topics, uniformly drawn,
    independent of role and position (primary: one, mirroring Stage 1 profiles)."""
    rng = stream("interests", interests_per_agent=interests_per_agent, **graph_key)
    return tuple(frozenset(rng.sample(topics, interests_per_agent)) for _ in range(size))


def relevance_map(interests, topic):
    return tuple("high" if topic in held else "low" for held in interests)
