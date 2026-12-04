import contextlib
import csv
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from openai import APIError

from analyze_contextual_pilot import (
    _bootstrap_matched_difference,
    analyze_data,
    distribution,
    jensen_shannon_divergence,
)
from contextual_pilot import (
    build_design_matrix,
    load_contextual_configuration,
    render_scenario_prompt,
    validate_design_matching,
)
from run_contextual_pilot import (
    ATTEMPT_FIELDS,
    DECISION_FIELDS,
    decision_key,
    main,
    run_design,
)
from validate_output import validate_action


class MockApiError(APIError):
    def __init__(self, status_code):
        self.status_code = status_code


def as_csv_row(row):
    return {key: "" if value is None else str(value) for key, value in row.items()}


class ContextualPilotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.configuration = load_contextual_configuration()
        cls.design = build_design_matrix(cls.configuration, repetitions=1)

    def test_profiles_are_crossed_and_interest_sets_balanced_across_roles(self):
        profiles_by_post = self.configuration["profile_pairs"]
        self.assertEqual(set(profiles_by_post), set(range(1, 11)))
        # Profile configuration is keyed by post, not role; the design builder
        # crosses the same pair with every role.
        for post_id, pair in profiles_by_post.items():
            role_scenarios = [
                row for row in self.design
                if row["experimental_arm"] == "contextual"
                and row["post_id"] == post_id
            ]
            self.assertEqual(
                {row["role"] for row in role_scenarios},
                {"viewer", "socializer", "sharer", "debater"},
            )
            self.assertEqual(pair["focal_interest"], self.configuration["topic_posts"][post_id - 1]["topic"])

    def test_matched_profiles_change_only_one_interest(self):
        self.assertTrue(validate_design_matching(self.design))
        for row in self.design:
            if row["experimental_arm"] != "contextual" or row["relevance_condition"] != "high":
                continue
            low = next(
                candidate for candidate in self.design
                if candidate["experimental_arm"] == "contextual"
                and candidate["relevance_condition"] == "low"
                and candidate["model_name"] == row["model_name"]
                and candidate["role"] == row["role"]
                and candidate["prompt_type"] == row["prompt_type"]
                and candidate["post_id"] == row["post_id"]
                and candidate["repetition"] == row["repetition"]
                and candidate["pair_id"] == row["pair_id"]
            )
            self.assertEqual(row["background_interests"], low["background_interests"])
            self.assertEqual(row["personal_description"], low["personal_description"])
            self.assertEqual(row["social_context"], low["social_context"])
            high_interests = set(row["user_interests"].split("; "))
            low_interests = set(low["user_interests"].split("; "))
            self.assertEqual(len(high_interests - low_interests), 1)
            self.assertEqual(len(low_interests - high_interests), 1)
            self.assertEqual(high_interests - low_interests, {row["focal_interest"]})
            self.assertEqual(low_interests - high_interests, {row["replacement_interest"]})
            high_prompt = render_scenario_prompt(dict(row), self.configuration)
            low_prompt = render_scenario_prompt(dict(low), self.configuration)
            self.assertEqual(
                high_prompt.replace(row["user_interests"], "<INTERESTS>"),
                low_prompt.replace(low["user_interests"], "<INTERESTS>"),
            )

    def test_design_target_and_per_post_relevance_balance(self):
        self.assertEqual(len(self.design), 720)
        self.assertTrue(validate_design_matching(self.design))
        model_role_prompt_post = {}
        for row in self.design:
            if row["experimental_arm"] != "contextual":
                continue
            key = (row["model_name"], row["role"], row["prompt_type"], row["post_id"])
            model_role_prompt_post.setdefault(key, set()).add(row["relevance_condition"])
        self.assertEqual(len(model_role_prompt_post), 3 * 4 * 2 * 10)
        self.assertTrue(all(values == {"high", "low"} for values in model_role_prompt_post.values()))

    def test_same_scenarios_are_run_for_all_models(self):
        model_scenarios = {}
        for model in self.configuration["experiment"]["models"]:
            model_scenarios[model] = {
                (row["role"], row["prompt_type"], row["post_id"], row["repetition"], row["experimental_arm"], row["profile_id"])
                for row in self.design if row["model_name"] == model
            }
        self.assertEqual(len({frozenset(value) for value in model_scenarios.values()}), 1)

    def test_request_order_is_reproducible_and_interleaved(self):
        repeated = build_design_matrix(self.configuration, repetitions=1)
        self.assertEqual(
            [row["design_order"] for row in self.design],
            list(range(1, len(self.design) + 1)),
        )
        self.assertEqual(
            [(row["model_name"], row["role"], row["post_id"], row["experimental_arm"], row["profile_id"]) for row in self.design],
            [(row["model_name"], row["role"], row["post_id"], row["experimental_arm"], row["profile_id"]) for row in repeated],
        )

    def test_prompts_render_requested_context_without_leaking_relevance(self):
        contextual = next(
            row for row in self.design
            if row["experimental_arm"] == "contextual"
            and row["relevance_condition"] == "high"
            and row["prompt_type"] == "concise"
        )
        contextual_prompt = render_scenario_prompt(dict(contextual), self.configuration)
        self.assertIn("Personal interests:", contextual_prompt)
        self.assertIn("Social context:", contextual_prompt)
        self.assertIn(contextual["post_text"], contextual_prompt)
        self.assertEqual(contextual_prompt.count(contextual["user_interests"]), 1)
        self.assertEqual(contextual_prompt.count("Personal interests:"), 1)
        self.assertNotIn(contextual["user_interests"].replace("; ", ", "), contextual_prompt)
        self.assertNotIn("high relevance", contextual_prompt.lower())
        self.assertNotIn("low relevance", contextual_prompt.lower())
        self.assertTrue(contextual["prompt_hash"] == "")  # render mutates its own row only

        detailed = dict(contextual, prompt_type="detailed")
        detailed_prompt = render_scenario_prompt(detailed, self.configuration)
        self.assertIn("A behavioral role describes a tendency rather than a fixed action rule.", detailed_prompt)
        self.assertIn(contextual["user_interests"], detailed_prompt)
        detailed_guidance = (
            "Consider the person's interests, behavioral tendencies, and the specific post before deciding. "
            "A behavioral role describes a tendency rather than a fixed action rule.\n\n"
        )
        self.assertEqual(detailed_prompt.replace(detailed_guidance, ""), contextual_prompt)

        baseline = next(row for row in self.design if row["experimental_arm"] == "baseline")
        baseline_prompt = render_scenario_prompt(dict(baseline), self.configuration)
        self.assertIn(baseline["post_text"], baseline_prompt)
        self.assertNotIn("Personal interests:", baseline_prompt)

    def test_strict_validator_is_reused(self):
        self.assertEqual(validate_action(" reshare\n"), "RESHARE")
        self.assertEqual(validate_action("RESHARE."), "INVALID")

    def test_csv_schemas_and_valid_invalid_api_error_logging(self):
        scenario = next(row for row in self.design if row["experimental_arm"] == "baseline")
        with tempfile.TemporaryDirectory() as directory:
            decision_path = Path(directory) / "decisions.csv"
            attempt_path = Path(directory) / "attempts.csv"
            responses = iter(["not an action", "ENGAGE"])
            result = run_design(
                self.configuration,
                [scenario],
                lambda **kwargs: next(responses),
                lambda model_id: {"temperature": 0.7, "max_tokens": 300},
                decision_path,
                attempt_path,
                Path(directory) / "metadata.jsonl",
            )
            self.assertEqual(result["status"], "complete")
            with decision_path.open(newline="", encoding="utf-8") as file:
                reader = csv.DictReader(file)
                decisions = list(reader)
                self.assertEqual(reader.fieldnames, DECISION_FIELDS)
            with attempt_path.open(newline="", encoding="utf-8") as file:
                reader = csv.DictReader(file)
                attempts = list(reader)
                self.assertEqual(reader.fieldnames, ATTEMPT_FIELDS)
            self.assertEqual(len(decisions), 1)
            self.assertEqual(decisions[0]["action"], "ENGAGE")
            self.assertEqual(decisions[0]["inference_parameters"], '{"max_tokens": 300, "temperature": 0.7}')
            self.assertEqual(len(attempts), 2)
            self.assertEqual([row["action"] for row in attempts], ["INVALID", "ENGAGE"])

        with tempfile.TemporaryDirectory() as directory:
            decision_path = Path(directory) / "decisions.csv"
            attempt_path = Path(directory) / "attempts.csv"
            call_count = 0

            def api_then_valid(**kwargs):
                nonlocal call_count
                call_count += 1
                if call_count == 1:
                    raise MockApiError(503)
                return "IGNORE"

            result = run_design(
                self.configuration,
                [scenario],
                api_then_valid,
                lambda model_id: {"temperature": 0.7, "max_tokens": 300},
                decision_path,
                attempt_path,
                Path(directory) / "metadata.jsonl",
            )
            self.assertEqual(result["status"], "complete")
            with attempt_path.open(newline="", encoding="utf-8") as file:
                attempts = list(csv.DictReader(file))
            self.assertEqual([row["action"] for row in attempts], ["API_ERROR", "IGNORE"])
            self.assertEqual(attempts[0]["error_type"], "MockApiError")
            self.assertEqual(attempts[0]["error_status"], "503")
            with decision_path.open(newline="", encoding="utf-8") as file:
                decisions = list(csv.DictReader(file))
            self.assertEqual([row["action"] for row in decisions], ["IGNORE"])

    def test_recovery_promotes_valid_attempt_without_duplicate_call(self):
        scenario = dict(next(row for row in self.design if row["experimental_arm"] == "contextual"))
        with tempfile.TemporaryDirectory() as directory:
            decision_path = Path(directory) / "decisions.csv"
            attempt_path = Path(directory) / "attempts.csv"
            response = Mock(return_value="RESHARE")
            result = run_design(
                self.configuration,
                [scenario],
                response,
                lambda model_id: {"temperature": 0.7, "max_tokens": 300},
                decision_path,
                attempt_path,
                Path(directory) / "metadata.jsonl",
            )
            self.assertEqual(result["status"], "complete")
            self.assertEqual(response.call_count, 1)

            # Simulate crash after durable attempt write but before decision write.
            decision_path.unlink()
            response2 = Mock(side_effect=AssertionError("must not make a duplicate call"))
            recovered = run_design(
                self.configuration,
                [scenario],
                response2,
                lambda model_id: {"temperature": 0.7, "max_tokens": 300},
                decision_path,
                attempt_path,
                Path(directory) / "metadata.jsonl",
            )
            self.assertEqual(recovered["recovered"], 1)
            self.assertEqual(response2.call_count, 0)
            with decision_path.open(newline="", encoding="utf-8") as file:
                row = next(csv.DictReader(file))
            self.assertEqual(row["action"], "RESHARE")
            self.assertEqual(decision_key(row), decision_key(scenario))

    def test_duplicate_decision_rows_block_resume(self):
        scenario = dict(next(row for row in self.design if row["experimental_arm"] == "baseline"))
        with tempfile.TemporaryDirectory() as directory:
            decisions_path = Path(directory) / "decisions.csv"
            attempts_path = Path(directory) / "attempts.csv"
            row = {**scenario, "action": "IGNORE", "is_valid": True}
            from run_contextual_pilot import append_row
            append_row(decisions_path, DECISION_FIELDS, row)
            append_row(decisions_path, DECISION_FIELDS, row)
            with self.assertRaisesRegex(ValueError, "Duplicate decision"):
                run_design(
                    self.configuration,
                    [scenario],
                    Mock(),
                    lambda model_id: {},
                    decisions_path,
                    attempts_path,
                    Path(directory) / "metadata.jsonl",
                )

    def test_configuration_hash_mismatch_blocks_mixed_results(self):
        scenario = dict(next(row for row in self.design if row["experimental_arm"] == "baseline"))
        with tempfile.TemporaryDirectory() as directory:
            decisions_path = Path(directory) / "decisions.csv"
            from run_contextual_pilot import append_row
            append_row(
                decisions_path,
                DECISION_FIELDS,
                {**scenario, "action": "IGNORE", "is_valid": True, "config_hash": "old-version"},
            )
            with self.assertRaisesRegex(ValueError, "different configuration hash"):
                run_design(
                    self.configuration,
                    [scenario],
                    Mock(),
                    lambda model_id: {},
                    decisions_path,
                    Path(directory) / "attempts.csv",
                    Path(directory) / "metadata.jsonl",
                )

    def test_permanent_api_error_stops_without_retry(self):
        scenario = next(row for row in self.design if row["experimental_arm"] == "baseline")
        with tempfile.TemporaryDirectory() as directory:
            response = Mock(side_effect=MockApiError(404))
            result = run_design(
                self.configuration,
                [scenario],
                response,
                lambda model_id: {"temperature": 0.7, "max_tokens": 300},
                Path(directory) / "decisions.csv",
                Path(directory) / "attempts.csv",
                Path(directory) / "metadata.jsonl",
            )
            self.assertEqual(result["status"], "permanent_api_error")
            self.assertEqual(response.call_count, 1)

    def test_invalid_response_retry_limit_is_bounded(self):
        scenario = next(row for row in self.design if row["experimental_arm"] == "baseline")
        with tempfile.TemporaryDirectory() as directory:
            response = Mock(return_value="not an action")
            result = run_design(
                self.configuration,
                [scenario],
                response,
                lambda model_id: {"temperature": 0.7, "max_tokens": 300},
                Path(directory) / "decisions.csv",
                Path(directory) / "attempts.csv",
                Path(directory) / "metadata.jsonl",
                max_attempts=2,
            )
            self.assertEqual(result["status"], "invalid_retry_limit")
            self.assertEqual(response.call_count, 2)
            self.assertFalse((Path(directory) / "decisions.csv").exists())
            with (Path(directory) / "attempts.csv").open(newline="", encoding="utf-8") as file:
                attempts = list(csv.DictReader(file))
            self.assertEqual([row["action"] for row in attempts], ["INVALID", "INVALID"])

    def test_consent_gate_and_plan_only_make_no_requests(self):
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            self.assertEqual(main(["--plan-only"]), 0)
            self.assertEqual(main([]), 0)
        output = stdout.getvalue()
        self.assertIn("Expected first-attempt API requests: 1440", output)
        self.assertIn("Maximum API requests with 5 attempts per decision: 7200", output)
        self.assertIn("baseline=20; contextual=40 (high=20, low=20)", output)
        self.assertIn("No API requests sent", output)

    def test_distribution_zeros_jsd_and_summary_metrics(self):
        empty = distribution([])
        self.assertEqual(empty["counts"], {"IGNORE": 0, "ENGAGE": 0, "RESHARE": 0})
        self.assertEqual(empty["percentages"]["RESHARE"], 0)
        self.assertEqual(jensen_shannon_divergence({"IGNORE": 3}, {"IGNORE": 3}), 0.0)
        self.assertAlmostEqual(jensen_shannon_divergence({"IGNORE": 1}, {"ENGAGE": 1}), 1.0)
        self.assertIsNone(jensen_shannon_divergence({}, {"ENGAGE": 1}))

        subset = [
            row for row in self.design
            if row["model_name"] == "llama"
            and row["role"] == "viewer"
            and row["prompt_type"] == "concise"
            and row["post_id"] == 1
            and (row["experimental_arm"] == "baseline" or row["experimental_arm"] == "contextual")
        ]
        decisions = []
        attempts = []
        for row in subset:
            if row["experimental_arm"] == "baseline":
                action = "IGNORE"
            else:
                action = "ENGAGE" if row["relevance_condition"] == "high" else "IGNORE"
            observed = {**row, "action": action, "is_valid": True}
            decisions.append(observed)
            attempts.append(observed)
        attempts.append({**subset[0], "action": "INVALID", "error_type": "", "error_status": ""})
        attempts.append({**subset[0], "action": "API_ERROR", "error_type": "MockApiError", "error_status": 503})
        report = analyze_data(subset, decisions, attempts, bootstrap_samples=100)
        overall = report["overall_by_model_role_prompt_arm"]
        self.assertEqual(len(overall), 2)
        self.assertEqual(overall[0]["counts"]["RESHARE"], 0)
        rates = report["attempt_rates"]
        self.assertTrue(any(row["invalid_responses"] == 1 for row in rates))
        self.assertTrue(any(row["api_errors"] == 1 for row in rates))
        relevance = report["interest_relevance_differences"][0]
        self.assertEqual(relevance["high_relevance"]["counts"]["ENGAGE"], 1)
        self.assertEqual(relevance["low_relevance"]["counts"]["IGNORE"], 1)
        post_interest_effect = next(
            row for row in report["interest_effect_by_post"]
            if row["model_name"] == "llama"
            and row["role"] == "viewer"
            and row["prompt_type"] == "concise"
            and row["post_id"] == "1"
        )
        self.assertEqual(post_interest_effect["high_relevance"]["n"], 1)
        self.assertEqual(post_interest_effect["low_relevance"]["n"], 1)
        affected = next(row for row in rates if row["invalid_responses"] and row["api_errors"])
        self.assertEqual(affected["model_response_attempts"], affected["attempts"] - affected["api_errors"])
        self.assertEqual(
            affected["invalid_response_rate"],
            affected["invalid_responses"] / affected["model_response_attempts"],
        )
        self.assertEqual(affected["invalid_response_rate"], 1 / 3)
        self.assertEqual(len(report["per_post"]), 3)

    def test_matched_post_cluster_bootstrap_reports_interval(self):
        baseline = [
            {"post_id": post_id, "action": "IGNORE"}
            for post_id in (1, 2, 3)
        ]
        contextual = [
            {"post_id": post_id, "action": "ENGAGE"}
            for post_id in (1, 2, 3)
        ]
        estimate = _bootstrap_matched_difference(
            baseline,
            contextual,
            "ENGAGE",
            samples=200,
            seed=15,
        )
        self.assertEqual(estimate["matched_posts"], 3)
        self.assertEqual(estimate["percent_difference_ci_95"], [100.0, 100.0])
        self.assertEqual(estimate["jsd_bits_ci_95"], [1.0, 1.0])

    def test_confirm_costs_reaches_mocked_execution_path(self):
        import os
        from unittest.mock import patch

        with tempfile.TemporaryDirectory():
            with patch.dict(os.environ, {"OPENROUTER_API_KEY": "offline-test-key"}), \
                    patch("run_contextual_pilot.run_design") as mocked_run_design:
                mocked_run_design.return_value = {"status": "complete", "completed": 1440, "recovered": 0}
                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout):
                    exit_code = main(["--confirm-api-costs"])

        self.assertEqual(exit_code, 0)
        self.assertEqual(mocked_run_design.call_count, 1)
        args, kwargs = mocked_run_design.call_args
        self.assertEqual(len(args[1]), 1440)
        self.assertIn("=== CONTEXTUAL PILOT DESIGN", stdout.getvalue())
        self.assertIn("Pilot status: complete", stdout.getvalue())

    def test_v2_outputs_and_resume_do_not_mix_v1_history(self):
        import run_contextual_pilot as runner

        self.assertEqual(str(runner.OUTPUT_DIR), "data/raw/contextual_pilot_v2")
        self.assertEqual(str(runner.DECISIONS_FILE), "data/raw/contextual_pilot_v2/decisions.csv")
        self.assertEqual(str(runner.ATTEMPTS_FILE), "data/raw/contextual_pilot_v2/attempts.csv")
        self.assertEqual(str(runner.REQUEST_METADATA_FILE), "data/raw/contextual_pilot_v2/request_metadata.jsonl")

        scenario = dict(next(row for row in self.design if row["experimental_arm"] == "baseline"))
        with tempfile.TemporaryDirectory() as directory:
            decision_path = Path(directory) / "decisions.csv"
            attempt_path = Path(directory) / "attempts.csv"
            response = Mock(return_value="IGNORE")

            first = run_design(
                self.configuration,
                [scenario],
                response,
                lambda model_id: {"temperature": 0.7, "max_tokens": 300},
                decision_path,
                attempt_path,
                Path(directory) / "metadata.jsonl",
            )
            second = run_design(
                self.configuration,
                [scenario],
                Mock(side_effect=AssertionError("resume must not restart")),
                lambda model_id: {"temperature": 0.7, "max_tokens": 300},
                decision_path,
                attempt_path,
                Path(directory) / "metadata.jsonl",
            )

            self.assertEqual(first["status"], "complete")
            self.assertEqual(first["completed"], 1)
            self.assertEqual(second["completed"], 1)
            self.assertEqual(response.call_count, 1)


if __name__ == "__main__":
    unittest.main()
