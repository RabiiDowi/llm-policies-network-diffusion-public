"""Descriptive and cluster-bootstrap analysis for contextual-pilot CSVs."""

import argparse
import csv
import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path

from contextual_pilot import build_design_matrix, load_contextual_configuration
from run_contextual_pilot import ATTEMPT_FIELDS, DECISION_FIELDS


ACTIONS = ("IGNORE", "ENGAGE", "RESHARE")
DEFAULT_DECISIONS = Path("data/raw/contextual_pilot_v2/decisions.csv")
DEFAULT_ATTEMPTS = Path("data/raw/contextual_pilot_v2/attempts.csv")


def load_csv(path, expected_fields):
    path = Path(path)
    if not path.exists():
        return []
    with path.open("r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != expected_fields:
            raise ValueError(f"Unexpected schema in {path}.")
        return list(reader)


def distribution(rows):
    counts = Counter(row["action"] for row in rows if row.get("action") in ACTIONS)
    total = sum(counts.values())
    return {
        "n": total,
        "counts": {action: counts[action] for action in ACTIONS},
        "percentages": {
            action: (100.0 * counts[action] / total if total else 0.0)
            for action in ACTIONS
        },
    }


def jensen_shannon_divergence(left, right):
    """Base-2 Jensen-Shannon divergence; zero-count actions are retained."""
    left_total = sum(left.get(action, 0) for action in ACTIONS)
    right_total = sum(right.get(action, 0) for action in ACTIONS)
    p = {a: left.get(a, 0) / left_total if left_total else 0.0 for a in ACTIONS}
    q = {a: right.get(a, 0) / right_total if right_total else 0.0 for a in ACTIONS}
    midpoint = {a: (p[a] + q[a]) / 2 for a in ACTIONS}

    def kl(source, target):
        return sum(
            source[action] * math.log2(source[action] / target[action])
            for action in ACTIONS
            if source[action] > 0 and target[action] > 0
        )

    if not left_total or not right_total:
        return None
    return 0.5 * kl(p, midpoint) + 0.5 * kl(q, midpoint)


def _group_rows(rows, fields):
    grouped = defaultdict(list)
    for row in rows:
        grouped[tuple(str(row[field]) for field in fields)].append(row)
    return grouped


def _table_for_universe(design, observations, group_fields, filter_fn=None):
    allowed = [row for row in design if filter_fn is None or filter_fn(row)]
    universe = sorted({tuple(str(row[field]) for field in group_fields) for row in allowed})
    observed = _group_rows(
        [row for row in observations if filter_fn is None or filter_fn(row)],
        group_fields,
    )
    output = []
    for key in universe:
        matching = observed.get(key, [])
        output.append({**dict(zip(group_fields, key)), **distribution(matching)})
    return output


def _bootstrap_matched_difference(baseline, contextual, action, samples=1000, seed=2026):
    baseline_by_post = _group_rows(baseline, ["post_id"])
    contextual_by_post = _group_rows(contextual, ["post_id"])
    matched_posts = sorted(set(baseline_by_post) & set(contextual_by_post))
    if len(matched_posts) < 2:
        return None
    rng = random.Random(seed)
    deltas = []
    divergences = []
    for _ in range(samples):
        selected = [rng.choice(matched_posts) for _ in matched_posts]
        base_sample = [row for post in selected for row in baseline_by_post[post]]
        context_sample = [row for post in selected for row in contextual_by_post[post]]
        base_dist = distribution(base_sample)
        context_dist = distribution(context_sample)
        deltas.append(context_dist["percentages"][action] - base_dist["percentages"][action])
        divergences.append(
            jensen_shannon_divergence(context_dist["counts"], base_dist["counts"])
        )
    deltas.sort()
    divergences.sort()
    low = int(0.025 * (samples - 1))
    high = int(0.975 * (samples - 1))
    return {
        "matched_posts": len(matched_posts),
        "percent_difference_ci_95": [deltas[low], deltas[high]],
        "jsd_bits_ci_95": [divergences[low], divergences[high]],
        "method": "post-cluster percentile bootstrap; matched posts resampled with replacement",
    }


def analyze_data(design, decisions, attempts, bootstrap_samples=1000):
    overall_groups = ["model_name", "role", "prompt_type", "experimental_arm"]
    relevance_groups = ["model_name", "role", "prompt_type", "relevance_condition"]
    post_groups = [
        "model_name", "role", "prompt_type", "experimental_arm",
        "relevance_condition", "post_id",
    ]
    report = {
        "interpretation_note": (
            "Action diversity and entropy are descriptive variability measures, "
            "not evidence of realism or human-like behavior. Comparisons are "
            "exploratory; no significance claims are computed."
        ),
        "valid_decision_rows": len(decisions),
        "attempt_rows": len(attempts),
        "overall_by_model_role_prompt_arm": _table_for_universe(
            design,
            decisions,
            overall_groups,
            lambda row: row["experimental_arm"] in ("baseline", "contextual"),
        ),
        "contextual_by_relevance": _table_for_universe(
            design,
            decisions,
            relevance_groups,
            lambda row: row["experimental_arm"] == "contextual",
        ),
        "per_post": _table_for_universe(design, decisions, post_groups),
        "within_post_variability": [],
        "attempt_rates": [],
        "baseline_contextual_differences": [],
        "interest_relevance_differences": [],
        "interest_effect_by_post": [],
    }

    variability_fields = [
        "model_name", "role", "prompt_type", "experimental_arm", "profile_id", "post_id"
    ]
    variability_universe = sorted({tuple(str(row[field]) for field in variability_fields) for row in design})
    valid_grouped = _group_rows(decisions, variability_fields)
    for key in variability_universe:
        group = valid_grouped.get(key, [])
        counts = distribution(group)["counts"]
        probabilities = [counts[action] / len(group) for action in ACTIONS] if group else []
        entropy = -sum(p * math.log2(p) for p in probabilities if p > 0)
        report["within_post_variability"].append({
            **dict(zip(variability_fields, key)),
            "valid_repetitions": len(group),
            "distinct_actions_observed": sum(counts[action] > 0 for action in ACTIONS),
            "action_entropy_bits": entropy,
            "max_action_share": max(probabilities, default=0.0),
            "variability_estimable": len(group) > 1,
        })

    attempted_groups = _group_rows(attempts, overall_groups)
    design_groups = sorted({tuple(str(row[field]) for field in overall_groups) for row in design})
    for key in design_groups:
        group = attempted_groups.get(key, [])
        invalid = sum(row.get("action") == "INVALID" for row in group)
        api_errors = sum(row.get("action") == "API_ERROR" for row in group)
        total = len(group)
        model_response_attempts = sum(
            row.get("action") in (*ACTIONS, "INVALID")
            for row in group
        )
        report["attempt_rates"].append({
            **dict(zip(overall_groups, key)),
            "attempts": total,
            "invalid_responses": invalid,
            "model_response_attempts": model_response_attempts,
            "invalid_rate": invalid / model_response_attempts if model_response_attempts else 0.0,
            "invalid_response_rate": invalid / model_response_attempts if model_response_attempts else 0.0,
            "api_errors": api_errors,
            "api_error_rate": api_errors / total if total else 0.0,
        })

    comparison_groups = sorted({(row["model_name"], row["role"], row["prompt_type"]) for row in design})
    contextual_post_groups = sorted({
        (row["model_name"], row["role"], row["prompt_type"], str(row["post_id"]))
        for row in design
        if row["experimental_arm"] == "contextual"
    })
    for model_name, role, prompt_type, post_id in contextual_post_groups:
        high_rows = [
            row for row in decisions
            if row["model_name"] == model_name
            and row["role"] == role
            and row["prompt_type"] == prompt_type
            and str(row["post_id"]) == post_id
            and row["experimental_arm"] == "contextual"
            and row["relevance_condition"] == "high"
        ]
        low_rows = [
            row for row in decisions
            if row["model_name"] == model_name
            and row["role"] == role
            and row["prompt_type"] == prompt_type
            and str(row["post_id"]) == post_id
            and row["experimental_arm"] == "contextual"
            and row["relevance_condition"] == "low"
        ]
        high_dist = distribution(high_rows)
        low_dist = distribution(low_rows)
        report["interest_effect_by_post"].append({
            "model_name": model_name,
            "role": role,
            "prompt_type": prompt_type,
            "post_id": post_id,
            "high_relevance": high_dist,
            "low_relevance": low_dist,
            "percentage_point_difference_high_minus_low": {
                action: high_dist["percentages"][action] - low_dist["percentages"][action]
                for action in ACTIONS
            },
            "jsd_bits": jensen_shannon_divergence(high_dist["counts"], low_dist["counts"]),
        })

    for model_name, role, prompt_type in comparison_groups:
        eligible = lambda row: row["model_name"] == model_name and row["role"] == role and row["prompt_type"] == prompt_type
        baseline = [row for row in decisions if eligible(row) and row["experimental_arm"] == "baseline"]
        contextual = [row for row in decisions if eligible(row) and row["experimental_arm"] == "contextual"]
        base_dist = distribution(baseline)
        context_dist = distribution(contextual)
        differences = {
            action: context_dist["percentages"][action] - base_dist["percentages"][action]
            for action in ACTIONS
        }
        ci = {
            action: _bootstrap_matched_difference(
                baseline,
                contextual,
                action,
                samples=bootstrap_samples,
                seed=2026 + len(report["baseline_contextual_differences"]),
            )
            for action in ACTIONS
        }
        report["baseline_contextual_differences"].append({
            "model_name": model_name,
            "role": role,
            "prompt_type": prompt_type,
            "baseline": base_dist,
            "contextual": context_dist,
            "percentage_point_difference_contextual_minus_baseline": differences,
            "jsd_bits": jensen_shannon_divergence(context_dist["counts"], base_dist["counts"]),
            "cluster_bootstrap_ci_95": ci,
        })

        high_rows = [row for row in contextual if row["relevance_condition"] == "high"]
        low_rows = [row for row in contextual if row["relevance_condition"] == "low"]
        high_dist = distribution(high_rows)
        low_dist = distribution(low_rows)
        relevance_ci = {
            action: _bootstrap_matched_difference(
                low_rows,
                high_rows,
                action,
                samples=bootstrap_samples,
                seed=3026 + len(report["interest_relevance_differences"]),
            )
            for action in ACTIONS
        }
        report["interest_relevance_differences"].append({
            "model_name": model_name,
            "role": role,
            "prompt_type": prompt_type,
            "high_relevance": high_dist,
            "low_relevance": low_dist,
            "percentage_point_difference_high_minus_low": {
                action: high_dist["percentages"][action] - low_dist["percentages"][action]
                for action in ACTIONS
            },
            "jsd_bits": jensen_shannon_divergence(high_dist["counts"], low_dist["counts"]),
            "cluster_bootstrap_ci_95": relevance_ci,
        })

    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description="Analyze isolated contextual-pilot results.")
    parser.add_argument("--decisions", type=Path, default=DEFAULT_DECISIONS)
    parser.add_argument("--attempts", type=Path, default=DEFAULT_ATTEMPTS)
    parser.add_argument("--bootstrap-samples", type=int, default=1000)
    args = parser.parse_args(argv)
    if args.bootstrap_samples < 100:
        parser.error("Use at least 100 bootstrap samples for uncertainty estimates.")
    configuration = load_contextual_configuration()
    design = build_design_matrix(configuration, repetitions=1)
    decisions = load_csv(args.decisions, DECISION_FIELDS)
    attempts = load_csv(args.attempts, ATTEMPT_FIELDS)
    report = analyze_data(design, decisions, attempts, args.bootstrap_samples)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
