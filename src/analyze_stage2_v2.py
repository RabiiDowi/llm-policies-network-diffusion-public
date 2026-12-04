"""Analyze Stage 2 v2 outputs (contrasts, truncation, Shapley). Reads results; writes <dir>/analysis/."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from stage2v2.analysis import run_analysis, run_sensitivity_analysis  # noqa: E402
from stage2v2.arms import CONFIG_PATH, load_config  # noqa: E402
from stage2v2.scenarios import find_scenario  # noqa: E402


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default="results/stage2_v2")
    parser.add_argument("--config", default=str(CONFIG_PATH))
    parser.add_argument("--scenario", help="sensitivity scenario name (default: primary analysis)")
    parser.add_argument("--layer", default="graph", choices=["graph", "policy"])
    args = parser.parse_args(argv)
    if args.scenario:
        scenario = find_scenario(load_config(args.config), args.scenario, args.layer)
        print(json.dumps(run_sensitivity_analysis(args.output_dir, scenario), indent=2))
    else:
        print(json.dumps(run_analysis(args.output_dir), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
