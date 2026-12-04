"""Deterministic end-to-end tests of every primary and sensitivity pathway, each with
checkpoint recovery (partial run + torn trailing row + resume == uninterrupted run),
row counts equal to the planned schedule, separation of outputs, and analysis."""

import copy
import csv
import hashlib
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_s2v2_runner import ROOT, launch  # noqa: E402

from stage2v2.agents import load_topics  # noqa: E402
from stage2v2.analysis import run_analysis, run_sensitivity_analysis  # noqa: E402
from stage2v2.arms import compute_plan, load_config  # noqa: E402
from stage2v2.scenarios import all_scenarios, scenario_run_count, sensitivity_scenarios  # noqa: E402

ENV = {**os.environ, "PYTHONPATH": str(ROOT / "src")}


def pathway_config(directory):
    config = copy.deepcopy(load_config(ROOT / "config/stage2/main_protocol_v2.yaml"))
    config["network"]["sizes"] = [200]
    config["network"]["realizations_per_topology_size"] = 2
    config["uncertainty"]["graph_layer"]["replicates_per_graph"] = 3
    config["uncertainty"]["policy_layer"].update({"bootstrap_draws": 3, "panel_realizations": [0, 1],
                                                  "replicates": [0, 1, 2]})
    config["comparators"]["independent_cascade"]["reach_matched"].update(
        {"calibration_realizations": [1000], "calibration_replicates": 1, "bisection_iterations": 8})
    config["shapley"].update({"graph_layer_replicates_per_graph": 2, "policy_layer_bootstrap_draws": 2,
                              "policy_layer_replicates": [0, 1]})
    topics, _ = load_topics(ROOT / "config/contextual_posts.yaml")
    config["expected_counts"] = compute_plan(config, topics)
    config["sensitivity_expected_counts"] = {f"{s['name']}/{s['layer']}": scenario_run_count(s, topics)
                                             for s in sensitivity_scenarios(config)}
    path = Path(directory) / "config.yaml"
    path.write_text(yaml.safe_dump(config, sort_keys=False), encoding="utf-8")
    return path, config, topics


def run(config_path, out, *args):
    result = subprocess.run(launch(config_path, out, *args), cwd=ROOT, env=ENV, capture_output=True, text=True)
    if result.returncode:
        raise AssertionError(f"{args} failed:\n{result.stderr[-2000:]}")
    return result


def stage_args(scenario):
    if scenario["sensitivity"]:
        return ("--stage", "sensitivity", "--scenario", scenario["name"], "--layer", scenario["layer"])
    return ("--stage", scenario["name"], "--layer", scenario["layer"])


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    with Path(path).open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


class PathwayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.config_path, cls.config, cls.topics = pathway_config(cls.tmp.name)
        cls.scenarios = all_scenarios(cls.config)
        cls.reference = Path(cls.tmp.name) / "reference"
        cls.resumed = Path(cls.tmp.name) / "resumed"
        for out in (cls.reference, cls.resumed):
            run(cls.config_path, out, "--stage", "calibrate")
            run(cls.config_path, out, "--stage", "calibrate", "--scenario", "directed_er")
        # Primary graph layer first: it is the draw-0 reference for policy-layer pathways.
        ordered = sorted(cls.scenarios, key=lambda s: (s["name"] != "primary" or s["layer"] != "graph"))
        cls.primary_hashes = {}
        for scenario in ordered:
            run(cls.config_path, cls.reference, *stage_args(scenario), "--max-units", "100000")
            output = cls.resumed / scenario["output"]
            run(cls.config_path, cls.resumed, *stage_args(scenario), "--max-units", "1")   # interrupted
            with output.open("a", encoding="utf-8") as file:
                file.write("stage2-v2.0.0|torn|row")                                        # torn write
            run(cls.config_path, cls.resumed, *stage_args(scenario), "--max-units", "100000")
            if scenario["name"] == "primary" and scenario["layer"] == "graph":
                cls.primary_hashes = {p.name: digest(p) for p in cls.reference.glob("primary_*.csv")}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_every_pathway_complete_unique_and_recovered(self):
        for scenario in self.scenarios:
            with self.subTest(scenario=f"{scenario['name']}/{scenario['layer']}"):
                reference = read(self.reference / scenario["output"])
                resumed = read(self.resumed / scenario["output"])
                planned = scenario_run_count(scenario, self.topics)
                deterministic = sum(r["arm"] == "__empty_coalition__" for r in reference)
                self.assertEqual(len(reference) - deterministic, planned)
                self.assertEqual(len({r["run_key"] for r in reference}), len(reference))
                key = lambda r: r["run_key"]
                self.assertEqual(sorted(resumed, key=key), sorted(reference, key=key))
                self.assertTrue(all(r["truncated"] == "False" for r in reference))
                self.assertTrue(all(r["stage"] == scenario["name"] for r in reference))

    def test_sensitivity_outputs_are_separate_and_primary_unchanged(self):
        for scenario in self.scenarios:
            path = Path(scenario["output"])
            if scenario["sensitivity"]:
                self.assertEqual(path.parts[0], "sensitivity")
                self.assertEqual(path.parts[1], scenario["name"])
            else:
                self.assertEqual(len(path.parts), 1)
        self.assertEqual(self.primary_hashes["primary_graph.csv"],
                         digest(self.reference / "primary_graph.csv"))
        all_keys = []
        for scenario in self.scenarios:
            all_keys += [r["run_key"] for r in read(self.reference / scenario["output"])]
        self.assertEqual(len(all_keys), len(set(all_keys)))

    def test_pathway_specific_semantics(self):
        rows = {f"{s['name']}/{s['layer']}": read(self.reference / s["output"]) for s in self.scenarios}
        primary = rows["primary/graph"]
        ic = {r["parameter"] for r in rows["ic_grid/graph"]}
        self.assertEqual({float(p) for p in ic}, {0.02, 0.05, 0.10, 0.21819444444444444, 0.30})
        lt_fixed = [r for r in rows["lt_grid/graph"] if r["arm"].startswith("lt:fixed")]
        self.assertTrue(all(r["replicate"] == "0" for r in lt_fixed))
        self.assertEqual({r["seed_count"] for r in rows["seed_fraction_0.05/graph"]}, {"10"})
        self.assertEqual({r["seed_count"] for r in primary}, {"4"})
        self.assertEqual({r["topology"] for r in rows["directed_er/graph"]}, {"er_directed"})
        self.assertIn("EMPTY", {r["coalition"] for r in rows["shapley_mean_matched/graph"]})
        self.assertNotIn("EMPTY", {r["coalition"] for r in rows["shapley/graph"] if r["arm"] != "__empty_coalition__"})
        # Smoothed policies: no IC/LT arms, same CRN units as primary, and different outcomes
        # (Jeffreys smoothing moves every cell, e.g. Mistral non-sharers gain P(RESHARE) > 0).
        smoothed = rows["smoothed_policies/graph"]
        self.assertFalse({r["family"] for r in smoothed} & {"ic", "lt"})
        key = lambda r: (r["arm"], r["topology"], r["realization"], r["replicate"], r["placement"], r["topic"])
        raw = {key(r): r["reach"] for r in primary}
        self.assertEqual({key(r) for r in smoothed} - set(raw), set())
        self.assertTrue(any(raw[key(r)] != r["reach"] for r in smoothed))
        # More interests per agent -> more high-relevance agents.
        self.assertEqual({r["family"] for r in rows["interests_4/graph"]}, {"per_agent", "matched_per_agent"})
        # Topic-cluster bootstrap writes policy draws only.
        self.assertEqual({r["draw"] for r in rows["bootstrap_topic_clusters/policy"]}, {"1", "2", "3"})

    def test_analysis_runs_for_every_pathway(self):
        summary = run_analysis(self.reference)
        self.assertEqual(summary["truncated_runs"], 0)
        for scenario in self.scenarios:
            if scenario["sensitivity"]:
                with self.subTest(scenario=scenario["name"]):
                    result = run_sensitivity_analysis(self.reference, scenario)
                    self.assertEqual(result["truncated_runs"], 0)
                    folder = (self.reference / scenario["output"]).parent / "analysis"
                    self.assertTrue(any(folder.glob("*.csv")))


if __name__ == "__main__":
    unittest.main()
