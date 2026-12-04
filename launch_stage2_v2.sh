#!/bin/bash
# Stage 2 v2 full-programme launcher. The SAME command launches and resumes.
#
#   ./launch_stage2_v2.sh [OUTPUT_DIR] [WORKERS] [MIN_FREE_GB]
#   defaults:              results/stage2_v2  4         5
#
# Refuses to simulate unless execution.full_experiment_authorized is true in
# config/stage2/main_protocol_v2.yaml (an investigator decision). Each stage stops
# cleanly (exit 3) if free disk would fall below MIN_FREE_GB; free space and re-run.
# Never makes API calls; never writes Stage 1 files.
set -euo pipefail
cd "$(dirname "$0")"
OUT="${1:-results/stage2_v2}"
WORKERS="${2:-4}"
MIN_FREE="${3:-5}"
PY=./.venv/bin/python
export PYTHONPATH=src
RUN="$PY src/run_stage2_v2.py --output-dir $OUT --workers $WORKERS --min-free-gb $MIN_FREE"

echo "== Stage 1 integrity"
grep -v '^#' provenance/stage1_frozen_inputs.sha256 | shasum -a 256 -c - > /dev/null
echo "== plan (verifies 18,273,600 primary/Shapley + 9,558,360 sensitivity runs)"
$PY src/run_stage2_v2.py > /dev/null
grep -q "full_experiment_authorized: true" config/stage2/main_protocol_v2.yaml || {
  echo "Not authorized: set execution.full_experiment_authorized: true (investigator decision)."; exit 2; }

echo "== IC calibrations (re-fitted only if missing or stale for the current config)"
mkdir -p "$OUT/sensitivity/directed_er"
$PY - "$OUT" <<'PYCHECK' || $PY src/run_stage2_v2.py --stage calibrate --output-dir "$OUT"
import sys; from pathlib import Path
from stage2v2.runner import load_calibration; from stage2v2.policies import load_post_counts, plugin_draw
load_calibration(Path("config/stage2/main_protocol_v2.yaml").read_bytes(), Path(sys.argv[1]) / "ic_calibration.json",
                 plugin_draw(load_post_counts()).digest())
PYCHECK
$PY - "$OUT" <<'PYCHECK' || $PY src/run_stage2_v2.py --stage calibrate --scenario directed_er --output-dir "$OUT"
import sys; from pathlib import Path
from stage2v2.runner import load_calibration; from stage2v2.policies import load_post_counts, plugin_draw
load_calibration(Path("config/stage2/main_protocol_v2.yaml").read_bytes(),
                 Path(sys.argv[1]) / "sensitivity/directed_er/ic_calibration.json", plugin_draw(load_post_counts()).digest())
PYCHECK

echo "== preregistered stages"
for STAGE in primary shapley; do
  for LAYER in graph policy; do
    echo "-- $STAGE/$LAYER"; $RUN --stage $STAGE --layer $LAYER
  done
done

echo "== sensitivity scenarios (separate outputs under $OUT/sensitivity/)"
for S in smoothed_policies ic_grid lt_grid interests_2 interests_4 seed_fraction_0.01 seed_fraction_0.05 directed_er shapley_mean_matched; do
  echo "-- $S/graph"; $RUN --stage sensitivity --scenario $S --layer graph
done
echo "-- bootstrap_topic_clusters/policy"; $RUN --stage sensitivity --scenario bootstrap_topic_clusters --layer policy

echo "== Stage 1 integrity (post-run)"
grep -v '^#' provenance/stage1_frozen_inputs.sha256 | shasum -a 256 -c - > /dev/null
echo "All stages complete. Analyse with:"
echo "  PYTHONPATH=src $PY src/analyze_stage2_v2.py --output-dir $OUT"
