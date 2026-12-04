"""Post hoc, exploratory held-out prediction of LLM-agent decisions (Stage 1 data only).

Question: how well do frozen behavioural policies, estimated without a post, predict the LLM agents'
IGNORE / ENGAGE / RESHARE decisions on that unseen post? This is prediction of LLM-agent decisions,
NOT of human decisions or of real-world diffusion. No new LLM calls, no simulations.

Design (fixed before looking at held-out results):
  * Folds: leave-one-post-out (10 folds; each test fold = all 1,440 decisions on one post). Stricter
    variant: leave-one-topic-out (8 folds; posts 1/7 and 2/10 share a topic and are held out together).
  * Predictors, all estimated from the training posts only:
      pooled             one distribution for everything
      role               by role
      model+prompt+role  by model x prompt x role (the role-only policy structure)
      full cell          by model x prompt x role x condition (baseline / high / low)
  * Zero counts: additive (Dirichlet) smoothing with the pseudocounts of the Stage 1 protocol's
    smoothing grid, fixed a priori: 0.5 per action (Jeffreys; primary), 1 (Laplace) and 0 (raw;
    reported only as the number of held-out decisions that receive probability 0, since log-loss
    is then infinite). No pseudocount is selected using test performance.
  * Every predictor is evaluated on exactly the same held-out decisions.
  * Metrics: multiclass log-loss (natural log) and multiclass Brier score (sum over the 3 actions of
    the squared error), averaged over decisions within a fold, then summarised ACROSS FOLDS (folds,
    i.e. posts or topics, are the independent units; the 20 repetitions are not).
  * Uncertainty: mean, SD and range across folds; paired per-fold differences between predictors with
    a t interval (df = folds - 1) and the number of folds in which the richer predictor is better.

Outputs: paper/prediction_analysis/heldout_folds.csv, heldout_summary.csv, summary.md
Run:  .venv/bin/python paper/scripts/heldout_prediction.py
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "paper" / "prediction_analysis"
OUT.mkdir(parents=True, exist_ok=True)
A = ["IGNORE", "ENGAGE", "RESHARE"]
PREDICTORS = {
    "pooled": [],
    "role": ["role"],
    "model+prompt+role": ["model_name", "prompt_type", "role"],
    "full cell": ["model_name", "prompt_type", "role", "relevance_condition"],
}
PSEUDO = {"Jeffreys (0.5)": 0.5, "Laplace (1)": 1.0, "raw (0)": 0.0}

d = pd.read_csv(ROOT / "data/raw/stage1_main_v1/decisions.csv")
assert len(d) == 14400 and d.is_valid.all()
y = pd.Categorical(d.action, categories=A).codes
Y = np.eye(3)[y]


def predict(train, test, keys, alpha):
    if keys:
        counts = train.groupby(keys).action.value_counts().unstack(fill_value=0).reindex(columns=A, fill_value=0)
        probs = (counts + alpha).div(counts.sum(axis=1) + 3 * alpha, axis=0)
        p = test[keys].join(probs, on=keys)[A].to_numpy()
    else:
        counts = train.action.value_counts().reindex(A, fill_value=0)
        probs = (counts + alpha) / (counts.sum() + 3 * alpha)
        p = np.tile(probs.to_numpy(), (len(test), 1))
    assert not np.isnan(p).any(), "a held-out cell has no training data"
    return p


def evaluate(fold_col):
    rows = []
    for fold, test in d.groupby(fold_col):
        train = d[d[fold_col] != fold]
        yt, Yt = y[test.index], Y[test.index]
        for pname, keys in PREDICTORS.items():
            for sname, alpha in PSEUDO.items():
                p = predict(train, test, keys, alpha)
                pt = p[np.arange(len(yt)), yt]
                zero = int((pt == 0).sum())
                rows.append({"scheme": fold_col, "fold": fold, "predictor": pname, "smoothing": sname,
                             "n_test": len(test), "zero_prob_decisions": zero,
                             "log_loss": float(-np.log(pt).mean()) if zero == 0 else np.inf,
                             "brier": float(((p - Yt) ** 2).sum(axis=1).mean())})
    return pd.DataFrame(rows)


d["post"] = d.post_id
d["topic"] = d.post_topic
folds = pd.concat([evaluate("post"), evaluate("topic")])
folds.to_csv(OUT / "heldout_folds.csv", index=False)

summ = []
for (scheme, pred, sm), g in folds.groupby(["scheme", "predictor", "smoothing"], sort=False):
    finite = np.isfinite(g.log_loss).all()
    summ.append({"scheme": scheme, "predictor": pred, "smoothing": sm, "folds": len(g),
                 "log_loss_mean": g.log_loss.mean() if finite else np.inf,
                 "log_loss_sd": g.log_loss.std(ddof=1) if finite else np.nan,
                 "log_loss_min": g.log_loss.min(), "log_loss_max": g.log_loss.max(),
                 "brier_mean": g.brier.mean(), "brier_sd": g.brier.std(ddof=1),
                 "zero_prob_decisions": int(g.zero_prob_decisions.sum())})
summ = pd.DataFrame(summ)
summ.to_csv(OUT / "heldout_summary.csv", index=False)

# paired comparisons (primary smoothing): each richer predictor vs the previous one, per fold
order = list(PREDICTORS)
pairs = []
for scheme, g in folds[folds.smoothing == "Jeffreys (0.5)"].groupby("scheme", sort=False):
    w = g.pivot(index="fold", columns="predictor", values="log_loss")
    wb = g.pivot(index="fold", columns="predictor", values="brier")
    for a, b in zip(order[:-1], order[1:]):
        for metric, tab in [("log_loss", w), ("brier", wb)]:
            diff = (tab[b] - tab[a]).to_numpy()   # negative = richer predictor better
            n = len(diff)
            half = stats.t.ppf(0.975, n - 1) * diff.std(ddof=1) / np.sqrt(n)
            pairs.append({"scheme": scheme, "comparison": f"{b} − {a}", "metric": metric, "folds": n,
                          "mean_diff": diff.mean(), "ci_low": diff.mean() - half, "ci_high": diff.mean() + half,
                          "folds_better": int((diff < 0).sum())})
pairs = pd.DataFrame(pairs)
pairs.to_csv(OUT / "heldout_paired.csv", index=False)

L = ["# Held-out prediction of LLM-agent decisions (post hoc, exploratory)", "",
     "Prediction of the Stage 1 LLM agents' own decisions on unseen posts; not prediction of human behaviour or real-world diffusion. "
     "Generated by `paper/scripts/heldout_prediction.py` from `data/raw/stage1_main_v1/decisions.csv` (read-only).", ""]
for scheme, g in summ.groupby("scheme", sort=False):
    L += [f"## Scheme: leave-one-{scheme}-out", "",
          "| Predictor | Smoothing | Log-loss mean (SD) [min, max] | Brier mean (SD) | Held-out decisions with p = 0 |", "|---|---|---|---|---|"]
    for x in g.itertuples():
        ll = (f"{x.log_loss_mean:.3f} ({x.log_loss_sd:.3f}) [{x.log_loss_min:.3f}, {x.log_loss_max:.3f}]"
              if np.isfinite(x.log_loss_mean) else "∞ (zero-probability decisions)")
        L.append(f"| {x.predictor} | {x.smoothing} | {ll} | {x.brier_mean:.3f} ({x.brier_sd:.3f}) | {x.zero_prob_decisions} |")
    L.append("")
L += ["## Paired per-fold differences (Jeffreys smoothing; negative = richer predictor better)", "",
      "| Scheme | Comparison | Metric | Mean diff [95% t interval over folds] | Folds where richer is better |", "|---|---|---|---|---|"]
for x in pairs.itertuples():
    L.append(f"| {x.scheme} | {x.comparison} | {x.metric} | {x.mean_diff:+.3f} [{x.ci_low:+.3f}, {x.ci_high:+.3f}] | {x.folds_better}/{x.folds} |")
(OUT / "summary.md").write_text("\n".join(L) + "\n")
print("\n".join(L))
