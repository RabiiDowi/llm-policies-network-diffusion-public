"""Post-analysis correction of boundary-variance p-values (read-only; no simulation, no API calls).

Problem (found after the preregistered analysis was run):
  For contrasts whose method-of-moments policy variance is at the zero boundary, the
  preregistered reporting rule (Amendment C5) reports the CONSERVATIVE interval, i.e. the
  percentile interval of  theta_hat + graph-bootstrap deviation + UNCORRECTED policy deviation,
  but src/stage2v2/analysis.py computed `p_value` from the CORRECTED draws, whose policy deviations
  are shrunk to zero at the boundary. Interval and p-value therefore used different uncertainty
  treatments for these contrasts.

Correction:
  For boundary contrasts, the p-value is recomputed from exactly the draws that define the reported
  conservative interval: combined_interval(graph_means, uncorrected_deltas) with the same seed and
  number of samples as the original analysis. Its p = 2 min{Pr(T <= 0), Pr(T >= 0)} (floored at
  1/20000), so "reported 95% interval excludes 0" and "p < 0.05" now agree by construction, as they
  already did for every non-boundary contrast. Non-boundary contrasts keep their original p-values.
  Holm (primary), Benjamini–Hochberg and Benjamini–Yekutieli are then re-applied within the original
  families, separately per outcome metric.

Validation before use: the script recomputes every H-family contrast (the only family with boundary
cases) from the stored run files with the analysis module's own functions and asserts that the
recomputed estimate, corrected p-value, corrected interval and conservative interval equal the
committed values. Original outputs are never modified; results go to paper/boundary_correction/.

Run:  .venv/bin/python paper/scripts/boundary_correction.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from stage2v2.analysis import (KEYS, _align, _graph_values, _policy_deviation, combined_interval,  # noqa: E402
                               contrast_families, correct_policy_deviations, holm, iter_row_chunks, concat_lean)

OUT = ROOT / "paper" / "boundary_correction"
OUT.mkdir(parents=True, exist_ok=True)
Q = 0.05


def bh(p):
    p = np.asarray(p, dtype=float)
    m = len(p)
    o = np.argsort(p)
    a = np.minimum.accumulate((p[o] * m / np.arange(1, m + 1))[::-1])[::-1]
    out = np.empty(m)
    out[o] = np.minimum(a, 1.0)
    return out


def by(p):
    return np.minimum(bh(p) * np.sum(1.0 / np.arange(1, len(p) + 1)), 1.0)


def read_arms(path, arms):
    parts = []
    for chunk in iter_row_chunks(path):
        keep = chunk[chunk["arm"].isin(arms)]
        if len(keep):
            parts.append(keep.copy())
    return concat_lean(parts)


def recompute_h(graph_rows, policy_rows, metric):
    """Same computation as analysis.analyze_contrasts for the H family, additionally returning the
    p-value of the conservative (uncorrected) combined distribution."""
    fams = [f for f in contrast_families() if f[0] == "H_heterogeneity"]
    graph_rows = graph_rows.copy()
    policy_rows = policy_rows.copy()
    for df in (graph_rows, policy_rows):
        df["placement"] = df["placement"].astype(str).replace("nan", "")
        df["topic"] = df["topic"].astype(str).replace("nan", "")
    rows = []
    for family, arm_a, arm_b in fams:
        a = _graph_values(graph_rows, arm_a, metric)
        b = _graph_values(graph_rows, arm_b, metric)
        paired = _align(a, b, KEYS + ["replicate", "placement"])
        paired["diff"] = paired[f"{metric}_a"] - paired[f"{metric}_b"]
        dev_a = _policy_deviation(graph_rows, policy_rows, arm_a, metric)
        dev_b = _policy_deviation(graph_rows, policy_rows, arm_b, metric)
        dev = _align(dev_a, dev_b, KEYS + ["replicate", "draw", "placement"])
        dev["delta"] = dev["dev_a"] - dev["dev_b"]
        for (topology, size, placement), stratum in paired.groupby(["topology", "size", "placement"]):
            graph_means = stratum.groupby("realization")["diff"].mean().to_numpy()
            d = dev[(dev["topology"] == topology) & (dev["size"] == size) & (dev["placement"] == placement)]
            matrix = d.pivot_table(index="draw", columns="realization", values="delta", aggfunc="mean")
            deltas, diag = correct_policy_deviations(matrix.to_numpy())
            raw = diag["uncorrected_deltas"]
            corr = combined_interval(graph_means, deltas)
            cons = combined_interval(graph_means, raw)
            rows.append({"family": family, "arm_a": arm_a, "arm_b": arm_b, "metric": metric,
                         "topology": topology, "size": size, "placement": placement or "-",
                         "re_estimate": corr["estimate"], "re_p_value": corr["p_value"],
                         "re_ci_low": corr["ci_low"], "re_ci_high": corr["ci_high"],
                         "re_uncorrected_ci_low": cons["ci_low"], "re_uncorrected_ci_high": cons["ci_high"],
                         "re_boundary": bool(diag["policy_var_at_boundary"]),
                         "p_value_conservative": cons["p_value"]})
    return pd.DataFrame(rows)


def run(label, contrasts_path, policy_path):
    committed = pd.read_csv(contrasts_path)
    h_arms = sorted({a for f in contrast_families() if f[0] == "H_heterogeneity" for a in f[1:]})
    graph_rows = read_arms(ROOT / "results/stage2_v2/primary_graph.csv", h_arms)
    policy_rows = read_arms(policy_path, h_arms)
    re = pd.concat([recompute_h(graph_rows, policy_rows, m) for m in ("reach", "cascade_size")])
    del graph_rows, policy_rows
    key = ["family", "arm_a", "arm_b", "metric", "topology", "size", "placement"]
    committed["size"] = committed["size"].astype(int)
    re["size"] = re["size"].astype(int)
    h = committed[committed.family == "H_heterogeneity"].merge(re, on=key, how="left", validate="one_to_one")
    assert h.re_p_value.notna().all() and len(h) == len(re), "recomputation does not cover all H contrasts"
    checks = {
        "estimate": np.allclose(h.estimate, h.re_estimate, rtol=0, atol=1e-6),
        "p_value": np.allclose(h.p_value, h.re_p_value, rtol=0, atol=1e-12),
        "ci": np.allclose(h.ci_low, h.re_ci_low, atol=1e-6) and np.allclose(h.ci_high, h.re_ci_high, atol=1e-6),
        "conservative_ci": np.allclose(h.uncorrected_ci_low, h.re_uncorrected_ci_low, atol=1e-6)
        and np.allclose(h.uncorrected_ci_high, h.re_uncorrected_ci_high, atol=1e-6),
        "boundary_flag": (h.policy_var_at_boundary.astype(bool) == h.re_boundary).all(),
    }
    assert all(checks.values()), (label, checks)
    out = committed.merge(re[key + ["p_value_conservative"]], on=key, how="left")
    b = out.policy_var_at_boundary.fillna(False).astype(bool)
    out["boundary"] = b
    out["p_value_corrected"] = np.where(b, out.p_value_conservative, out.p_value)
    out["p_holm_corr"] = np.nan
    out["p_holm_recheck"] = np.nan
    out["p_bh"] = np.nan
    out["p_by"] = np.nan
    out["p_bh_corr"] = np.nan
    out["p_by_corr"] = np.nan
    for (metric, fam), idx in out.groupby(["metric", "family"]).groups.items():
        out.loc[idx, "p_holm_recheck"] = holm(out.loc[idx, "p_value"])
        out.loc[idx, "p_holm_corr"] = holm(out.loc[idx, "p_value_corrected"])
        out.loc[idx, "p_bh"] = bh(out.loc[idx, "p_value"])
        out.loc[idx, "p_by"] = by(out.loc[idx, "p_value"])
        out.loc[idx, "p_bh_corr"] = bh(out.loc[idx, "p_value_corrected"])
        out.loc[idx, "p_by_corr"] = by(out.loc[idx, "p_value_corrected"])
    assert np.allclose(out.p_holm_recheck, out.p_holm), "Holm recheck failed"
    excl0 = (out.reported_ci_low > 0) | (out.reported_ci_high < 0)
    dual_before = int(((out.p_value < 0.05) != excl0).sum())
    dual_after = int(((out.p_value_corrected < 0.05) != excl0).sum())
    out["source"] = label
    return out, checks, dual_before, dual_after


results, notes = [], []
for label, cpath, ppath in [
    ("primary", ROOT / "results/stage2_v2/analysis/contrasts.csv", ROOT / "results/stage2_v2/primary_policy.csv"),
    ("topic_cluster", ROOT / "results/stage2_v2/sensitivity/bootstrap_topic_clusters/analysis/contrasts.csv",
     ROOT / "results/stage2_v2/sensitivity/bootstrap_topic_clusters/policy.csv"),
]:
    out, checks, db, da = run(label, cpath, ppath)
    results.append(out)
    notes.append((label, checks, db, da))
    print(label, checks, "p<0.05 vs reported-CI-excludes-0 disagreements: before", db, "after", da, flush=True)

allr = pd.concat(results)
cols = ["source", "metric", "family", "arm_a", "arm_b", "topology", "size", "placement", "estimate",
        "reported_interval", "reported_ci_low", "reported_ci_high", "boundary", "p_value", "p_value_conservative",
        "p_value_corrected", "p_holm", "p_holm_corr", "p_bh", "p_bh_corr", "p_by", "p_by_corr"]
allr[cols].to_csv(OUT / "contrasts_boundary_corrected.csv", index=False)
print("wrote", OUT / "contrasts_boundary_corrected.csv")
