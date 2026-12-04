"""Offline Stage 2 information-diffusion engine.

No network or API calls are made. Stage 1 raw empirical policies are read-only inputs.
"""

import csv
import json
import math
import random
from dataclasses import dataclass, field
from pathlib import Path

ACTIONS = ("IGNORE", "ENGAGE", "RESHARE")
ROLES = ("viewer", "socializer", "sharer", "debater")
MODELS = ("llama", "ministral", "qwen")
PROMPTS = ("concise", "detailed")
CONDITIONS = ("baseline", "high", "low")


class PolicyError(ValueError):
    pass


@dataclass
class Agent:
    node_id: int
    role: str
    model: str = "llama"
    prompt: str = "concise"
    relevance: str = "baseline"
    threshold: float | None = None
    exposed: bool = False
    exposure_round: int | None = None
    exposure_depth: int | None = None
    propagation_depth: int | None = None
    depth: int | None = None
    reshared: bool = False
    action_history: list = field(default_factory=list)


@dataclass
class CascadeResult:
    reach: int
    exposed_count: int
    cascade_size: int
    propagating_count: int
    resharing_count: int
    max_depth: int
    mean_depth: float
    rounds: int
    exposure_count: int
    action_counts: dict


class PolicyTable:
    def __init__(self, path, source_label="raw_empirical"):
        with Path(path).open("r", encoding="utf-8") as file:
            payload = json.load(file)
        self.source_label = source_label
        self.table = {}
        for policy in payload["policies"]:
            if policy.get("data_type") not in ("raw_empirical", "smoothed_sensitivity"):
                continue
            if source_label == "raw_empirical" and policy.get("data_type") != "raw_empirical":
                continue
            if source_label == "smoothed_sensitivity" and policy.get("data_type") != "smoothed_sensitivity":
                continue
            key = (policy["model"], policy["role"], policy["prompt"], policy["relevance_condition"])
            probabilities = policy["probabilities"]
            validate_probabilities(probabilities)
            self.table[key] = {action: float(probabilities[action]) for action in ACTIONS}

    def get(self, model, role, prompt, relevance):
        lookup_model = "mistral" if model == "ministral" else model
        key = (lookup_model, role, prompt, relevance)
        if key not in self.table:
            raise PolicyError(f"Missing Stage 1 policy: {key}")
        return self.table[key]


def validate_probabilities(probabilities):
    if set(probabilities) != set(ACTIONS):
        raise PolicyError("Policy must contain exactly IGNORE, ENGAGE, and RESHARE")
    values = [float(probabilities[action]) for action in ACTIONS]
    if any(not math.isfinite(value) or value < 0.0 or value > 1.0 for value in values):
        raise PolicyError("Policy probabilities must be finite values within [0,1]")
    if not math.isclose(sum(values), 1.0, rel_tol=1e-9, abs_tol=1e-9):
        raise PolicyError(f"Policy probabilities sum to {sum(values)}, not 1")


def sample_action(probabilities, rng):
    validate_probabilities(probabilities)
    draw = rng.random()
    cumulative = 0.0
    for action in ACTIONS:
        cumulative += probabilities[action]
        if draw < cumulative:
            return action
    return "RESHARE"


def generate_directed_network(size, topology, rng, edge_probability=0.08):
    """Generate an offline fixed directed network without external dependencies."""
    if size < 1:
        raise ValueError("Network size must be positive")
    adjacency = {node: set() for node in range(size)}
    if topology == "erdos_renyi_directed":
        for source in range(size):
            for target in range(size):
                if source != target and rng.random() < edge_probability:
                    adjacency[source].add(target)
    elif topology == "scale_free_directed":
        incoming = [0] * size
        for target in range(1, size):
            candidates = list(range(target))
            weights = [incoming[source] + 1 for source in candidates]
            source = weighted_choice(candidates, weights, rng)
            adjacency[source].add(target)
            incoming[target] += 1
            incoming[source] += 1
            if rng.random() < 0.35:
                source2 = weighted_choice(candidates, weights, rng)
                if source2 != source:
                    adjacency[target].add(source2)
    elif topology == "modular_directed":
        modules = max(2, int(math.sqrt(size)))
        module_size = max(1, size // modules)
        for source in range(size):
            source_module = source // module_size
            for target in range(size):
                if source == target:
                    continue
                target_module = target // module_size
                probability = edge_probability * 3.0 if source_module == target_module else edge_probability * 0.25
                if rng.random() < probability:
                    adjacency[source].add(target)
    else:
        raise ValueError(f"Unknown topology: {topology}")
    return adjacency


def weighted_choice(items, weights, rng):
    total = sum(weights)
    draw = rng.random() * total
    for item, weight in zip(items, weights):
        draw -= weight
        if draw < 0:
            return item
    return items[-1]


def assign_agents(size, role_cycle=("viewer", "socializer", "sharer", "debater"),
                  model="llama", prompt="concise", relevance="baseline", rng=None,
                  threshold_range=(0.20, 0.50)):
    rng = rng or random.Random()
    agents = {}
    for node in range(size):
        role = role_cycle[node % len(role_cycle)]
        threshold = rng.uniform(*threshold_range)
        agents[node] = Agent(node, role, model, prompt, relevance, threshold)
    return agents


def expose(agents, node, round_number, depth):
    agent = agents[node]
    if not agent.exposed:
        agent.exposed = True
        agent.exposure_round = round_number
        agent.exposure_depth = depth
        agent.depth = depth
    elif agent.exposure_depth is None or depth < agent.exposure_depth:
        agent.exposure_depth = depth
        agent.depth = depth


def run_llm_policy(adjacency, agents, seeds, policy_table, rng, max_rounds=50,
                   role_only=False):
    for seed in seeds:
        expose(agents, seed, 0, 0)
        agents[seed].reshared = True
        agents[seed].propagation_depth = 0

    resharing_count = 0
    action_counts = {action: 0 for action in ACTIONS}
    newly_reshared = set(seeds)

    for round_number in range(1, max_rounds + 1):
        if not newly_reshared:
            break
        next_resharers = set()
        for source in sorted(newly_reshared):
            for target in sorted(adjacency[source]):
                expose(agents, target, round_number, agents[source].depth + 1)

        exposed_this_round = sorted(
            node for node, agent in agents.items()
            if agent.exposed and agent.exposure_round == round_number
        )
        for node in exposed_this_round:
            agent = agents[node]
            relevance = "baseline" if role_only else agent.relevance
            probabilities = policy_table.get(agent.model, agent.role, agent.prompt, relevance)
            action = sample_action(probabilities, rng)
            agent.action_history.append(action)
            action_counts[action] += 1
            if action == "RESHARE":
                agent.reshared = True
                agent.propagation_depth = agent.exposure_depth
                next_resharers.add(node)
                resharing_count += 1
        newly_reshared = next_resharers

    return summarize(agents, resharing_count, action_counts, max_rounds, round_number)


def summarize(agents, resharing_count, action_counts, max_rounds, final_round):
    exposed = [agent for agent in agents.values() if agent.exposed]
    propagating = [agent for agent in agents.values() if agent.reshared]
    propagation_depths = [agent.propagation_depth for agent in propagating if agent.propagation_depth is not None]
    max_depth = max(propagation_depths) if propagation_depths else 0
    mean_depth = sum(propagation_depths) / len(propagation_depths) if propagation_depths else 0.0
    reach = len(exposed)
    cascade_size = len(propagating)
    return CascadeResult(
        reach=reach,
        exposed_count=reach,
        cascade_size=cascade_size,
        propagating_count=cascade_size,
        resharing_count=resharing_count,
        max_depth=max_depth,
        mean_depth=mean_depth,
        rounds=min(final_round, max_rounds),
        exposure_count=sum(len(agent.action_history) for agent in agents.values()),
        action_counts=action_counts,
    )


def run_independent_cascade(adjacency, agents, seeds, edge_probability, rng, max_rounds=50):
    for seed in seeds:
        expose(agents, seed, 0, 0)
        agents[seed].reshared = True
        agents[seed].propagation_depth = 0

    active = set(seeds)
    resharing_count = 0
    action_counts = {"IGNORE": 0, "ENGAGE": 0, "RESHARE": 0}

    round_number = 0
    while active and round_number < max_rounds:
        round_number += 1
        newly_active = set()
        for source in sorted(active):
            for target in sorted(adjacency[source]):
                if agents[target].reshared:
                    continue
                expose(agents, target, round_number, agents[source].depth + 1)
                if rng.random() < edge_probability:
                    agents[target].reshared = True
                    agents[target].propagation_depth = agents[source].propagation_depth + 1
                    newly_active.add(target)
                    resharing_count += 1
                    action_counts["RESHARE"] += 1
        active = newly_active
    return summarize(agents, resharing_count, action_counts, max_rounds, round_number)


def run_linear_threshold(adjacency, agents, seeds, rng, max_rounds=50):
    incoming = {node: set() for node in agents}
    for source, targets in adjacency.items():
        for target in targets:
            incoming[target].add(source)
    for seed in seeds:
        expose(agents, seed, 0, 0)
        agents[seed].reshared = True
        agents[seed].propagation_depth = 0

    resharing_count = 0
    action_counts = {"IGNORE": 0, "ENGAGE": 0, "RESHARE": 0}
    round_number = 0
    active = set(seeds)
    while round_number < max_rounds:
        round_number += 1
        newly_active = set()
        for node, agent in agents.items():
            if agent.reshared:
                continue
            neighbors = incoming[node]
            if not neighbors:
                continue
            active_neighbors = [neighbor for neighbor in neighbors if agents[neighbor].reshared]
            if active_neighbors:
                depth = min((agents[neighbor].propagation_depth or 0) + 1 for neighbor in active_neighbors)
                expose(agents, node, round_number, depth)
            active_fraction = sum(neighbor in active or agents[neighbor].reshared for neighbor in neighbors) / len(neighbors)
            if active_fraction >= agent.threshold:
                agent.reshared = True
                agent.propagation_depth = depth
                newly_active.add(node)
                resharing_count += 1
                action_counts["RESHARE"] += 1
        if not newly_active:
            break
        active.update(newly_active)
    return summarize(agents, resharing_count, action_counts, max_rounds, round_number)


def write_smoke_csv(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = ["seed", "topology", "arm", "reach", "resharing_count", "cascade_size", "max_depth", "mean_depth", "rounds"]
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def run_fixed_probability(adjacency, agents, seeds, probabilities, rng, max_rounds=50):
    return run_llm_policy(
        adjacency=adjacency,
        agents=agents,
        seeds=seeds,
        policy_table=FixedPolicyTable(probabilities),
        rng=rng,
        max_rounds=max_rounds,
        role_only=True,
    )


class FixedPolicyTable:
    def __init__(self, probabilities):
        validate_probabilities(probabilities)
        self.probabilities = dict(probabilities)

    def get(self, model, role, prompt, relevance):
        return self.probabilities
