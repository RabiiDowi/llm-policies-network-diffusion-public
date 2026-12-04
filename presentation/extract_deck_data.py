"""Extract every number used in the final presentation from the committed analysis outputs.

Read-only: reads Stage 1 decisions, results/stage2_v2/analysis/*.csv and the generated
results tables; writes presentation/deck_data.json. Run with the project venv:
    .venv/bin/python presentation/extract_deck_data.py
"""
import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "presentation" / "deck_data.json"
TABLES = (ROOT / "reports" / "stage2_v2_results_tables.md").read_text()

data = {}

# ---------------- Stage 1 ----------------
d = pd.read_csv(ROOT / "data/raw/stage1_main_v1/decisions.csv")
assert len(d) == 14400 and d.is_valid.all()
data["stage1"] = {
    "decisions": int(len(d)),
    "posts": int(d.post_id.nunique()),
    "topics": int(d.post_topic.nunique()),
    "action_share": d.action.value_counts(normalize=True).round(3).to_dict(),
}
base = d[d.relevance_condition == "not_applicable"]
rate = (base.assign(r=base.action.eq("RESHARE"))
        .groupby(["model_name", "prompt_type", "role"]).r.mean().unstack())
data["stage1"]["baseline_reshare_by_role"] = {
    f"{m}/{p}": {k: round(float(v), 3) for k, v in row.items()}
    for (m, p), row in rate.iterrows()
}
data["stage1"]["role_only_qbar"] = {f"{m}/{p}": round(float(v), 4) for (m, p), v in rate.mean(axis=1).items()}

# ---------------- arm means (generated table §2) ----------------
arm = {}
for line in TABLES.splitlines():
    m = "±" in line and re.match(r"\| ([a-z_:\[\]\.0-9,]+) \((random|sharer_hub|sharer_periphery|-)\) \|(.*)\|$", line)
    if m:
        vals = [float(x.split("±")[0]) for x in m.group(3).split("|")]
        cols = ["BA1000", "BA200", "ER1000", "ER200", "WS1000", "WS200"]
        arm[f"{m.group(1)}|{m.group(2)}"] = dict(zip(cols, vals))
data["arm_means"] = {k: v for k, v in arm.items() if k.startswith(("role_only:qwen:concise", "homogeneous", "ic:", "lt:"))}

# ---------------- contrasts (reach only, pp of N) ----------------
c = pd.read_csv(ROOT / "results/stage2_v2/analysis/contrasts.csv")
c = c[c.metric == "reach"].copy()
for col in ["estimate", "reported_ci_low", "reported_ci_high"]:
    c[col + "_pp"] = c[col] / c["size"] * 100
# Significance uses the boundary-corrected Holm p-values (post-analysis correction, paper/boundary_correction/;
# original committed p_holm kept in contrasts.csv). Only family H has corrected contrasts.
bc = pd.read_csv(ROOT / "paper/boundary_correction/contrasts_boundary_corrected.csv")
bc = bc[(bc.source == "primary") & (bc.metric == "reach")]
kcols = ["family", "arm_a", "arm_b", "topology", "size", "placement"]
c = c.merge(bc[kcols + ["p_holm_corr"]], on=kcols, how="left", validate="one_to_one")
assert c.p_holm_corr.notna().all()
c["sig"] = c.p_holm_corr < 0.05

fam = c.groupby("family").agg(n=("sig", "size"), sig=("sig", "sum")).astype(int)
data["family_counts"] = fam.to_dict(orient="index")
h = c[c.family == "H_heterogeneity"]
data["H_by_placement"] = {p: {"n": int(len(g)), "sig": int(g.sig.sum())} for p, g in h.groupby("placement")}

def pick(family, a, b, topo="er", size=1000, placement="random"):
    r = c[(c.family == family) & (c.arm_a == a) & (c.arm_b == b) & (c.topology == topo)
          & (c["size"] == size) & (c.placement == placement)]
    assert len(r) == 1, (family, a, b)
    r = r.iloc[0]
    return {"est": round(r.estimate_pp, 1), "lo": round(r.reported_ci_low_pp, 1),
            "hi": round(r.reported_ci_high_pp, 1), "sig": bool(r.sig), "p_holm": float(r.p_holm),
            "interval": r.reported_interval}

R = "role_only:"
data["forest_er1000_random"] = [
    ("Llama/det − Mistral/det", pick("M_models", R + "llama:detailed", R + "mistral:detailed")),
    ("Llama/det − Qwen/det", pick("M_models", R + "llama:detailed", R + "qwen:detailed")),
    ("Qwen/con − Llama/con", None),
    ("Qwen/con − Mistral/con", None),
    ("Llama/con − Mistral/con", pick("M_models", R + "llama:concise", R + "mistral:concise")),
    ("Mistral/det − Qwen/det", pick("M_models", R + "mistral:detailed", R + "qwen:detailed")),
    ("Llama: det − con", pick("P_prompts", R + "llama:detailed", R + "llama:concise")),
    ("Mistral: det − con", pick("P_prompts", R + "mistral:detailed", R + "mistral:concise")),
    ("Qwen: det − con", pick("P_prompts", R + "qwen:detailed", R + "qwen:concise")),
]
# Qwen/con − X/con = −(X/con − Qwen/con): flip sign and interval
for i, other in [(2, "llama"), (3, "mistral")]:
    r = pick("M_models", R + f"{other}:concise", R + "qwen:concise")
    data["forest_er1000_random"][i] = (data["forest_er1000_random"][i][0],
                                       {**r, "est": -r["est"], "lo": -r["hi"], "hi": -r["lo"]})

data["H_example_qwen_con_1000"] = {
    t: {p: pick("H_heterogeneity", R + "qwen:concise", "matched_role_only:qwen:concise", t, 1000, p)
        for p in ["random", "sharer_hub", "sharer_periphery"]} for t in ["ba", "er", "ws"]}

# ---------------- Shapley ----------------
s = pd.read_csv(ROOT / "results/stage2_v2/analysis/shapley.csv")
data["shapley_max_eff_gap"] = float(s.max_abs_efficiency_gap.max())
ex = s[(s.topology == "er") & (s["size"] == 1000) & (s.placement == "random") & (s.arm == R + "qwen:concise")]
data["shapley_example_qwen_con_er1000_random"] = {
    r.role: [round(r.estimate / 10, 1), round(r.ci_low / 10, 1), round(r.ci_high / 10, 1)] for r in ex.itertuples()}
# mean Shapley share of v(full) - v(empty), full precision (avoids double rounding in the slide table)
s["share"] = s.estimate / s.groupby(["topology", "size", "placement", "arm"]).estimate.transform("sum")
sh = s.groupby(["placement", "role"]).share.mean().unstack()
data["shapley_share"] = {p: {r: round(float(sh.loc[p, r]), 4) for r in ["debater", "sharer", "socializer", "viewer"]}
                         for p in ["random", "sharer_hub", "sharer_periphery"]}

OUT.write_text(json.dumps(data, indent=1, ensure_ascii=False))
print(json.dumps(data, indent=1, ensure_ascii=False))
