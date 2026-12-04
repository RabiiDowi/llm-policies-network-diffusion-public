"""Run an isolated, resumable diagnostic for six low-variation conditions.

This script can issue up to 300 valid decisions (plus bounded retries), so it
requires explicit cost authorization. It writes only under
``data/raw/stage1_diagnostic/`` and never uses the final Stage 1 CSVs.
"""

import argparse
import csv
import json
import os
from collections import Counter, defaultdict

import yaml
from dotenv import load_dotenv
from openai import APIError, RateLimitError


OUTPUT_DIR = "data/raw/stage1_diagnostic"
VALID_OUTPUT = os.path.join(OUTPUT_DIR, "decisions.csv")
ATTEMPT_OUTPUT = os.path.join(OUTPUT_DIR, "attempts.csv")
REPETITIONS_PER_POST = 5
MAX_ATTEMPTS_PER_DECISION = 5

# Use the aliases in experiment.yaml; model IDs are resolved from that file.
DIAGNOSTIC_CONDITIONS = (
    ("llama", "debater", "concise"),
    ("llama", "debater", "detailed"),
    ("mistral", "viewer", "concise"),
    ("mistral", "socializer", "concise"),
    ("mistral", "socializer", "detailed"),
    ("qwen", "sharer", "concise"),
)

DECISION_FIELDS = [
    "model_name",
    "model_id",
    "role",
    "prompt_type",
    "post_id",
    "post_text",
    "repetition",
    "attempt_id",
    "raw_response",
    "action",
    "inference_parameters",
]
ATTEMPT_FIELDS = DECISION_FIELDS + ["is_valid", "error_type", "error_status"]
PERMANENT_HTTP_STATUSES = {400, 401, 403, 404, 405, 410, 422}


def load_configuration():
    with open("config/experiment.yaml", "r", encoding="utf-8") as file:
        experiment = yaml.safe_load(file)
    with open("config/roles.yaml", "r", encoding="utf-8") as file:
        roles = yaml.safe_load(file)
    with open("config/prompts.yaml", "r", encoding="utf-8") as file:
        prompts = yaml.safe_load(file)
    with open("config/posts.yaml", "r", encoding="utf-8") as file:
        posts = yaml.safe_load(file)["posts"]

    if len(posts) != 10:
        raise ValueError(f"Diagnostic requires exactly 10 posts; found {len(posts)}")

    for model_name, role_name, prompt_type in DIAGNOSTIC_CONDITIONS:
        if model_name not in experiment["models"]:
            raise ValueError(f"Unknown configured model alias: {model_name}")
        if role_name not in roles:
            raise ValueError(f"Unknown configured role: {role_name}")
        if prompt_type not in prompts:
            raise ValueError(f"Unknown configured prompt type: {prompt_type}")

    return experiment, roles, prompts, posts


def load_rows(path, expected_fields):
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        return []
    with open(path, "r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != expected_fields:
            raise ValueError(
                f"Unexpected CSV schema in {path}; refusing to append or overwrite."
            )
        return list(reader)


def append_row(path, fields, row):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    exists = os.path.exists(path) and os.path.getsize(path) > 0
    with open(path, "a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        if not exists:
            writer.writeheader()
        writer.writerow(row)
        file.flush()
        os.fsync(file.fileno())


def _record_api_error(base, error, attempts_path=ATTEMPT_OUTPUT):
    attempt_row = {
        **{field: base.get(field, "") for field in DECISION_FIELDS},
        "action": "API_ERROR",
        "is_valid": False,
        "error_type": type(error).__name__,
        "error_status": getattr(error, "status_code", None),
    }
    append_row(attempts_path, ATTEMPT_FIELDS, attempt_row)
    return attempt_row


def _record_model_response(
    base,
    raw_response,
    validate_action,
    attempts_path=ATTEMPT_OUTPUT,
    decisions_path=VALID_OUTPUT,
):
    action = validate_action(raw_response)
    decision_row = {
        **{field: base.get(field, "") for field in DECISION_FIELDS},
        "raw_response": raw_response,
        "action": action,
    }
    attempt_row = {
        **decision_row,
        "is_valid": action != "INVALID",
        "error_type": "",
        "error_status": "",
    }
    append_row(attempts_path, ATTEMPT_FIELDS, attempt_row)
    if action != "INVALID":
        # Keep attempt-only fields out of decisions.csv (regression fix).
        append_row(decisions_path, DECISION_FIELDS, decision_row)
    return action, decision_row, attempt_row


def _recover_valid_attempts(valid_rows, attempts, validate_action, decisions_path=VALID_OUTPUT):
    """Promote a successfully logged valid response if its decision write was interrupted."""
    completed = {_decision_key(row) for row in valid_rows}
    recovered = []
    for attempt in attempts:
        if str(attempt.get("is_valid", "")).lower() not in ("true", "1"):
            continue
        validated_action = validate_action(attempt.get("raw_response", ""))
        if validated_action == "INVALID" or validated_action != attempt.get("action"):
            continue
        key = _decision_key(attempt)
        if key in completed:
            continue
        decision_row = {field: attempt.get(field, "") for field in DECISION_FIELDS}
        append_row(decisions_path, DECISION_FIELDS, decision_row)
        valid_rows.append(decision_row)
        completed.add(key)
        recovered.append(decision_row)
    return recovered


def _decision_key(row):
    return (
        row["model_name"],
        row["role"],
        row["prompt_type"],
        int(row["post_id"]),
        int(row["repetition"]),
    )


def summarize(valid_rows, attempts, expected):
    completed = {_decision_key(row) for row in valid_rows}
    print("\n=== STAGE 1 DIAGNOSTIC SUMMARY ===")
    print(f"Valid decisions: {len(completed)}/{expected}")
    print(f"Recorded API attempts: {len(attempts)}")
    invalid_count = sum(row["action"] == "INVALID" for row in attempts)
    api_error_count = sum(row["action"] == "API_ERROR" for row in attempts)
    print(f"Invalid model responses: {invalid_count}")
    print(f"API errors: {api_error_count}")

    by_condition = defaultdict(Counter)
    by_post = defaultdict(Counter)
    for row in valid_rows:
        by_condition[(row["model_name"], row["role"], row["prompt_type"])][row["action"]] += 1
        by_post[(row["model_name"], row["role"], row["prompt_type"], int(row["post_id"]))][row["action"]] += 1

    action_order = ("IGNORE", "ENGAGE", "RESHARE")
    print("\nAction counts by condition:")
    for condition in DIAGNOSTIC_CONDITIONS:
        counts = by_condition[condition]
        label = " × ".join(condition)
        print(f"{label}: " + ", ".join(f"{action}={counts[action]}" for action in action_order))

    print("\nAction counts by condition and post:")
    for model_name, role_name, prompt_type in DIAGNOSTIC_CONDITIONS:
        for post_id in range(1, 11):
            counts = by_post[(model_name, role_name, prompt_type, post_id)]
            label = f"{model_name} × {role_name} × {prompt_type} | post {post_id}"
            print(f"{label}: " + ", ".join(f"{action}={counts[action]}" for action in action_order))


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=(
            "Run up to 300 valid diagnostic decisions plus bounded retries; "
            "API charges may apply."
        )
    )
    parser.add_argument(
        "--confirm-api-costs",
        action="store_true",
        help="Authorize the diagnostic's API requests and possible charges.",
    )
    args = parser.parse_args(argv)
    if not args.confirm_api_costs:
        parser.error(
            "No API requests sent. Rerun with --confirm-api-costs only after "
            "authorizing applicable charges."
        )

    load_dotenv()
    if not os.getenv("OPENROUTER_API_KEY"):
        raise RuntimeError("OPENROUTER_API_KEY is not set; no request was sent.")

    experiment, roles, prompts, posts = load_configuration()
    # Import after the explicit opt-in so an offline import/config check does not
    # initialize the authenticated OpenRouter client.
    from model_clients.openrouter_client import (
        get_inference_parameters,
        get_model_response,
    )
    from validate_output import validate_action

    valid_rows = load_rows(VALID_OUTPUT, DECISION_FIELDS)
    attempts = load_rows(ATTEMPT_OUTPUT, ATTEMPT_FIELDS)
    recovered = _recover_valid_attempts(
        valid_rows,
        attempts,
        validate_action,
    )
    if recovered:
        print(
            f"Recovered {len(recovered)} valid decision(s) from the attempt "
            "checkpoint; no duplicate API request was needed."
        )
    completed = {_decision_key(row) for row in valid_rows}
    attempts_by_decision = Counter(_decision_key(row) for row in attempts)
    expected = len(DIAGNOSTIC_CONDITIONS) * len(posts) * REPETITIONS_PER_POST

    print(f"Diagnostic target: {expected} valid decisions")
    print(f"Already completed: {len(completed)}")

    for model_name, role_name, prompt_type in DIAGNOSTIC_CONDITIONS:
        model_id = experiment["models"][model_name]["id"]
        parameters = get_inference_parameters(model_id)
        parameters_json = json.dumps(parameters, sort_keys=True)
        print(
            f"Condition {model_name} × {role_name} × {prompt_type} | "
            f"model_id={model_id} | inference_parameters={parameters_json}"
        )

        role_description = roles[role_name]["description"]
        for post_id, post_text in enumerate(posts, start=1):
            prompt = prompts[prompt_type].format(
                role_description=role_description,
                post_text=post_text,
            )
            for repetition in range(1, REPETITIONS_PER_POST + 1):
                key = (model_name, role_name, prompt_type, post_id, repetition)
                if key in completed:
                    continue

                prior_attempts = attempts_by_decision[key]
                if prior_attempts >= MAX_ATTEMPTS_PER_DECISION:
                    print(
                        f"Retry budget already exhausted for {key}; stopping "
                        "without another request."
                    )
                    summarize(valid_rows, attempts, expected)
                    return 5

                for attempt_id in range(
                    prior_attempts + 1,
                    MAX_ATTEMPTS_PER_DECISION + 1,
                ):
                    print(
                        f"{model_name} | {role_name} | {prompt_type} | "
                        f"post {post_id}/10 | repetition {repetition}/5 | "
                        f"attempt {attempt_id}/{MAX_ATTEMPTS_PER_DECISION}"
                    )
                    base = {
                        "model_name": model_name,
                        "model_id": model_id,
                        "role": role_name,
                        "prompt_type": prompt_type,
                        "post_id": post_id,
                        "post_text": post_text,
                        "repetition": repetition,
                        "attempt_id": attempt_id,
                        "raw_response": "",
                        "action": "",
                        "inference_parameters": parameters_json,
                    }
                    try:
                        raw = get_model_response(model_id=model_id, prompt=prompt)
                    except RateLimitError as error:
                        attempt_row = _record_api_error(base, error)
                        attempts.append(attempt_row)
                        print("Rate limit reached; checkpoint saved. Rerun to resume later.")
                        summarize(valid_rows, attempts, expected)
                        return 2
                    except APIError as error:
                        status_code = getattr(error, "status_code", None)
                        attempt_row = _record_api_error(base, error)
                        attempts.append(attempt_row)
                        attempts_by_decision[key] += 1
                        print(
                            f"API error ({type(error).__name__}, HTTP {status_code!r}); "
                            "error details omitted."
                        )
                        if status_code in PERMANENT_HTTP_STATUSES:
                            print("Permanent model/request error; stopping diagnostic.")
                            summarize(valid_rows, attempts, expected)
                            return 3
                        if attempt_id == MAX_ATTEMPTS_PER_DECISION:
                            print("API retry limit reached; stopping diagnostic.")
                            summarize(valid_rows, attempts, expected)
                            return 4
                        continue

                    action, decision_row, attempt_row = _record_model_response(
                        base,
                        raw,
                        validate_action,
                    )
                    attempts.append(attempt_row)
                    attempts_by_decision[key] += 1

                    if action == "INVALID":
                        print(f"Invalid response: {raw!r}")
                        if attempt_id == MAX_ATTEMPTS_PER_DECISION:
                            print("Invalid-response retry limit reached; stopping.")
                            summarize(valid_rows, attempts, expected)
                            return 6
                        continue

                    valid_rows.append(decision_row)
                    completed.add(key)
                    print(f"Valid action: {action} | completed {len(completed)}/{expected}")
                    break
                else:
                    summarize(valid_rows, attempts, expected)
                    return 6

    summarize(valid_rows, attempts, expected)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
