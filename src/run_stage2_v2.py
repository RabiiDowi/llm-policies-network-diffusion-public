"""Stage 2 v2 launcher. Plan-only by default; never calls an API.

  --stage plan                         verify and print every scenario's run count (writes nothing)
  --stage calibrate [--scenario NAME]  fit reach-matched IC on held-out graphs (primary, or a
                                       scenario with its own calibration, e.g. directed_er)
  --stage primary|shapley --layer graph|policy           preregistered stages
  --stage sensitivity --scenario NAME --layer graph|policy  sensitivity scenarios
  --list-scenarios                     print scenario names and layers

Every run is bounded by --max-units unless execution.full_experiment_authorized is true in
the YAML (false in the frozen protocol; changing it is an investigator decision).
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from stage2v2.agents import load_topics  # noqa: E402
from stage2v2.arms import CONFIG_PATH, load_config  # noqa: E402
from stage2v2.runner import run_calibration, run_scenario  # noqa: E402
from stage2v2.scenarios import all_scenarios, find_scenario, verify_all  # noqa: E402


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--config", default=str(CONFIG_PATH))
    parser.add_argument("--stage", default="plan", choices=["plan", "calibrate", "primary", "shapley", "sensitivity"])
    parser.add_argument("--scenario")
    parser.add_argument("--layer", default="graph", choices=["graph", "policy"])
    parser.add_argument("--output-dir")
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--max-units", type=int)
    parser.add_argument("--list-scenarios", action="store_true")
    parser.add_argument("--min-free-gb", type=float, default=2.0,
                        help="stop cleanly between units if free disk would fall below this (default 2.0)")
    args = parser.parse_args(argv)

    config_bytes = Path(args.config).read_bytes()
    config = load_config(args.config)
    topics, _ = load_topics(config["protocol"]["posts"])
    output_dir = args.output_dir or config["execution"]["output_directory"]

    if args.list_scenarios:
        for s in all_scenarios(config):
            print(f"{s['name']:28} {s['layer']:7} {'sensitivity' if s['sensitivity'] else 'preregistered'}")
        return 0
    if args.stage == "plan":
        print(json.dumps(verify_all(config, topics), indent=2))
        print("Plan only: no simulations executed and no files written.")
        return 0
    if args.stage == "calibrate":
        scenario = find_scenario(config, args.scenario, args.layer) if args.scenario else None
        if scenario is not None and scenario["calibration"] != "own":
            raise SystemExit(f"Scenario {args.scenario} uses the primary calibration")
        print(json.dumps(run_calibration(config, config_bytes, output_dir, scenario)["strata"], indent=2))
        return 0
    if args.max_units is None and not config["execution"].get("full_experiment_authorized", False):
        raise SystemExit("Refusing full run: execution.full_experiment_authorized is false. "
                         "Use --max-units for a bounded run.")
    name = args.scenario if args.stage == "sensitivity" else args.stage
    if args.stage == "sensitivity" and not args.scenario:
        raise SystemExit("--scenario is required for --stage sensitivity")
    if args.stage != "sensitivity" and args.scenario:
        raise SystemExit("--scenario is only valid with --stage sensitivity or calibrate")
    scenario = find_scenario(config, name, args.layer)
    if args.stage == "sensitivity" and not scenario["sensitivity"]:
        raise SystemExit(f"{name} is a preregistered stage, not a sensitivity scenario")
    from stage2v2.runner import InsufficientDiskSpace
    try:
        summary = run_scenario(config, config_bytes, name, args.layer, output_dir, workers=args.workers,
                               max_units=args.max_units, min_free_gb=args.min_free_gb)
    except InsufficientDiskSpace as error:
        print(f"STOPPED (disk): {error}", file=sys.stderr)
        return 3
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
