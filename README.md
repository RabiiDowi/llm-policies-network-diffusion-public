# Who Spreads It, and Where They Sit

**LLM-derived behavioral policies in a preregistered network diffusion experiment**

Code, data, analysis outputs and manuscript materials for a two-stage study of simulated information diffusion. In Stage 1, open-weight large language models (LLMs) make one-shot decisions about social-media posts, and those decisions are frozen as explicit behavioral policies. In Stage 2, the frozen policies (and no further LLM calls) drive a preregistered diffusion experiment on synthetic networks.

The project was completed for CSC689, Research Methods in Computer Science. The manuscript is being prepared for *Information Processing & Management* (Elsevier), Virtual Special Issue AINet. It has not been peer reviewed.

> **Scope.** All findings concern *simulated* behavior of LLM agents. The study makes no claim of human realism, and no claim that the LLM policies predict better than Independent Cascade (IC) or Linear Threshold (LT) models.

## Research questions

| | Question |
|---|---|
| **RQ1** | Do the LLM and the prompt strategy produce different behavioral policies and, in turn, different simulated reach? |
| **RQ2** | Does heterogeneity in behavioral roles change diffusion beyond the mean reshare propensity, and does it matter where roles are placed in the network? |
| **RQ3** | Does contextual relevance (whether a post matches an agent's interest) change simulated diffusion? |
| **RQ4** | Which roles account for simulated reach (exact Shapley attribution), and how do the LLM-derived policies compare with IC and LT reference models? |

## Study design

### Stage 1: eliciting LLM behavior

- **Models** (via OpenRouter):
  - `meta-llama/llama-3.1-8b-instruct`
  - `qwen/qwen3.5-9b`
  - `mistralai/ministral-8b-2512`
- **Factors:** 4 behavioral roles × 2 prompt strategies × 3 relevance conditions.
- **Content:** 10 posts covering 8 topics.
- **Output:** 14,400 valid decisions, each IGNORE, ENGAGE or RESHARE. They are frozen as probability tables (policies) by model, prompt, role and condition.
- **Integrity:** the frozen Stage 1 inputs are checksummed in `provenance/stage1_frozen_inputs.sha256`.

### Stage 2: preregistered diffusion experiment

- **Topologies:** Erdős–Rényi, Watts–Strogatz and Barabási–Albert. Sizes are N = 200 and N = 1,000, with 20 realizations per topology and size (120 graphs).
- **Engine:** single exposure. Each node decides once, independently, when first exposed. If it reshares, all its neighbors are exposed.
- **Arms:** 39 arms, including:
  - model and prompt policies;
  - homogeneous vs heterogeneous role mixes;
  - a placement factor (random, sharers on hubs, sharers on the periphery) that holds the mean reshare propensity fixed;
  - relevance conditions;
  - IC and LT references.
- **Scale:** 27,831,960 simulation runs, covering the primary, Shapley and sensitivity scenarios.
- **Inference:**
  - Graph-level variability and Stage 1 policy uncertainty (clustered by post) are both propagated into every paired contrast.
  - Holm correction is applied within contrast families.
  - Benjamini–Hochberg and Benjamini–Yekutieli are reported as sensitivity analyses.
- **Attribution:** exact Shapley values of simulated reach over behavioral roles.
- **Protocol:**
  - the machine-readable protocol is `config/stage2/main_protocol_v2.yaml`;
  - the design documents are `reports/stage2_main_protocol_v2_PROPOSED.md` and `reports/stage2_v2_launch_readiness.md`. Deviations and post-analysis corrections are documented in the paper (§4) and in `paper/revision_changelog.md`.

## Main findings (qualified)

- **Placement.** With the mean reshare propensity held fixed:
  - placing high-resharing roles on the highest-degree nodes increased simulated reach by up to 27.7 percentage points of N (65/72 contrasts significant, Holm);
  - placing them on the lowest-degree nodes reduced reach by up to 41.5 points (71/72, after the documented post-analysis boundary p-value correction).

  Placement is an imposed counterfactual. It is not an empirical claim about real networks.
- **Random placement.** Under random placement, role heterogeneity had no detectable effect (0/72). This is a design property of the single-exposure engine, not an empirical discovery.
- **Models and prompts.** Model and prompt effects largely followed the mean reshare propensity.
- **Held-out prediction** (exploratory, post hoc). The frozen policies predicted the LLM agents' own decisions on unseen posts better than pooled rates (log-loss 0.582 vs 1.061). This is not prediction of human behavior.
- **Shapley attribution** mostly restated Stage 1 reshare rates, except where placement redistributed credit.

### Limitations

The main limitations are:

- only 10 posts and 8 topics;
- three small open-weight models;
- a single-exposure engine with no social reinforcement;
- synthetic networks only;
- no human or real-cascade validation.

The full list is in §7 of the paper.

## Repository structure

| Path | Contents |
|---|---|
| `config/` | Stage 1 design (`stage1_main.yaml`, `prompts.yaml`, `roles.yaml`, `posts.yaml`) and the Stage 2 protocol (`stage2/main_protocol_v2.yaml`) |
| `src/` | Stage 1 collection (`run_stage1_main.py`, `model_clients/`), policy export, Stage 2 engine (`stage2v2/`), runner and analysis (`run_stage2_v2.py`, `analyze_stage2_v2.py`) |
| `tests/` | Unit tests for the Stage 2 engine, arms, policies, analysis and Shapley code |
| `data/raw/` | Stage 1 raw LLM decisions and attempts, request metadata, pilots and smoke tests |
| `provenance/` | Checksums and frozen Stage 1 inputs |
| `results/stage2_v2/` | Stage 2 analysis outputs (`analysis/contrasts.csv`, `shapley.csv`, `summary.json`), run manifests, IC calibration and sensitivity analyses. The raw per-run files are **not** in Git (see [Data availability](#data-availability)). |
| `reports/` | Protocols, validation, audit and results reports |
| `paper/` | Manuscript (`final_research_paper.docx`, PDF preview, source `manuscript_source.md`), figures, verification and post hoc analyses. See `paper/README.md`. |
| `presentation/` | Final presentation, speaking script and build scripts. See `presentation/README.md`. |
| `docs/` | Stage 1 and pilot protocols, raw-output checksums, data availability (`DATA_AVAILABILITY.md`) and figure provenance (`visual_provenance.md`) |
| `launch_stage2_v2.sh` | Launcher for the full Stage 2 programme (see below) |


## Requirements and installation

- **Python:** developed and tested with Python 3.15.0. All versions are pinned:
  - `requirements.txt`: core analysis and Stage 1 client;
  - `paper/scripts/requirements.txt`: adds matplotlib for figures;
  - `requirements-dev.txt`: everything above, plus pytest.
- **Node.js** (tested with v24): needed only to rebuild the presentation. Its dependencies are pinned in `presentation/package.json`.
- No API key is needed for anything except new Stage 1 data collection.

```bash
git clone https://github.com/RabiiDowi/llm-policies-network-diffusion-public.git
cd llm-policies-network-diffusion-public
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
```

## What can be reproduced, and from what

| Result | Needs | Command |
|---|---|---|
| Stage 1 integrity check (18 frozen inputs) | this repository | `grep -v '^#' provenance/stage1_frozen_inputs.sha256 \| shasum -a 256 -c -` |
| Stage 1 policies, integrity report and cell-level statistics (`analysis/stage1_main_v1*/`) | this repository | `PYTHONPATH=src .venv/bin/python src/export_stage1_policies.py` and `PYTHONPATH=src .venv/bin/python src/stage1_supplementary_stats.py` |
| Every key number in the paper (81 checks) | this repository | `.venv/bin/python paper/scripts/verify_numbers.py` |
| BH/BY multiple-testing sensitivity | this repository | `.venv/bin/python paper/scripts/bh_sensitivity.py` |
| Summary of the boundary p-value correction (Holm/BH/BY, original vs corrected) | this repository (committed corrected contrasts) | `.venv/bin/python paper/scripts/boundary_correction_summary.py` |
| Exploratory held-out prediction | this repository | `.venv/bin/python paper/scripts/heldout_prediction.py` |
| All nine paper figures and their plotted data | this repository | `.venv/bin/python paper/scripts/make_figures.py` |
| Presentation data and topology figure | this repository | `.venv/bin/python presentation/extract_deck_data.py` and `.venv/bin/python presentation/make_topology_figure.py` |
| Presentation (`.pptx`) | this repository + Node.js | `cd presentation && npm ci && node build_deck.js` |
| Unit tests | this repository | `PYTHONPATH=src .venv/bin/python -m pytest tests` |
| Recomputing the boundary correction itself (`paper/scripts/boundary_correction.py`) | **raw Stage 2 run files** (release `stage2-raw-v1`; `./download_stage2_raw.sh`) | see [Data availability](#data-availability) |
| Re-running the Stage 2 analysis from runs (`src/analyze_stage2_v2.py`) | **raw Stage 2 run files** (release `stage2-raw-v1`) | as above |
| Rebuilding the Word manuscript (`paper/scripts/build_paper.py`) | **the course's Word template** (third-party, not distributed) | the committed `.docx` and its PDF preview are the built manuscript |
| Re-running the Stage 2 simulations | this repository + many CPU-hours (no API) | see below |
| Collecting Stage 1 LLM decisions | **paid OpenRouter API access**; model versions may no longer be served | see below |

**Verification on 4 December 2026.** In a fresh environment installed from `requirements-dev.txt`, using a copy of this repository without the raw files or the template:

- every command marked "this repository" ran successfully;
- the regenerated Stage 1 analyses, BH/BY results, held-out prediction, correction summary and presentation data were byte-identical to the committed files;
- the nine figures were pixel-identical (their PDFs differ only in creation dates);
- all 81 number checks passed.

**Tests.** All 98 tests pass (and 24 subtests), run on 4 December 2026 in the fresh environment. `test_full_run_refused_without_authorization` checks the launch gate, so it sets `execution.full_experiment_authorized: false` in its own temporary copy of the configuration. The committed protocol stays as it was run, with the flag `true`.

## Running the experiments (not needed to reproduce the results)

> **Cost warning.**
> - **Stage 1** calls paid LLM APIs through OpenRouter. It needs your own `OPENROUTER_API_KEY` in a local `.env` file (copy `.env.example`; never commit `.env`). The providers may have changed or withdrawn the model versions, so a new run will **not** reproduce the original decisions exactly. The frozen Stage 1 data in `data/raw/stage1_main_v1/` is the authoritative input.
> - **Stage 2** makes no API calls, but the full programme is 27.8 million runs. It takes many CPU-hours and about 7 GB of disk for the raw outputs. `launch_stage2_v2.sh` verifies the Stage 1 checksums first and runs only when `execution.full_experiment_authorized` is `true` in the protocol configuration.

```bash
# Stage 2 dry run: prints the plan and verifies run counts, without simulating
PYTHONPATH=src .venv/bin/python src/run_stage2_v2.py

# Full Stage 2 programme (long-running; see warning above)
./launch_stage2_v2.sh results/stage2_v2 4 5
```

The engine uses seeded random-number streams, so re-running Stage 2 with the committed configuration is designed to reproduce the per-run outputs. Compare them with `docs/stage2_raw_outputs.sha256` and the run manifests (`*.manifest.json`), which record code, configuration and policy digests.

## Data availability

- **In this repository:**
  - Stage 1 raw LLM decisions;
  - frozen policies and checksums;
  - configurations and protocols;
  - all Stage 2 analysis outputs used in the paper, including the boundary-corrected contrasts;
  - the manuscript, figures and presentation.
- **Not in the Git tree, but on GitHub:** the 14 raw per-run Stage 2 files (about 7 GB; three exceed 1.8 GB, above GitHub's file-size limit for Git) are attached, gzip-compressed (about 0.54 GB), to the release [`stage2-raw-v1`](https://github.com/RabiiDowi/llm-policies-network-diffusion-public/releases/tag/stage2-raw-v1). `./download_stage2_raw.sh` downloads them to their original paths and verifies them against `docs/stage2_raw_outputs.sha256`. See `docs/DATA_AVAILABILITY.md`.

## Figures

Every figure is drawn by code from the committed research outputs, or from explicitly defined structure for the workflow diagram and network illustrations. No image-generation model was used. Origins and scripts are listed in `docs/visual_provenance.md`.

## Citation

If you use this code or data, please cite the manuscript (see `CITATION.cff`):

> Eldawi, R. (2026). *Who Spreads It, and Where They Sit: LLM-Derived Behavioral Policies in a Preregistered Network Diffusion Experiment.* Manuscript in preparation.

## License

No license has been chosen yet, so all rights are reserved. The repository is public for reading and review. Please contact the author before reusing the code or data. A license will be added after third-party terms have been checked (see below).

## Third-party software, models and materials

- **Python packages:**
  - NumPy, pandas and SciPy: BSD;
  - Matplotlib: PSF-based Matplotlib license;
  - PyYAML: MIT;
  - openai client: Apache 2.0;
  - python-dotenv: BSD;
  - pytest: MIT.
- **Node packages:**
  - PptxGenJS: MIT;
  - JSZip: MIT or GPLv3.
- **LLMs** (Stage 1, accessed through OpenRouter):
  - Meta Llama 3.1 8B Instruct: Llama 3.1 Community License (built with Llama);
  - Qwen3.5-9B: Apache 2.0;
  - Ministral 3 8B (2512): Apache 2.0.

  Reuse of the generated decisions is subject to these terms, including the Llama acceptable-use policy.
- **Course Word template:** the paper was formatted with a journal-style template supplied for the course. The template is third-party material and is **not** included. `paper/scripts/build_paper.py` needs it to rebuild the `.docx`.
- **AI assistance:** ChatGPT (OpenAI) and Claude Code (Anthropic) helped write, debug and validate code, analysis scripts and analysis workflows, draft and edit the manuscript and documentation, and check the consistency of the reported numbers; this went beyond grammar correction. The author ran all code, made or approved every research decision, and remains fully responsible for the final research. No figure was created or altered with an image-generation model. See §4.7 and the AI declaration in the paper.
