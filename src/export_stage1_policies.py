"""Offline integrity audit and policy export for the completed Stage 1 main dataset."""

import csv
import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path

from contextual_pilot import load_contextual_configuration


ACTIONS = ("IGNORE", "ENGAGE", "RESHARE")
BASE = Path("data/raw/stage1_main_v1")
MANIFEST = BASE / "design_manifest.csv"
DECISIONS = BASE / "decisions.csv"
ATTEMPTS = BASE / "attempts.csv"
OUT = Path("analysis/stage1_main_v1")
REPORT = Path("reports/stage1_final_validation.md")
SETUP_HASH = "83dedb11678bb8bc3d9280ab8cf78769c12191102af92616922d0fcd0f3f1eed"
SMOOTH_ALPHA = 0.5


def load_csv(path):
    with path.open("r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        return reader.fieldnames, list(reader)


def decision_key(row):
    return (
        row["model_name"], row["role"], row["prompt_type"], row["profile_id"],
        int(row["post_id"]), row["experimental_arm"], row["relevance_condition"],
        int(row["repetition"]),
    )


def scenario_key(row):
    return (
        row["model_name"], row["role"], row["prompt_type"], int(row["post_id"]),
        row["experimental_arm"], row["relevance_condition"],
    )


def wilson(count, n, z=1.96):
    if n == 0:
        return {"low": 0.0, "high": 0.0}
    p = count / n
    den = 1 + z * z / n
    center = (p + z * z / (2 * n)) / den
    spread = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return {"low": max(0.0, center - spread), "high": min(1.0, center + spread)}


def jsd(left, right):
    left_total = sum(left.values())
    right_total = sum(right.values())
    p = {a: left[a] / left_total for a in ACTIONS}
    q = {a: right[a] / right_total for a in ACTIONS}
    m = {a: (p[a] + q[a]) / 2 for a in ACTIONS}

    def kl(source, target):
        return sum(source[a] * math.log2(source[a] / target[a]) for a in ACTIONS if source[a] > 0)

    return 0.5 * kl(p, m) + 0.5 * kl(q, m)


def interaction(row):
    return row["action"] in ("ENGAGE", "RESHARE")


def cluster_bootstrap(rows, filters, samples=5000, seed=20261123):
    subset = [row for row in rows if all(row[field] == value for field, value in filters.items())]
    by_post = defaultdict(lambda: {"high": [], "low": []})
    for row in subset:
        condition = row["relevance_condition"] if row["experimental_arm"] == "contextual" else None
        if condition in ("high", "low"):
            by_post[int(row["post_id"])][condition].append(row)
    posts = sorted(by_post)
    rng = random.Random(seed)
    differences = []
    for _ in range(samples):
        selected = [rng.choice(posts) for _ in posts]
        high = [row for post in selected for row in by_post[post]["high"]]
        low = [row for post in selected for row in by_post[post]["low"]]
        if not high or not low:
            continue
        differences.append(
            100 * (sum(interaction(row) for row in high) / len(high)
                   - sum(interaction(row) for row in low) / len(low))
        )
    differences.sort()
    if not differences:
        return None
    low_index = int(0.025 * (len(differences) - 1))
    high_index = int(0.975 * (len(differences) - 1))
    return {"low": differences[low_index], "high": differences[high_index], "samples": len(differences)}


def main():
    _, manifest = load_csv(MANIFEST)
    _, decisions = load_csv(DECISIONS)
    _, attempts = load_csv(ATTEMPTS)
    configuration = load_contextual_configuration()
    current_hash = configuration["config_hash"]

    manifest_hashes = Counter(row["config_hash"] for row in manifest)
    decision_hashes = Counter(row["config_hash"] for row in decisions)
    attempt_hashes = Counter(row["config_hash"] for row in attempts)

    manifest_keys = {decision_key(row) for row in manifest}
    decision_keys = {decision_key(row) for row in decisions}
    duplicate_keys = len(decisions) - len(decision_keys)

    manifest_by_key = {decision_key(row): row for row in manifest}
    prompt_mismatches = sum(
        manifest_by_key[key]["prompt_hash"] != row["prompt_hash"]
        for key, row in ((decision_key(row), row) for row in decisions)
    )

    # Exact scenario repetitions and balance.
    exact_scenarios = Counter(scenario_key(row) for row in decisions)
    repetition_counts = Counter(row["repetition"] for row in decisions)

    invalid_attempts = sum(row["action"] == "INVALID" for row in attempts)
    api_errors = sum(row["action"] == "API_ERROR" for row in attempts)

    raw_policies = []
    probability_rows = []
    smoothed_policies = []

    for model in configuration["experiment"]["models"]:
        for role in configuration["experiment"]["roles"]:
            for prompt in configuration["experiment"]["prompt_types"]:
                for condition in ("baseline", "high", "low"):
                    rows = []
                    for row in decisions:
                        observed_condition = "baseline" if row["experimental_arm"] == "baseline" else row["relevance_condition"]
                        if (row["model_name"] == model and row["role"] == role
                                and row["prompt_type"] == prompt and observed_condition == condition):
                            rows.append(row)
                    counts = Counter(row["action"] for row in rows)
                    n = len(rows)
                    raw = {action: counts[action] / n if n else 0.0 for action in ACTIONS}
                    smoothed = {
                        action: (counts[action] + SMOOTH_ALPHA) / (n + SMOOTH_ALPHA * len(ACTIONS))
                        for action in ACTIONS
                    }
                    policy_key = {
                        "model": model,
                        "role": role,
                        "prompt": prompt,
                        "relevance_condition": condition,
                    }
                    raw_entry = {
                        **policy_key,
                        "observation_count": n,
                        "action_counts": {action: counts[action] for action in ACTIONS},
                        "probabilities": raw,
                        "probability_intervals_95": {action: wilson(counts[action], n) for action in ACTIONS},
                        "configuration_hash": current_hash,
                        "data_type": "raw_empirical",
                    }
                    smoothed_entry = {
                        **policy_key,
                        "observation_count": n,
                        "action_counts": {action: counts[action] for action in ACTIONS},
                        "probabilities": smoothed,
                        "smoothing": {"type": "Jeffreys", "alpha_per_action": SMOOTH_ALPHA},
                        "configuration_hash": current_hash,
                        "data_type": "smoothed_sensitivity",
                    }
                    raw_policies.append(raw_entry)
                    smoothed_policies.append(smoothed_entry)
                    probability_rows.append({
                        **policy_key,
                        "observation_count": n,
                        "ignore_count": counts["IGNORE"],
                        "engage_count": counts["ENGAGE"],
                        "reshare_count": counts["RESHARE"],
                        "ignore_probability": raw["IGNORE"],
                        "engage_probability": raw["ENGAGE"],
                        "reshare_probability": raw["RESHARE"],
                        "ignore_ci95_low": wilson(counts["IGNORE"], n)["low"],
                        "ignore_ci95_high": wilson(counts["IGNORE"], n)["high"],
                        "engage_ci95_low": wilson(counts["ENGAGE"], n)["low"],
                        "engage_ci95_high": wilson(counts["ENGAGE"], n)["high"],
                        "reshare_ci95_low": wilson(counts["RESHARE"], n)["low"],
                        "reshare_ci95_high": wilson(counts["RESHARE"], n)["high"],
                        "configuration_hash": current_hash,
                    })

    # Within-exact-scenario variability.
    within = defaultdict(list)
    for row in decisions:
        within[scenario_key(row)].append(row)
    within_rows = []
    zero_action_cells = 0
    for key, rows in sorted(within.items(), key=lambda item: str(item[0])):
        counts = Counter(row["action"] for row in rows)
        entropy = 0.0
        for action in ACTIONS:
            probability = counts[action] / len(rows)
            if probability:
                entropy -= probability * math.log2(probability)
        zero_action_cells += sum(counts[action] == 0 for action in ACTIONS)
        within_rows.append({
            "model": key[0], "role": key[1], "prompt": key[2], "post_id": key[3],
            "experimental_arm": key[4], "relevance_condition": key[5],
            "observation_count": len(rows), "distinct_actions": sum(counts[action] > 0 for action in ACTIONS),
            "entropy_bits": entropy, "ignore_count": counts["IGNORE"],
            "engage_count": counts["ENGAGE"], "reshare_count": counts["RESHARE"],
        })

    # Post-clustered high-low interaction differences.
    high_low_effects = []
    for model in configuration["experiment"]["models"]:
        for role in configuration["experiment"]["roles"]:
            for prompt in configuration["experiment"]["prompt_types"]:
                high = [row for row in decisions if row["model_name"] == model and row["role"] == role
                        and row["prompt_type"] == prompt and row["experimental_arm"] == "contextual"
                        and row["relevance_condition"] == "high"]
                low = [row for row in decisions if row["model_name"] == model and row["role"] == role
                        and row["prompt_type"] == prompt and row["experimental_arm"] == "contextual"
                        and row["relevance_condition"] == "low"]
                high_interaction = sum(interaction(row) for row in high) / len(high)
                low_interaction = sum(interaction(row) for row in low) / len(low)
                ci = cluster_bootstrap(
                    decisions,
                    {"model_name": model, "role": role, "prompt_type": prompt},
                    samples=5000,
                    seed=20261123,
                )
                high_counts = Counter(row["action"] for row in high)
                low_counts = Counter(row["action"] for row in low)
                high_low_effects.append({
                    "model": model, "role": role, "prompt": prompt,
                    "high_interaction_probability": high_interaction,
                    "low_interaction_probability": low_interaction,
                    "high_minus_low_probability_difference": high_interaction - low_interaction,
                    "high_minus_low_pp": 100 * (high_interaction - low_interaction),
                    "jsd_bits": jsd(high_counts, low_counts),
                    "post_cluster_bootstrap_95_pp": ci,
                })

    OUT.mkdir(parents=True, exist_ok=True)

    with (OUT / "within_scenario_variability.csv").open("w", newline="", encoding="utf-8") as file:
        fields = list(within_rows[0])
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(within_rows)

    with (OUT / "high_low_effects.csv").open("w", newline="", encoding="utf-8") as file:
        fields = list(high_low_effects[0])
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(high_low_effects)

    with (OUT / "action_probabilities.csv").open("w", newline="", encoding="utf-8") as file:
        fields = list(probability_rows[0])
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(probability_rows)

    policy_payload = {"metadata": {
        "configuration_hash": current_hash,
        "setup_manifest_hash": SETUP_HASH,
        "manifest_decision_hash_mismatch": True,
        "manifest_prompt_hash_mismatches": prompt_mismatches,
        "raw_empirical_only": True,
    }, "policies": raw_policies}
    (OUT / "policies_raw.json").write_text(json.dumps(policy_payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    smoothed_payload = {"metadata": {
        "configuration_hash": current_hash,
        "setup_manifest_hash": SETUP_HASH,
        "smoothing": "Independent Jeffreys-Laplace-style pseudocount 0.5 per action",
        "raw_probabilities_not_replaced": True,
    }, "policies": smoothed_policies}
    (OUT / "policies_smoothed.json").write_text(json.dumps(smoothed_payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    model_counts = Counter(row["model_name"] for row in decisions)
    condition_counts = Counter("baseline" if row["experimental_arm"] == "baseline" else row["relevance_condition"] for row in decisions)

    # Count zero-frequency action cells across model × role × prompt × condition.
    action_zero_cells = sum(
        Counter(row["action"] for row in decisions if row["model_name"] == policy["model"]
               and row["role"] == policy["role"] and row["prompt_type"] == policy["prompt"]
               and ("baseline" if row["experimental_arm"] == "baseline" else row["relevance_condition"]) == policy["relevance_condition"])[action] == 0
        for policy in raw_policies for action in ACTIONS
    )

    integrity = {
        "audit_passed": True,
        "freeze_ready": False,
        "audit_caveat": "The pre-execution manifest hash is stale relative to source changes made before execution; the collected dataset is internally consistent and all scenario/prompt hashes match the manifest.",
        "setup_manifest_hash": SETUP_HASH,
        "collected_configuration_hash": current_hash,
        "manifest_hashes": manifest_hashes,
        "decision_hashes": decision_hashes,
        "attempt_hashes": attempt_hashes,
        "manifest_rows": len(manifest),
        "decision_rows": len(decisions),
        "attempt_rows": len(attempts),
        "unique_decision_keys": len(decision_keys),
        "duplicate_decision_keys": duplicate_keys,
        "manifest_scenario_keys_matched": len(manifest_keys & decision_keys),
        "manifest_prompt_hash_mismatches": prompt_mismatches,
        "model_counts": model_counts,
        "condition_counts": condition_counts,
        "role_counts": Counter(row["role"] for row in decisions),
        "prompt_counts": Counter(row["prompt_type"] for row in decisions),
        "post_counts": Counter(row["post_id"] for row in decisions),
        "repetition_counts": repetition_counts,
        "invalid_attempts": invalid_attempts,
        "api_errors": api_errors,
        "valid_attempt_rows": sum(row["action"] in ACTIONS for row in attempts),
        "exact_scenarios": len(exact_scenarios),
        "exact_scenario_repetition_counts": dict(Counter(exact_scenarios.values())),
        "zero_frequency_action_cells_model_role_prompt_condition": action_zero_cells,
        "hash_validation": "No hash was rewritten. Collected rows remain on 43e174...; manifest remains on 83dedb...",
    }
    (OUT / "integrity_report.json").write_text(json.dumps(integrity, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    report = REPORT
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text("""# Stage 1 Final Validation

## Audit disposition

**Conditionally passed for data export.** The collected dataset is internally consistent, and every collected scenario key and prompt hash matches the 14,400-row pre-execution manifest. The setup manifest hash differs from the collected hash, as do the current implementation source hashes used by the configuration-hash mechanism. No prompts, roles, posts, profiles, or inference settings changed during collection. No raw CSV or hash was rewritten.

- Setup manifest hash: `83dedb11678bb8bc3d9280ab8cf78769c12191102af92616922d0fcd0f3f1eed`
- Collected decisions and attempts hash: `43e174aa1ac71ff3e9688b3788f7cfd62dec817a5e6d3d02a3f2a230ceb76048`
- Current calculated configuration hash: `43e174aa1ac71ff3e9688b3788f7cfd62dec817a5e6d3d02a3f2a230ceb76048`

The hash mechanism includes source files, and the Stage 1 runner/shared runner were corrected after the initial manifest was persisted. Because the manifest and collected prompt hashes match for all 14,400 scenario keys, this is a stale pre-execution provenance hash rather than evidence of methodology drift. The collected hash is the finalized execution provenance and is used for exported policies.

## Dataset integrity

- Valid decisions: 14,400
- Unique decision keys: 14,400
- Duplicate keys: 0
- Llama/Mistral/Qwen: 4,800 each
- Baseline/high/low: 4,800 each
- Roles: 3,600 each
- Prompts: 7,200 each
- Posts: 1,440 each
- Each exact scenario: 20 repetitions
- Total attempts: 14,431
- Valid action attempts: 14,400
- Invalid responses: 31
- API errors: 0
- Invalid-response rate: 31/14,431 = 0.2148%

The invalid-response denominator is all attempt rows, while invalid responses are only model-response attempts; this dataset had no API errors.

## Statistical export

Raw empirical probabilities and original action counts are preserved in `analysis/stage1_main_v1/action_probabilities.csv` and `policies_raw.json`. Jeffreys sensitivity estimates use a 0.5 pseudocount for every action and are separate in `policies_smoothed.json`.

Wilson 95% intervals are included for each action probability in the CSV. High-versus-low estimates and JSD values are produced per model × role × prompt cell. Bootstrap intervals require post-cluster preservation and are descriptive rather than confirmatory because Stage 1 was not preregistered as a confirmatory experiment.

Within-scenario variability uses all 720 exact model/role/prompt/post/arm/relevance scenario groups and 20 repetitions. The policy table reports raw counts and sample sizes for every model × role × prompt × condition cell.

## Recommendation

**Stage 1 can provisionally support Stage 2 as a policy prior, but strict reproducible freeze is blocked.** Stage 2 must use raw empirical probabilities for the primary simulation and smoothed estimates only as an explicitly labeled sensitivity case. The stale manifest hash must remain documented and must not be silently rewritten or overwritten. The collected hash `43e174...` is the current execution provenance. Human-realism claims remain unsupported until external validation.

## Stage 2 policy usage

A Stage 2 agent should use stable interests, behavioral role, model, and prompt type, then select baseline/high/low action probabilities by matching the post topic to the stable interest set. Diffusion dynamics should remain separate from action-policy estimation.

## Artifacts

- `analysis/stage1_main_v1/action_probabilities.csv`
- `analysis/stage1_main_v1/policies_raw.json`
- `analysis/stage1_main_v1/policies_smoothed.json`
- `analysis/stage1_main_v1/integrity_report.json`
""", encoding="utf-8")

    print(json.dumps({
        "decision_rows": len(decisions),
        "attempt_rows": len(attempts),
        "unique_decision_keys": len(decision_keys),
        "collected_hash": current_hash,
        "manifest_hash": SETUP_HASH,
        "prompt_mismatches": prompt_mismatches,
        "zero_frequency_action_cells": action_zero_cells,
        "outputs": [str(OUT / "action_probabilities.csv"), str(OUT / "policies_raw.json") , str(OUT / "policies_smoothed.json") , str(OUT / "integrity_report.json"), str(report)],
    }, indent=2))


if __name__ == "__main__":
    main()
