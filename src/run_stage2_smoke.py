"""Deterministic offline Stage 2 smoke test. No API or network calls."""

import argparse
import copy
import csv
import random
from pathlib import Path

from stage2_diffusion import (
    PolicyTable,
    assign_agents,
    generate_directed_network,
    run_fixed_probability,
    run_independent_cascade,
    run_linear_threshold,
    run_llm_policy,
    write_smoke_csv,
)


def run_smoke(output=Path("results/stage2_smoke/smoke_results.csv"), seed=20261127, repetitions=20, size=12):
    policy = PolicyTable("analysis/stage1_main_v1/policies_raw.json", "raw_empirical")
    rows = []
    master_rng = random.Random(seed)

    for repetition in range(repetitions):
        network_seed = master_rng.randrange(1, 2**31)
        network_rng = random.Random(network_seed)
        adjacency = generate_directed_network(size, "erdos_renyi_directed", network_rng, edge_probability=0.18)
        seeds = sorted(network_rng.sample(range(size), k=min(2, size)))

        scenarios = (
            ("homogeneous", lambda agents, rng: run_fixed_probability(adjacency, copy.deepcopy(agents), seeds,
                {"IGNORE": 4591 / 14400, "ENGAGE": 6667 / 14400, "RESHARE": 3142 / 14400}, rng, max_rounds=12)),
            ("role_only_llm", lambda agents, rng: run_llm_policy(adjacency, copy.deepcopy(agents), seeds,
                policy, rng, max_rounds=12, role_only=True)),
            ("contextual_llm", lambda agents, rng: run_llm_policy(adjacency, copy.deepcopy(agents), seeds,
                policy, rng, max_rounds=12, role_only=False)),
            ("independent_cascade", lambda agents, rng: run_independent_cascade(adjacency, copy.deepcopy(agents),
                seeds, 0.05, rng, max_rounds=12)),
            ("linear_threshold", lambda agents, rng: run_linear_threshold(adjacency, copy.deepcopy(agents),
                seeds, rng, max_rounds=12)),
        )

        assignment_rng = random.Random(seed + repetition * 1000)
        agents = assign_agents(size, model="llama", prompt="concise", relevance="baseline",
                               rng=assignment_rng, threshold_range=(0.20, 0.50))
        for arm_index, (arm, runner) in enumerate(scenarios):
            draw_rng = random.Random(seed + repetition * 1000 + arm_index)
            result = runner(agents, draw_rng)
            rows.append({
                "seed": seed + repetition,
                "topology": "erdos_renyi_directed",
                "arm": arm,
                "reach": result.reach,
                "resharing_count": result.resharing_count,
                "cascade_size": result.cascade_size,
                "max_depth": result.max_depth,
                "mean_depth": round(result.mean_depth, 6),
                "rounds": result.rounds,
            })

    write_smoke_csv(output, rows)
    print(f"Smoke repetitions: {repetitions}")
    print(f"Network size: {size}")
    print(f"Arms: 5")
    print(f"Output: {output}")
    print("Stage 1 data modified: no")
    print("Paid API calls: 0")
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run a deterministic offline Stage 2 smoke test.")
    parser.add_argument("--output", default="results/stage2_smoke/smoke_results.csv")
    parser.add_argument("--seed", type=int, default=20261127)
    parser.add_argument("--repetitions", type=int, default=20)
    parser.add_argument("--size", type=int, default=12)
    args = parser.parse_args(argv)
    run_smoke(Path(args.output), args.seed, args.repetitions, args.size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
