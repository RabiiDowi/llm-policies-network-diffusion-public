import csv
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from run_stage1_diagnostic import (
    ATTEMPT_FIELDS,
    DECISION_FIELDS,
    _record_api_error,
    _record_model_response,
    _recover_valid_attempts,
    load_rows,
)
from validate_output import validate_action


class MockAPIError(Exception):
    status_code = 503


def make_base():
    return {
        "model_name": "llama",
        "model_id": "meta-llama/llama-3.1-8b-instruct",
        "role": "debater",
        "prompt_type": "concise",
        "post_id": 1,
        "post_text": "offline fixture",
        "repetition": 1,
        "attempt_id": 1,
        "raw_response": "",
        "action": "",
        "inference_parameters": '{"max_tokens": 300, "temperature": 0.7}',
    }


def as_csv_row(row):
    return {key: "" if value is None else str(value) for key, value in row.items()}


class Stage1DiagnosticCsvTests(unittest.TestCase):
    def test_valid_response_does_not_send_attempt_fields_to_decisions_csv(self):
        with tempfile.TemporaryDirectory() as directory:
            attempts_path = str(Path(directory) / "attempts.csv")
            decisions_path = str(Path(directory) / "decisions.csv")
            mocked_request = Mock(return_value="ENGAGE")
            raw = mocked_request()

            action, decision, attempt = _record_model_response(
                make_base(),
                raw,
                validate_action,
                attempts_path,
                decisions_path,
            )

            self.assertEqual(action, "ENGAGE")
            self.assertEqual(set(decision), set(DECISION_FIELDS))
            self.assertEqual(set(attempt), set(ATTEMPT_FIELDS))
            self.assertEqual(
                load_rows(decisions_path, DECISION_FIELDS),
                [as_csv_row(decision)],
            )
            logged_attempts = load_rows(attempts_path, ATTEMPT_FIELDS)
            self.assertEqual(len(logged_attempts), 1)
            self.assertEqual(logged_attempts[0]["raw_response"], "ENGAGE")
            with open(decisions_path, newline="", encoding="utf-8") as file:
                self.assertEqual(next(csv.reader(file)), DECISION_FIELDS)

    def test_invalid_response_is_preserved_only_in_attempts_csv(self):
        with tempfile.TemporaryDirectory() as directory:
            attempts_path = str(Path(directory) / "attempts.csv")
            decisions_path = str(Path(directory) / "decisions.csv")
            mocked_request = Mock(return_value="I would engage")

            action, _, attempt = _record_model_response(
                make_base(),
                mocked_request(),
                validate_action,
                attempts_path,
                decisions_path,
            )

            self.assertEqual(action, "INVALID")
            self.assertEqual(attempt["raw_response"], "I would engage")
            self.assertEqual(load_rows(attempts_path, ATTEMPT_FIELDS)[0]["action"], "INVALID")
            self.assertFalse(Path(decisions_path).exists())

    def test_api_error_is_logged_in_attempts_only(self):
        with tempfile.TemporaryDirectory() as directory:
            attempts_path = str(Path(directory) / "attempts.csv")
            decisions_path = str(Path(directory) / "decisions.csv")
            mocked_request = Mock(side_effect=MockAPIError("offline simulated API failure"))
            with self.assertRaises(MockAPIError) as caught:
                mocked_request()

            attempt = _record_api_error(make_base(), caught.exception, attempts_path)

            self.assertEqual(attempt["action"], "API_ERROR")
            self.assertEqual(attempt["error_type"], "MockAPIError")
            self.assertEqual(attempt["error_status"], 503)
            self.assertFalse(attempt["is_valid"])
            self.assertEqual(
                load_rows(attempts_path, ATTEMPT_FIELDS),
                [as_csv_row(attempt)],
            )
            self.assertFalse(Path(decisions_path).exists())

    def test_resume_promotes_valid_attempt_without_request_or_duplicate(self):
        with tempfile.TemporaryDirectory() as directory:
            attempts_path = str(Path(directory) / "attempts.csv")
            decisions_path = str(Path(directory) / "decisions.csv")
            request = Mock(return_value="RESHARE")
            _, _, attempt = _record_model_response(
                make_base(), request(), validate_action, attempts_path, decisions_path
            )
            Path(decisions_path).unlink()  # simulate crash after attempt checkpoint
            attempts = load_rows(attempts_path, ATTEMPT_FIELDS)
            valid_rows = []

            recovered = _recover_valid_attempts(
                valid_rows, attempts, validate_action, decisions_path
            )

            self.assertEqual(len(recovered), 1)
            self.assertEqual(set(recovered[0]), set(DECISION_FIELDS))
            self.assertEqual(load_rows(decisions_path, DECISION_FIELDS), recovered)
            self.assertEqual(request.call_count, 1)
            self.assertEqual(attempt["action"], "RESHARE")


if __name__ == "__main__":
    unittest.main()
