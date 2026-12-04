"""Scenario definitions: the preregistered primary/Shapley stages and every sensitivity
analysis, each with its own arms, overrides, output location, and enumerated run keys.

Sensitivity results are written under <output>/sensitivity/<name>/ and never into the
primary files; run keys carry the scenario name, so keys are unique across all scenarios.
"""

import itertools

from .agents import ROLES
from .arms import POLICY_DEPENDENT, ROLE_BASED, enumerate_arms, ic_arm, lt_arm, sample_topic
from .shapley import all_coalitions, coalition_label

EMPTY = "EMPTY"


def _base(config, name, kind, layer):
    network = config["network"]
    graph_cfg = config["uncertainty"]["graph_layer"]
    policy_cfg = config["uncertainty"]["policy_layer"]
    if layer == "graph":
        realizations = list(range(network["realizations_per_topology_size"]))
        replicates = list(range(graph_cfg["replicates_per_graph"] if kind == "diffusion"
                                else config["shapley"]["graph_layer_replicates_per_graph"]))
        draws = [0]
    else:
        realizations = list(policy_cfg["panel_realizations"])
        replicates = list(policy_cfg["replicates"] if kind == "diffusion"
                          else config["shapley"]["policy_layer_replicates"])
        count = policy_cfg["bootstrap_draws"] if kind == "diffusion" else config["shapley"]["policy_layer_bootstrap_draws"]
        draws = list(range(1, count + 1))
    return {
        "name": name, "kind": kind, "layer": layer,
        "topologies": dict(network["topologies"]), "sizes": list(network["sizes"]),
        "realizations": realizations, "replicates": replicates, "draws": draws,
        "placements": list(config["agents"]["placements"]),
        "policy_source": "raw", "bootstrap_cluster": "post",
        "seed_fraction": config["seeds"]["fraction"],
        "interests_per_agent": config["agents"]["interests_per_agent"],
        "shapley_reference": config["shapley"]["primary_reference"],
        "calibration": "primary", "sensitivity": False,
    }


def _shapley_variants(config):
    return [a for a in enumerate_arms(config) if a["family"] in config["shapley"]["variant_families"]]


def _coalitions(reference):
    coalitions = all_coalitions()
    if reference == "non_resharing":
        coalitions = [c for c in coalitions if c]  # empty coalition is deterministic, written once
    return [coalition_label(c) or EMPTY for c in coalitions]


def primary_scenarios(config):
    scenarios = []
    for kind, name in (("diffusion", "primary"), ("shapley", "shapley")):
        for layer in ("graph", "policy"):
            scenario = _base(config, name, kind, layer)
            scenario["arms"] = enumerate_arms(config) if kind == "diffusion" else _shapley_variants(config)
            scenario["coalitions"] = _coalitions(scenario["shapley_reference"]) if kind == "shapley" else None
            scenario["output"] = f"{name}_{layer}.csv"
            scenarios.append(scenario)
    return scenarios


def sensitivity_scenarios(config):
    arms = enumerate_arms(config)
    policy_arms = [a for a in arms if a["family"] in POLICY_DEPENDENT]
    per_agent_arms = [a for a in arms if a["family"] in ("per_agent", "matched_per_agent")]
    ic_cfg = config["comparators"]["independent_cascade"]
    lt_cfg = config["comparators"]["linear_threshold"]
    out = []

    def add(name, kind, layer, arm_list, **overrides):
        scenario = _base(config, name, kind, layer)
        scenario.update(overrides)
        scenario["arms"] = arm_list
        scenario["coalitions"] = _coalitions(scenario["shapley_reference"]) if kind == "shapley" else None
        scenario["sensitivity"] = True
        scenario["output"] = f"sensitivity/{name}/{layer}.csv"
        out.append(scenario)

    add("smoothed_policies", "diffusion", "graph", policy_arms, policy_source="smoothed")
    add("ic_grid", "diffusion", "graph", [ic_arm(p) for p in ic_cfg["sensitivity_probabilities"]])
    add("lt_grid", "diffusion", "graph", [lt_arm(s) for s in lt_cfg["sensitivity"]])
    for count in config["agents"]["sensitivity_interests_per_agent"]:
        add(f"interests_{count}", "diffusion", "graph", per_agent_arms, interests_per_agent=count)
    for fraction in config["seeds"]["sensitivity_fractions"]:
        add(f"seed_fraction_{fraction}", "diffusion", "graph", arms, seed_fraction=fraction)
    add("directed_er", "diffusion", "graph", arms,
        topologies=dict(config["network"]["sensitivity_topologies"]), calibration="own")
    add("shapley_mean_matched", "shapley", "graph", _shapley_variants(config),
        shapley_reference=config["shapley"]["sensitivity_reference"])
    add("bootstrap_topic_clusters", "diffusion", "policy", arms, bootstrap_cluster="topic")
    return out


def all_scenarios(config):
    return primary_scenarios(config) + sensitivity_scenarios(config)


def find_scenario(config, name, layer):
    for scenario in all_scenarios(config):
        if scenario["name"] == name and scenario["layer"] == layer:
            return scenario
    raise ValueError(f"Unknown scenario/layer: {name}/{layer}")


# ----------------------------------------------------------------------------- units and cells

DRAW_BLOCK = 50


def units(scenario):
    for topology in scenario["topologies"]:
        for size in scenario["sizes"]:
            for realization in scenario["realizations"]:
                if scenario["layer"] == "graph":
                    yield {"topology": topology, "size": size, "realization": realization,
                           "replicates": scenario["replicates"], "draws": [0]}
                else:
                    draws = scenario["draws"]
                    for start in range(0, len(draws), DRAW_BLOCK):
                        yield {"topology": topology, "size": size, "realization": realization,
                               "replicates": scenario["replicates"], "draws": draws[start:start + DRAW_BLOCK]}


def cells(scenario, unit, topics, replicate, draw):
    """Design cells for one (unit, replicate, draw): dicts with arm, placement, topic, coalition."""
    key = {"topology": unit["topology"], "size": int(unit["size"]), "realization": int(unit["realization"])}
    result = []
    if scenario["kind"] == "diffusion":
        policy_topic = sample_topic(key, "policy", draw, topics) if scenario["layer"] == "policy" else None
        for arm in scenario["arms"]:
            if scenario["layer"] == "policy" and arm["family"] not in POLICY_DEPENDENT:
                continue
            if replicate not in arm.get("replicates", [replicate]):
                continue
            placements = scenario["placements"] if arm["family"] in ROLE_BASED else [None]
            if arm["family"] == "per_agent":
                arm_topics = [policy_topic] if policy_topic else list(topics)
            else:
                arm_topics = [None]
            for placement, topic in itertools.product(placements, arm_topics):
                result.append({"arm": arm, "placement": placement, "topic": topic, "coalition": None})
        return result
    # One per-agent topic per (graph, replicate), identical in both layers, so every policy-layer
    # replicate has a draw-0 reference (graph layer, same replicate) at the same topic.
    topic = sample_topic(key, "shapley", replicate, topics)
    for arm, coalition, placement in itertools.product(scenario["arms"], scenario["coalitions"],
                                                       scenario["placements"]):
        result.append({"arm": arm, "placement": placement,
                       "topic": topic if arm["family"] == "per_agent" else None, "coalition": coalition})
    return result


def run_key(scenario, unit, replicate, draw, cell):
    from . import PROTOCOL_VERSION
    return "|".join(str(x) for x in (
        PROTOCOL_VERSION, scenario["name"], scenario["layer"], unit["topology"], unit["size"],
        unit["realization"], replicate, draw, cell["placement"] or "-", cell["topic"] or "-",
        cell["arm"]["id"], cell["coalition"] or "-"))


def empty_coalition_key(scenario, unit):
    from . import PROTOCOL_VERSION
    return "|".join(str(x) for x in (PROTOCOL_VERSION, scenario["name"], scenario["layer"], unit["topology"],
                                     unit["size"], unit["realization"], "-", "-", "-", "-",
                                     "__empty_coalition__", "-"))


def has_deterministic_empty(scenario):
    return scenario["kind"] == "shapley" and scenario["layer"] == "graph" \
        and scenario["shapley_reference"] == "non_resharing"


def iter_keys(scenario, topics):
    """Every simulated run key of a scenario, in schedule order (deterministic rows excluded)."""
    for unit in units(scenario):
        for replicate in unit["replicates"]:
            for draw in unit["draws"]:
                for cell in cells(scenario, unit, topics, replicate, draw):
                    yield run_key(scenario, unit, replicate, draw, cell)


def scenario_run_count(scenario, topics):
    """Closed-form count from one representative unit (cells per unit are constant)."""
    unit = next(units(scenario))
    per_unit = sum(len(cells(scenario, unit, topics, r, d)) for r in unit["replicates"] for d in unit["draws"])
    total_units = len(scenario["topologies"]) * len(scenario["sizes"]) * len(scenario["realizations"])
    if scenario["layer"] == "policy":
        return per_unit // len(unit["draws"]) * len(scenario["draws"]) * total_units
    return per_unit * total_units


def verify_all(config, topics):
    """Check primary counts (arms.verify_plan), the scenario enumeration's agreement with them,
    and every sensitivity count against the hand-derived YAML values."""
    from .arms import verify_plan
    plan = verify_plan(config, topics)
    # Amendment C invariant: every policy-layer replicate r needs the graph layer's replicate r
    # (same random numbers, draw 0) on every panel graph as its paired reference.
    graph_reps = set(range(config["uncertainty"]["graph_layer"]["replicates_per_graph"]))
    shapley_reps = set(range(config["shapley"]["graph_layer_replicates_per_graph"]))
    if not set(config["uncertainty"]["policy_layer"]["replicates"]) <= graph_reps:
        raise ValueError("Policy-layer replicates must be a subset of the graph-layer replicates")
    if not set(config["shapley"]["policy_layer_replicates"]) <= shapley_reps:
        raise ValueError("Shapley policy-layer replicates must be a subset of Shapley graph-layer replicates")
    if not set(config["uncertainty"]["policy_layer"]["panel_realizations"]) <= \
            set(range(config["network"]["realizations_per_topology_size"])):
        raise ValueError("Panel graphs must be primary graph realizations")
    expected = {"primary/graph": plan["graph_layer_runs"], "primary/policy": plan["policy_layer_runs"],
                "shapley/graph": plan["shapley_graph_layer_runs"],
                "shapley/policy": plan["shapley_policy_layer_runs"],
                **config.get("sensitivity_expected_counts", {})}
    computed = {f"{s['name']}/{s['layer']}": scenario_run_count(s, topics) for s in all_scenarios(config)}
    if set(computed) != set(expected):
        raise ValueError(f"Scenario set differs from expected: {sorted(set(computed) ^ set(expected))}")
    mismatches = {k: (computed[k], expected[k]) for k in computed if computed[k] != expected[k]}
    if mismatches:
        raise ValueError(f"Scenario run counts differ from expected: {mismatches}")
    primary_total = sum(v for k, v in computed.items() if k.split("/")[0] in ("primary", "shapley"))
    sensitivity_total = sum(v for k, v in computed.items() if k.split("/")[0] not in ("primary", "shapley"))
    return {"scenarios": computed, "primary_and_shapley_total": primary_total,
            "sensitivity_total": sensitivity_total, "primary_plan": plan}
