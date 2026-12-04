"""Definitive Stage 1 main-experiment runner for the frozen V2 methodology."""

import argparse
import csv
import json
import os
from pathlib import Path

import yaml

from contextual_pilot import (
    build_design_matrix,
    load_contextual_configuration,
    render_scenario_prompt,
    validate_design_matching,
)
from run_contextual_pilot import (
    DECISION_FIELDS,
    print_design_plan,
    run_design,
)


CONFIG_PATH = Path("config/stage1_main.yaml")
OUTPUT_DIR = Path("data/raw/stage1_main_v1")
DECISIONS_FILE = OUTPUT_DIR / "decisions.csv"
ATTEMPTS_FILE = OUTPUT_DIR / "attempts.csv"
METADATA_FILE = OUTPUT_DIR / "request_metadata.jsonl"
MANIFEST_FILE = OUTPUT_DIR / "design_manifest.csv"


def load_stage1_configuration():
    with CONFIG_PATH.open("r", encoding="utf-8") as file:
        main_config = yaml.safe_load(file)
    frozen = load_contextual_configuration()
    return frozen, main_config


def persist_manifest(design, configuration, manifest_path=MANIFEST_FILE):
    manifest_path = Path(manifest_path)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    fields = DECISION_FIELDS.copy()
    if manifest_path.exists() and manifest_path.stat().st_size:
        with manifest_path.open("r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            if reader.fieldnames != fields:
                raise ValueError("Existing Stage 1 manifest schema differs; refusing to overwrite.")
            existing = list(reader)
        if len(existing) != len(design):
            raise ValueError("Existing Stage 1 manifest has an unexpected row count; refusing to overwrite.")
        if all(row["config_hash"] == configuration["config_hash"] for row in existing):
            return len(existing)
        decisions_path = manifest_path.parent / "decisions.csv"
        attempts_path = manifest_path.parent / "attempts.csv"
        has_decisions = decisions_path.exists() and decisions_path.stat().st_size > 0
        has_attempts = attempts_path.exists() and attempts_path.stat().st_size > 0
        if has_decisions or has_attempts:
            raise ValueError("Existing Stage 1 results use a different configuration hash; refusing to remanifest.")
        return len(existing)

    with manifest_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields, extrasaction="raise")
        writer.writeheader()
        for scenario in design:
            render_scenario_prompt(scenario, configuration)
            writer.writerow({field: scenario.get(field, "") for field in fields})
            file.flush()
            os.fsync(file.fileno())
    return len(design)


def load_manifest(path=MANIFEST_FILE):
    path = Path(path)
    if not path.exists() or path.stat().st_size == 0:
        return []
    with path.open("r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != DECISION_FIELDS:
            raise ValueError("Unexpected Stage 1 manifest schema; refusing to resume.")
        return list(reader)


def print_stage1_plan(configuration, main_config, design, max_attempts):
    expected = print_design_plan(
        configuration,
        design,
        main_config["experiment"]["repetitions"],
        max_attempts,
        decisions_path=DECISIONS_FILE,
        attempts_path=ATTEMPTS_FILE,
        shuffle_seed=int(main_config["experiment"]["shuffle_seed"]),
    )
    print(f"Deterministic interleaved Stage 1 request order seed: {main_config['experiment']['shuffle_seed']}")
    print(f"Manifest: {MANIFEST_FILE}")
    print("This plan makes zero API requests.")
    return expected


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run the definitive 14,400-decision Stage 1 contextual-policy experiment.")
    parser.add_argument("--repetitions", type=int, default=20,
                        help="Override design repetitions; default: 20")
    parser.add_argument("--max-attempts", type=int, default=5,
                        help="Maximum attempts per decision; default: 5")
    parser.add_argument("--confirm-api-costs", action="store_true")
    parser.add_argument("--plan-only", action="store_true")
    args = parser.parse_args(argv)

    if args.repetitions < 1 or args.max_attempts < 1:
        parser.error("--repetitions and --max-attempts must be at least one")
    if args.plan_only and args.confirm_api_costs:
        parser.error("--plan-only cannot be combined with --confirm-api-costs")

    configuration, main_config = load_stage1_configuration()
    configured_seed = int(main_config["experiment"]["shuffle_seed"])
    design = build_design_matrix(configuration, args.repetitions, shuffle_seed=configured_seed)
    validate_design_matching(design)

    if args.repetitions == 20:
        if len(design) != int(main_config["experiment"]["expected_valid_decisions"]):
            raise RuntimeError("Stage 1 design count differs from the configured 14,400 decisions.")

    persist_manifest(design, configuration)
    print_stage1_plan(configuration, main_config, design, args.max_attempts)

    if args.plan_only:
        return 0
    if not args.confirm_api_costs:
        print("No API requests sent. Review the plan and rerun with --confirm-api-costs only when paid execution is authorized.")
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
        decisions_path=DECISIONS_FILE,
        attempts_path=ATTEMPTS_FILE,
        metadata_path=str(METADATA_FILE),
        max_attempts=args.max_attempts,
    )
    print(
        f"Stage 1 status: {result['status']} | valid decisions: {result['completed']}/{len(design)} "
        f"| remaining: {len(design) - result['completed']} | recovered: {result['recovered']}"
    )
    return 0 if result["status"] == "complete" else 1


if __name__ == "__main__":
    raise SystemExit(main())
