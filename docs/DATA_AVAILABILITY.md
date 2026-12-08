# Data and code availability

## In the Git repository

| Material | Location |
|---|---|
| Stage 1 raw LLM decisions, attempts and request metadata (14,400 valid decisions) | `data/raw/stage1_main_v1/` |
| Frozen Stage 1 inputs and checksums (18 files) | `provenance/` |
| Stage 1 and Stage 2 configuration and protocol | `config/`, `docs/`, `reports/` |
| Stage 2 analysis outputs used in the paper (contrasts, Shapley values, summaries, IC calibration, sensitivity analyses) | `results/stage2_v2/**/analysis/`, `results/stage2_v2/*.json` |
| Run manifests (code, configuration and policy digests for each raw file) | `results/stage2_v2/**/*.manifest.json` |
| Post-analysis boundary correction, BH/BY sensitivity, held-out prediction | `paper/boundary_correction/`, `paper/bh_sensitivity_*`, `paper/prediction_analysis/` |
| Code | `src/`, `tests/`, `paper/scripts/`, `presentation/*.py`, `presentation/build_deck.js` |

These files are enough to verify every number in the paper (`paper/scripts/verify_numbers.py`), to regenerate all figures and to rebuild the manuscript.

## Not in the Git repository: raw Stage 2 run files (GitHub Release)

The per-run outputs of the Stage 2 experiment (27,831,960 runs) total about 7.0 GB in 14 CSV files. Three of the files are between 1.8 and 2.5 GB, far above GitHub's 100 MB per-file limit, so they are not committed. They are needed only for:

- `paper/scripts/boundary_correction.py`, which reads `primary_graph.csv`, `primary_policy.csv` and `sensitivity/bootstrap_topic_clusters/policy.csv`;
- a full re-analysis with `src/analyze_stage2_v2.py`.

| File | Size |
|---|---|
| `results/stage2_v2/primary_graph.csv` | 61 MB |
| `results/stage2_v2/primary_policy.csv` | 1.8 GB |
| `results/stage2_v2/shapley_graph.csv` | 166 MB |
| `results/stage2_v2/shapley_policy.csv` | 2.5 GB |
| `results/stage2_v2/sensitivity/bootstrap_topic_clusters/policy.csv` | 2.0 GB |
| `results/stage2_v2/sensitivity/directed_er/graph.csv` | 23 MB |
| `results/stage2_v2/sensitivity/ic_grid/graph.csv` | 0.9 MB |
| `results/stage2_v2/sensitivity/interests_2/graph.csv` | 45 MB |
| `results/stage2_v2/sensitivity/interests_4/graph.csv` | 45 MB |
| `results/stage2_v2/sensitivity/lt_grid/graph.csv` | 0.3 MB |
| `results/stage2_v2/sensitivity/seed_fraction_0.01/graph.csv` | 66 MB |
| `results/stage2_v2/sensitivity/seed_fraction_0.05/graph.csv` | 67 MB |
| `results/stage2_v2/sensitivity/shapley_mean_matched/graph.csv` | 196 MB |
| `results/stage2_v2/sensitivity/smoothed_policies/graph.csv` | 66 MB |

**Content.** Each row is one simulation run. The columns are:

- run identifiers: stage, layer, topology, size, realization, replicate, draw, placement;
- design factors: topic, arm, family, model, prompt, coalition, parameter;
- outcomes: reach, cascade size, depth, rounds, truncation, seed count, largest component.

The files contain no personal data and no LLM text.

**Checksums.** SHA-256 checksums of all 14 files are in `docs/stage2_raw_outputs.sha256`, computed on 4 December 2026 from the original files. With the files at the paths above, verify them from the repository root:

```bash
shasum -a 256 -c docs/stage2_raw_outputs.sha256
```

**Download (GitHub Release `stage2-raw-v1`).** All 14 files are attached, gzip-compressed, to the release [`stage2-raw-v1`](https://github.com/RabiiDowi/llm-policies-network-diffusion-public/releases/tag/stage2-raw-v1) (about 0.54 GB in total; largest asset 170 MB, below GitHub's 2 GiB limit per release file). Each asset is one CSV, compressed with `gzip -n` (no stored file name or timestamp); its name is the path below `results/` with `/` replaced by `__`, for example `stage2_v2__sensitivity__ic_grid__graph.csv.gz`.

From the repository root:

```bash
./download_stage2_raw.sh            # all 14 files, about 7.5 GB free disk needed
./download_stage2_raw.sh primary    # only files whose path contains "primary"
```

The script downloads each asset, checks it against `docs/stage2_raw_release_assets.sha256`, decompresses it to its original path and checks the result against `docs/stage2_raw_outputs.sha256`. It stops on any mismatch. To do the same by hand:

```bash
curl -fLO https://github.com/RabiiDowi/llm-policies-network-diffusion-public/releases/download/stage2-raw-v1/stage2_v2__primary_graph.csv.gz
gzip -dc stage2_v2__primary_graph.csv.gz > results/stage2_v2/primary_graph.csv
shasum -a 256 -c docs/stage2_raw_outputs.sha256 --ignore-missing
```

With the files in place, `paper/scripts/boundary_correction.py` and `src/analyze_stage2_v2.py` can be run as described in `README.md`. Alternatively, re-running Stage 2 (`launch_stage2_v2.sh`, no API calls, many CPU-hours) is designed to regenerate the same files; compare them with the same checksums.

**Archive.** No archive with a DOI exists yet. Any deposit (for example on Zenodo) will be made only after a separate decision; its DOI will then be added here and to the paper.

## What the public repository can and cannot reproduce

- **Reproducible from this repository alone:**
  - every number reported in the paper (`paper/scripts/verify_numbers.py`, 81 checks);
  - all figures and their plotted data;
  - the Stage 1 policies and statistics;
  - the BH/BY sensitivity analysis;
  - the summary of the boundary p-value correction;
  - the exploratory held-out prediction;
  - the presentation.

  This was verified on 4 December 2026 in a fresh environment without the raw files (see `README.md`).
- **Needs the raw Stage 2 run files:**
  - recomputing the boundary-variance correction itself (`paper/scripts/boundary_correction.py`);
  - re-running the Stage 2 analysis from individual runs (`src/analyze_stage2_v2.py`).

  Both scripts' outputs are committed. The raw files are downloadable from the release `stage2-raw-v1` (see above).
- **Needs paid API access or models that may no longer be served:**
  - collecting new Stage 1 LLM decisions.

  The frozen Stage 1 data in this repository is the authoritative input; a new collection would not reproduce it exactly.
- **Needs the course Word template (not distributed):** rebuilding the `.docx` manuscript. The built `.docx` and its PDF preview are committed.

## Logs

`results/stage2_v2/launch.log` and `analysis_run.log` are the original console logs of the launch and analysis. In the public repository, absolute paths on the author's computer are replaced by `<project-root>`. Nothing else in the logs is changed.

## Model outputs

Stage 1 decisions were generated by:

- `meta-llama/llama-3.1-8b-instruct` (Llama 3.1 Community License);
- `qwen/qwen3.5-9b` (Apache 2.0);
- `mistralai/ministral-8b-2512` (Ministral 3 8B, Apache 2.0).

All three were accessed via OpenRouter. Reuse of the outputs is subject to each model's license terms.
