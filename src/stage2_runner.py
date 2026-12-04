"""Offline paired Stage 2 runner with streaming results and checkpoint resume."""

import csv
import hashlib
import json
import random
from pathlib import Path

from stage2_diffusion import (
    PolicyTable,
    assign_agents,
    run_fixed_probability,
    run_independent_cascade,
    run_linear_threshold,
    run_llm_policy,
)
from stage2_networks import (
    generate_directed_ba,
    generate_directed_er,
    generate_directed_ws,
    validate_directed_network,
)

ACTIONS = ("IGNORE", "ENGAGE", "RESHARE")


def config_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def seed_set(adjacency, fraction, minimum=3, degree_fraction=0.5, rng=None):
    rng = rng or random.Random()
    size = len(adjacency)
    count = max(minimum, int(round(size * fraction)))
    count = min(count, size)
    ordered = sorted(adjacency, key=lambda node: (-len(adjacency[node]), node))
    degree_count = int(round(count * degree_fraction))
    selected = ordered[:degree_count]
    remaining = [node for node in ordered if node not in set(selected)]
    rng.shuffle(remaining)
    selected.extend(remaining[:count - len(selected)])
    return sorted(selected)


def enumerate_primary_variants():
    variants = [{"id": "homogeneous", "family": "homogeneous"}]
    for model in ("llama", "mistral", "qwen"):
        for prompt in ("concise", "detailed"):
            variants.append({"id": f"role_only:{model}:{prompt}", "family": "role_only_llm",
                             "model": model, "prompt": prompt})
    for model in ("llama", "mistral", "qwen"):
        for prompt in ("concise", "detailed"):
            for relevance in ("high", "low"):
                variants.append({"id": f"context:{model}:{prompt}:{relevance}", "family": "context_aware_llm",
                                 "model": model, "prompt": prompt, "relevance": relevance})
    variants.append({"id": "ic:p=0.05", "family": "independent_cascade", "edge_probability": 0.05})
    variants.append({"id": "lt:uniform[0.20,0.50]", "family": "linear_threshold",
                     "threshold_min": 0.20, "threshold_max": 0.50})
    if len(variants) != 21:
        raise ValueError("Primary variant count must equal 21")
    return variants


def generate_network(size, topology, rng):
    if topology == "erdos_renyi_directed":
        adjacency = generate_directed_er(size, 6, rng)
    elif topology == "watts_strogatz_directed":
        adjacency = generate_directed_ws(size, 6, 0.10, rng)
    elif topology == "barabasi_albert_directed":
        adjacency = generate_directed_ba(size, 3, rng)
    else:
        raise ValueError(f"Unknown topology: {topology}")
    validate_directed_network(adjacency, size)
    return adjacency


def load_completed_keys(checkpoint_path):
    path = Path(checkpoint_path)
    if not path.exists() or path.stat().st_size == 0:
        return set()
    with path.open("r", newline="", encoding="utf-8") as file:
        return {row["run_key"] for row in csv.DictReader(file)}


def validate_result(result, seeds):
    if result.reach < len(seeds):
        raise ValueError("Reach is below the initial seed count")
    if result.cascade_size < len(seeds):
        raise ValueError("Cascade size is below the initial seed count")
    if result.reach < result.cascade_size:
        raise ValueError("Reach cannot be less than cascade size")
    if result.resharing_count < 0:
        raise ValueError("Negative resharing count")
