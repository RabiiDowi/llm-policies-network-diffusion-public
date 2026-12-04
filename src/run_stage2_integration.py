"""Bounded 21-arm Stage 2 integration smoke; no full experiment."""

import copy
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
from stage2_networks import generate_directed_er, validate_directed_network
from stage2_runner import enumerate_primary_variants, seed_set

OUTPUT = Path("results/stage2_integration/integration_results.csv")
METADATA = Path("results/stage2_integration/metadata.json")


def run_integration(size=24, repetitions=3, seed=20261127, output=OUTPUT):
    policy = PolicyTable("analysis/stage1_main_v1/policies_raw.json", "raw_empirical")
    graph_rng = random.Random(seed)
    adjacency = generate_directed_er(size, 6, graph_rng)
    validate_directed_network(adjacency, size)
    seeds = seed_set(adjacency, 0.10, minimum=3, degree_fraction=0.50,
                     rng=random.Random(seed + 1))

    role_rng = random.Random(seed + 2)
    base_agents = assign_agents(size, model="llama", prompt="concise", relevance="baseline",
                                rng=role_rng, threshold_range=(0.20, 0.50))

    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    fields = ["run_key", "topology", "post_id", "repetition", "variant", "family",
              "model", "prompt", "relevance", "reach", "cascade_size", "resharing_count",
              "max_depth", "mean_depth", "rounds", "graph_hash", "seed_hash"]
    graph_hash = hashlib.sha256(repr(sorted((n, sorted(t)) for n, t in adjacency.items())).encode()).hexdigest()
    seed_hash = hashlib.sha256(repr(seeds).encode()).hexdigest()

    rows = []
    for repetition in range(repetitions):
        for arm_index, variant in enumerate(enumerate_primary_variants(), start=1):
            agents = copy.deepcopy(base_agents)
            draw_rng = random.Random(seed + repetition * 10000 + arm_index)
            model = variant.get("model", "N/A")
            prompt = variant.get("prompt", "N/A")
            relevance = variant.get("relevance", "baseline")

            if variant["family"] == "homogeneous":
                result = run_fixed_probability(adjacency, agents, seeds,
                    {"IGNORE": 4591 / 14400, "ENGAGE": 6667 / 14400, "RESHARE": 3142 / 14400},
                    draw_rng, max_rounds=12)
            elif variant["family"] == "role_only_llm":
                for node in agents:
                    agents[node].model = model
                    agents[node].prompt = prompt
                    agents[node].relevance = "baseline"
                result = run_llm_policy(adjacency, agents, seeds, policy, draw_rng, max_rounds=12,
                                        role_only=True)
            elif variant["family"] == "context_aware_llm":
                for node in agents:
                    agents[node].model = model
                    agents[node].prompt = prompt
                    agents[node].relevance = relevance
                result = run_llm_policy(adjacency, agents, seeds, policy, draw_rng, max_rounds=12,
                                        role_only=False)
            elif variant["family"] == "independent_cascade":
                result = run_fixed_probability(adjacency, agents, seeds,
                    {"IGNORE": 4591 / 14400, "ENGAGE": 6667 / 14400, "RESHARE": 3142 / 14400},
                    draw_rng, max_rounds=12)
                # Preserve the exact IC mechanism for this integration arm.
                result = __import__("stage2_diffusion", fromlist=["run_independent_cascade"]).run_independent_cascade(
                    adjacency, copy.deepcopy(base_agents), seeds, 0.05, draw_rng, max_rounds=12)
            elif variant["family"] == "linear_threshold":
                from stage2_diffusion import run_linear_threshold
                result = run_linear_threshold(adjacency, copy.deepcopy(base_agents), seeds,
                                              draw_rng, max_rounds=12)

            run_key = f"repetition={repetition}|post=1|variant={variant['id']}"
            rows.append({
                "run_key": run_key,
                "topology": "erdos_renyi_directed",
                "post_id": 1,
                "repetition": repetition,
                "variant": variant["id"],
                "family": variant["family"],
                "model": model,
                "prompt": prompt,
                "relevance": relevance,
                "reach": result.reach,
                "cascade_size": result.cascade_size,
                "resharing_count": result.resharing_count,
                "max_depth": result.max_depth,
                "mean_depth": round(result.mean_depth, 6),
                "rounds": result.rounds,
                "graph_hash": graph_hash,
                "seed_hash": seed_hash,
            })

    with output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    metadata = {
        "variant_count": len(enumerate_primary_variants()),
        "repetition_count": repetitions,
        "row_count": len(rows),
        "size": size,
        "topology": "erdos_renyi_directed",
        "post_id": 1,
        "base_seed": seed,
        "seeds": seeds,
        "graph_hash": graph_hash,
        "seed_hash": seed_hash,
        "stage1_modified": False,
        "paid_api_calls": 0,
    }
    METADATA.write_text(json.dumps(metadata, indent=2, sort_keys=True), encoding="utf-8")
    return rows, metadata


if __name__ == "__main__":
    rows, metadata = run_integration()
    print("Rows:", len(rows))
    print(json.dumps(metadata, sort_keys=True))
