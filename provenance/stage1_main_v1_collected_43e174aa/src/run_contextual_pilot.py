"""Matched baseline/contextual pilot. Requires explicit API-cost authorization."""

import argparse
import csv
import json
import os
from pathlib import Path

from openai import APIError, RateLimitError

from contextual_pilot import (
    DESIGN_ORDER_SEED,
    build_design_matrix,
    design_matrix_counts,
    load_contextual_configuration,
    render_scenario_prompt,
    validate_design_matching,
)
from validate_output import validate_action


# The original contextual-pilot-v1 checkpoint is kept immutable at
# data/raw/contextual_pilot/. Revised methodology outputs use v2 paths.
OUTPUT_DIR = Path("data/raw/contextual_pilot_v2")
DECISIONS_FILE = OUTPUT_DIR / "decisions.csv"
ATTEMPTS_FILE = OUTPUT_DIR / "attempts.csv"
REQUEST_METADATA_FILE = OUTPUT_DIR / "request_metadata.jsonl"
DEFAULT_REPETITIONS = 2
DEFAULT_MAX_ATTEMPTS = 5

DECISION_FIELDS = [
    "model_name",
    "model_id",
    "role",
    "prompt_type",
    "profile_id",
    "pair_id",
    "interest_set",
    "personal_description",
    "focal_interest",
    "replacement_interest",
    "background_interests",
    "user_interests",
    "social_context",
    "post_id",
    "post_topic",
    "post_text",
    "relevance_condition",
    "experimental_arm",
    "repetition",
    "design_order",
    "attempt_id",
    "raw_response",
    "action",
    "is_valid",
    "error_type",
    "error_status",
    "inference_parameters",
    "config_hash",
    "prompt_hash",
]
ATTEMPT_FIELDS = DECISION_FIELDS
PERMANENT_HTTP_STATUSES = {400, 401, 403, 404, 405, 410, 422}


def load_rows(path, expected_fields):
    path = Path(path)
    if not path.exists() or path.stat().st_size == 0:
        return []
    with path.open("r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != expected_fields:
            raise ValueError(f"Unexpected CSV schema in {path}; refusing to append.")
        rows = list(reader)
    if any(None in row or any(value is None for value in row.values()) for row in rows):
        raise ValueError(f"Malformed CSV row in {path}; refusing to resume.")
    return rows


def append_row(path, fields, row):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    exists = path.exists() and path.stat().st_size > 0
    with path.open("a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields, extrasaction="raise")
        if not exists:
            writer.writeheader()
        writer.writerow({field: row.get(field, "") for field in fields})
        file.flush()
        os.fsync(file.fileno())


def decision_key(row):
    return (
        row["model_name"],
        row["role"],
        row["prompt_type"],
        row["profile_id"],
        int(row["post_id"]),
        row["experimental_arm"],
        int(row["repetition"]),
    )


def recover_successful_attempts(decisions, attempts, decisions_path, validator=validate_action):
    completed = {decision_key(row) for row in decisions}
    candidates = {}
    for attempt in attempts:
        if str(attempt.get("is_valid", "")).lower() not in ("true", "1"):
            continue
        action = validator(attempt.get("raw_response", ""))
        if action == "INVALID" or action != attempt.get("action"):
            continue
        key = decision_key(attempt)
        if key in completed:
            continue
        candidates.setdefault(key, []).append(attempt)

    duplicates = [key for key, rows in candidates.items() if len(rows) > 1]
    if duplicates:
        raise ValueError(
            "Multiple valid attempt checkpoints exist for a decision; "
            "manual review required before resuming."
        )

    recovered = []
    for key, matches in candidates.items():
        row = {field: matches[0].get(field, "") for field in DECISION_FIELDS}
        append_row(decisions_path, DECISION_FIELDS, row)
        decisions.append(row)
        completed.add(key)
        recovered.append(row)
    return recovered


def print_design_plan(
    configuration,
    design,
    repetitions,
    max_attempts,
    decisions_path=DECISIONS_FILE,
    attempts_path=ATTEMPTS_FILE,
    shuffle_seed=DESIGN_ORDER_SEED,
):
    counts = design_matrix_counts(design)
    experiment = configuration["experiment"]
    print("=== CONTEXTUAL PILOT DESIGN (no API calls) ===")
    print(
        f"Models={len(experiment['models'])}; roles={len(experiment['roles'])}; "
        f"prompts={len(experiment['prompt_types'])}; posts={len(configuration['topic_posts'])}; "
        f"matched profile pairs/post={len(configuration['profile_pairs'])}; "
        f"repetitions={repetitions}"
    )
    print("Per model × role × prompt cell:")
    for model_name, model_info in experiment["models"].items():
        for role in experiment["roles"]:
            for prompt_type in experiment["prompt_types"]:
                baseline = counts[(model_name, role, prompt_type, "baseline", "not_applicable")]
                high = counts[(model_name, role, prompt_type, "contextual", "high")]
                low = counts[(model_name, role, prompt_type, "contextual", "low")]
                contextual = high + low
                print(
                    f"{model_name} ({model_info['id']}) × {role} × {prompt_type}: "
                    f"baseline={baseline}; contextual={contextual} (high={high}, low={low})"
                )
    expected = len(design)
    print(f"Expected first-attempt API requests: {expected}")
    print(f"Maximum API requests with {max_attempts} attempts per decision: {expected * max_attempts}")
    print(f"Decision rows expected if all valid: {expected}")
    print("Inference: temperature=0.7, max_tokens=300; Qwen3.5 reasoning disabled by shared client.")
    print(f"Deterministic interleaved request order seed: {shuffle_seed}")
    print(f"Outputs: {decisions_path} and {attempts_path}")
    return expected


def run_design(
    configuration,
    design,
    response_fn,
    inference_parameters_fn,
    decisions_path=DECISIONS_FILE,
    attempts_path=ATTEMPTS_FILE,
    metadata_path=REQUEST_METADATA_FILE,
    max_attempts=DEFAULT_MAX_ATTEMPTS,
    validator=validate_action,
):
    decisions = load_rows(decisions_path, DECISION_FIELDS)
    attempts = load_rows(attempts_path, ATTEMPT_FIELDS)
    expected_config_hash = configuration["config_hash"]
    if any(row["config_hash"] != expected_config_hash for row in decisions + attempts):
        raise ValueError(
            "Existing contextual-pilot rows use a different configuration hash; "
            "refusing to mix experimental versions."
        )
    decision_keys = [decision_key(row) for row in decisions]
    if len(decision_keys) != len(set(decision_keys)):
        raise ValueError("Duplicate decision rows found; refusing to resume.")

    recovered = recover_successful_attempts(decisions, attempts, decisions_path, validator)
    completed = {decision_key(row) for row in decisions}
    attempts_by_key = {}
    for attempt in attempts:
        key = decision_key(attempt)
        attempts_by_key.setdefault(key, []).append(attempt)

    print(
        f"Starting contextual-pilot execution: {len(completed)}/{len(design)} decisions completed; "
        f"{len(design) - len(completed)} remaining.",
        flush=True,
    )

    for scenario in design:
        key = decision_key(scenario)
        if key in completed:
            continue
        prior_attempts = attempts_by_key.get(key, [])
        if prior_attempts:
            attempt_numbers = sorted(int(row["attempt_id"]) for row in prior_attempts)
            if attempt_numbers != list(range(1, len(prior_attempts) + 1)):
                raise ValueError(f"Non-sequential attempt checkpoint for {key}; manual review required.")
            if any(
                row.get("action") == "API_ERROR"
                and str(row.get("error_status", "")) in {str(code) for code in PERMANENT_HTTP_STATUSES}
                for row in prior_attempts
            ):
                return {
                    "status": "permanent_api_error",
                    "completed": len(completed),
                    "recovered": len(recovered),
                }
        if len(prior_attempts) >= max_attempts:
            raise RuntimeError(f"Retry budget exhausted for {key}; no duplicate request sent.")

        model_id = scenario["model_id"]
        parameters = inference_parameters_fn(model_id)
        prompt = render_scenario_prompt(scenario, configuration)
        for attempt_id in range(len(prior_attempts) + 1, max_attempts + 1):
            request_row = dict(scenario)
            request_row["attempt_id"] = attempt_id
            request_row["inference_parameters"] = json.dumps(parameters, sort_keys=True)
            print(
                f"Requesting decision {scenario['design_order']}/{len(design)} "
                f"({scenario['model_name']}, {scenario['role']}, {scenario['prompt_type']}, "
                f"post {scenario['post_id']}, {scenario['experimental_arm']}/{scenario['relevance_condition']}) "
                f"attempt {attempt_id}/{max_attempts}",
                flush=True,
            )
            try:
                raw = response_fn(
                    model_id=model_id,
                    prompt=prompt,
                    metadata_file=str(metadata_path),
                )
            except RateLimitError as error:
                status = getattr(error, "status_code", None)
                attempt_row = {
                    **request_row,
                    "raw_response": "",
                    "action": "API_ERROR",
                    "is_valid": False,
                    "error_type": type(error).__name__,
                    "error_status": status if status is not None else "",
                }
                append_row(attempts_path, ATTEMPT_FIELDS, attempt_row)
                attempts.append(attempt_row)
                print("Rate limit reached; checkpoint saved. Resume after resolving access/rate limits.")
                return {"status": "rate_limited", "completed": len(completed), "recovered": len(recovered)}
            except APIError as error:
                status = getattr(error, "status_code", None)
                attempt_row = {
                    **request_row,
                    "raw_response": "",
                    "action": "API_ERROR",
                    "is_valid": False,
                    "error_type": type(error).__name__,
                    "error_status": status if status is not None else "",
                }
                append_row(attempts_path, ATTEMPT_FIELDS, attempt_row)
                attempts.append(attempt_row)
                attempts_by_key.setdefault(key, []).append(attempt_row)
                if status in PERMANENT_HTTP_STATUSES:
                    return {"status": "permanent_api_error", "completed": len(completed), "recovered": len(recovered)}
                if attempt_id == max_attempts:
                    return {"status": "retry_limit", "completed": len(completed), "recovered": len(recovered)}
                continue

            action = validator(raw)
            attempt_row = {
                **request_row,
                "raw_response": raw,
                "action": action,
                "is_valid": action != "INVALID",
                "error_type": "",
                "error_status": "",
            }
            append_row(attempts_path, ATTEMPT_FIELDS, attempt_row)
            attempts.append(attempt_row)
            attempts_by_key.setdefault(key, []).append(attempt_row)
            if action == "INVALID":
                if attempt_id == max_attempts:
                    return {"status": "invalid_retry_limit", "completed": len(completed), "recovered": len(recovered)}
                continue

            # Only declared decision columns are written; write follows durable attempt log.
            decision_row = {field: attempt_row[field] for field in DECISION_FIELDS}
            append_row(decisions_path, DECISION_FIELDS, decision_row)
            decisions.append(decision_row)
            completed.add(key)
            break
        else:
            return {"status": "retry_limit", "completed": len(completed), "recovered": len(recovered)}

    return {"status": "complete", "completed": len(completed), "recovered": len(recovered)}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run the isolated, matched context-aware Stage 1 pilot.")
    parser.add_argument("--repetitions", type=int, default=DEFAULT_REPETITIONS)
    parser.add_argument("--max-attempts", type=int, default=DEFAULT_MAX_ATTEMPTS)
    parser.add_argument("--confirm-api-costs", action="store_true")
    parser.add_argument("--plan-only", action="store_true", help="Print design and request counts without API calls.")
    args = parser.parse_args(argv)
    if args.repetitions < 1 or args.max_attempts < 1:
        parser.error("--repetitions and --max-attempts must be at least one")
    if args.plan_only and args.confirm_api_costs:
        parser.error("--plan-only cannot be combined with --confirm-api-costs")

    configuration = load_contextual_configuration()
    design = build_design_matrix(configuration, args.repetitions)
    validate_design_matching(design)
    print_design_plan(configuration, design, args.repetitions, args.max_attempts)

    if args.plan_only:
        return 0
    if not args.confirm_api_costs:
        print("No API requests sent. Review the design and obtain approval before adding --confirm-api-costs.")
        return 0

    from dotenv import load_dotenv
    load_dotenv()
    if not os.getenv("OPENROUTER_API_KEY"):
        raise RuntimeError("OPENROUTER_API_KEY is not set; no request was sent.")
    from model_clients.openrouter_client import get_inference_parameters, get_model_response

    result = run_design(
        configuration,
        design,
        get_model_response,
        get_inference_parameters,
        max_attempts=args.max_attempts,
    )
    print(f"Pilot status: {result['status']} | valid decisions: {result['completed']}/{len(design)}")
    return 0 if result["status"] == "complete" else 1


if __name__ == "__main__":
    raise SystemExit(main())
