"""Stage 2 v2 analysis: paired contrasts with combined graph + policy uncertainty, Holm
multiplicity control, truncation reporting, and Shapley attribution (protocol §7, Amendment A2).

Interval construction for a contrast in one stratum:
  theta_hat     = mean paired difference over graphs and replicates at the plug-in policy (draw 0)
  graph layer   = cluster bootstrap over graph realizations (all replicates kept together)
  policy layer  = delta_b = mean over panel graphs of [D(g, rep 0, draw b) - D(g, rep 0, draw 0)],
                  b = 1..B, common random numbers isolating Stage 1 sampling variability
  combined      = percentiles of theta_hat + (graph bootstrap deviation) + corrected delta_b

Why the policy deviations are corrected (no double counting of simulation noise):
The graph-cluster bootstrap of the graph-layer estimator already contains simulation
noise (divided by the 10 replicates) together with graph-to-graph variability. The policy
layer should add only Var_pi[theta(pi*)], the variability of the ensemble-mean effect under
Stage 1 resampling. Each panel deviation is modelled in a two-way layout
    d[b, g] = mu_b + c_g + e[b, g],
mu_b the policy effect common to all graphs, c_g a graph-specific offset CONSTANT across draws
(it contains the draw-0 reference run's own noise, which enters every d[b, g]), and e[b, g]
residual simulation noise plus graph x policy interaction. Only e contributes to the spread of
delta_b = mean_g d[b, g] beyond mu_b:
    Var_b(delta_b) = Var(mu) + Var(e) / G_p,
and Var(e) is estimated by the draw x graph interaction mean square (two-way random-effects
ANOVA without replication), giving Var(mu) = max(0, Var_b(delta_b) - MS_int / G_p).
(Amendment C4 corrects Amendment B2, which used the within-draw variance across graphs; that
also counted c_g, which does not vary across draws, and therefore over-corrected.) The deviations are shrunk toward
their mean by k = sqrt(Var(mu) / Var_b(delta_b)) before being combined.

With R replicates per panel graph (Amendment C, R = 3), d is first averaged over replicates;
s_b^2 is then the between-graph variance of replicate means, which estimates
sigma_gamma^2 + sigma_eps^2 / R, so the two-way estimator removes the
interaction and the (now R-fold smaller) simulation noise. sigma_eps^2 is also estimated directly from the
within-(graph, draw) spread over replicates and reported.

Three intervals are reported for every contrast (Amendment C):
  corrected        Var(mu) at its method-of-moments point estimate;
  corrected_upper  Var(mu) at the 95% upper bound of a bootstrap over draws of the estimate,
                   so a boundary estimate of 0 is never taken as "no policy uncertainty";
  conservative     no correction (all residual noise counted again: wider than necessary).

Remaining approximations: additivity of the two components; the policy effect is estimated
on the panel graphs; only 10 Stage 1 post clusters, so intervals under-cover and are
labelled approximate.
"""

import itertools
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .agents import ROLES
from .shapley import all_coalitions, efficiency_gap, shapley_values

ROLE_BASED = {"role_only", "uniform_relevance", "per_agent"}
KEYS = ["topology", "size", "realization"]
BOOTSTRAP_SAMPLES = 20000


def contrast_families(models=("llama", "mistral", "qwen"), prompts=("concise", "detailed")):
    families = []
    for m, p in itertools.product(models, prompts):
        families.append(("H_heterogeneity", f"role_only:{m}:{p}", f"matched_role_only:{m}:{p}"))
        families.append(("H_heterogeneity", f"per_agent:{m}:{p}", f"matched_per_agent:{m}:{p}"))
        families.append(("R_relevance", f"uniform_relevance:{m}:{p}:high", f"uniform_relevance:{m}:{p}:low"))
        families.append(("R_relevance", f"per_agent:{m}:{p}", f"uniform_relevance:{m}:{p}:low"))
        families.append(("T_template_plus_context", f"per_agent:{m}:{p}", f"role_only:{m}:{p}"))
        families.append(("A_legacy_pooled", f"role_only:{m}:{p}", "homogeneous_pooled"))
        for comparator in ("ic:reach_matched", "lt:uniform[0.0,1.0]"):
            families.append(("E_conventional", f"role_only:{m}:{p}", comparator))
            families.append(("E_conventional", f"per_agent:{m}:{p}", comparator))
    for family, p in itertools.product(("role_only", "per_agent"), prompts):
        for a, b in itertools.combinations(models, 2):
            families.append(("M_models", f"{family}:{a}:{p}", f"{family}:{b}:{p}"))
    for family, m in itertools.product(("role_only", "per_agent"), models):
        families.append(("P_prompts", f"{family}:{m}:detailed", f"{family}:{m}:concise"))
    return families


def apply_reporting_rule(table):
    """Amendment C5 reporting rule. A boundary (zero) estimate of the policy variance component
    is not evidence of zero uncertainty, and a percentile bootstrap is unreliable at the
    boundary, so whenever the method-of-moments estimate is at the boundary the CONSERVATIVE
    (uncorrected) interval is the reported one; otherwise the corrected interval is reported.
    All three intervals remain in the table."""
    table = table.copy()
    if "policy_var_at_boundary" not in table:
        table["reported_interval"] = "graph_only"
        table["reported_ci_low"], table["reported_ci_high"] = table["ci_low"], table["ci_high"]
        return table
    boundary = table["policy_var_at_boundary"].fillna(False).astype(bool)
    table["reported_interval"] = np.where(boundary, "conservative", "corrected")
    table.loc[table["policy_draws"] == 0, "reported_interval"] = "graph_only"
    table["reported_ci_low"] = np.where(boundary, table["uncorrected_ci_low"], table["ci_low"])
    table["reported_ci_high"] = np.where(boundary, table["uncorrected_ci_high"], table["ci_high"])
    return table


def holm(p_values):
    p = np.asarray(p_values, dtype=float)
    order = np.argsort(p)
    adjusted = np.empty_like(p)
    running = 0.0
    m = len(p)
    for rank, index in enumerate(order):
        running = max(running, min(1.0, (m - rank) * p[index]))
        adjusted[index] = running
    return adjusted


def _mom_policy_variance(d):
    """Two-way random-effects decomposition of d[b, g] = mu_b + c_g + e[b, g] (Amendment C4).

    c_g is constant across draws for a panel graph (e.g. the draw-0 reference run's own noise,
    which enters every d[g, b] = D(g, b) - D(g, 0)); it cancels from Var_b(delta_b) and must not
    be subtracted. e is estimated by the draw x graph interaction mean square, so
    Var(mu) = Var_b(delta_b) - MS_interaction / G.
    """
    draws, graphs = d.shape
    delta = d.mean(axis=1)
    raw = float(delta.var(ddof=1)) if draws > 1 else 0.0
    if draws > 1 and graphs > 1:
        residual = d - d.mean(axis=1, keepdims=True) - d.mean(axis=0, keepdims=True) + d.mean()
        interaction_ms = float((residual ** 2).sum() / ((draws - 1) * (graphs - 1)))
        noise = interaction_ms / graphs
    else:
        noise = 0.0
    return raw, noise, raw - noise


def correct_policy_deviations(deviation_matrix, upper_samples=2000, seed=20261127):
    """deviation_matrix: array [draws, panel graphs] of replicate-averaged d[g, b].
    Returns (corrected delta_b, diagnostics including upper-bound deltas)."""
    d = np.asarray(deviation_matrix, dtype=float)
    if d.ndim != 2 or d.shape[0] == 0:
        return np.array([]), {}
    delta = d.mean(axis=1)
    raw_var, noise_var, estimate = _mom_policy_variance(d)
    policy_var = max(0.0, estimate)
    rng = np.random.default_rng(seed)
    boot = [_mom_policy_variance(d[rng.integers(0, d.shape[0], d.shape[0])])[2] for _ in range(upper_samples)] \
        if d.shape[0] > 1 else [0.0]
    upper_var = min(raw_var, max(0.0, float(np.quantile(boot, 0.95))))

    def shrunk(variance):
        k = float(np.sqrt(variance / raw_var)) if raw_var > 0 else 0.0
        return delta.mean() + k * (delta - delta.mean()), k

    corrected, shrink = shrunk(policy_var)
    upper, upper_shrink = shrunk(upper_var)
    return corrected, {"policy_var_raw": raw_var, "policy_noise_var": noise_var,
                       "policy_var_mom_unclipped": estimate,
                       "policy_var_corrected": policy_var, "policy_var_upper95": upper_var,
                       "policy_var_at_boundary": bool(estimate <= 0),
                       "policy_shrink": shrink, "policy_shrink_upper95": upper_shrink,
                       "policy_noise_fraction": noise_var / raw_var if raw_var > 0 else float("nan"),
                       "policy_mean_deviation": float(delta.mean()),
                       "uncorrected_deltas": delta, "upper_deltas": upper}


def combined_interval(graph_means, deltas, samples=BOOTSTRAP_SAMPLES, seed=20261127, level=0.95):
    """graph_means: per-graph mean paired differences (draw 0). deltas: (corrected) policy
    deviations per draw (may be empty)."""
    graph_means = np.asarray(graph_means, dtype=float)
    deltas = np.asarray(deltas, dtype=float)
    rng = np.random.default_rng(seed)
    theta = float(graph_means.mean())
    boot = graph_means[rng.integers(0, len(graph_means), (samples, len(graph_means)))].mean(axis=1)
    graph_dev = boot - theta
    policy_dev = deltas[rng.integers(0, len(deltas), samples)] if len(deltas) else np.zeros(samples)
    total = theta + graph_dev + policy_dev
    alpha = (1 - level) / 2
    p_two_sided = min(1.0, 2 * min((total <= 0).mean(), (total >= 0).mean()))
    return {
        "estimate": theta,
        "ci_low": float(np.quantile(total, alpha)),
        "ci_high": float(np.quantile(total, 1 - alpha)),
        "graph_ci_low": float(np.quantile(theta + graph_dev, alpha)),
        "graph_ci_high": float(np.quantile(theta + graph_dev, 1 - alpha)),
        "se_graph": float(graph_dev.std(ddof=1)),
        "se_policy": float(deltas.std(ddof=1)) if len(deltas) > 1 else 0.0,
        "se_total": float(total.std(ddof=1)),
        "p_value": max(p_two_sided, 1.0 / samples),
        "policy_draws": int(len(deltas)),
        "graphs": int(len(graph_means)),
    }


def _arm_family(arm):
    return arm.split(":")[0]


def _placement_dependent(arm):
    return _arm_family(arm) in ROLE_BASED


def _graph_values(graph_rows, arm, metric):
    """Per (graph, replicate, placement) value, averaged over topics."""
    rows = graph_rows[graph_rows["arm"] == arm]
    if rows.empty:
        raise KeyError(f"No graph-layer rows for arm {arm}")
    return rows.groupby(KEYS + ["replicate", "placement"], dropna=False)[metric].mean().reset_index()


def _policy_deviation(graph_rows, policy_rows, arm, metric):
    """Per (panel graph, draw, placement): metric(draw b) - metric(draw 0) at the same topic."""
    family = _arm_family(arm)
    if family in ("ic", "lt"):
        return None  # independent of Stage 1 policies: deviation is identically zero
    rows = policy_rows[policy_rows["arm"] == arm]
    if rows.empty:
        return pd.DataFrame(columns=KEYS + ["replicate", "draw", "placement", "dev"])
    base = graph_rows[(graph_rows["arm"] == arm) & graph_rows["replicate"].isin(rows["replicate"].unique())]
    on = KEYS + ["replicate", "placement", "topic"]
    merged = rows.merge(base[on + [metric]], on=on, suffixes=("", "_draw0"), how="left", validate="many_to_one")
    if merged[f"{metric}_draw0"].isna().any():
        raise ValueError(f"Missing draw-0 reference (same graph, replicate, topic) for policy rows of {arm}")
    merged["dev"] = merged[metric] - merged[f"{metric}_draw0"]
    return merged[KEYS + ["replicate", "draw", "placement", "dev"]]


def _align(a, b, on):
    """Join two per-unit frames; placement-invariant arms (placement '') broadcast over placements."""
    if (a["placement"] == "").all() and not (b["placement"] == "").all():
        a = a.drop(columns="placement")
        return b.merge(a, on=[k for k in on if k != "placement"], suffixes=("_b", "_a"))
    if (b["placement"] == "").all() and not (a["placement"] == "").all():
        b = b.drop(columns="placement")
        return a.merge(b, on=[k for k in on if k != "placement"], suffixes=("_a", "_b"))
    return a.merge(b, on=on, suffixes=("_a", "_b"))


def contrast_deviations(graph_rows, policy_rows, arm_a, arm_b, metric="reach"):
    """Per (graph, replicate, draw, placement) policy deviation of the paired difference A - B."""
    graph_rows = graph_rows.assign(placement=graph_rows["placement"].fillna(""), topic=graph_rows["topic"].fillna(""))
    policy_rows = policy_rows.assign(placement=policy_rows["placement"].fillna(""), topic=policy_rows["topic"].fillna(""))
    dev_a = _policy_deviation(graph_rows, policy_rows, arm_a, metric)
    dev_b = _policy_deviation(graph_rows, policy_rows, arm_b, metric)
    template = dev_a if dev_a is not None else dev_b
    dev_a = template.assign(dev=0.0) if dev_a is None else dev_a
    dev_b = template.assign(dev=0.0) if dev_b is None else dev_b
    deviations = _align(dev_a, dev_b, KEYS + ["replicate", "draw", "placement"])
    deviations["delta"] = deviations["dev_a"] - deviations["dev_b"]
    return deviations


def analyze_contrasts(graph_rows, policy_rows, metric="reach", families=None):
    families = families or contrast_families()
    available = set(graph_rows["arm"])
    families = [f for f in families if f[1] in available and f[2] in available]
    graph_rows = graph_rows.copy()
    graph_rows["placement"] = graph_rows["placement"].fillna("")
    graph_rows["topic"] = graph_rows["topic"].fillna("")
    if policy_rows is not None:
        policy_rows = policy_rows.copy()
        policy_rows["placement"] = policy_rows["placement"].fillna("")
        policy_rows["topic"] = policy_rows["topic"].fillna("")
    results = []
    for family, arm_a, arm_b in families:
        a = _graph_values(graph_rows, arm_a, metric)
        b = _graph_values(graph_rows, arm_b, metric)
        paired = _align(a, b, KEYS + ["replicate", "placement"])
        paired["diff"] = paired[f"{metric}_a"] - paired[f"{metric}_b"]
        deviations = None
        if policy_rows is not None:
            dev_a = _policy_deviation(graph_rows, policy_rows, arm_a, metric)
            dev_b = _policy_deviation(graph_rows, policy_rows, arm_b, metric)
            template = dev_a if dev_a is not None else dev_b
            if template is not None and not template.empty:
                if dev_a is None:
                    dev_a = template.assign(dev=0.0)
                if dev_b is None:
                    dev_b = template.assign(dev=0.0)
                deviations = _align(dev_a, dev_b, KEYS + ["replicate", "draw", "placement"])
                deviations["delta"] = deviations["dev_a"] - deviations["dev_b"]
        if "placement" not in paired:
            paired["placement"] = ""
        for (topology, size, placement), stratum in paired.groupby(["topology", "size", "placement"]):
            graph_means = stratum.groupby("realization")["diff"].mean().to_numpy()
            deltas, diagnostics, raw_deltas = np.array([]), {}, np.array([])
            if deviations is not None:
                d = deviations[(deviations["topology"] == topology) & (deviations["size"] == size)]
                if "placement" in d:
                    d = d[d["placement"] == placement]
                matrix = d.pivot_table(index="draw", columns="realization", values="delta", aggfunc="mean")
                deltas, diagnostics = correct_policy_deviations(matrix.to_numpy())
                raw_deltas = diagnostics.pop("uncorrected_deltas", np.array([]))
                upper_deltas = diagnostics.pop("upper_deltas", np.array([]))
                replicates = d["replicate"].nunique()
                diagnostics["policy_replicates"] = int(replicates)
                if replicates > 1:
                    within = d.groupby(["realization", "draw"])["delta"].var(ddof=1)
                    diagnostics["sim_noise_var_per_run"] = float(within.mean())
            interval = combined_interval(graph_means, deltas)
            uncorrected = combined_interval(graph_means, raw_deltas) if len(raw_deltas) else interval
            upper = combined_interval(graph_means, upper_deltas) if len(raw_deltas) else interval
            half = combined_interval(graph_means, deltas[: max(1, len(deltas) // 2)]) if len(deltas) else interval
            results.append({"family": family, "arm_a": arm_a, "arm_b": arm_b, "metric": metric,
                            "topology": topology, "size": size, "placement": placement or "-",
                            **interval, **diagnostics,
                            "corrected_upper_ci_low": upper["ci_low"],
                            "corrected_upper_ci_high": upper["ci_high"],
                            "uncorrected_ci_low": uncorrected["ci_low"],
                            "uncorrected_ci_high": uncorrected["ci_high"],
                            "stability_ci_low_half_draws": half["ci_low"],
                            "stability_ci_high_half_draws": half["ci_high"],
                            "interval_label": "approximate; graph + Stage 1 policy uncertainty"
                            if len(deltas) else "conditional on plug-in Stage 1 policies"})
    table = pd.DataFrame(results)
    if table.empty:
        return table
    table = apply_reporting_rule(table)
    table["p_holm"] = np.nan
    for family, index in table.groupby("family").groups.items():
        table.loc[index, "p_holm"] = holm(table.loc[index, "p_value"])
    return table


def truncation_report(*frames):
    """Per (topology, size, arm) truncated and total run counts, aggregated frame by frame
    (no concatenation of the large frames)."""
    parts = []
    for frame in frames:
        if frame is None:
            continue
        flag = (frame["truncated"].astype(str) == "True")
        keys = [frame[c].astype(str) for c in ("topology", "size", "arm")]
        parts.append(flag.groupby(keys).agg(["sum", "count"]))
    report = pd.concat(parts).groupby(level=[0, 1, 2]).sum().reset_index()
    report.columns = ["topology", "size", "arm", "truncated", "runs"]
    return report


def _unit_shapley_reference(rows, empty):
    """Loop implementation (one Python dict per unit). Kept as the test oracle for the
    vectorized version below."""
    out = []
    keys = KEYS + ["replicate", "draw", "placement", "topic", "arm"]
    for unit, group in rows.groupby(keys, dropna=False, observed=True):
        unit = dict(zip(keys, unit))
        value = {(frozenset() if label == "EMPTY" else frozenset(label.split("+"))): reach
                 for label, reach in zip(group["coalition"], group["reach"])}
        if frozenset() not in value:
            value[frozenset()] = empty[(unit["topology"], unit["size"], unit["realization"])]
        phi = shapley_values(value)
        gap = efficiency_gap(phi, value)
        for role in ROLES:
            out.append({**unit, "role": role, "phi": phi[role], "efficiency_gap": gap})
    return pd.DataFrame(out)


def shapley_weight_matrix():
    """W[coalition, role] such that phi = v @ W for v over all 16 coalitions (exact Shapley)."""
    from math import factorial
    coalitions = all_coalitions()
    n = len(ROLES)
    weights = np.zeros((len(coalitions), n))
    for c_index, coalition in enumerate(coalitions):
        for r_index, role in enumerate(ROLES):
            if role in coalition:
                k = len(coalition) - 1
                weights[c_index, r_index] += factorial(k) * factorial(n - k - 1) / factorial(n)
            else:
                k = len(coalition)
                weights[c_index, r_index] -= factorial(k) * factorial(n - k - 1) / factorial(n)
    return coalitions, weights


def _unit_shapley(rows, empty):
    """Vectorized exact Shapley: pivot reach into a units x 16 coalition matrix and multiply by the
    fixed weight matrix. Memory is O(units x 16) floats instead of one dict per unit."""
    from .shapley import coalition_label
    coalitions, weights = shapley_weight_matrix()
    index_of = {(coalition_label(c) or "EMPTY"): i for i, c in enumerate(coalitions)}
    keys = KEYS + ["replicate", "draw", "placement", "topic", "arm"]
    frame = rows[keys + ["coalition", "reach"]].copy()
    frame["ci"] = frame["coalition"].astype(str).map(index_of)
    if frame["ci"].isna().any():
        raise ValueError("Unknown coalition label in Shapley rows")
    matrix = frame.groupby(keys + ["ci"], observed=True, dropna=False)["reach"].first().unstack("ci")
    del frame
    matrix = matrix.reindex(columns=range(len(coalitions)))
    empty_col = index_of["EMPTY"]
    if matrix[empty_col].isna().any():
        idx = matrix.index.to_frame(index=False)
        fill = [empty[(t, int(s), int(r))] for t, s, r in zip(idx["topology"], idx["size"], idx["realization"])]
        matrix[empty_col] = matrix[empty_col].fillna(pd.Series(fill, index=matrix.index))
    if matrix.isna().any().any():
        raise ValueError("Incomplete coalition set for at least one Shapley unit")
    values = matrix.to_numpy(dtype=float)
    phi = values @ weights
    full_col = index_of[coalition_label(frozenset(ROLES))]
    gap = phi.sum(axis=1) - (values[:, full_col] - values[:, empty_col])
    units_frame = matrix.index.to_frame(index=False)
    del matrix, values
    parts = []
    for r_index, role in enumerate(ROLES):
        part = units_frame.copy()
        part["role"] = role
        part["phi"] = phi[:, r_index]
        part["efficiency_gap"] = gap
        parts.append(part)
    return pd.concat(parts, ignore_index=True)


UNIT_KEYS = ["topology", "size", "realization", "replicate", "draw"]


def stream_unit_shapley(path, empty, chunksize=250_000):
    """Per-unit Shapley values for a large Shapley result file, streamed. Rows of one
    (graph, replicate, draw) block are contiguous (schedule order), so rows of the block still
    open at a chunk boundary are carried into the next chunk; no unit is ever split."""
    parts, carry = [], None
    for chunk in iter_row_chunks(path, chunksize):
        if carry is not None:
            chunk = concat_lean([carry, chunk])
        last = chunk.iloc[-1][UNIT_KEYS]
        open_mask = np.logical_and.reduce([(chunk[k] == last[k]).to_numpy() for k in UNIT_KEYS])
        carry = chunk[open_mask]
        done = chunk[~open_mask]
        if len(done):
            parts.append(_lean_phi(_unit_shapley(done, empty)))
    if carry is not None and len(carry):
        parts.append(_lean_phi(_unit_shapley(carry, empty)))
    return concat_lean(parts)


def _lean_phi(frame):
    for column in ("topology", "placement", "topic", "arm", "role"):
        frame[column] = frame[column].astype(str).astype("category")
    for column in ("replicate", "draw"):
        frame[column] = frame[column].astype("float32")
    frame["phi"] = frame["phi"].astype("float64")
    return frame


def analyze_shapley(shapley_graph, shapley_policy=None, shapley_policy_path=None):
    deterministic = shapley_graph["arm"] == "__empty_coalition__"
    empty = {(r.topology, r.size, r.realization): r.reach for r in shapley_graph[deterministic].itertuples()}
    graph_phi = _lean_phi(_unit_shapley(shapley_graph[~deterministic], empty))
    if shapley_policy_path is not None:
        policy_phi = stream_unit_shapley(shapley_policy_path, empty)
    else:
        policy_phi = _lean_phi(_unit_shapley(shapley_policy, empty)) if shapley_policy is not None else None
    results = []
    for (topology, size, placement, arm, role), stratum in graph_phi.groupby(
            ["topology", "size", "placement", "arm", "role"]):
        graph_means = stratum.groupby("realization")["phi"].mean().to_numpy()
        deltas = np.array([])
        if policy_phi is not None:
            p = policy_phi[(policy_phi["topology"] == topology) & (policy_phi["size"] == size)
                           & (policy_phi["placement"] == placement) & (policy_phi["arm"] == arm)
                           & (policy_phi["role"] == role)]
            base = stratum[KEYS + ["replicate", "topic", "phi"]]
            merged = p.merge(base, on=KEYS + ["replicate", "topic"], suffixes=("", "_draw0"))
            merged["dev"] = merged["phi"] - merged["phi_draw0"]
            matrix = merged.pivot_table(index="draw", columns="realization", values="dev", aggfunc="mean")
            deltas, diagnostics = correct_policy_deviations(matrix.to_numpy())
            raw_deltas = diagnostics.pop("uncorrected_deltas", None)
            upper_deltas = diagnostics.pop("upper_deltas", None)
            up = combined_interval(graph_means, upper_deltas)
            cons = combined_interval(graph_means, raw_deltas)
            diagnostics.update({"corrected_upper_ci_low": up["ci_low"], "corrected_upper_ci_high": up["ci_high"],
                                "uncorrected_ci_low": cons["ci_low"], "uncorrected_ci_high": cons["ci_high"]})
        else:
            diagnostics = {}
        results.append({"topology": topology, "size": size, "placement": placement, "arm": arm,
                        "role": role, **combined_interval(graph_means, deltas), **diagnostics,
                        "max_abs_efficiency_gap": float(stratum["efficiency_gap"].abs().max())})
    return pd.DataFrame(results)


ANALYSIS_COLUMNS = ["topology", "size", "realization", "replicate", "draw", "placement", "topic",
                    "arm", "coalition", "reach", "cascade_size", "truncated"]
CATEGORICAL = ["topology", "placement", "topic", "arm", "coalition", "truncated"]


def _lean(chunk):
    for column in ("replicate", "draw"):
        chunk[column] = pd.to_numeric(chunk[column], errors="coerce").astype("float32")
    for column in ("size", "realization", "reach", "cascade_size"):
        chunk[column] = pd.to_numeric(chunk[column]).astype("int32")
    for column in CATEGORICAL:
        if column in chunk:
            chunk[column] = chunk[column].astype("category")
    return chunk


def iter_row_chunks(path, chunksize=250_000):
    """Stream a result CSV as lean chunks (needed columns only; strings converted to categoricals
    per chunk, so no chunk of Python string objects outlives its conversion)."""
    for chunk in pd.read_csv(path, usecols=ANALYSIS_COLUMNS, keep_default_na=False, chunksize=chunksize,
                             dtype={c: str for c in CATEGORICAL}):
        yield _lean(chunk)


def concat_lean(parts):
    """Concatenate lean frames, unifying categoricals without materializing strings."""
    from pandas.api.types import union_categoricals
    if not parts:
        return None
    columns = parts[0].columns
    data = {}
    for column in columns:
        if isinstance(parts[0][column].dtype, pd.CategoricalDtype):
            merged = union_categoricals([p[column] for p in parts], ignore_order=True)
            if "" not in merged.categories:
                merged = merged.add_categories([""])
            data[column] = merged
        else:
            data[column] = np.concatenate([p[column].to_numpy() for p in parts])
    return pd.DataFrame(data)


def read_rows(path, chunksize=250_000):
    """Memory-lean loader: about 30 bytes per row resident (instead of ~1 kB for the full schema),
    with transient memory bounded by one chunk."""
    path = Path(path)
    if not path.exists():
        return None
    return concat_lean(list(iter_row_chunks(path, chunksize)))


def paired_against_primary(rows, primary, metric="reach", reference=None):
    """Paired sensitivity-minus-primary differences on shared graphs, replicates, placements,
    topics (valid only when the scenario reuses the primary graphs). `reference` maps a
    sensitivity arm to the primary arm it is compared with (default: same arm id)."""
    keys = KEYS + ["replicate", "placement", "topic"]
    out = []
    for arm, group in rows.groupby("arm"):
        target = (reference or {}).get(arm, arm)
        base = primary[primary["arm"] == target]
        if base.empty:
            continue
        merged = group.merge(base[keys + [metric]], on=keys, suffixes=("", "_primary"))
        if merged.empty:
            continue
        merged["diff"] = merged[metric] - merged[f"{metric}_primary"]
        for (topology, size, placement), stratum in merged.groupby(["topology", "size", "placement"]):
            graph_means = stratum.groupby("realization")["diff"].mean().to_numpy()
            out.append({"arm": arm, "primary_arm": target, "metric": metric, "topology": topology,
                        "size": size, "placement": placement or "-",
                        "sensitivity_mean": float(stratum[metric].mean()),
                        "primary_mean": float(stratum[f"{metric}_primary"].mean()),
                        **combined_interval(graph_means, np.array([])),
                        "interval_label": "graph-layer only; conditional on Stage 1 point estimates"})
    return pd.DataFrame(out)


def run_sensitivity_analysis(output_dir, scenario):
    """Analyze one sensitivity scenario into <output>/sensitivity/<name>/analysis/ (separate
    from the primary analysis)."""
    output_dir = Path(output_dir)
    rows = read_rows(output_dir / scenario["output"])
    if rows is None:
        raise RuntimeError(f"No results for scenario {scenario['name']}")
    target = (output_dir / scenario["output"]).parent / "analysis"
    target.mkdir(parents=True, exist_ok=True)
    primary = read_rows(output_dir / "primary_graph.csv")
    summary = {"scenario": scenario["name"], "layer": scenario["layer"], "rows": int(len(rows)),
               "truncated_runs": int((rows["truncated"].astype(str) == "True").sum())}
    if scenario["kind"] == "shapley":
        analyze_shapley(rows).to_csv(target / "shapley.csv", index=False)
    elif scenario["layer"] == "policy":
        if primary is None:
            raise RuntimeError("Policy-layer sensitivity needs the primary graph layer as its draw-0 reference")
        pd.concat([analyze_contrasts(primary, rows, m) for m in ("reach", "cascade_size")]) \
            .to_csv(target / "contrasts.csv", index=False)
    else:
        contrasts = [analyze_contrasts(rows, None, m) for m in ("reach", "cascade_size")]
        contrasts = [c for c in contrasts if not c.empty]
        if contrasts:
            pd.concat(contrasts).to_csv(target / "contrasts.csv", index=False)
        shares_graphs = set(scenario["topologies"]) <= {"er", "ws", "ba"}
        if primary is not None and shares_graphs:
            reference = None
            if scenario["name"] == "ic_grid":
                reference = {arm: "ic:reach_matched" for arm in rows["arm"].unique()}
            elif scenario["name"] == "lt_grid":
                reference = {arm: "lt:uniform[0.0,1.0]" for arm in rows["arm"].unique()}
            paired_against_primary(rows, primary, "reach", reference).to_csv(
                target / "paired_vs_primary.csv", index=False)
    (target / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def run_analysis(output_dir):
    output_dir = Path(output_dir)
    read = lambda name: read_rows(output_dir / name)
    graph_rows, policy_rows = read("primary_graph.csv"), read("primary_policy.csv")
    if graph_rows is None:
        raise RuntimeError("primary_graph.csv not found")
    target = output_dir / "analysis"
    target.mkdir(parents=True, exist_ok=True)
    summary = {"truncated_runs": 0}
    contrasts = []
    for metric in ("reach", "cascade_size"):
        contrasts.append(analyze_contrasts(graph_rows, policy_rows, metric))
    pd.concat(contrasts).to_csv(target / "contrasts.csv", index=False)
    report = truncation_report(graph_rows, policy_rows)
    report.to_csv(target / "truncation.csv", index=False)
    summary["truncated_runs"] = int(report["truncated"].sum())
    del graph_rows, policy_rows, contrasts   # free the primary layers before loading Shapley
    import gc
    gc.collect()
    shapley_graph = read("shapley_graph.csv")
    policy_path = output_dir / "shapley_policy.csv"
    if shapley_graph is not None:
        analyze_shapley(shapley_graph, shapley_policy_path=policy_path if policy_path.exists() else None).to_csv(
            target / "shapley.csv", index=False)
    (target / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary
