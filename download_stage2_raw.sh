#!/bin/bash
# Download the 14 raw Stage 2 run files (about 0.54 GB compressed, 7.0 GB uncompressed) from the
# GitHub Release "stage2-raw-v1", verify them, and place them at their original paths under results/.
#
#   ./download_stage2_raw.sh            # all 14 files
#   ./download_stage2_raw.sh primary    # only files whose path contains "primary"
#
# Needs: bash, curl, gzip, shasum (macOS) or sha256sum (Linux), and about 7.5 GB of free disk space.
# STAGE2_RAW_BASE overrides the download location (for example a mirror or a local file:// copy).
# Two checks: (1) each downloaded .gz against docs/stage2_raw_release_assets.sha256,
#             (2) each decompressed .csv against docs/stage2_raw_outputs.sha256 (the original files).
set -euo pipefail
cd "$(dirname "$0")"
BASE="${STAGE2_RAW_BASE:-https://github.com/RabiiDowi/llm-policies-network-diffusion-public/releases/download/stage2-raw-v1}"
FILTER="${1:-}"
if command -v shasum >/dev/null; then SHA="shasum -a 256"; else SHA="sha256sum"; fi
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT

grep -v '^#' docs/stage2_raw_outputs.sha256 | while read -r want_csv path; do
  [[ -n "$FILTER" && "$path" != *"$FILTER"* ]] && continue
  asset="$(echo "${path#results/}" | sed 's|/|__|g').gz"
  want_gz="$(grep " ${asset}\$" docs/stage2_raw_release_assets.sha256 | cut -d' ' -f1)"
  if [[ -f "$path" ]] && [[ "$($SHA "$path" | cut -d' ' -f1)" == "$want_csv" ]]; then
    echo "ok (already present)  $path"; continue
  fi
  echo "downloading           $asset"
  curl -fL --retry 3 -o "$TMP/$asset" "$BASE/$asset"
  [[ "$($SHA "$TMP/$asset" | cut -d' ' -f1)" == "$want_gz" ]] || { echo "CHECKSUM MISMATCH (download): $asset" >&2; exit 1; }
  mkdir -p "$(dirname "$path")"
  gzip -dc "$TMP/$asset" > "$path.part"
  [[ "$($SHA "$path.part" | cut -d' ' -f1)" == "$want_csv" ]] || { rm -f "$path.part"; echo "CHECKSUM MISMATCH (decompressed): $path" >&2; exit 1; }
  mv "$path.part" "$path"; rm -f "$TMP/$asset"
  echo "ok                    $path"
done
echo "Done. All requested files match docs/stage2_raw_outputs.sha256."
