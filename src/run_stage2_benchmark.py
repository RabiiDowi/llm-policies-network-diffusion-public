"""Small offline computational benchmark. Never runs the full experiment."""

import random
import time

from stage2_diffusion import (
    PolicyTable,
    assign_agents,
    run_fixed_probability,
    run_independent_cascade,
    run_linear_threshold,
    run_llm_policy,
)
from stage2_networks import generate_directed_ba, generate_directed_er, generate_directed_ws
from stage2_q1_adaptation import run_q1_heterogeneous_adaptation


def benchmark_network(size, generator, seed=20261127):
    rng = random.Random(seed)
    start = time.perf_counter()
    adjacency = generator(size, rng)
    generation_seconds = time.perf_counter() - start
    seeds = sorted(rng.sample(range(size), k=max(3, int(round(size * 0.02)))))

    agents = assign_agents(size, rng=random.Random(seed + 1), threshold_range=(0.20, 0.50))
    policy = PolicyTable("analysis/stage1_main_v1/policies_raw.json", "raw_empirical")
    timings = {}

    mechanisms = {
        "homogeneous": lambda: run_fixed_probability(adjacency, assign_agents(size, rng=random.Random(seed + 1), threshold_range=(0.20, 0.50)), seeds,
                                                     {"IGNORE": 4591 / 14400, "ENGAGE": 6667 / 14400, "RESHARE": 3142 / 14400},
                                                     random.Random(seed + 2), max_rounds=50),
        "role_llm": lambda: run_llm_policy(adjacency, assign_agents(size, rng=random.Random(seed + 1)), seeds,
                                           policy, random.Random(seed + 3), max_rounds=50, role_only=True),
        "ic": lambda: run_independent_cascade(adjacency, assign_agents(size, rng=random.Random(seed + 1)), seeds,
                                              0.05, random.Random(seed + 4), max_rounds=50),
        "lt": lambda: run_linear_threshold(adjacency, assign_agents(size, rng=random.Random(seed + 1), threshold_range=(0.20, 0.50)), seeds,
                                           random.Random(seed + 5), max_rounds=50),
        "q1_adaptation": lambda: run_q1_heterogeneous_adaptation(adjacency, assign_agents(size, rng=random.Random(seed + 1)), seeds,
                                                                  random.Random(seed + 6), simple_fraction=0.50,
                                                                  threshold=0.50, threshold_preference="random", max_rounds=50),
    }

    for name, mechanism in mechanisms.items():
        start = time.perf_counter()
        result = mechanism()
        timings[name] = {
            "seconds": time.perf_counter() - start,
            "reach": result.reach,
            "cascade_size": result.cascade_size,
        }
    return generation_seconds, timings


def main():
    print("Stage 2 bounded offline benchmark")
    for size in (200, 1000):
        generators = {
            "er": lambda n, rng: generate_directed_er(n, 6, rng),
            "ws": lambda n, rng: generate_directed_ws(n, 6, 0.10, rng),
            "ba": lambda n, rng: generate_directed_ba(n, 3, rng),
        }
        for topology, generator in generators.items():
            generation, timings = benchmark_network(size, generator)
            print(size, topology, "generation_seconds", round(generation, 6))
            for name, timing in timings.items():
                print(" ", name, "seconds", round(timing["seconds"], 6),
                      "reach", timing["reach"], "cascade_size", timing["cascade_size"])
    print("Full 252,000-run experiment was not executed.")


if __name__ == "__main__":
    main()
