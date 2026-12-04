"""Final offline validation of the Stage 2 v2 design (no experiment launch, no API calls).

Writes reports/stage2_v2_validation.json. Checks:
  A. full enumeration of every planned run key (primary, Shapley, sensitivity), uniqueness
  B. posts/topics and agent interests drive per-agent policy selection
  C. Stage 1 bootstrap: shared post multiset per draw, preserved cross-condition dependence,
     topic-cluster alternative (descriptive only)
  D. bounded empirical check of the policy-layer noise correction (in memory, not saved as results)
  E. Stage 1 integrity
"""

import hashlib
import json
import statistics
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

from stage2v2 import runner  # noqa: E402
from stage2v2.agents import ROLES, assign_interests, load_topics, relevance_map  # noqa: E402
from stage2v2.analysis import analyze_contrasts  # noqa: E402
from stage2v2.arms import enumerate_arms, load_config, node_probabilities  # noqa: E402
from stage2v2.context import build_context  # noqa: E402
from stage2v2.policies import (DECISIONS, RAW_POLICIES, SMOOTHED_POLICIES, bootstrap_draw,  # noqa: E402
                               file_sha256, load_post_counts, plugin_draw)
from stage2v2.scenarios import all_scenarios, iter_keys, scenario_run_count, verify_all  # noqa: E402

OUT = Path("reports/stage2_v2_validation.json")


def enumerate_schedule(config, topics):
    """A. Enumerate every key; uniqueness via 64-bit BLAKE2b digests, with an exact string
    re-check of any digest collision."""
    per_scenario, digests, start = {}, [], time.time()
    for scenario in all_scenarios(config):
        count = 0
        for key in iter_keys(scenario, topics):
            digests.append(int.from_bytes(hashlib.blake2b(key.encode(), digest_size=8).digest(), "big"))
            count += 1
        name = f"{scenario['name']}/{scenario['layer']}"
        per_scenario[name] = {"enumerated": count, "closed_form": scenario_run_count(scenario, topics)}
    array = np.array(digests, dtype=np.uint64)
    array.sort()
    duplicate_digests = int((array[1:] == array[:-1]).sum())
    if duplicate_digests:
        strings = [k for s in all_scenarios(config) for k in iter_keys(s, topics)]
        exact_duplicates = len(strings) - len(set(strings))
    else:
        exact_duplicates = 0
    primary = sum(v["enumerated"] for k, v in per_scenario.items() if k.split("/")[0] in ("primary", "shapley"))
    return {"per_scenario": per_scenario,
            "all_match_closed_form": all(v["enumerated"] == v["closed_form"] for v in per_scenario.values()),
            "primary_and_shapley_enumerated": primary,
            "sensitivity_enumerated": len(digests) - primary,
            "total_enumerated": len(digests),
            "duplicate_digests": duplicate_digests, "exact_duplicate_keys": exact_duplicates,
            "seconds": round(time.time() - start, 1)}


def check_policy_selection(config, topics, post_topic, policy):
    """B. Posts act through their topic; agent interests decide high vs low per agent."""
    out = {"post_to_topic": post_topic}
    arms = {a["id"]: a for a in enumerate_arms(config)}
    arm = arms["per_agent:qwen:concise"]
    checks = []
    for topology in ("er", "ba"):
        context = build_context(config, topology, 1000, 0, topics)
        roles = context.roles["random"]
        maps = {}
        for topic in topics:
            relevance = relevance_map(context.interests, topic)
            maps[topic] = relevance
            reshare, _ = node_probabilities(arm, policy, roles, relevance)
            mismatches = 0
            for node in range(1000):
                expected = "high" if topic in context.interests[node] else "low"
                want = policy.get("qwen", roles[node], "concise", expected)["RESHARE"]
                mismatches += relevance[node] != expected or reshare[node] != want
            checks.append({"topology": topology, "topic": topic, "high_share": relevance.count("high") / 1000,
                           "selection_mismatches": mismatches})
        distinct_maps = len({maps[t] for t in topics})
        same_topic_posts_identical = all(
            maps[post_topic[a]] == maps[post_topic[b]] for a, b in ((1, 7), (2, 10)))
        out[f"{topology}_distinct_relevance_maps_over_8_topics"] = distinct_maps
        out[f"{topology}_posts_sharing_topic_identical"] = same_topic_posts_identical
        # Outcome-level effect: per-agent reach varies across topics within a graph/replicate.
        from stage2v2.mechanisms import run_policy
        from stage2v2.streams import node_uniforms
        u = node_uniforms(context.key, 0, 1000)
        reaches = {}
        for topic in topics:
            reshare, engage = node_probabilities(arm, policy, roles, maps[topic])
            reaches[topic] = run_policy(context.graph, context.seeds, reshare, engage, u, 200).reach
        out[f"{topology}_per_agent_reach_by_topic_rep0"] = reaches
    out["selection_checks"] = checks
    out["total_selection_mismatches"] = sum(c["selection_mismatches"] for c in checks)
    key = {"topology": "er", "size": 1000, "realization": 0}
    for count in (1, 2, 4):
        interests = assign_interests(key, 1000, topics, count)
        out[f"mean_high_share_interests_{count}"] = statistics.mean(
            relevance_map(interests, t).count("high") / 1000 for t in topics)
    out["note"] = ("Stage 1 policies depend on the post only through high/low relevance, so posts affect "
                   "diffusion only via which agents hold the post's topic; posts 1/7 and 2/10 share topics "
                   "and are therefore one design topic each (8 topics). Role-only, uniform-relevance, "
                   "homogeneous, IC and LT arms do not depend on the post by construction and are run once "
                   "per graph/replicate rather than duplicated across posts.")
    return out


def check_bootstrap(post_counts, post_topic, draws=1000):
    """C. Shared post multiset, preserved dependence, topic-cluster alternative."""
    posts = sorted(post_counts)
    cells = sorted(post_counts[posts[0]])
    reconstruction_failures = 0
    for b in range(1, draws + 1):
        draw = bootstrap_draw(post_counts, b)
        for cell in cells:
            for action in ("IGNORE", "ENGAGE", "RESHARE"):
                if draw.counts[cell][action] != sum(post_counts[p][cell][action] for p in draw.sampled_posts):
                    reconstruction_failures += 1
    rows = []
    rng = np.random.default_rng(1)
    for model in ("llama", "mistral", "qwen"):
        for role in ROLES:
            for prompt in ("concise", "detailed"):
                hi_p = np.array([post_counts[p][(model, role, prompt, "high")]["RESHARE"] / 20 for p in posts])
                lo_p = np.array([post_counts[p][(model, role, prompt, "low")]["RESHARE"] / 20 for p in posts])
                if hi_p.std() == 0 or lo_p.std() == 0:
                    continue
                hi_b, lo_b, hi_t = [], [], []
                for b in range(1, draws + 1):
                    d = bootstrap_draw(post_counts, b)
                    hi_b.append(d.get(model, role, prompt, "high")["RESHARE"])
                    lo_b.append(d.get(model, role, prompt, "low")["RESHARE"])
                    hi_t.append(bootstrap_draw(post_counts, b, "topic", post_topic).get(model, role, prompt, "high")["RESHARE"])
                independent_lo = [lo_p[rng.integers(0, 10, 10)].mean() for _ in range(draws)]
                rows.append({"cell": f"{model}/{role}/{prompt}",
                             "post_level_corr_high_low": float(np.corrcoef(hi_p, lo_p)[0, 1]),
                             "shared_bootstrap_corr_high_low": float(np.corrcoef(hi_b, lo_b)[0, 1]),
                             "independent_resampling_corr_high_low": float(np.corrcoef(hi_b, independent_lo)[0, 1]),
                             "sd_high_post_cluster": float(np.std(hi_b, ddof=1)),
                             "sd_high_topic_cluster": float(np.std(hi_t, ddof=1))})
    frame = pd.DataFrame(rows)
    return {"draws_checked": draws, "reconstruction_failures": reconstruction_failures,
            "cells_with_variation_in_both_conditions": len(rows),
            "mean_abs_gap_post_vs_bootstrap_corr": float((frame["post_level_corr_high_low"]
                                                         - frame["shared_bootstrap_corr_high_low"]).abs().mean()),
            "mean_abs_corr_independent_resampling": float(frame["independent_resampling_corr_high_low"].abs().mean()),
            "median_sd_ratio_topic_over_post_cluster": float((frame["sd_high_topic_cluster"]
                                                              / frame["sd_high_post_cluster"]).median()),
            "cells": rows,
            "note": "Topic clustering is a prespecified sensitivity analysis; the approved primary "
                    "scheme (post clusters) is not changed on the basis of this comparison."}


def check_noise_correction(config, topics, draws=100):
    """D. Bounded in-memory diagnostic (ER n=200; 20 graphs x 10 replicates; panel graphs 0-4 x
    `draws` draws x replicates 0-2). Compares the policy layer with 1 replicate (previous design)
    and 3 replicates (Amendment C) on identical draws, and reassesses boundary estimates."""
    scenario_cfg = json.loads(json.dumps(config))
    scenario_cfg["network"]["sizes"] = [200]
    scenario_cfg["network"]["topologies"] = {"er": config["network"]["topologies"]["er"]}
    calibration = runner.load_calibration(Path("config/stage2/main_protocol_v2.yaml").read_bytes(),
                                          "results/stage2_v2/ic_calibration.json",
                                          plugin_draw(load_post_counts()).digest())
    from stage2v2.scenarios import find_scenario
    from stage2v2.analysis import contrast_families
    graph_s = find_scenario(scenario_cfg, "primary", "graph")
    policy_s = find_scenario(scenario_cfg, "primary", "policy")
    graph_rows, policy_rows = [], []
    runner._init_worker(scenario_cfg, graph_s, calibration)
    for realization in range(20):
        graph_rows += runner.compute_unit({"topology": "er", "size": 200, "realization": realization,
                                           "replicates": list(range(10)), "draws": [0]})
    runner._init_worker(scenario_cfg, policy_s, calibration)
    for realization in range(5):
        policy_rows += runner.compute_unit({"topology": "er", "size": 200, "realization": realization,
                                            "replicates": [0, 1, 2], "draws": list(range(1, draws + 1))})
    g, p = pd.DataFrame(graph_rows), pd.DataFrame(policy_rows)
    for frame in (g, p):
        frame["placement"] = frame["placement"].fillna("")
        frame["topic"] = frame["topic"].fillna("")
    families = [f for f in contrast_families() if f[0] in ("H_heterogeneity", "R_relevance", "M_models")]
    one = analyze_contrasts(g, p[p["replicate"] == 0], "reach", families)
    three = analyze_contrasts(g, p, "reach", families)
    one, three = one[one["placement"] == "random"], three[three["placement"] == "random"]
    key = ["family", "arm_a", "arm_b"]
    merged = one.merge(three, on=key, suffixes=("_r1", "_r3"))
    merged["noise_var_ratio_r3_over_r1"] = merged["policy_noise_var_r3"] / merged["policy_noise_var_r1"]
    boundary = merged[merged["policy_var_at_boundary_r1"]]
    cols = key + ["estimate_r3", "policy_noise_fraction_r1", "policy_noise_fraction_r3",
                  "policy_var_corrected_r1", "policy_var_corrected_r3", "policy_var_upper95_r3",
                  "policy_var_at_boundary_r3", "ci_low_r3", "ci_high_r3", "corrected_upper_ci_low_r3",
                  "corrected_upper_ci_high_r3", "uncorrected_ci_low_r3", "uncorrected_ci_high_r3",
                  "se_graph_r3", "sim_noise_var_per_run"]
    summary_cols = key + ["estimate_r3", "policy_noise_fraction_r1", "policy_noise_fraction_r3",
                          "noise_var_ratio_r3_over_r1", "se_graph_r3", "se_policy_r1", "se_policy_r3",
                          "ci_low_r3", "ci_high_r3", "corrected_upper_ci_low_r3", "corrected_upper_ci_high_r3",
                          "uncorrected_ci_low_r3", "uncorrected_ci_high_r3", "policy_var_at_boundary_r3"]
    # Separation check on real data: sigma_eps^2 is estimated independently from the spread over the
    # 3 replicates within each (graph, draw); the two-way interaction mean square at R = 1 and R = 3
    # must then imply the same graph x policy interaction variance and the same Var(mu).
    from stage2v2.analysis import _mom_policy_variance, contrast_deviations
    separation = []
    for family, arm_a, arm_b in families:
        dev = contrast_deviations(g, p, arm_a, arm_b)
        dev = dev[dev["placement"].isin(["random", ""])] if "placement" in dev else dev
        if dev.empty:
            continue
        cube = dev.pivot_table(index=["draw", "realization"], columns="replicate", values="delta", aggfunc="mean")
        # Three-way layout d[b, g, r] = mu_b + c[g, r] + gamma[g, b] + eps: c[g, r] (each replicate's own
        # draw-0 reference noise) is constant across draws and gamma[g, b] is constant across replicates,
        # so sigma_eps^2 is the draw x replicate interaction mean square within each graph.
        ms = []
        for _, block in cube.groupby(level="realization"):
            x = block.to_numpy()
            resid = x - x.mean(axis=1, keepdims=True) - x.mean(axis=0, keepdims=True) + x.mean()
            ms.append((resid ** 2).sum() / ((x.shape[0] - 1) * (x.shape[1] - 1)))
        sigma_eps2 = float(np.mean(ms))
        m1 = cube[0].unstack("realization").to_numpy()
        m3 = cube.mean(axis=1).unstack("realization").to_numpy()
        raw1, noise1, mu1 = _mom_policy_variance(m1)
        raw3, noise3, mu3 = _mom_policy_variance(m3)
        G = m1.shape[1]
        gamma_from_r1 = noise1 * G - sigma_eps2
        gamma_from_r3 = noise3 * G - sigma_eps2 / 3
        separation.append({"family": family, "arm_a": arm_a, "arm_b": arm_b, "sigma_eps2": sigma_eps2,
                           "interaction_var_from_r1": gamma_from_r1, "interaction_var_from_r3": gamma_from_r3,
                           "var_mu_r1": mu1, "var_mu_r3": mu3,
                           "noise_term_r1": noise1, "noise_term_r3": noise3,
                           "expected_noise_term_r3_given_r1": (gamma_from_r1 + sigma_eps2 / 3) / G})
    sep = pd.DataFrame(separation)
    sep_summary = {
        "contrasts": int(len(sep)),
        "median_abs_gap_interaction_var_r1_vs_r3": float((sep["interaction_var_from_r1"]
                                                         - sep["interaction_var_from_r3"]).abs().median()),
        "median_sigma_eps2": float(sep["sigma_eps2"].median()),
        "median_ratio_observed_to_expected_noise_term_r3": float(
            (sep["noise_term_r3"] / sep["expected_noise_term_r3_given_r1"]).median()),
        "median_interaction_var_r1": float(sep["interaction_var_from_r1"].median()),
        "median_interaction_var_r3": float(sep["interaction_var_from_r3"].median()),
        "share_contrasts_interaction_var_nonnegative_r3": float((sep["interaction_var_from_r3"] > -1e-9).mean()),
        "corr_var_mu_r1_r3": float(np.corrcoef(sep["var_mu_r1"], sep["var_mu_r3"])[0, 1]),
        "by_family_median": sep.groupby("family")[["sigma_eps2", "interaction_var_from_r1",
                                                   "interaction_var_from_r3", "var_mu_r1", "var_mu_r3"]]
                               .median().round(3).to_dict(orient="index"),
    }
    return {"variance_separation": sep_summary,
            "variance_separation_contrasts": sep.round(4).to_dict(orient="records"),
            "stratum": f"er/200/random placement; 20 graphs x 10 replicates; 5 panel graphs x {draws} draws",
            "contrasts": int(len(merged)),
            "median_noise_fraction_r1": float(merged["policy_noise_fraction_r1"].median()),
            "median_noise_fraction_r3": float(merged["policy_noise_fraction_r3"].median()),
            "median_noise_var_ratio_r3_over_r1": float(merged["noise_var_ratio_r3_over_r1"].median()),
            "boundary_estimates_r1": int(merged["policy_var_at_boundary_r1"].sum()),
            "boundary_estimates_r3": int(merged["policy_var_at_boundary_r3"].sum()),
            "reassessed_r1_boundary_contrasts": boundary[cols].round(4).to_dict(orient="records"),
            "all_contrasts": merged[summary_cols].round(4).to_dict(orient="records"),
            "note": "Bounded diagnostic only; not saved as experimental results and not used to choose any "
                    "parameter. A boundary (zero) variance-component estimate is not evidence of zero "
                    "policy uncertainty; see corrected_upper and conservative intervals."}


def main():
    config = load_config()
    topics, post_topic = load_topics()
    before = {str(p): file_sha256(p) for p in (DECISIONS, RAW_POLICIES, SMOOTHED_POLICIES)}
    report = {"plan": verify_all(config, topics)}
    report["plan"].pop("primary_plan", None)
    print("A. enumerating schedule ...", flush=True)
    report["A_schedule"] = enumerate_schedule(config, topics)
    post_counts = load_post_counts()
    policy = plugin_draw(post_counts)
    print("B. policy selection ...", flush=True)
    report["B_policy_selection"] = check_policy_selection(config, topics, post_topic, policy)
    print("C. bootstrap ...", flush=True)
    report["C_bootstrap"] = check_bootstrap(post_counts, post_topic)
    print("D. noise correction ...", flush=True)
    report["D_noise_correction"] = check_noise_correction(config, topics)
    after = {str(p): file_sha256(p) for p in (DECISIONS, RAW_POLICIES, SMOOTHED_POLICIES)}
    report["E_stage1_unchanged"] = before == after
    OUT.write_text(json.dumps(report, indent=2, default=float) + "\n", encoding="utf-8")
    summary = {
        "enumerated_primary_and_shapley": report["A_schedule"]["primary_and_shapley_enumerated"],
        "enumerated_sensitivity": report["A_schedule"]["sensitivity_enumerated"],
        "duplicate_keys": report["A_schedule"]["exact_duplicate_keys"],
        "duplicate_digests": report["A_schedule"]["duplicate_digests"],
        "all_match_closed_form": report["A_schedule"]["all_match_closed_form"],
        "selection_mismatches": report["B_policy_selection"]["total_selection_mismatches"],
        "bootstrap_reconstruction_failures": report["C_bootstrap"]["reconstruction_failures"],
        "median_noise_fraction_r1_vs_r3": (report["D_noise_correction"]["median_noise_fraction_r1"],
                                           report["D_noise_correction"]["median_noise_fraction_r3"]),
        "median_noise_var_ratio_r3_over_r1": report["D_noise_correction"]["median_noise_var_ratio_r3_over_r1"],
        "boundary_estimates_r1_vs_r3": (report["D_noise_correction"]["boundary_estimates_r1"],
                                        report["D_noise_correction"]["boundary_estimates_r3"]),
        "stage1_unchanged": report["E_stage1_unchanged"],
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
