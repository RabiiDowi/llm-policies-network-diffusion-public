"""Summarise original vs boundary-corrected significance (reads paper/boundary_correction/contrasts_boundary_corrected.csv).
Writes paper/boundary_correction/summary.md and changed_contrasts.csv. Run: .venv/bin/python paper/scripts/boundary_correction_summary.py"""
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "paper" / "boundary_correction"
t = pd.read_csv(D / "contrasts_boundary_corrected.csv")
Q = 0.05
for k in ["holm", "bh", "by"]:
    t[f"sig_{k}"] = t[f"p_{k}"] < Q
    t[f"sig_{k}_corr"] = t[f"p_{k}_corr"] < Q
t["pp"] = t.estimate / t["size"] * 100
L = ["# Boundary-variance p-value correction: original vs corrected significance", "",
     "Post-analysis correction (not part of the preregistered execution). For the contrasts whose policy-variance estimate is at the "
     "zero boundary (family H only), p-values are recomputed from the same conservative bootstrap draws that define the reported interval; "
     "all other p-values are unchanged. Holm (primary), BH and BY are re-applied within the original families, per outcome. "
     "Source: `paper/scripts/boundary_correction.py` (validated against the committed outputs).", ""]
for src, g in t.groupby("source", sort=False):
    L += [f"## {src}", "", "| Outcome | Family | n | boundary | Holm orig → corr | BH orig → corr | BY orig → corr |", "|---|---|---|---|---|---|---|"]
    for (m, f), x in g.groupby(["metric", "family"]):
        L.append(f"| {m} | {f} | {len(x)} | {int(x.boundary.sum())} | {int(x.sig_holm.sum())} → {int(x.sig_holm_corr.sum())} | "
                 f"{int(x.sig_bh.sum())} → {int(x.sig_bh_corr.sum())} | {int(x.sig_by.sum())} → {int(x.sig_by_corr.sum())} |")
    for m, x in g.groupby("metric"):
        L.append(f"| {m} | **all** | {len(x)} | {int(x.boundary.sum())} | {int(x.sig_holm.sum())} → {int(x.sig_holm_corr.sum())} | "
                 f"{int(x.sig_bh.sum())} → {int(x.sig_bh_corr.sum())} | {int(x.sig_by.sum())} → {int(x.sig_by_corr.sum())} |")
    h = g[g.family == "H_heterogeneity"]
    L += ["", "| H by placement | Outcome | Holm orig → corr | BH orig → corr | BY orig → corr |", "|---|---|---|---|---|"]
    for (m, pl), x in h.groupby(["metric", "placement"]):
        L.append(f"| {pl} | {m} | {int(x.sig_holm.sum())}/72 → {int(x.sig_holm_corr.sum())}/72 | {int(x.sig_bh.sum())} → {int(x.sig_bh_corr.sum())} | "
                 f"{int(x.sig_by.sum())} → {int(x.sig_by_corr.sum())} |")
    L.append("")
ch = t[(t.sig_holm != t.sig_holm_corr) | (t.sig_bh != t.sig_bh_corr) | (t.sig_by != t.sig_by_corr)]
ch.to_csv(D / "changed_contrasts.csv", index=False)
L += ["## Every contrast whose significance changed under any procedure", "",
      "| Source | Outcome | Family | arm_a | Topology | N | Placement | Δ (pp of N) | reported 95% interval (pp) | p orig | p corr | Holm | BH | BY |",
      "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
f = lambda a, b: ("sig→ns" if a and not b else "ns→sig" if b and not a else ("sig" if a else "ns"))
for x in ch.sort_values(["source", "metric", "placement", "topology", "size"]).itertuples():
    L.append(f"| {x.source} | {x.metric} | {x.family} | {x.arm_a} | {x.topology} | {x.size} | {x.placement} | {x.pp:+.2f} | "
             f"[{x.reported_ci_low / x.size * 100:.2f}, {x.reported_ci_high / x.size * 100:.2f}] | {x.p_value:.5f} | {x.p_value_corrected:.5f} | "
             f"{f(x.sig_holm, x.sig_holm_corr)} | {f(x.sig_bh, x.sig_bh_corr)} | {f(x.sig_by, x.sig_by_corr)} |")
(D / "summary.md").write_text("\n".join(L) + "\n")
print("\n".join(L))
