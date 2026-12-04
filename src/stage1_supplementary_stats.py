"""Supplementary Stage 1 statistics (audit S1-H1, S1-M1, S1-M2). Read-only on Stage 1 data.

Writes only to analysis/stage1_main_v1_supplement/:
  policy_cell_uncertainty.csv  per model x role x prompt x condition x action: naive Wilson
                               interval, post-cluster SE, ICC, design effect, effective n,
                               and a post-cluster bootstrap percentile interval.
  reshare_high_low.csv         RESHARE high-minus-low per model x role x prompt, paired by post:
                               post-paired t test (df = 9), bootstrap interval, Holm across 24.
The original Stage 1 exports and reports are not modified.
"""

import csv
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))

from stage2v2.analysis import holm  # noqa: E402
from stage2v2.policies import ACTIONS, DECISIONS, RAW_POLICIES, file_sha256, load_post_counts  # noqa: E402

OUT = Path("analysis/stage1_main_v1_supplement")
BOOTSTRAP = 10000
SEED = 20261127


def wilson(count, n, z=1.96):
    p = count / n
    den = 1 + z * z / n
    center = (p + z * z / (2 * n)) / den
    spread = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, center - spread), min(1.0, center + spread)


def main():
    before = (file_sha256(DECISIONS), file_sha256(RAW_POLICIES))
    counts = load_post_counts()
    posts = sorted(counts)
    cells = sorted(counts[posts[0]])
    rng = np.random.default_rng(SEED)
    resample = rng.integers(0, len(posts), (BOOTSTRAP, len(posts)))  # shared post vectors
    OUT.mkdir(parents=True, exist_ok=True)

    rows = []
    for cell in cells:
        per_post = {a: np.array([counts[p][cell][a] for p in posts], dtype=float) for a in ACTIONS}
        reps = np.array([sum(counts[p][cell][a] for a in ACTIONS) for p in posts], dtype=float)
        n = reps.sum()
        m = reps[0]
        for action in ACTIONS:
            share = per_post[action] / reps
            total = per_post[action].sum()
            p = total / n
            low, high = wilson(total, n)
            cluster_se = share.std(ddof=1) / math.sqrt(len(posts))
            if 0 < p < 1:
                msb = m * ((share - p) ** 2).sum() / (len(posts) - 1)
                msw = (m * share * (1 - share)).sum() / (len(posts) * (m - 1))
                icc = max(0.0, (msb - msw) / (msb + (m - 1) * msw)) if msb + (m - 1) * msw > 0 else 0.0
            else:
                icc = float("nan")
            deff = 1 + (m - 1) * icc if not math.isnan(icc) else float("nan")
            boot = (per_post[action][resample].sum(axis=1) / reps[resample].sum(axis=1))
            rows.append({"model": cell[0], "role": cell[1], "prompt": cell[2], "condition": cell[3],
                         "action": action, "count": int(total), "n": int(n), "probability": p,
                         "wilson_low_naive": low, "wilson_high_naive": high,
                         "naive_se": math.sqrt(p * (1 - p) / n), "post_cluster_se": cluster_se,
                         "icc_post": icc, "design_effect": deff,
                         "effective_n": n / deff if deff and not math.isnan(deff) else float("nan"),
                         "post_bootstrap_low": float(np.quantile(boot, 0.025)),
                         "post_bootstrap_high": float(np.quantile(boot, 0.975)),
                         "zero_count": int(total == 0)})
    with (OUT / "policy_cell_uncertainty.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    effects = []
    for model, role, prompt in sorted({c[:3] for c in cells}):
        high = np.array([counts[p][(model, role, prompt, "high")]["RESHARE"] / 20 for p in posts])
        low = np.array([counts[p][(model, role, prompt, "low")]["RESHARE"] / 20 for p in posts])
        diff = high - low
        if diff.std(ddof=1) > 0:
            t, pvalue = stats.ttest_1samp(diff, 0.0)
        else:
            t, pvalue = (float("nan"), 1.0 if diff.mean() == 0 else 0.0)
        boot = diff[resample].mean(axis=1)
        effects.append({"model": model, "role": role, "prompt": prompt,
                        "reshare_high": high.mean(), "reshare_low": low.mean(),
                        "high_minus_low_pp": 100 * diff.mean(),
                        "posts_positive": int((diff > 0).sum()), "posts_negative": int((diff < 0).sum()),
                        "t_df9": t, "p_value": pvalue,
                        "bootstrap_low_pp": 100 * float(np.quantile(boot, 0.025)),
                        "bootstrap_high_pp": 100 * float(np.quantile(boot, 0.975))})
    adjusted = holm([e["p_value"] for e in effects])
    for effect, value in zip(effects, adjusted):
        effect["p_holm_24"] = value
    with (OUT / "reshare_high_low.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(effects[0]))
        writer.writeheader()
        writer.writerows(effects)

    after = (file_sha256(DECISIONS), file_sha256(RAW_POLICIES))
    if before != after:
        raise RuntimeError("Stage 1 inputs changed during analysis")
    finite = [r for r in rows if not math.isnan(r["design_effect"])]
    summary = {
        "stage1_inputs_unchanged": True,
        "policy_cells_x_actions": len(rows),
        "median_design_effect": float(np.median([r["design_effect"] for r in finite])),
        "median_effective_n": float(np.median([r["effective_n"] for r in finite])),
        "cells_cluster_se_over_2x_naive": int(sum(r["post_cluster_se"] > 2 * r["naive_se"] for r in finite)),
        "nondegenerate_cells": len(finite),
        "reshare_contrasts": len(effects),
        "reshare_contrasts_holm_below_0.05": int(sum(e["p_holm_24"] < 0.05 for e in effects)),
        "reshare_contrasts_exactly_zero": int(sum(e["high_minus_low_pp"] == 0 for e in effects)),
        "caveat": "10 post clusters: t and bootstrap inference are approximate; exploratory, not preregistered.",
    }
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
