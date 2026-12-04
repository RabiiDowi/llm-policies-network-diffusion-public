import copy
import csv
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

import yaml

from stage2v2.agents import load_topics
from stage2v2.arms import compute_plan, load_config
from stage2v2.runner import FIELDS, load_existing_keys, repair_partial_line

ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = ROOT / "src" / "run_stage2_v2.py"


def small_config(directory):
    config = copy.deepcopy(load_config(ROOT / "config/stage2/main_protocol_v2.yaml"))
    config["network"]["sizes"] = [200]
    config["network"]["realizations_per_topology_size"] = 4
    config["uncertainty"]["graph_layer"]["replicates_per_graph"] = 3
    config["uncertainty"]["policy_layer"].update({"bootstrap_draws": 3, "panel_realizations": [0],
                                                  "replicates": [0, 1, 2]})
    config["comparators"]["independent_cascade"]["reach_matched"].update(
        {"calibration_realizations": [1000], "calibration_replicates": 1, "bisection_iterations": 8})
    config["shapley"].update({"graph_layer_replicates_per_graph": 1, "policy_layer_bootstrap_draws": 2,
                              "policy_layer_replicates": [0]})
    topics, _ = load_topics(ROOT / "config/contextual_posts.yaml")
    config["expected_counts"] = compute_plan(config, topics)
    from stage2v2.scenarios import sensitivity_scenarios, scenario_run_count
    config["sensitivity_expected_counts"] = {f"{s['name']}/{s['layer']}": scenario_run_count(s, topics)
                                             for s in sensitivity_scenarios(config)}
    path = Path(directory) / "config.yaml"
    path.write_text(yaml.safe_dump(config, sort_keys=False), encoding="utf-8")
    return path


def launch(config_path, output_dir, *extra):
    return [sys.executable, str(LAUNCHER), "--config", str(config_path), "--output-dir", str(output_dir), *extra]


def rows(path):
    with Path(path).open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


class RunnerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.config = small_config(cls.tmp.name)
        cls.env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
        cls.reference = Path(cls.tmp.name) / "reference"
        for args in (("--stage", "calibrate"),
                     ("--stage", "primary", "--layer", "graph", "--max-units", "1000")):
            subprocess.run(launch(cls.config, cls.reference, *args), cwd=ROOT, env=cls.env,
                           check=True, capture_output=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_reference_complete_unique_and_counted(self):
        result = rows(self.reference / "primary_graph.csv")
        self.assertEqual(len(result), 213 * 12 * 3)
        self.assertEqual(len({r["run_key"] for r in result}), len(result))
        self.assertEqual(list(result[0]), FIELDS)
        self.assertTrue(all(r["truncated"] == "False" for r in result))

    def test_kill_resume_matches_uninterrupted_run(self):
        out = Path(self.tmp.name) / "interrupted"
        subprocess.run(launch(self.config, out, "--stage", "calibrate"), cwd=ROOT, env=self.env,
                       check=True, capture_output=True)
        process = subprocess.Popen(launch(self.config, out, "--stage", "primary", "--layer", "graph",
                                          "--max-units", "1000"),
                                   cwd=ROOT, env=self.env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        csv_path = out / "primary_graph.csv"
        deadline = time.time() + 60
        while time.time() < deadline and (not csv_path.exists() or csv_path.stat().st_size < 1000):
            time.sleep(0.02)
        process.send_signal(signal.SIGKILL)
        process.wait()
        partial = len(rows(csv_path))
        self.assertLess(partial, 213 * 12 * 3, "process finished before it could be interrupted")
        with csv_path.open("a", encoding="utf-8") as file:
            file.write("v2|primary|graph|er|200|9|0|0|interrupted-mid-row")  # simulate torn write
        subprocess.run(launch(self.config, out, "--stage", "primary", "--layer", "graph", "--max-units", "1000"),
                       cwd=ROOT, env=self.env, check=True, capture_output=True)
        resumed = rows(csv_path)
        reference = rows(self.reference / "primary_graph.csv")
        self.assertEqual(len(resumed), len({r["run_key"] for r in resumed}))
        key = lambda r: r["run_key"]
        self.assertEqual(sorted(resumed, key=key), sorted(reference, key=key))
        # A further resume is a no-op.
        before = csv_path.read_bytes()
        subprocess.run(launch(self.config, out, "--stage", "primary", "--layer", "graph", "--max-units", "1000"),
                       cwd=ROOT, env=self.env, check=True, capture_output=True)
        self.assertEqual(before, csv_path.read_bytes())

    def test_policy_and_shapley_layers_bounded(self):
        out = Path(self.tmp.name) / "layers"
        for args in (("--stage", "calibrate"),
                     ("--stage", "primary", "--layer", "policy", "--max-units", "10"),
                     ("--stage", "shapley", "--layer", "graph", "--max-units", "1")):
            subprocess.run(launch(self.config, out, *args), cwd=ROOT, env=self.env, check=True,
                           capture_output=True)
        policy_rows = rows(out / "primary_policy.csv")
        self.assertEqual(len(policy_rows), 85 * 3 * 3 * 3)  # 3 panel graphs x 3 draws x 3 replicates
        self.assertEqual({r["draw"] for r in policy_rows}, {"1", "2", "3"})
        self.assertEqual({r["replicate"] for r in policy_rows}, {"0", "1", "2"})
        shapley_rows = rows(out / "shapley_graph.csv")
        self.assertEqual(len(shapley_rows), 540 + 1)  # one unit + deterministic empty coalition

    def test_policy_replicates_distinct_and_paired_with_graph_layer(self):
        """Amendment C: each policy-layer replicate r uses the graph layer's replicate-r random
        numbers (paired), and different replicates use different streams (independent)."""
        from stage2v2 import runner
        from stage2v2.arms import load_config as load
        from stage2v2.scenarios import find_scenario
        config = load(self.config)
        graph_s = find_scenario(config, "primary", "graph")
        policy_s = find_scenario(config, "primary", "policy")
        runner._init_worker(config, graph_s, {("er", 200): 0.15, ("ws", 200): 0.15, ("ba", 200): 0.15})
        unit = {"topology": "ba", "size": 200, "realization": 0, "replicates": [0, 1, 2], "draws": [0]}
        graph_rows = {(r["arm"], r["replicate"], r["placement"], r["topic"]): r["reach"]
                      for r in runner.compute_unit(unit)}
        runner._init_worker(config, policy_s, {})
        plugin = runner._WORKER["base"]
        runner._policy_for = lambda draw: plugin   # a bootstrap draw identical to the plug-in policy
        try:
            rows = runner.compute_unit({"topology": "ba", "size": 200, "realization": 0,
                                        "replicates": [0, 1, 2], "draws": [1]})
        finally:
            import importlib
            importlib.reload(runner)
        for r in rows:
            self.assertEqual(r["reach"], graph_rows[(r["arm"], r["replicate"], r["placement"], r["topic"])])
        by_rep = {}
        for r in rows:
            by_rep.setdefault(r["replicate"], []).append(r["reach"])
        self.assertEqual(len({tuple(v) for v in by_rep.values()}), 3)

    def test_manifest_mismatch_refuses_to_mix(self):
        out = Path(self.tmp.name) / "mismatch"
        subprocess.run(launch(self.config, out, "--stage", "calibrate"), cwd=ROOT, env=self.env,
                       check=True, capture_output=True)
        subprocess.run(launch(self.config, out, "--stage", "primary", "--max-units", "1"), cwd=ROOT,
                       env=self.env, check=True, capture_output=True)
        manifest = out / "primary_graph.manifest.json"
        manifest.write_text(manifest.read_text().replace("2.0.0", "1.9.9"))
        result = subprocess.run(launch(self.config, out, "--stage", "primary", "--max-units", "1"),
                                cwd=ROOT, env=self.env, capture_output=True)
        self.assertNotEqual(result.returncode, 0)

    def test_disk_guard_refuses_before_writing(self):
        out = Path(self.tmp.name) / "diskguard"
        subprocess.run(launch(self.config, out, "--stage", "calibrate"), cwd=ROOT, env=self.env,
                       check=True, capture_output=True)
        result = subprocess.run(launch(self.config, out, "--stage", "primary", "--max-units", "2",
                                       "--min-free-gb", "1000000"), cwd=ROOT, env=self.env,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 3)
        self.assertIn("STOPPED (disk)", result.stderr)
        self.assertFalse((out / "primary_graph.csv").exists())

    def test_disk_guard_accounts_for_pending_rows(self):
        from stage2v2.runner import InsufficientDiskSpace, check_disk, free_gb
        available = free_gb(self.tmp.name)
        check_disk(self.tmp.name, 0.0, rows_to_write=1000)
        with self.assertRaises(InsufficientDiskSpace):
            check_disk(self.tmp.name, 0.0, rows_to_write=int((available + 1) * 1e9 / 320))

    def test_digest_resume_set_matches_string_set(self):
        from stage2v2.runner import key_digest
        path = self.reference / "primary_graph.csv"
        strings = load_existing_keys(path)
        digests = load_existing_keys(path, digests=True)
        self.assertEqual(len(strings), len(digests))
        self.assertEqual({key_digest(k) for k in strings}, digests)

    def test_streaming_resume_refuses_out_of_order_or_foreign_rows(self):
        import shutil
        out = Path(self.tmp.name) / "foreign"
        shutil.copytree(self.reference, out)
        path = out / "primary_graph.csv"
        lines = path.read_text().splitlines(keepends=True)
        lines[5], lines[6] = lines[6], lines[5]          # swap two complete rows
        path.write_text("".join(lines))
        result = subprocess.run(launch(self.config, out, "--stage", "primary", "--max-units", "1000"),
                                cwd=ROOT, env=self.env, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("not the next scheduled run", result.stderr)

    def test_scan_prefix_on_complete_reference(self):
        from stage2v2.runner import scan_prefix, scheduled_rows
        from stage2v2.scenarios import find_scenario
        config = load_config(self.config)
        topics, _ = load_topics(ROOT / "config/contextual_posts.yaml")
        scenario = find_scenario(config, "primary", "graph")
        matched, _, _ = scan_prefix(self.reference / "primary_graph.csv", scenario, topics)
        self.assertEqual(matched, scheduled_rows(scenario, topics))

    def test_full_run_refused_without_authorization(self):
        # The committed protocol is authorized (the full run was launched), so the small config inherits
        # full_experiment_authorized: true. This test checks the gate itself, so it sets the flag to false
        # explicitly in its own copy of the config.
        config = yaml.safe_load(Path(self.config).read_text(encoding="utf-8"))
        config["execution"]["full_experiment_authorized"] = False
        unauthorized = Path(self.tmp.name) / "config_unauthorized.yaml"
        unauthorized.write_text(yaml.safe_dump(config, sort_keys=False), encoding="utf-8")
        result = subprocess.run(launch(unauthorized, Path(self.tmp.name) / "x", "--stage", "primary"),
                                cwd=ROOT, env=self.env, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("full_experiment_authorized", result.stderr)

    def test_repair_and_duplicate_detection(self):
        path = Path(self.tmp.name) / "dup.csv"
        with path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerow({f: "k" if f == "run_key" else "" for f in FIELDS})
            writer.writerow({f: "k" if f == "run_key" else "" for f in FIELDS})
        with path.open("a") as file:
            file.write("partial")
        self.assertEqual(repair_partial_line(path), len("partial"))
        with self.assertRaises(ValueError):
            load_existing_keys(path)


if __name__ == "__main__":
    unittest.main()
