# Stage 2 v2 — Implementation Report (Tier-0 remediation)

**Date:** 2026-11-27
**Protocol:** `reports/stage2_main_protocol_v2_PROPOSED.md`. Decisions D1–D8 and Amendment A (safeguards S1–S5) were approved by the investigator.
**Machine config:** `config/stage2/main_protocol_v2.yaml`. Status `approved-design-not-launched`; `full_experiment_authorized: false`.
**Not done (by instruction):** the full Stage 2 and Shapley experiments were not launched; no paid API calls were made; Stage 1 raw data were not modified.

## 1. Commit trail

| Commit | Content |
|---|---|
| `fb192f1` | Pristine pre-remediation snapshot (`.env`, `.venv` excluded) |
| `ddeea98` | Audit report, Stage 1 frozen-input checksums, v2 protocol proposal |
| `b465fcf` | Step 1 — SHA-256 tuple-keyed streams; common random numbers (CRN) |
| `df0d250` | Step 2 — undirected ER/WS/BA (mean degree ≈ 6); directed-ER sensitivity |
| `5fcd059` | Step 3 — seeds; balanced random roles; sharer-hub/periphery placement; interests; per-agent relevance |
| `aaabbd8` | Step 4 — CRN policy diffusion, IC, synchronous LT; unified metrics; safety limit and truncation flag |
| `268fb4c` | Step 5 — plug-in / post-cluster bootstrap / smoothed Stage 1 policies |
| `000e422` | Step 6 — 39-arm matrix, v2 YAML, held-out IC calibration, programmatic plan verification, Amendment A |
| `6683adb` | Step 7 — resumable, deduplicating runner; guarded launcher |
| `c95d1ac` | Step 8 — exact Shapley; combined-uncertainty contrasts; Holm; truncation report |
| `c6bf506` | Stage 1 supplementary statistics (read-only) and an erratum to the audit report |
| `951f001` | Step 10 — Q1 adaptation corrections; IC/LT attribution fixed |

The v1 Stage 2 modules (`src/stage2_*.py`, `src/run_stage2_*.py`, `config/stage2/main_protocol_v1.yaml`) are retained unchanged for provenance and are **superseded** by `src/stage2v2/`. The exception is `src/stage2_q1_adaptation.py`, which was corrected in place.

## 2. Verification

- **Tests:** 79 offline tests pass: the original 19 Stage 2 tests plus 60 new ones.
  ```sh
  PYTHONPATH=src:. ./.venv/bin/python -m unittest discover -s tests -p 'test_*.py'
  ```
- **What the new tests cover:**
  - **Streams:** stream-seed uniqueness over the full grid.
  - **Networks:** graph density and reciprocity; the WS rewiring rate; BA is neither a DAG nor density-mismatched.
  - **Roles:** exact role quotas and placement ordering.
  - **Relevance:** relevance prevalence of 1/8.
  - **Dynamics:**
    - monotone CRN coupling;
    - the protocol §1 heterogeneity ≈ mean-matched regression;
    - IC exposure and multi-attempt semantics;
    - LT invariance to node relabelling;
    - LT thresholds unchanged during a run (S4);
    - the safety limit and truncation flag (S3).
  - **Policies:**
    - draw 0 equals the exported Stage 1 policies;
    - bootstrap cell totals are correct;
    - Stage 1 file hashes are unchanged.
  - **Plan:** `verify_plan` matches every expected count and rejects a wrong one (S5).
  - **Runner:**
    - a real `SIGKILL` mid-run plus a torn trailing row, followed by resume, reproduces an uninterrupted run exactly;
    - a second resume is a no-op;
    - a manifest mismatch is refused, and an unauthorized full run is refused;
    - multiprocess output is byte-identical to single-process output.
  - **Shapley:** efficiency, symmetry and null-player axioms.
  - **Analysis:** known-effect and coverage checks, Holm, and a bounded end-to-end pipeline:
    - efficiency gap < 1e-9;
    - Mistral's zero-RESHARE roles receive exactly zero attribution.
  - **Q1:** strict `>`, absorbing-state stopping, no out-neighbour fallback, exposure accounting, truncation.
- **Stage 1 integrity:** `shasum -a 256 -c` against `provenance/stage1_frozen_inputs.sha256` passes, and is also checked inside the policy and supplementary scripts.
- **Programmatic run counts** (`python src/run_stage2_v2.py`, plan-only):

| Quantity | Count |
|---|---|
| Primary arms | 39 |
| Graph-layer runs (213 per graph × replicate) | 255,600 |
| Policy-layer runs (85 per panel graph × draw; 1,000 draws) | 2,550,000 |
| Shapley graph layer (540 per unit) | 648,000 |
| Shapley policy layer (200 draws) | 3,240,000 |

## 3. IC calibration (S1) — executed on held-out graphs only

`python src/run_stage2_v2.py --stage calibrate` wrote `results/stage2_v2/ic_calibration.json`. It used realizations 1000–1019 × 5 replicates per stratum; these are disjoint from the primary graphs 0–19. The target is the pooled homogeneous arm's mean reach under the plug-in policy.

| Topology | n | Target reach | Reach-matched p* | Achieved | Reach at rate-matched p = 0.2182 |
|---|---|---|---|---|---|
| ER | 200 | 123.8 | 0.161 | 123.9 | 177.9 (+44%) |
| ER | 1000 | 625.8 | 0.154 | 626.0 | 938.5 (+50%) |
| WS | 200 | 67.5 | 0.173 | 67.5 | 91.9 (+36%) |
| WS | 1000 | 315.5 | 0.177 | 315.5 | 432.8 (+37%) |
| BA | 200 | 142.9 | 0.108 | 143.1 | 196.2 (+37%) |
| BA | 1000 | 760.5 | 0.101 | 760.5 | 982.4 (+29%) |

This confirms empirically that equal per-node and per-arc rates are **not** equivalent. IC overshoots by 29–50% because a node exposed by several active neighbours gets several chances. The rate-matched value is kept only as a sensitivity arm.

## 4. Runtime (bounded timing; one unit per stratum)

- **Per run:** about 0.1 ms (n = 200) to 0.5 ms (n = 1000) for a 213-run unit. Every stratum had 0 truncated runs; the maximum was 16 rounds against the 200-round safety limit.
- **Single-core estimates:**
  - primary graph layer ≈ 0.02 h;
  - primary policy layer (1,000 draws) ≈ 0.2 h;
  - Shapley graph layer ≈ 0.05 h;
  - Shapley policy layer (200 draws) ≈ 0.3 h.
- **Implication:** the Shapley policy layer could be raised to 1,000 draws for about 1.4 h. That is a protocol change for the investigator to decide.

## 5. Stage 1 supplementary statistics (`analysis/stage1_main_v1_supplement/`)

- **Effective sample size:** median post-cluster design effect 3.78; median effective n ≈ 53 per nominal 200. In 86 of 179 non-degenerate cell-actions, the cluster SE is more than twice the naive SE.
- **RESHARE high−low** (the outcome relevant to diffusion), post-paired across 10 posts:
  - 7 of 24 model × role × prompt cells are exactly 0: the six Mistral non-sharer cells and Llama socializer/concise.
  - After Holm correction across the 24 cells, only Llama/viewer/detailed (+22.0 pp) has p < 0.05.
- **Inference status:** exploratory (not preregistered); with only 10 clusters, intervals are approximate.

## 6. Remaining limitations and open items

1. **Sensitivity grids not yet wired into the runner.** These are specified in the YAML but not executed by `run_stage2_v2.py`:
   - smoothed policies;
   - the IC grid, including rate-matched p;
   - the LT grid;
   - 2 and 4 interests per agent;
   - seed fractions 1% and 5%;
   - directed ER;
   - the mean-matched Shapley reference.

   The required building blocks exist and are tested (`policies.smoothed_draw`, `networks.generate('er_directed')`, `node_probabilities(reference='mean_matched')`, and the threshold bounds in `streams.thresholds`). Adding a `sensitivity` stage is the next implementation step and should precede any launch.
2. **Additive two-layer interval.** The interval and its panel-based policy layer are approximations, and 10 post clusters under-cover no matter how many draws are used (Amendment A2).
3. **Random placement is near-null by construction (protocol §1).** Model, prompt and relevance differences in diffusion are mediated by mean RESHARE propensity unless roles correlate with network position. Results must be interpreted this way.
4. **Exposure-dependent behaviour is not modelled.** Stage 1 has no decisions conditioned on how many neighbours reshared, and collecting them would require new (paid) data.
5. **Launch is still gated.** It requires the investigator to set `execution.full_experiment_authorized: true` and to give explicit authorization.
