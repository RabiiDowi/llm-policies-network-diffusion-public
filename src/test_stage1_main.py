"""Offline tests for the definitive Stage 1 main experiment."""

import contextlib
import csv
import io
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from contextual_pilot import (
    build_design_matrix,
    load_contextual_configuration,
    validate_design_matching,
)
from run_stage1_main import (
    DECISION_FIELDS,
    MANIFEST_FILE,
    persist_manifest,
)


class Stage1MainTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.configuration = load_contextual_configuration()
        cls.design = build_design_matrix(cls.configuration, repetitions=20, shuffle_seed=20261123)

    def test_full_factorial_exact_count_and_balance(self):
        self.assertEqual(len(self.design), 14400)
        self.assertTrue(validate_design_matching(self.design))
        keys = Counter(
            (
                row["model_name"], row["role"], row["prompt_type"],
                row["experimental_arm"], row["relevance_condition"], row["post_id"],
                row["repetition"],
            )
            for row in self.design
        )
        self.assertEqual(len(keys), 14400)
        self.assertTrue(all(count == 1 for count in keys.values()))

        condition_counts = Counter(row["experimental_arm"] for row in self.design)
        self.assertEqual(condition_counts["baseline"], 4800)
        self.assertEqual(condition_counts["contextual"], 9600)

        for model in self.configuration["experiment"]["models"]:
            model_rows = [row for row in self.design if row["model_name"] == model]
            self.assertEqual(len(model_rows), 4800)
            for role in self.configuration["experiment"]["roles"]:
                for prompt in self.configuration["experiment"]["prompt_types"]:
                    cell = [
                        row for row in model_rows
                        if row["role"] == role and row["prompt_type"] == prompt
                    ]
                    self.assertEqual(len(cell), 600)

    def test_deterministic_order_and_manifest_hashes(self):
        repeated = build_design_matrix(self.configuration, repetitions=20, shuffle_seed=20261123)
        self.assertEqual([row["design_order"] for row in repeated], list(range(1, 14401)))
        self.assertEqual(repeated, self.design)

        with tempfile.TemporaryDirectory() as directory:
            manifest = Path(directory) / "design_manifest.csv"
            persisted = persist_manifest(self.design, self.configuration, manifest)
            self.assertEqual(persisted, 14400)
            with manifest.open("r", newline="", encoding="utf-8") as file:
                reader = csv.DictReader(file)
                rows = list(reader)
                self.assertEqual(reader.fieldnames, DECISION_FIELDS)
            self.assertEqual(len(rows), 14400)
            self.assertEqual(len({row["prompt_hash"] for row in rows}), len(set(row["prompt_hash"] for row in rows)))
            self.assertTrue(all(row["config_hash"] == self.configuration["config_hash"] for row in rows))
            self.assertTrue(all(row["prompt_hash"] for row in rows))

    def test_plan_only_makes_no_request_and_reports_expected_decisions(self):
        from run_stage1_main import main

        stdout = io.StringIO()
        with patch("run_stage1_main.persist_manifest", return_value=14400), \
             patch("run_stage1_main.run_design") as mocked_run, \
             contextlib.redirect_stdout(stdout):
            exit_code = main(["--plan-only"])
        self.assertEqual(exit_code, 0)
        self.assertEqual(mocked_run.call_count, 0)
        output = stdout.getvalue()
        self.assertIn("Expected first-attempt API requests: 14400", output)
        self.assertIn("Maximum API requests with 5 attempts per decision: 72000", output)
        self.assertIn("data/raw/stage1_main_v1/decisions.csv", output)
        self.assertIn("20261123", output)

    def test_confirm_authorization_reaches_mocked_execution_only(self):
        import os
        from run_stage1_main import main

        with patch.dict(os.environ, {"OPENROUTER_API_KEY": "offline-test-key"}), \
             patch("run_stage1_main.persist_manifest", return_value=14400), \
             patch("run_stage1_main.run_design") as mocked_run:
            mocked_run.return_value = {"status": "complete", "completed": 14400, "recovered": 0}
            exit_code = main(["--confirm-api-costs"])
        self.assertEqual(exit_code, 0)
        self.assertEqual(mocked_run.call_count, 1)

    def test_v1_and_v2_hashes_cannot_be_stage1_checkpoint(self):
        import tempfile
        from run_contextual_pilot import DECISION_FIELDS, append_row

        with tempfile.TemporaryDirectory() as directory:
            decisions = Path(directory) / "decisions.csv"
            attempts = Path(directory) / "attempts.csv"
            from run_contextual_pilot import run_design
            scenario = dict(self.design[0])
            append_row(decisions, DECISION_FIELDS, {**scenario, "config_hash": "historical-v1-or-v2-hash", "action": "IGNORE", "is_valid": True})
            with self.assertRaisesRegex(ValueError, "different configuration hash"):
                run_design(
                    self.configuration,
                    [scenario],
                    lambda **kwargs: (_ for _ in ()).throw(AssertionError("must not request")),
                    lambda model_id: {},
                    decisions,
                    attempts,
                    Path(directory) / "metadata.jsonl",
                )


if __name__ == "__main__":
    unittest.main()
