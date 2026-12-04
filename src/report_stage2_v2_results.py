"""Tabulate Stage 2 v2 results from the analysis outputs (read-only on results/).

Writes reports/stage2_v2_results_tables.md. Reach is shown as % of network size (N).
Contrast intervals are the preregistered *reported* intervals (corrected, or conservative at
a variance boundary); '*' marks Holm-adjusted p < 0.05 within the contrast family.
Shapley intervals use the uncorrected (conservative) interval where the policy-variance
estimate sits at the zero boundary, mirroring the contrast reporting rule.
"""

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

from stage2v2.arms import enumerate_arms, load_config, matched_probabilities  # noqa: E402
from stage2v2.policies import load_post_counts, plugin_draw  # noqa: E402

KEY = ["family", "arm_a", "arm_b", "metric", "topology", "size", "placement"]
TOPS = ["ba", "er", "ws"]
PLACES = ["random", "sharer_hub", "sharer_periphery"]


def fmt(est, lo, hi, star=False):
    return f"{est:+.1f} [{lo:+.1f}, {hi:+.1f}]{'*' if star else ''}"


def md(df):
    cols = [str(c) for c in df.columns]
    lines = ["| " + " | ".join([df.index.name or ""] + cols) + " |",
             "|" + "---|" * (len(cols) + 1)]
    for idx, row in df.iterrows():
        lines.append("| " + " | ".join([str(idx)] + [str(v) for v in row.values]) + " |")
    return "\n".join(lines)


def arm_means(out):
    g = pd.read_csv(out / "primary_graph.csv",
                    usecols=["topology", "size", "realization", "placement", "arm", "reach"])
    g["placement"] = g["placement"].fillna("-")
    g["pct"] = g["reach"] / g["size"] * 100
    per_graph = g.groupby(["arm", "placement", "topology", "size", "realization"]).pct.mean()
    t = per_graph.groupby(["arm", "placement", "topology", "size"]).agg(["mean", "std"]).reset_index()
    t["cell"] = t.apply(lambda r: f"{r['mean']:.1f} ± {r['std'] / np.sqrt(20):.1f}", axis=1)
    t["col"] = t.topology.str.upper() + " N=" + t["size"].astype(str)
    w = t.pivot_table(index=["arm", "placement"], columns="col", values="cell", aggfunc="first")
    w.index = [f"{a} ({p})" for a, p in w.index]
    w.index.name = "arm (placement)"
    return w


def mean_reshare():
    cfg, d = load_config(), plugin_draw(load_post_counts())
    rows = {"homogeneous_pooled": d.pooled()["RESHARE"]}
    for a in enumerate_arms(cfg):
        if a["family"] in ("matched_role_only", "matched_per_agent"):
            rows[a["id"]] = matched_probabilities(a, d, 1, 8)["RESHARE"]
    return pd.Series(rows, name="mean P(RESHARE)")


def contrast_tables(c):
    c = c[c.metric == "reach"].copy()
    for k in ("estimate", "reported_ci_low", "reported_ci_high"):
        c[k] = c[k] / c["size"] * 100
    c["cell"] = [fmt(e, lo, hi, p < 0.05) for e, lo, hi, p in
                 zip(c.estimate, c.reported_ci_low, c.reported_ci_high, c.p_holm)]
    c["pair"] = c.arm_a + " − " + c.arm_b
    c["col"] = c.topology.str.upper() + " " + c.placement
    out = {}
    for (fam, size), sub in c.groupby(["family", "size"]):
        w = sub.pivot_table(index="pair", columns="col", values="cell", aggfunc="first")
        w = w[[f"{t.upper()} {p}" for t in TOPS for p in PLACES if f"{t.upper()} {p}" in w.columns]]
        w.index.name = "contrast (Δ reach, % of N)"
        out[(fam, size)] = w
    summary = c.groupby("family").agg(contrasts=("cell", "size"),
                                      holm_significant=("p_holm", lambda s: int((s < 0.05).sum())),
                                      conservative_interval=("reported_interval",
                                                             lambda s: int((s == "conservative").sum())))
    summary.index.name = "family (reach, all 18 strata)"
    return out, summary


def shapley_tables(s):
    s = s.copy()
    lo = np.where(s.policy_var_at_boundary, s.uncorrected_ci_low, s.ci_low)
    hi = np.where(s.policy_var_at_boundary, s.uncorrected_ci_high, s.ci_high)
    s["cell"] = [f"{e / n * 100:.1f} [{a / n * 100:.1f}, {b / n * 100:.1f}]"
                 for e, a, b, n in zip(s.estimate, lo, hi, s["size"])]
    tot = s.groupby(["topology", "size", "placement", "arm"]).estimate.transform("sum")
    s["share"] = s.estimate / tot
    out = {}
    for (top, size), sub in s.groupby(["topology", "size"]):
        w = sub.pivot_table(index=["arm", "placement"], columns="role", values="cell", aggfunc="first")
        w.index = [f"{a} ({p})" for a, p in w.index]
        w.index.name = "arm (placement)"
        out[(top, size)] = w
    shares = s.groupby(["placement", "role"]).share.mean().unstack().round(3)
    shares.index.name = "placement (mean share of v(full) − v(∅))"
    return out, shares, float(s.max_abs_efficiency_gap.max())


def robustness(out, primary):
    rows = []
    p = primary[primary.metric == "reach"]
    base = out / "sensitivity"
    for f in sorted(base.glob("*/analysis/contrasts.csv")):
        s = pd.read_csv(f)
        s = s[s.metric == "reach"].copy()
        # directed ER is compared against its undirected ER counterpart
        s["topology"] = s["topology"].replace({"er_directed": "er"})
        m = p.merge(s, on=KEY, suffixes=("_p", "_s"))
        if m.empty:
            continue
        sp = m.p_holm_p < 0.05
        ss = (m.p_holm_s if "p_holm_s" in m else m.p_value_s) < 0.05
        sig_both = sp & ss & (np.sign(m.estimate_p) == np.sign(m.estimate_s))
        width_p = m.reported_ci_high_p - m.reported_ci_low_p if "reported_ci_high_p" in m else np.nan
        width_s = (m.reported_ci_high_s - m.reported_ci_low_s) if "reported_ci_high_s" in m else (m.ci_high_s - m.ci_low_s)
        name = f.parent.parent.name
        inferential = "p_holm_s" in m and name.startswith("bootstrap")
        rows.append({
            "scenario": name,
            "evidence type": ("significance (policy layer re-estimated, Holm)" if inferential
                              else "direction/stability only (graph layer, no policy uncertainty)"),
            "matched contrasts": len(m),
            "same sign (primary abs Δ > 1% N)": f"{(np.sign(m.estimate_p) == np.sign(m.estimate_s))[m.estimate_p.abs() > m['size'] / 100].mean():.3f}",
            "primary Holm-sig.": int(sp.sum()),
            ("still Holm-sig., same sign" if inferential
             else "same sign and unadjusted p<0.05 (not inference)"): int(sig_both.sum()),
            "median CI width ratio (sens/primary)": f"{np.nanmedian(width_s / width_p):.2f}",
        })
    df = pd.DataFrame(rows).set_index("scenario")
    return df


def pair_significance(c):
    """Holm-significant strata (of 18; of the 6 random-placement strata) per M/P contrast pair."""
    c = c[(c.metric == "reach") & c.family.isin(["M_models", "P_prompts"])].copy()
    c["pp"] = c.estimate / c["size"] * 100
    c["sig"] = c.p_holm < 0.05
    g = c.groupby(["family", "arm_a", "arm_b"])
    t = pd.DataFrame({
        "Holm-sig. strata (of 18)": g.sig.sum().astype(int),
        "of which random placement (of 6)": c[c.placement == "random"].groupby(["family", "arm_a", "arm_b"]).sig.sum().astype(int),
        "strata with Δ > 0": g.pp.apply(lambda x: int((x > 0).sum())),
        "Δ range, % of N (all strata)": g.pp.apply(lambda x: f"{x.min():+.1f} to {x.max():+.1f}"),
    })
    t.index = [f"{f}: {a} − {b}" for f, a, b in t.index]
    t.index.name = "contrast"
    return t


def claim_ranges(c):
    """Ranges quoted in reports/stage2_v2_results.md (reach, % of N, N = 1000)."""
    c = c[(c.metric == "reach") & (c["size"] == 1000)].copy()
    c["pp"] = c.estimate / c["size"] * 100
    c["sig"] = c.p_holm < 0.05

    def rng(mask, label):
        x = c[mask]
        return {"claim": label, "n": len(x), "min": round(x.pp.min(), 1), "max": round(x.pp.max(), 1),
                "Holm-sig.": int(x.sig.sum())}

    fam, pl, top = c.family, c.placement, c.topology
    a, b = c.arm_a, c.arm_b
    rows = [
        rng((fam == "H_heterogeneity") & (pl == "random"), "H, random placement"),
        rng((fam == "H_heterogeneity") & (pl == "sharer_hub") & top.isin(["ba", "er"]), "H, hub, BA+ER"),
        rng((fam == "H_heterogeneity") & (pl == "sharer_hub") & (top == "ws"), "H, hub, WS"),
        rng((fam == "H_heterogeneity") & (pl == "sharer_periphery") & top.isin(["ba", "er"]), "H, periphery, BA+ER"),
        rng((fam == "H_heterogeneity") & (pl == "sharer_periphery") & (top == "ws"), "H, periphery, WS"),
        rng((a == "role_only:llama:detailed") & (b == "role_only:mistral:detailed"), "M, role-only Llama/det − Mistral/det"),
        rng((a == "role_only:llama:detailed") & (b == "role_only:qwen:detailed"), "M, role-only Llama/det − Qwen/det"),
        rng(a.isin(["role_only:llama:concise", "role_only:mistral:concise"]) & (b == "role_only:qwen:concise"),
            "M, role-only Llama/con & Mistral/con − Qwen/con"),
        rng(a.isin(["per_agent:llama:concise", "per_agent:mistral:concise"]) & (b == "per_agent:qwen:concise"),
            "M, per-agent Llama/con & Mistral/con − Qwen/con"),
        rng((a == "per_agent:llama:detailed") & (b == "per_agent:mistral:detailed"), "M, per-agent Llama/det − Mistral/det"),
        rng((a == "role_only:llama:detailed") & (b == "role_only:llama:concise"), "P, role-only Llama det − con"),
        rng((a == "per_agent:llama:detailed") & (b == "per_agent:llama:concise"), "P, per-agent Llama det − con"),
        rng((a == "per_agent:qwen:detailed") & (b == "per_agent:qwen:concise"), "P, per-agent Qwen det − con"),
        rng((fam == "R_relevance") & a.str.startswith("uniform"), "R, uniform high − low"),
        rng((fam == "R_relevance") & a.str.startswith("uniform") & a.str.contains("mistral"), "R, uniform high − low, Mistral"),
        rng((fam == "R_relevance") & a.str.startswith("per_agent"), "R, per-agent − uniform low"),
        rng(fam == "T_template_plus_context", "T, per-agent − role-only"),
    ]
    return pd.DataFrame(rows).set_index("claim")


def interests_effect(out):
    res = {}
    for name in ("interests_2", "interests_4"):
        f = out / "sensitivity" / name / "analysis" / "paired_vs_primary.csv"
        d = pd.read_csv(f)
        d = d[d.metric == "reach"]
        res[name] = (d.estimate / d["size"] * 100).set_axis(
            pd.MultiIndex.from_frame(d[["arm", "topology", "size", "placement"]]))
    m = pd.concat(res, axis=1).dropna()
    t = m.describe().T[["count", "min", "50%", "max"]].round(2)
    t["share > 0"] = [(m[col] > 0).mean().round(3) for col in m]
    t.loc["interests_4", "share > interests_2"] = (m.interests_4 > m.interests_2).mean().round(3)
    t.index.name = "Δ reach vs 1 interest, % of N"
    return t


def shapley_vs_reshare_mass(s):
    """Correlation of each role's Shapley share with its share of Σ_role P(RESHARE)."""
    from stage2v2.agents import ROLES  # noqa: F401
    d = plugin_draw(load_post_counts())
    s = s.copy()
    parts = s.arm.str.split(":", expand=True)
    s["fam"], s["model"], s["prompt"] = parts[0], parts[1], parts[2]

    def q(model, role, prompt, fam):
        if fam == "role_only":
            return d.get(model, role, prompt, "baseline")["RESHARE"]
        return (d.get(model, role, prompt, "high")["RESHARE"] + 7 * d.get(model, role, prompt, "low")["RESHARE"]) / 8

    s["q"] = [q(m, r, p, f) for m, r, p, f in zip(s.model, s.role, s.prompt, s.fam)]
    grp = ["topology", "size", "placement", "arm"]
    s["qshare"] = s.q / s.groupby(grp).q.transform("sum")
    s["share"] = s.estimate / s.groupby(grp).estimate.transform("sum")
    rows = []
    for pl, x in s.groupby("placement"):
        rows.append({"placement": pl, "corr(Shapley share, reshare-mass share)": round(np.corrcoef(x.share, x.qshare)[0, 1], 3),
                     "mean abs difference": round((x.share - x.qshare).abs().mean(), 3),
                     "non-sharer Shapley share (mean)": round(x[x.role != "sharer"].groupby(grp).share.sum().mean(), 3)})
    return pd.DataFrame(rows).set_index("placement")


def hub_ceiling(out):
    g = pd.read_csv(out / "primary_graph.csv", usecols=["topology", "size", "placement", "arm", "reach"])
    x = g[(g.placement == "sharer_hub") & (g["size"] == 1000)]
    m = x.groupby(["topology", "arm"]).reach.mean() / 10
    t = m.groupby(level=0).agg(arms="size", at_or_above_95pct=lambda v: int((v >= 95).sum()), max_pct=lambda v: round(v.max(), 1))
    t.index.name = "hub placement, N=1000"
    return t


def reach_vs_qbar(out):
    """Spearman rank correlation of mean P(RESHARE) and mean reach, random-placement arms."""
    d = plugin_draw(load_post_counts())
    q = {"homogeneous_pooled": d.pooled()["RESHARE"]}
    for a in enumerate_arms(load_config()):
        if a["family"].startswith("matched_"):
            q[a["id"]] = q[a["id"].replace("matched_", "")] = matched_probabilities(a, d, 1, 8)["RESHARE"]
    g = pd.read_csv(out / "primary_graph.csv", usecols=["topology", "size", "placement", "arm", "reach"])
    g = g[(g.placement.isna() | (g.placement == "random")) & g.arm.isin(q)]
    m = g.groupby(["topology", "size", "arm"]).reach.mean().reset_index()
    m["q"] = m.arm.map(q)
    t = m.groupby(["topology", "size"]).apply(
        lambda x: pd.Series({"arms": len(x), "spearman(q̄, reach)": round(x[["q", "reach"]].corr("spearman").iloc[0, 1], 3)}))
    t.index = [f"{a.upper()} N={b}" for a, b in t.index]
    t.index.name = "stratum (random placement)"
    return t


def paired_tables(out):
    res = {}
    for name in ("ic_grid", "lt_grid"):
        f = out / "sensitivity" / name / "analysis" / "paired_vs_primary.csv"
        if not f.exists():
            continue
        d = pd.read_csv(f)
        d = d[d.metric == "reach"]
        d["pct"] = d.sensitivity_mean / d["size"] * 100
        d["col"] = d.topology.str.upper() + " N=" + d["size"].astype(str)
        w = d.pivot_table(index="arm", columns="col", values="pct").round(1)
        w.index.name = f"{name}: mean reach, % of N"
        res[name] = w
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output-dir", default="results/stage2_v2")
    ap.add_argument("--report", default="reports/stage2_v2_results_tables.md")
    a = ap.parse_args(argv)
    out = Path(a.output_dir)
    c = pd.read_csv(out / "analysis" / "contrasts.csv")
    s = pd.read_csv(out / "analysis" / "shapley.csv")
    trunc = pd.read_csv(out / "analysis" / "truncation.csv")

    parts = ["# Stage 2 v2 — results tables (generated by src/report_stage2_v2_results.py)", "",
             "Reach = unique exposed nodes incl. seeds, as % of N. Contrast cells: estimate "
             "[reported 95% interval], * = Holm p < 0.05 within family. Arm means: mean ± SE "
             "over 20 graph realizations (graph layer, Stage 1 plug-in policies).", "",
             f"Truncated runs (primary analysis): {int(trunc.filter(like='trunc').select_dtypes('number').sum().sum())}", ""]
    parts += ["## 1. Mean P(RESHARE) of each policy (plug-in)", "",
              md(mean_reshare().round(4).to_frame()), ""]
    parts += ["## 2. Mean reach by arm", "", md(arm_means(out)), ""]
    tabs, summ = contrast_tables(c)
    parts += ["## 3. Contrast families — summary", "", md(summ), ""]
    for (fam, size), w in sorted(tabs.items()):
        parts += [f"### {fam}, N={size}", "", md(w), ""]
    stabs, shares, gap = shapley_tables(s)
    parts += ["## 4. Shapley role contributions (non-resharing reference; % of N)", "",
              f"Max |efficiency gap| = {gap:.2e}.", "", md(shares), ""]
    for (top, size), w in sorted(stabs.items()):
        parts += [f"### Shapley, {top.upper()} N={size}", "", md(w), ""]
    parts += ["### Shapley share vs Stage 1 reshare-mass share", "", md(shapley_vs_reshare_mass(s)), ""]
    mm_path = out / "sensitivity" / "shapley_mean_matched" / "analysis" / "shapley.csv"
    if mm_path.exists():
        mm = pd.read_csv(mm_path)
        mm = mm[mm["size"] == 1000]
        mt = (mm.assign(pct=mm.estimate / mm["size"] * 100)
              .groupby(["placement", "role"]).pct.mean().unstack().round(1))
        mt.index.name = "mean-matched reference, N=1000: mean φ over arms and topologies, % of N"
        parts += ["### Shapley under the mean-matched reference (sensitivity)", "", md(mt), ""]
    parts += ["## 5. Sensitivity scenarios vs primary (reach contrasts)", "",
              "Only bootstrap_topic_clusters re-estimates policy uncertainty, so only it speaks to "
              "robustness of statistical significance; its point estimates equal the primary ones by "
              "construction (same-sign = 1 trivially). Graph-layer scenarios carry no policy "
              "uncertainty: they test robustness of effect directions/magnitudes only.", "",
              md(robustness(out, c)), ""]
    parts += ["### Interests per agent: Δ reach vs primary (1 interest)", "", md(interests_effect(out)), ""]
    parts += ["## 6. Verification tables for ranges quoted in the report", "",
              "### Ranges (reach, % of N, N = 1000)", "", md(claim_ranges(c)), "",
              "### Holm significance per model/prompt pair", "", md(pair_significance(c)), "",
              "### Hub-placement ceiling", "", md(hub_ceiling(out)), "",
              "### Reach vs mean reshare propensity", "", md(reach_vs_qbar(out)), ""]
    for name, w in paired_tables(out).items():
        parts += [f"### {name}", "", md(w), ""]
    Path(a.report).write_text("\n".join(parts))
    print(f"wrote {a.report}")


if __name__ == "__main__":
    raise SystemExit(main())
