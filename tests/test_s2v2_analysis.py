import subprocess
import os
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_s2v2_runner import ROOT, launch, small_config  # noqa: E402

from stage2v2.analysis import (combined_interval, contrast_families, correct_policy_deviations,  # noqa: E402
                               holm, run_analysis)


class StatisticsTests(unittest.TestCase):
    def test_known_effect_without_noise(self):
        out = combined_interval(np.full(20, 5.0), np.zeros(100))
        self.assertEqual((out["estimate"], out["ci_low"], out["ci_high"]), (5.0, 5.0, 5.0))
        self.assertAlmostEqual(out["p_value"], 1 / 20000)

    def test_policy_layer_widens_interval(self):
        rng = np.random.default_rng(1)
        graph = 2.0 + rng.normal(0, 1, 20)
        narrow = combined_interval(graph, np.array([]))
        wide = combined_interval(graph, rng.normal(0, 3, 1000))
        self.assertGreater(wide["ci_high"] - wide["ci_low"], 2 * (narrow["ci_high"] - narrow["ci_low"]))
        self.assertAlmostEqual(wide["se_policy"], 3.0, delta=0.3)

    def test_coverage_of_known_null(self):
        rng = np.random.default_rng(2)
        covered = 0
        for _ in range(300):
            out = combined_interval(rng.normal(0, 1, 20), rng.normal(0, 1, 200), samples=2000,
                                    seed=int(rng.integers(1e9)))
            covered += out["ci_low"] <= 0 <= out["ci_high"]
        self.assertGreater(covered / 300, 0.9)

    def test_noise_correction_recovers_policy_variance(self):
        rng = np.random.default_rng(3)
        sigma_policy, sigma_noise, panel = 2.0, 6.0, 5
        mu = rng.normal(0, sigma_policy, 40000)
        d = mu[:, None] + rng.normal(0, sigma_noise, (40000, panel))
        corrected, diag = correct_policy_deviations(d)
        self.assertAlmostEqual(diag["policy_var_raw"], sigma_policy**2 + sigma_noise**2 / panel, delta=0.5)
        self.assertAlmostEqual(diag["policy_var_corrected"], sigma_policy**2, delta=0.5)
        self.assertAlmostEqual(corrected.std(ddof=1), sigma_policy, delta=0.1)

    def test_graph_offsets_constant_across_draws_are_not_subtracted(self):
        # d[b, g] = mu_b + c_g + e: c_g (e.g. the shared draw-0 reference noise) cancels from
        # Var_b(delta_b). The two-way estimator must not subtract it (Amendment C4).
        rng = np.random.default_rng(6)
        mu = rng.normal(0, 2.0, 20000)
        c = np.array([-15.0, -5.0, 0.0, 5.0, 15.0])
        d = mu[:, None] + c[None, :] + rng.normal(0, 3.0, (20000, 5))
        _, diag = correct_policy_deviations(d, upper_samples=200)
        self.assertAlmostEqual(diag["policy_var_corrected"], 4.0, delta=0.4)
        self.assertFalse(diag["policy_var_at_boundary"])
        # The superseded one-way estimator subtracts Var(c)/G = 25 as if it were noise and goes negative.
        delta = d.mean(axis=1)
        one_way = delta.var(ddof=1) - d.var(axis=1, ddof=1).mean() / 5
        self.assertLess(one_way, 0)

    def test_pure_noise_policy_layer_adds_nothing(self):
        rng = np.random.default_rng(4)
        d = rng.normal(0, 3, (2000, 5))           # no policy effect at all, only noise
        corrected, diag = correct_policy_deviations(d)
        self.assertLess(diag["policy_var_corrected"], 0.1 * diag["policy_var_raw"])
        graph = rng.normal(1, 1, 20)
        with_noise = combined_interval(graph, d.mean(axis=1))
        fixed = combined_interval(graph, corrected)
        self.assertLess(fixed["ci_high"] - fixed["ci_low"], with_noise["ci_high"] - with_noise["ci_low"])

    def test_boundary_estimate_gets_positive_upper_bound(self):
        rng = np.random.default_rng(5)
        mu = rng.normal(0, 0.5, 200)                       # small but real policy variance
        d = mu[:, None] + rng.normal(0, 4, (200, 5))       # dominated by noise
        _, diag = correct_policy_deviations(d)
        self.assertGreater(diag["policy_var_upper95"], diag["policy_var_corrected"])
        self.assertGreater(diag["policy_var_upper95"], 0.0)
        self.assertLessEqual(diag["policy_var_upper95"], diag["policy_var_raw"])

    def test_reporting_rule_uses_conservative_interval_at_boundary(self):
        from stage2v2.analysis import apply_reporting_rule
        table = pd.DataFrame({"policy_var_at_boundary": [True, False], "policy_draws": [10, 10],
                              "ci_low": [1.0, 1.0], "ci_high": [2.0, 2.0],
                              "uncorrected_ci_low": [0.0, 0.5], "uncorrected_ci_high": [3.0, 2.5]})
        out = apply_reporting_rule(table)
        self.assertEqual(list(out["reported_interval"]), ["conservative", "corrected"])
        self.assertEqual(list(out["reported_ci_low"]), [0.0, 1.0])

    def test_holm(self):
        np.testing.assert_allclose(holm([0.01, 0.04, 0.03, 0.005]), [0.03, 0.06, 0.06, 0.02])

    def test_family_sizes(self):
        families = contrast_families()
        counts = pd.Series([f for f, _, _ in families]).value_counts().to_dict()
        self.assertEqual(counts, {"H_heterogeneity": 12, "R_relevance": 12, "T_template_plus_context": 6,
                                  "A_legacy_pooled": 6, "E_conventional": 24, "M_models": 12, "P_prompts": 6})


class EndToEndTests(unittest.TestCase):
    def test_bounded_pipeline(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = small_config(tmp)
            out = Path(tmp) / "out"
            env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
            for args in (("--stage", "calibrate"),
                         ("--stage", "primary", "--layer", "graph", "--max-units", "1000"),
                         ("--stage", "primary", "--layer", "policy", "--max-units", "1000"),
                         ("--stage", "shapley", "--layer", "graph", "--max-units", "1000"),
                         ("--stage", "shapley", "--layer", "policy", "--max-units", "1000")):
                subprocess.run(launch(config, out, *args), cwd=ROOT, env=env, check=True, capture_output=True)
            summary = run_analysis(out)
            self.assertEqual(summary["truncated_runs"], 0)
            contrasts = pd.read_csv(out / "analysis" / "contrasts.csv")
            self.assertEqual(len(contrasts), 2 * 78 * 3 * 3)  # metrics x contrasts x topologies x placements
            # every contrast has at least one policy-dependent arm, so every row carries the policy layer
            self.assertTrue((contrasts["policy_draws"] == 3).all())
            self.assertTrue((contrasts["ci_low"] <= contrasts["ci_high"]).all())
            # Vectorized Shapley equals the loop oracle exactly.
            from stage2v2.analysis import _unit_shapley, _unit_shapley_reference, read_rows
            rows = read_rows(out / "shapley_graph.csv")
            det = rows["arm"] == "__empty_coalition__"
            empty = {(r.topology, r.size, r.realization): r.reach for r in rows[det].itertuples()}
            fast = _unit_shapley(rows[~det], empty)
            slow = _unit_shapley_reference(rows[~det], empty)
            key = ["topology", "size", "realization", "replicate", "draw", "placement", "topic", "arm", "role"]
            for frame in (fast, slow):
                for column in key:
                    frame[column] = frame[column].astype(str)
            merged = fast.merge(slow, on=key, suffixes=("_fast", "_slow"))
            self.assertEqual(len(merged), len(slow))
            self.assertLess((merged["phi_fast"] - merged["phi_slow"]).abs().max(), 1e-9)
            shapley = pd.read_csv(out / "analysis" / "shapley.csv")
            self.assertLess(shapley["max_abs_efficiency_gap"].max(), 1e-9)
            null = shapley[(shapley["arm"].str.contains(":mistral:")) & (shapley["role"] != "sharer")
                           & shapley["arm"].str.startswith("role_only")]
            self.assertTrue((null["estimate"].abs() < 1e-12).all())  # zero RESHARE roles are null players


if __name__ == "__main__":
    unittest.main()
