"""Primary arm matrix, run-unit enumeration, per-node policies, and plan verification.

Protocol v2 §3 (39 primary arms) and §6 / Amendment A2 (run counts). `verify_plan`
recomputes every count from the configuration and the enumeration code and fails if
it differs from `expected_counts` in the YAML (investigator safeguard S5).
"""

import itertools
from pathlib import Path

import yaml

from .agents import ROLES
from .streams import stream

CONFIG_PATH = Path("config/stage2/main_protocol_v2.yaml")
ROLE_BASED = ("role_only", "uniform_relevance", "per_agent")
POLICY_DEPENDENT = ROLE_BASED + ("homogeneous_pooled", "matched_role_only", "matched_per_agent")


def load_config(path=CONFIG_PATH):
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def enumerate_arms(config):
    models = config["agents"]["models"]
    prompts = config["agents"]["prompts"]
    arms = [{"id": "homogeneous_pooled", "family": "homogeneous_pooled"}]
    for model, prompt in itertools.product(models, prompts):
        arms.append({"id": f"role_only:{model}:{prompt}", "family": "role_only",
                     "model": model, "prompt": prompt})
    for model, prompt, level in itertools.product(models, prompts, ("high", "low")):
        arms.append({"id": f"uniform_relevance:{model}:{prompt}:{level}", "family": "uniform_relevance",
                     "model": model, "prompt": prompt, "level": level})
    for model, prompt in itertools.product(models, prompts):
        arms.append({"id": f"per_agent:{model}:{prompt}", "family": "per_agent",
                     "model": model, "prompt": prompt})
    for model, prompt in itertools.product(models, prompts):
        arms.append({"id": f"matched_role_only:{model}:{prompt}", "family": "matched_role_only",
                     "model": model, "prompt": prompt})
    for model, prompt in itertools.product(models, prompts):
        arms.append({"id": f"matched_per_agent:{model}:{prompt}", "family": "matched_per_agent",
                     "model": model, "prompt": prompt})
    arms.append({"id": "ic:reach_matched", "family": "ic", "probability": "calibrated"})
    arms.append(lt_arm(config["comparators"]["linear_threshold"]["primary"]))
    ids = [arm["id"] for arm in arms]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate arm id")
    return arms


def lt_arm(spec):
    if spec["distribution"] == "uniform":
        return {"id": f"lt:uniform[{spec['low']},{spec['high']}]", "family": "lt",
                "distribution": "uniform", "low": spec["low"], "high": spec["high"]}
    if spec["distribution"] == "fixed":
        # Fixed thresholds make LT deterministic given graph and seeds: one replicate only.
        return {"id": f"lt:fixed[{spec['value']}]", "family": "lt", "distribution": "fixed",
                "value": spec["value"], "replicates": [0]}
    raise ValueError(f"Unknown LT distribution: {spec}")


def ic_arm(probability):
    return {"id": f"ic:p={probability:.4f}", "family": "ic", "probability": float(probability)}


def graph_layer_cells(config, topics):
    """(arm, placement, topic) cells run once per (graph, replicate)."""
    cells = []
    for arm in enumerate_arms(config):
        placements = config["agents"]["placements"] if arm["family"] in ROLE_BASED else [None]
        arm_topics = topics if arm["family"] == "per_agent" else [None]
        for placement, topic in itertools.product(placements, arm_topics):
            cells.append((arm, placement, topic))
    return cells


def policy_layer_cells(config, sampled_topic):
    """Policy-dependent cells for one (panel graph, bootstrap draw); IC/LT do not depend on
    Stage 1 policies, so their policy-layer deviation is identically zero and they are skipped."""
    cells = []
    for arm in enumerate_arms(config):
        if arm["family"] not in POLICY_DEPENDENT:
            continue
        placements = config["agents"]["placements"] if arm["family"] in ROLE_BASED else [None]
        topic = sampled_topic if arm["family"] == "per_agent" else None
        for placement in placements:
            cells.append((arm, placement, topic))
    return cells


def sample_topic(graph_key, layer, index, topics):
    return stream("sampled_topic", layer=layer, index=int(index), **graph_key).choice(list(topics))


def shapley_coalitions():
    """All non-empty coalitions (15). The full coalition is rerun inside the Shapley stage so
    the stage is self-contained (no cross-stage joins); the empty coalition is deterministic
    (seeds plus their out-neighbours) and is written once per graph."""
    return [frozenset(c) for k in range(1, len(ROLES) + 1) for c in itertools.combinations(ROLES, k)]


def shapley_cells(config, sampled_topic):
    """(variant arm, coalition, placement, topic) for every simulated coalition."""
    variants = [arm for arm in enumerate_arms(config)
                if arm["family"] in config["shapley"]["variant_families"]]
    cells = []
    for arm, coalition, placement in itertools.product(
            variants, shapley_coalitions(), config["agents"]["placements"]):
        topic = sampled_topic if arm["family"] == "per_agent" else None
        cells.append((arm, coalition, placement, topic))
    return cells


def _mix(a, b, weight_a):
    return {action: weight_a * a[action] + (1 - weight_a) * b[action] for action in a}


def matched_probabilities(arm, policy, interests_per_agent, topic_count):
    """Population-mean policy of the matched heterogeneous variant (balanced roles)."""
    model, prompt = arm["model"], arm["prompt"]
    if arm["family"] == "matched_role_only":
        per_role = [policy.get(model, role, prompt, "baseline") for role in ROLES]
    else:
        share_high = interests_per_agent / topic_count
        per_role = [_mix(policy.get(model, role, prompt, "high"),
                         policy.get(model, role, prompt, "low"), share_high) for role in ROLES]
    return {action: sum(p[action] for p in per_role) / len(ROLES) for action in per_role[0]}


def node_probabilities(arm, policy, roles, relevance, interests_per_agent=1, topic_count=8,
                       coalition=None, reference="non_resharing"):
    """Per-node (reshare, engage) lists for a policy-based arm.

    For Shapley coalitions, roles outside `coalition` use the reference policy:
    non_resharing moves their RESHARE mass to IGNORE; mean_matched uses the variant's
    population-mean policy.
    """
    family = arm["family"]
    size = len(roles)
    if family == "homogeneous_pooled":
        probs = policy.pooled()
        return [probs["RESHARE"]] * size, [probs["ENGAGE"]] * size
    if family in ("matched_role_only", "matched_per_agent"):
        probs = matched_probabilities(arm, policy, interests_per_agent, topic_count)
        return [probs["RESHARE"]] * size, [probs["ENGAGE"]] * size
    model, prompt = arm["model"], arm["prompt"]
    reference_probs = None
    if coalition is not None and reference == "mean_matched":
        matched_family = "matched_role_only" if family == "role_only" else "matched_per_agent"
        reference_probs = matched_probabilities({**arm, "family": matched_family}, policy,
                                                interests_per_agent, topic_count)
    reshare, engage = [0.0] * size, [0.0] * size
    for node, role in enumerate(roles):
        if family == "role_only":
            condition = "baseline"
        elif family == "uniform_relevance":
            condition = arm["level"]
        elif family == "per_agent":
            condition = relevance[node]
        else:
            raise ValueError(f"Not a policy arm: {family}")
        probs = policy.get(model, role, prompt, condition)
        if coalition is not None and role not in coalition:
            if reference == "non_resharing":
                probs = {"IGNORE": probs["IGNORE"] + probs["RESHARE"], "ENGAGE": probs["ENGAGE"],
                         "RESHARE": 0.0}
            elif reference == "mean_matched":
                probs = reference_probs
            else:
                raise ValueError(f"Unknown Shapley reference: {reference}")
        reshare[node] = probs["RESHARE"]
        engage[node] = probs["ENGAGE"]
    return reshare, engage


def compute_plan(config, topics):
    network = config["network"]
    strata = len(network["topologies"]) * len(network["sizes"])
    graphs = strata * network["realizations_per_topology_size"]
    graph_layer = config["uncertainty"]["graph_layer"]["replicates_per_graph"]
    policy = config["uncertainty"]["policy_layer"]
    panel_graphs = strata * len(policy["panel_realizations"])
    per_graph_unit = len(graph_layer_cells(config, topics))
    per_policy_unit = len(policy_layer_cells(config, topics[0]))
    per_shapley_unit = len(shapley_cells(config, topics[0]))
    ic = config["comparators"]["independent_cascade"]["reach_matched"]
    return {
        "primary_arms": len(enumerate_arms(config)),
        "runs_per_graph_layer_unit": per_graph_unit,
        "graph_layer_runs": per_graph_unit * graphs * graph_layer,
        "runs_per_policy_layer_unit": per_policy_unit,
        "policy_layer_runs": per_policy_unit * panel_graphs * policy["bootstrap_draws"]
                             * len(policy["replicates"]),
        "ic_calibration_runs_per_evaluation": strata * len(ic["calibration_realizations"])
                                               * ic["calibration_replicates"],
        "shapley_runs_per_graph_layer_unit": per_shapley_unit,
        "shapley_graph_layer_runs": per_shapley_unit * graphs
                                     * config["shapley"]["graph_layer_replicates_per_graph"],
        "shapley_runs_per_policy_layer_unit": per_shapley_unit,
        "shapley_policy_layer_runs": per_shapley_unit * panel_graphs
                                      * config["shapley"]["policy_layer_bootstrap_draws"]
                                      * len(config["shapley"]["policy_layer_replicates"]),
    }


def verify_plan(config, topics):
    plan = compute_plan(config, topics)
    expected = config["expected_counts"]
    mismatches = {k: (plan[k], expected.get(k)) for k in plan if plan[k] != expected.get(k)}
    if mismatches or set(expected) != set(plan):
        raise ValueError(f"Plan does not match expected_counts: {mismatches}")
    return plan
