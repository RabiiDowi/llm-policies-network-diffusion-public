"""Stage 2 main runner. By default it only plans and makes no simulation runs."""

import argparse
import csv
import hashlib
import json
import random
import yaml
from pathlib import Path

from stage2_runner import enumerate_primary_variants, seed_set, generate_network, validate_result
from stage2_diffusion import (
    PolicyTable,
    assign_agents,
    run_fixed_probability,
    run_independent_cascade,
    run_linear_threshold,
    run_llm_policy,
)

CONFIG_PATH = Path("config/stage2/main_protocol_v1.yaml")
RESULTS_PATH = Path("results/stage2_main/results.csv")
CHECKPOINT_PATH = Path("results/stage2_main/checkpoint.csv")
METADATA_PATH = Path("results/stage2_main/metadata.json")


def hash_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def primary_run_count(config):
    return (
        len(config["network"]["sizes"])
        * len(config["network"]["topologies"])
        * config["network"]["realizations_per_topology_size"]
        * config["repetition_protocol"]["diffusion_repetitions_per_realization_post_arm"]
        * len(config["posts"]["post_ids"])
        * len(enumerate_primary_variants())
    )


def append_csv(path, row, fields):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    exists = path.exists() and path.stat().st_size > 0
    with path.open("a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        if not exists:
            writer.writeheader()
        writer.writerow(row)
        file.flush()


def run_variant(adjacency, agents, seeds, variant, policy, rng, max_rounds):
    family = variant["family"]
    if family == "homogeneous":
        probabilities = {"IGNORE": 4591 / 14400, "ENGAGE": 6667 / 14400, "RESHARE": 3142 / 14400}
        return run_fixed_probability(adjacency, agents, seeds, probabilities, rng, max_rounds)
    if family == "role_only_llm":
        return run_llm_policy(adjacency, agents, seeds, policy, rng, max_rounds, role_only=True)
    if family == "context_aware_llm":
        return run_llm_policy(adjacency, agents, seeds, policy, rng, max_rounds, role_only=False)
    if family == "independent_cascade":
        return run_independent_cascade(adjacency, agents, seeds, variant["edge_probability"], rng, max_rounds)
    if family == "linear_threshold":
        return run_linear_threshold(adjacency, agents, seeds, rng, max_rounds)
    raise ValueError(f"Unknown variant family: {family}")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Preregistered Stage 2 main runner; plan-only by default.")
    parser.add_argument("--plan-only", action="store_true")
    parser.add_argument("--confirm-primary-count", action="store_true")
    parser.add_argument("--full-experiment", action="store_true")
    args = parser.parse_args(argv)

    config = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8"))
    variants = enumerate_primary_variants()
    count = primary_run_count(config)
    policy = PolicyTable(config["protocol"]["stage1_source"], "raw_empirical")

    print(f"Protocol: {CONFIG_PATH}")
    print(f"Protocol SHA-256: {hash_file(CONFIG_PATH)}")
    print(f"Policy SHA-256: {hash_file(config['protocol']['stage1_source'])}")
    print(f"Primary variants: {len(variants)}")
    print(f"Expected primary simulations: {count}")

    if args.plan_only or not args.full_experiment:
        print("Plan only: no simulations executed and no results written.")
        return 0

    if not args.confirm_primary_count:
        raise SystemExit("Refusing full run: --confirm-primary-count is required.")

    raise SystemExit("Full execution is intentionally not implemented in this audit-ready phase.")


if __name__ == "__main__":
    raise SystemExit(main())
