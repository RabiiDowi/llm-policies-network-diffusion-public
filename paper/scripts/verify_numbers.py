"""Recompute the key numerical claims of the paper from the raw research outputs (read-only).

Prints a Markdown table (claim | value in paper | recomputed | status) used in paper/paper_validation.md.
Run with the project venv:  .venv/bin/python paper/scripts/verify_numbers.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
rows = []


def check(claim, paper, value, ok):
    rows.append((claim, paper, value, "OK" if ok else "MISMATCH"))


# ---------------- Stage 1
d = pd.read_csv(ROOT / "data/raw/stage1_main_v1/decisions.csv")
a = pd.read_csv(ROOT / "data/raw/stage1_main_v1/attempts.csv")
check("Valid Stage 1 decisions", "14,400", f"{len(d)} (all valid: {bool(d.is_valid.all())})", len(d) == 14400 and d.is_valid.all())
check("Attempts / invalid attempts", "14,431 / 31", f"{len(a)} / {int((~a.is_valid).sum())}", len(a) == 14431 and (~a.is_valid).sum() == 31)
sh = d.action.value_counts(normalize=True)
check("Action shares IGNORE/ENGAGE/RESHARE", "31.9 / 46.3 / 21.8%",
      f"{sh.IGNORE:.3f} / {sh.ENGAGE:.3f} / {sh.RESHARE:.3f}", (round(sh.IGNORE, 3), round(sh.ENGAGE, 3), round(sh.RESHARE, 3)) == (0.319, 0.463, 0.218))
check("Pooled RESHARE count", "3,142 of 14,400 (0.218)", int((d.action == "RESHARE").sum()), (d.action == "RESHARE").sum() == 3142)
base = d[d.relevance_condition == "not_applicable"]
q = base.assign(r=base.action.eq("RESHARE")).groupby(["model_name", "prompt_type", "role"]).r.mean()
shar = q.xs("sharer", level="role")
check("Baseline sharer P(RESHARE) range", "70.0–96.5%", f"{shar.min():.3f}–{shar.max():.3f}", (round(shar.min(), 3), round(shar.max(), 3)) == (0.7, 0.965))
non = q.drop("sharer", level="role")
exc = non.drop([("llama", "detailed", "viewer"), ("llama", "detailed", "socializer")])
check("Other baseline cells max (excl. Llama/det viewer, socializer)", "≤ 10.5%", f"{exc.max():.3f}", round(exc.max(), 3) == 0.105)
check("Llama/det viewer, socializer", "34.5%, 25.5%", f"{q['llama','detailed','viewer']:.3f}, {q['llama','detailed','socializer']:.3f}",
      (round(q["llama", "detailed", "viewer"], 3), round(q["llama", "detailed", "socializer"], 3)) == (0.345, 0.255))
mz = non.xs("mistral", level="model_name")
check("Mistral non-sharer baseline reshares", "0 of 200 per cell", f"max {mz.max():.3f}", mz.max() == 0)
rc = pd.crosstab(d.relevance_condition, d.action, normalize="index")
check("RESHARE high / low relevance", "23.9% / 15.5%", f"{rc.loc['high','RESHARE']:.3f} / {rc.loc['low','RESHARE']:.3f}",
      (round(rc.loc["high", "RESHARE"], 3), round(rc.loc["low", "RESHARE"], 3)) == (0.239, 0.155))
check("ENGAGE low → high relevance", "31.8% → 60.4%", f"{rc.loc['low','ENGAGE']:.3f} → {rc.loc['high','ENGAGE']:.3f}",
      (round(rc.loc["low", "ENGAGE"], 3), round(rc.loc["high", "ENGAGE"], 3)) == (0.318, 0.604))

# ---------------- Stage 2 contrasts
c = pd.read_csv(ROOT / "results/stage2_v2/analysis/contrasts.csv")
c = c[c.metric == "reach"].copy()
c["pp"] = c.estimate / c["size"] * 100
c["sig"] = c.p_holm < 0.05
check("Reach contrasts", "1,404", len(c), len(c) == 1404)
fam = c.groupby("family").sig.agg(["size", "sum"])
exp = {"H_heterogeneity": (216, 137), "M_models": (216, 130), "P_prompts": (108, 54), "R_relevance": (216, 88),
       "T_template_plus_context": (108, 84), "E_conventional": (432, 244), "A_legacy_pooled": (108, 70)}
for f, (n, s) in exp.items():
    check(f"Family {f}: contrasts / significant", f"{n} / {s}", f"{fam.loc[f,'size']} / {fam.loc[f,'sum']}", (fam.loc[f, "size"], fam.loc[f, "sum"]) == (n, s))
check("Total significant", "807", int(c.sig.sum()), c.sig.sum() == 807)
h = c[c.family == "H_heterogeneity"]
hr = h[h.placement == "random"]
check("H random: significant", "0 of 72", f"{int(hr.sig.sum())} of {len(hr)}", hr.sig.sum() == 0 and len(hr) == 72)
r1 = hr[hr["size"] == 1000].pp
check("H random N=1000 range", "−0.7 to +0.6 pp", f"{r1.min():.1f} to {r1.max():.1f}", (round(r1.min(), 1), round(r1.max(), 1)) == (-0.7, 0.6))
check("H random N=200 max |Δ|", "3.1 pp", f"{hr[hr['size']==200].pp.abs().max():.1f}", round(hr[hr["size"] == 200].pp.abs().max(), 1) == 3.1)
check("H random conservative intervals", "45 of 72", int((hr.reported_interval == "conservative").sum()), (hr.reported_interval == "conservative").sum() == 45)
check("H conservative intervals (all)", "54", int((h.reported_interval == "conservative").sum()), (h.reported_interval == "conservative").sum() == 54)
for pl, topo, lo, hi in [("sharer_hub", ["ba", "er"], 5.4, 27.7), ("sharer_hub", ["ws"], 2.9, 26.9),
                         ("sharer_periphery", ["ba", "er"], -41.5, -9.8), ("sharer_periphery", ["ws"], -15.5, -1.9)]:
    x = h[(h.placement == pl) & h.topology.isin(topo) & (h["size"] == 1000)].pp
    check(f"H {pl} {'/'.join(topo).upper()} N=1000 range", f"{lo} to {hi} pp", f"{x.min():.1f} to {x.max():.1f}",
          (round(x.min(), 1), round(x.max(), 1)) == (lo, hi))
hh = h[h.placement == "sharer_hub"]
check("H hub significant (all; N=1000)", "65 of 72; 36 of 36", f"{int(hh.sig.sum())} of {len(hh)}; {int(hh[hh['size']==1000].sig.sum())}",
      hh.sig.sum() == 65 and hh[hh["size"] == 1000].sig.sum() == 36)
hp = h[h.placement == "sharer_periphery"]
check("H periphery significant", "72 of 72", f"{int(hp.sig.sum())} of {len(hp)}", hp.sig.sum() == 72)
k1000 = c["size"] == 1000
place = h[(h.placement != "random") & (h["size"] == 1000)].pp.abs().median()
model = c[(c.family == "M_models") & k1000].pp.abs().median()
check("Median |Δ| placement (hub+periphery) vs models, N=1000", "17.8 vs 8.7 pp", f"{place:.1f} vs {model:.1f}", (round(place, 1), round(model, 1)) == (17.8, 8.7))
share = (c[(c.family == "M_models") & k1000].pp.abs() < place).mean()
check("Model contrasts below median placement effect, N=1000", "74%", f"{share:.2f}", round(share, 2) == 0.74)
m = c[c.family == "M_models"]
p = c[c.family == "P_prompts"]
r = c[c.family == "R_relevance"]
u = r[r.arm_a.str.startswith("uniform")]
u1 = u[u["size"] == 1000].pp
check("R uniform high−low: all positive; N=1000 range; significant", "all > 0; +1.5 to +32.1; 55 of 108",
      f"{bool((u.pp > 0).all())}; {u1.min():.1f} to {u1.max():.1f}; {int(u.sig.sum())} of {len(u)}",
      (u.pp > 0).all() and (round(u1.min(), 1), round(u1.max(), 1), u.sig.sum(), len(u)) == (1.5, 32.1, 55, 108))
for mod, s_ in [("mistral", 2), ("llama", 24), ("qwen", 29)]:
    x = u[u.arm_a.str.contains(f":{mod}:")]
    check(f"R uniform {mod} significant", f"{s_} of 36", f"{int(x.sig.sum())} of {len(x)}", x.sig.sum() == s_ and len(x) == 36)
xm = u[u.arm_a.str.contains(":mistral:") & (u["size"] == 1000)]
check("R uniform Mistral significant at N=1000", "0 of 18", f"{int(xm.sig.sum())} of {len(xm)}", xm.sig.sum() == 0)
ld = u[(u.arm_a == "uniform_relevance:llama:detailed:high") & (u.topology == "er") & (u["size"] == 1000) & (u.placement == "random")].pp.iloc[0]
check("R Llama/det ER random N=1000", "+20.4 pp", f"{ld:.1f}", round(ld, 1) == 20.4)
mix = r[r.arm_a.str.startswith("per_agent")]
check("R mix vs low range; significant", "+0.2 to +5.9; 33 of 108", f"{mix.pp.min():.1f} to {mix.pp.max():.1f}; {int(mix.sig.sum())} of {len(mix)}",
      (round(mix.pp.min(), 1), round(mix.pp.max(), 1), mix.sig.sum()) == (0.2, 5.9, 33))
t = c[c.family == "T_template_plus_context"]
t1 = t[t["size"] == 1000].pp
check("T all negative; N=1000 range; significant", "108 negative; −45.8 to −0.3; 84",
      f"{int((t.pp < 0).sum())} negative; {t1.min():.1f} to {t1.max():.1f}; {int(t.sig.sum())}",
      (t.pp < 0).all() and (round(t1.min(), 1), round(t1.max(), 1)) == (-45.8, -0.3) and t.sig.sum() == 84)
e = c[(c.family == "E_conventional") & c.arm_b.str.startswith("ic:reach")]
check("E vs reach-matched IC range", "up to +57 / down to −42 pp", f"{e.pp.max():.1f} / {e.pp.min():.1f}", (round(e.pp.max()), round(e.pp.min())) == (57, -42))

# ---------------- calibration, Shapley, runs
cal = json.loads((ROOT / "results/stage2_v2/ic_calibration.json").read_text())
ps = [s["reach_matched_probability"] for s in cal["strata"]]
check("IC p* range", "0.101–0.177", f"{min(ps):.3f}–{max(ps):.3f}", (round(min(ps), 3), round(max(ps), 3)) == (0.101, 0.177))
s = pd.read_csv(ROOT / "results/stage2_v2/analysis/shapley.csv")
check("Shapley max efficiency gap", "2.3 × 10⁻¹³", f"{s.max_abs_efficiency_gap.max():.2e}", round(s.max_abs_efficiency_gap.max(), 14) == 2.3e-13 or s.max_abs_efficiency_gap.max() < 2.35e-13)
check("Shapley rows at boundary / of which Mistral", "136 of 864 / 131", f"{int(s.policy_var_at_boundary.sum())} of {len(s)} / "
      f"{int((s.policy_var_at_boundary & s.arm.str.contains(':mistral:')).sum())}", s.policy_var_at_boundary.sum() == 136 and len(s) == 864)
ex = s[(s.topology == "er") & (s["size"] == 1000) & (s.placement == "random") & (s.arm == "role_only:qwen:concise")].set_index("role")
v = ex.loc["sharer"]
check("Shapley Qwen/con ER sharer [CI]", "51.1 [48.1, 53.6]", f"{v.estimate/10:.1f} [{v.ci_low/10:.1f}, {v.ci_high/10:.1f}]",
      (round(v.estimate / 10, 1), round(v.ci_low / 10, 1), round(v.ci_high / 10, 1)) == (51.1, 48.1, 53.6))
runs = 0
for mf in sorted((ROOT / "results/stage2_v2").rglob("*.manifest.json")):
    j = json.loads(mf.read_text())
    runs += j.get("rows", j.get("row_count", 0)) or 0
summary = json.loads((ROOT / "results/stage2_v2/analysis/summary.json").read_text())
check("Truncated runs (primary analysis)", "0", summary.get("truncated_runs"), summary.get("truncated_runs") == 0)


# ---------------- revision (audit M2, M4, M7, m17, Shapley text)
meta = [json.loads(l)["timestamp"] for l in open(ROOT / "data/raw/stage1_main_v1/request_metadata.jsonl")]
check("Stage 1 collection window (UTC)", "23 Nov 2026, 09:39–11:13", f"{min(meta)[:16]} – {max(meta)[11:16]}",
      min(meta).startswith("2026-11-23T09:39") and max(meta).startswith("2026-11-23T11:13"))
qq = d.assign(r=d.action.eq("RESHARE")).groupby(["model_name", "prompt_type", "relevance_condition", "role"]).r.mean().unstack()
margin = (qq["sharer"] - qq.drop(columns="sharer").max(axis=1)).min()
check("Sharer highest in every cell; min margin", "all; 0.345", f"{bool((qq.idxmax(axis=1) == 'sharer').all())}; {margin:.3f}",
      (qq.idxmax(axis=1) == "sharer").all() and round(margin, 3) == 0.345)
hi = qq.xs("high", level="relevance_condition")
lo = qq.xs("low", level="relevance_condition")
pa = ((hi + 7 * lo) / 8).mean(axis=1)
tabq = {("llama", "concise"): 0.1341, ("llama", "detailed"): 0.2183, ("mistral", "concise"): 0.0952,
        ("mistral", "detailed"): 0.1075, ("qwen", "concise"): 0.2397, ("qwen", "detailed"): 0.1964}
check("Per-agent q̄ = mean over roles of (P_high + 7 P_low)/8 (vs tables §1)", "definition",
      ", ".join(f"{k[0]}/{k[1]} {pa[k]:.4f}" for k in tabq), all(round(pa[k], 4) == v for k, v in tabq.items()))
shar_eff = pd.concat([q.xs("sharer", level="role"), ((hi["sharer"] + 7 * lo["sharer"]) / 8)])
check("Sharer reshare probability in role-only and per-agent policies", "0.381–0.965", f"{shar_eff.min():.3f}–{shar_eff.max():.3f}",
      (round(shar_eff.min(), 3), round(shar_eff.max(), 3)) == (0.381, 0.965))
sup = json.loads((ROOT / "analysis/stage1_main_v1_supplement/summary.json").read_text())
check("Stage 1 design effect / effective n / SE>2x naive of non-degenerate", "3.8 / ≈53 / 86 of 179",
      f"{sup['median_design_effect']:.2f} / {sup['median_effective_n']:.1f} / {sup['cells_cluster_se_over_2x_naive']} of {sup['nondegenerate_cells']}",
      round(sup["median_design_effect"], 1) == 3.8 and round(sup["median_effective_n"]) == 53 and sup["cells_cluster_se_over_2x_naive"] == 86 and sup["nondegenerate_cells"] == 179)
hl = pd.read_csv(ROOT / "analysis/stage1_main_v1_supplement/reshare_high_low.csv")
pos, zero, neg = int((hl.high_minus_low_pp > 0).sum()), int((hl.high_minus_low_pp == 0).sum()), int((hl.high_minus_low_pp < 0).sum())
sigc = hl[hl.p_holm_24 < 0.05]
r0 = sigc.iloc[0]
check("Stage 1 high−low cells: +/0/−; Holm-significant", "17 / 7 / 0; 1 (Llama/det viewer +22.0 [14.5, 29.5])",
      f"{pos} / {zero} / {neg}; {len(sigc)} ({r0.model}/{r0.prompt} {r0.role} {r0.high_minus_low_pp:+.1f} [{r0.bootstrap_low_pp:.1f}, {r0.bootstrap_high_pp:.1f}])",
      (pos, zero, neg, len(sigc)) == (17, 7, 0, 1) and r0.role == "viewer" and round(r0.high_minus_low_pp, 1) == 22.0)
zc = hl[hl.high_minus_low_pp == 0]
check("Zero cells: 6 Mistral non-sharer + Llama/concise socializer (6.0%)", "as stated",
      f"{int((zc.model == 'mistral').sum())} Mistral; others: " + ", ".join(f"{r.model}/{r.prompt} {r.role} {r.reshare_high:.3f}" for r in zc[zc.model != 'mistral'].itertuples()),
      (zc.model == "mistral").sum() == 6 and len(zc) == 7)
ms = hl[(hl.model == "mistral") & (hl.role == "sharer")].high_minus_low_pp.round(1).tolist()
check("Mistral sharer high−low", "+28.5, +40.0", ms, sorted(ms) == [28.5, 40.0])
cc = pd.read_csv(ROOT / "results/stage2_v2/analysis/contrasts.csv")
cs = cc[cc.metric == "cascade_size"].copy()
cs["pp"] = cs.estimate / cs["size"] * 100
cs["sig"] = cs.p_holm < 0.05
fam_c = cs.groupby("family").sig.sum()
exp_c = {"H_heterogeneity": 124, "M_models": 140, "P_prompts": 55, "R_relevance": 125, "T_template_plus_context": 85,
         "E_conventional": 233, "A_legacy_pooled": 59}
check("Cascade size: significant per family", str(exp_c), fam_c.to_dict(), all(fam_c[k] == v for k, v in exp_c.items()))
key = ["family", "arm_a", "arm_b", "topology", "size", "placement"]
jj = c.merge(cs[key + ["estimate", "sig"]], on=key, suffixes=("", "_c"))
agree = (np.sign(jj.estimate) == np.sign(jj.estimate_c)).mean()
check("Reach vs cascade: sign agreement; both / reach only / cascade only", "94.0%; 708 / 99 / 113",
      f"{agree*100:.1f}%; {int((jj.sig & jj.sig_c).sum())} / {int((jj.sig & ~jj.sig_c).sum())} / {int((~jj.sig & jj.sig_c).sum())}",
      round(agree * 100, 1) == 94.0 and ((jj.sig & jj.sig_c).sum(), (jj.sig & ~jj.sig_c).sum(), (~jj.sig & jj.sig_c).sum()) == (708, 99, 113))
hc = cs[cs.family == "H_heterogeneity"]
for pl, topo, lo_, hi_, nsig in [("sharer_hub", ["ba", "er"], 2.6, 7.4, None), ("sharer_hub", ["ws"], 0.4, 8.2, None),
                                 ("sharer_periphery", ["ba", "er"], -14.7, -1.6, None), ("sharer_periphery", ["ws"], -6.8, -0.4, None)]:
    x = hc[(hc.placement == pl) & hc.topology.isin(topo) & (hc["size"] == 1000)].pp
    check(f"Cascade H {pl} {'/'.join(topo).upper()} N=1000 range", f"{lo_} to {hi_} pp", f"{x.min():.1f} to {x.max():.1f}",
          (round(x.min(), 1), round(x.max(), 1)) == (lo_, hi_))
check("Cascade H hub / periphery significant", "61 of 72 / 62 of 72",
      f"{int(hc[hc.placement=='sharer_hub'].sig.sum())} / {int(hc[hc.placement=='sharer_periphery'].sig.sum())}",
      (hc[hc.placement == "sharer_hub"].sig.sum(), hc[hc.placement == "sharer_periphery"].sig.sum()) == (61, 62))
hcr = hc[(hc.placement == "random") & hc.sig]
x = hcr.iloc[0]
check("Cascade H random significant", "1 of 72: RO Llama/det ER N=1000 +0.24 [0.19, 0.82], Holm p 0.037",
      f"{len(hcr)}: {x.arm_a} {x.topology} {x['size']} {x.pp:+.2f} [{x.reported_ci_low/x['size']*100:.2f}, {x.reported_ci_high/x['size']*100:.2f}] p_holm {x.p_holm:.3f}",
      len(hcr) == 1 and x.arm_a == "role_only:llama:detailed" and round(x.pp, 2) == 0.24 and round(x.p_holm, 3) == 0.037)
k1 = cs["size"] == 1000
mp_ = hc[(hc.placement != "random") & (hc["size"] == 1000)].pp.abs().median()
mm_ = cs[(cs.family == "M_models") & k1].pp.abs().median()
check("Cascade median |Δ| placement vs models, N=1000", "4.5 vs 5.8 pp", f"{mp_:.1f} vs {mm_:.1f}", (round(mp_, 1), round(mm_, 1)) == (4.5, 5.8))


# ---------------- post-analysis boundary correction and multiple-testing sensitivity (paper §4.3, §5.10)
bcx = pd.read_csv(ROOT / "paper/boundary_correction/contrasts_boundary_corrected.csv")
bp = bcx[bcx.source == "primary"].copy()
bp["pp"] = bp.estimate / bp["size"] * 100
br = bp[bp.metric == "reach"]
bcs = bp[bp.metric == "cascade_size"]
s_ = lambda x, col: int((x[col] < 0.05).sum())
check("Boundary contrasts (reach / cascade size), all in H", "54 / 71",
      f"{int(br.boundary.sum())} / {int(bcs.boundary.sum())}; families {sorted(bp[bp.boundary].family.unique())}",
      (int(br.boundary.sum()), int(bcs.boundary.sum())) == (54, 71) and set(bp[bp.boundary].family) == {"H_heterogeneity"})
excl = (bp.reported_ci_low > 0) | (bp.reported_ci_high < 0)
check("p<0.05 vs reported CI excludes 0: disagreements before / after", "6 / 0",
      f"{int(((bp.p_value < 0.05) != excl).sum())} / {int(((bp.p_value_corrected < 0.05) != excl).sum())}",
      (int(((bp.p_value < 0.05) != excl).sum()), int(((bp.p_value_corrected < 0.05) != excl).sum())) == (6, 0))
hR = br[br.family == "H_heterogeneity"]
check("Corrected Holm reach: total; H; H random/hub/periphery", "806; 136; 0/65/71",
      f"{s_(br,'p_holm_corr')}; {s_(hR,'p_holm_corr')}; {s_(hR[hR.placement=='random'],'p_holm_corr')}/"
      f"{s_(hR[hR.placement=='sharer_hub'],'p_holm_corr')}/{s_(hR[hR.placement=='sharer_periphery'],'p_holm_corr')}",
      (s_(br, "p_holm_corr"), s_(hR, "p_holm_corr"), s_(hR[hR.placement == "random"], "p_holm_corr"),
       s_(hR[hR.placement == "sharer_hub"], "p_holm_corr"), s_(hR[hR.placement == "sharer_periphery"], "p_holm_corr")) == (806, 136, 0, 65, 71))
hC = bcs[bcs.family == "H_heterogeneity"]
check("Corrected Holm cascade: total; periphery; hub; random", "820; 61; 61; 1",
      f"{s_(bcs,'p_holm_corr')}; {s_(hC[hC.placement=='sharer_periphery'],'p_holm_corr')}; {s_(hC[hC.placement=='sharer_hub'],'p_holm_corr')}; {s_(hC[hC.placement=='random'],'p_holm_corr')}",
      (s_(bcs, "p_holm_corr"), s_(hC[hC.placement == "sharer_periphery"], "p_holm_corr"), s_(hC[hC.placement == "sharer_hub"], "p_holm_corr"),
       s_(hC[hC.placement == "random"], "p_holm_corr")) == (820, 61, 61, 1))
chg = hR[(hR.p_holm < 0.05) & (hR.p_holm_corr >= 0.05)].iloc[0]
check("Changed periphery contrast (reach)", "per-agent Mistral/con WS N=200, −1.6 pp, CI [−2.6, −0.5], p corr 0.0056",
      f"{chg.arm_a} {chg.topology} {chg['size']} {chg.pp:+.2f} [{chg.reported_ci_low/chg['size']*100:.2f}, {chg.reported_ci_high/chg['size']*100:.2f}] p {chg.p_value_corrected:.4f}",
      chg.arm_a == "per_agent:mistral:concise" and chg.topology == "ws" and chg["size"] == 200 and round(chg.p_value_corrected, 4) == 0.0056)
chc = hC[(hC.p_holm < 0.05) & (hC.p_holm_corr >= 0.05)].iloc[0]
check("Changed cascade contrast", "per-agent Qwen/det WS N=200, −1.2 pp, CI [−2.3, −0.2]",
      f"{chc.arm_a} {chc.topology} {chc['size']} {chc.pp:+.2f} [{chc.reported_ci_low/chc['size']*100:.2f}, {chc.reported_ci_high/chc['size']*100:.2f}]",
      chc.arm_a == "per_agent:qwen:detailed" and round(chc.pp, 1) == -1.2)
gone = hR[(hR.placement == "random") & (hR.p_bh < 0.05) & (hR.p_bh_corr >= 0.05)]
check("BH random-placement reach removed by correction", "2: +2.2 (Llama/con ER 200), −0.1 (Mistral/con WS 1000)",
      "; ".join(f"{x.arm_a} {x.topology} {x['size']} {x.pp:+.2f}" for _, x in gone.iterrows()), len(gone) == 2)
check("Reach (corrected): Holm / BH / BY totals", "806 / 1,039 / 895", f"{s_(br,'p_holm_corr')} / {s_(br,'p_bh_corr')} / {s_(br,'p_by_corr')}",
      (s_(br, "p_holm_corr"), s_(br, "p_bh_corr"), s_(br, "p_by_corr")) == (806, 1039, 895))
fam_ = lambda f: br[br.family == f]
check("R: Holm / BH / BY; M: Holm / BH / BY", "88/196/117; 130/160/147",
      f"{s_(fam_('R_relevance'),'p_holm_corr')}/{s_(fam_('R_relevance'),'p_bh_corr')}/{s_(fam_('R_relevance'),'p_by_corr')}; "
      f"{s_(fam_('M_models'),'p_holm_corr')}/{s_(fam_('M_models'),'p_bh_corr')}/{s_(fam_('M_models'),'p_by_corr')}",
      (s_(fam_("R_relevance"), "p_holm_corr"), s_(fam_("R_relevance"), "p_bh_corr"), s_(fam_("R_relevance"), "p_by_corr"),
       s_(fam_("M_models"), "p_holm_corr"), s_(fam_("M_models"), "p_bh_corr"), s_(fam_("M_models"), "p_by_corr")) == (88, 196, 117, 130, 160, 147))
check("H hub BH/BY; periphery BH/BY (corrected)", "71/67; 72/71",
      f"{s_(hR[hR.placement=='sharer_hub'],'p_bh_corr')}/{s_(hR[hR.placement=='sharer_hub'],'p_by_corr')}; "
      f"{s_(hR[hR.placement=='sharer_periphery'],'p_bh_corr')}/{s_(hR[hR.placement=='sharer_periphery'],'p_by_corr')}",
      (s_(hR[hR.placement == "sharer_hub"], "p_bh_corr"), s_(hR[hR.placement == "sharer_hub"], "p_by_corr"),
       s_(hR[hR.placement == "sharer_periphery"], "p_bh_corr"), s_(hR[hR.placement == "sharer_periphery"], "p_by_corr")) == (71, 67, 72, 71))
mu = br[(br.family == "R_relevance") & br.arm_a.str.startswith("uniform_relevance:mistral")]
check("Mistral uniform relevance: BH / BY", "31 / 4 of 36", f"{s_(mu,'p_bh_corr')} / {s_(mu,'p_by_corr')} of {len(mu)}",
      (s_(mu, "p_bh_corr"), s_(mu, "p_by_corr"), len(mu)) == (31, 4, 36))
jj2 = br.merge(bcs[key + ["p_holm_corr"]], on=key, suffixes=("", "_c"))
a_, b_ = jj2.p_holm_corr < 0.05, jj2.p_holm_corr_c < 0.05
check("Reach vs cascade overlap (corrected): both / reach only / cascade only", "707 / 99 / 113",
      f"{int((a_&b_).sum())} / {int((a_&~b_).sum())} / {int((~a_&b_).sum())}", (int((a_ & b_).sum()), int((a_ & ~b_).sum()), int((~a_ & b_).sum())) == (707, 99, 113))
tcx = bcx[(bcx.source == "topic_cluster") & (bcx.metric == "reach")]
jt = br.merge(tcx[key + ["p_holm_corr", "estimate"]], on=key, suffixes=("", "_tc"))
pr_ = jt[jt.p_holm_corr < 0.05]
kp = pr_[(pr_.p_holm_corr_tc < 0.05) & (np.sign(pr_.estimate) == np.sign(pr_.estimate_tc))]
check("Topic-cluster retention (corrected): all; H", "762/806; 134/136",
      f"{len(kp)}/{len(pr_)}; {int((kp.family=='H_heterogeneity').sum())}/{int((pr_.family=='H_heterogeneity').sum())}",
      (len(kp), len(pr_), int((kp.family == "H_heterogeneity").sum()), int((pr_.family == "H_heterogeneity").sum())) == (762, 806, 134, 136))

# ---------------- exploratory held-out prediction (paper §5.11)
hs = pd.read_csv(ROOT / "paper/prediction_analysis/heldout_summary.csv")
hp = pd.read_csv(ROOT / "paper/prediction_analysis/heldout_paired.csv")
jf = hs[hs.smoothing == "Jeffreys (0.5)"]
lp = jf[jf.scheme == "post"].set_index("predictor").log_loss_mean.round(3)
lt = jf[jf.scheme == "topic"].set_index("predictor").log_loss_mean.round(3)
order_ = ["pooled", "role", "model+prompt+role", "full cell"]
check("LOPO log-loss pooled/role/mpr/full", "1.061/0.730/0.679/0.582", "/".join(f"{lp[k]:.3f}" for k in order_),
      [lp[k] for k in order_] == [1.061, 0.730, 0.679, 0.582])
check("LOTO log-loss pooled/role/mpr/full", "1.069/0.745/0.696/0.596", "/".join(f"{lt[k]:.3f}" for k in order_),
      [lt[k] for k in order_] == [1.069, 0.745, 0.696, 0.596])
fc = jf[(jf.scheme == "post") & (jf.predictor == "full cell")].iloc[0]
check("Full-cell per-post log-loss range", "0.479–0.839", f"{fc.log_loss_min:.3f}–{fc.log_loss_max:.3f}",
      (round(fc.log_loss_min, 3), round(fc.log_loss_max, 3)) == (0.479, 0.839))
raw_fc = hs[(hs.scheme == "post") & (hs.predictor == "full cell") & (hs.smoothing == "raw (0)")].iloc[0]
check("Unsmoothed full cell: held-out decisions with p = 0", "30", int(raw_fc.zero_prob_decisions), int(raw_fc.zero_prob_decisions) == 30)
pll = hp[(hp.scheme == "post") & (hp.metric == "log_loss")]
check("Each richer predictor better on all held-out posts", "10/10 each", ", ".join(f"{x.comparison}: {x.folds_better}/{x.folds}" for x in pll.itertuples()),
      (pll.folds_better == 10).all())
print("| Claim | In paper | Recomputed | Status |\n|---|---|---|---|")
for row in rows:
    print("| " + " | ".join(str(x) for x in row) + " |")
bad = [r for r in rows if r[3] != "OK"]
print(f"\n{len(rows) - len(bad)} of {len(rows)} checks OK")
