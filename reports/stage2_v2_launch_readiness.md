# Stage 2 v2 — Final Launch-Readiness Report (after Amendment C and the final resource check)

**Date:** 2026-11-27
**State:** final pre-launch check at commit `0bd1be7`, plus the launcher script and this report.
- No primary, Shapley, or sensitivity experiment was run.
- `execution.full_experiment_authorized: false`.
- No paid API call was made.
- No Stage 1 file was changed.

## 0. Verdict

| Question | Verdict |
|---|---|
| Implementation technically correct and validated | **PASS** |
| Executable on this Mac (8 GB RAM, 20 GiB free on the output volume) | **PASS**, under the conditions in §10 |
| Authorized to launch | **No.** Waiting on the investigator's flag change and explicit go-ahead |

The earlier storage FAIL is resolved: the output volume now has 21.9 GB free. §10 records the final resource check.

## 1. Tests (item 1)

- **Suite:** 93/93 offline tests pass:
  ```sh
  PYTHONPATH=src:. ./.venv/bin/python -m unittest discover -s tests -p 'test_*.py'
  ```
- **Variance-estimator tests:**
  - With large graph offsets (d = μ_b + c_g + e), the two-way estimator recovers Var(μ) = 4.0. The superseded one-way estimator goes negative on the same data.
  - Pure noise contributes ≈ 0.
  - Known policy variance is recovered.
  - The boundary upper bound is checked.
  - The reporting rule picks the conservative interval at the boundary.

## 2. Separation of graph, policy, and simulation variability (item 2)

| Source | How it enters | Counted |
|---|---|---|
| Graph-to-graph variation, plus simulation noise / 10 | Graph-cluster bootstrap of the graph-layer estimator (20 graphs × 10 replicates) | Once |
| Stage 1 policy uncertainty, Var(μ) | Policy layer: 1,000 post-cluster draws × 5 panel graphs × 3 replicates | Once |
| Residual noise in the policy layer, Var(γ)/G + Var(ε)/(G·R) | Removed by the two-way interaction mean square (Amendment C4) | Not added |

- **The per-graph draw-0 offset c_g** (each replicate's reference noise) is constant across draws. It cancels from Var_b(δ_b) and is correctly not subtracted. This was the B2 error, fixed in C4.
- **Bounded real-data check** (ER n = 200, random placement, 36 contrasts, 100 draws; three-way layout d[b, g, r] = μ_b + c[g, r] + γ[g, b] + ε):

| Check | Result | Expected |
|---|---|---|
| Graph × policy interaction Var(γ) at R = 3 | median −1.1 (−0.4 to −3.6 by family) | ≈ 0; small negatives are sampling error |
| Residual noise term, R = 3 / R = 1 (paired, same draws and graphs) | 0.37 | ≈ 1/3 when ε dominates |
| Observed / predicted noise term at R = 3 | 0.83 | 1 |
| Corr. of Var(μ) estimates at R = 1 vs R = 3 | 0.965 | high (same underlying quantity) |

- **Conclusion:** the decomposition behaves as modelled. The residual is almost pure simulation noise, and three replicates cut it by ≈ 3×.
- **Family breakdown:**
  - **Relevance contrasts:** noise share of policy-layer variance 0.46 → 0.31.
  - **Model contrasts:** 0.15 → 0.07.
  - **Heterogeneity contrasts:** the noise share exceeds 1 at R = 3. There is essentially no policy variance to estimate (§3).

## 3. Reassessment of the seven original zero-boundary estimates (item 3)

The seven came from the superseded one-way estimator at R = 1. Under the corrected two-way estimator at R = 3:

| Contrast | Family | Status at R = 3 | Policy SE | Reported interval |
|---|---|---|---|---|
| per_agent:llama:concise vs uniform-low | Relevance | **Resolved** (Var(μ) > 0) | 0.58 | corrected [1.83, 4.21] |
| per_agent:qwen:detailed vs uniform-low | Relevance | **Resolved** | 1.54 | corrected [2.24, 8.32] |
| per_agent:llama:detailed vs matched | Heterogeneity | **Resolved** | 2.29 | corrected [−1.77, 10.83] |
| per_agent:llama:concise vs matched | Heterogeneity | Boundary remains | — | **conservative** [−2.05, 10.74] |
| role_only:qwen:concise vs matched | Heterogeneity | Boundary remains | — | **conservative** [−1.60, 8.26] |
| per_agent:qwen:concise vs matched | Heterogeneity | Boundary remains | — | **conservative** [−8.71, 4.11] |
| role_only:qwen:detailed vs matched | Heterogeneity | Boundary remains | — | **conservative** [−6.51, 3.88] |

- **Changes from the earlier analysis:**
  - Three of the original seven were artefacts of the B2 over-correction. With the corrected estimator, R = 1 has 4 boundary estimates, not 7.
  - At R = 3 there are 9 boundary estimates. **All are heterogeneity contrasts; none are relevance or model contrasts.**
- **Why the remaining four are at the boundary:** under random placement, a role-based arm and its mean-matched homogeneous arm respond almost identically to every Stage 1 draw, so their difference has almost no policy sensitivity. That is predicted by protocol §1.
- **A boundary estimate is not evidence of zero uncertainty.** The percentile bootstrap of the variance component is also unreliable at the boundary; its "upper bound" collapsed to 0 in these cases. The **conservative interval is therefore the reported interval** for every boundary case (Amendment C5). All three intervals stay in the output.

## 4. Three replicates reduce simulation noise (item 4)

Paired comparison on the same graphs, draws, and random numbers (R = 1 uses replicate 0 of the same runs):
- The median residual-noise term ratio R3/R1 is **0.37**, against ≈ 0.33 expected.
- Policy SEs are stable for relevance and model contrasts, which isolates the noise effect.
- Replicate pairing is tested directly. With a draw identical to the plug-in policy, each policy-layer replicate reproduces graph-layer replicate r exactly. The three replicates differ from each other.

## 5. Final run counts (item 5)

These are enumerated from the actual schedule: every key was generated and checked unique by 64-bit digests (0 duplicates). Every count also matches the closed form and the hand-derived YAML value.

| Scenario / layer | Runs |
|---|---|
| primary/graph | 255,600 |
| primary/policy | 7,650,000 |
| shapley/graph | 648,000 |
| shapley/policy | 9,720,000 |
| **Primary + Shapley** | **18,273,600** |
| 10 sensitivity scenarios (incl. bootstrap_topic_clusters/policy 7,650,000) | **9,558,360** |
| **Total** | **27,831,960** |

## 6. Benchmark: runtime, memory, storage (item 6)

Measured with the final code: one full-size unit per stratum and scenario, extrapolated by unit count. Machine: 8 cores, 8 GB RAM.

| Scenario / layer | Single-core hours | CSV size |
|---|---|---|
| primary/graph | 0.02 | 0.06 GB |
| primary/policy | 0.49 | 1.90 GB |
| shapley/graph | 0.05 | 0.17 GB |
| shapley/policy | 0.79 | 2.66 GB |
| all sensitivity | 0.63 | 2.70 GB |
| **Total** | **≈ 2.0 h** (≈ 0.3–0.5 h with 6 workers) | **≈ 7.5 GB** (~250–300 bytes/row) |

- **Disk: blocking.** 2.4 GiB is free, which is less than the 7.5 GB of output plus analysis tables and headroom.
  - **Remedy (no design change):** free ≥ 20 GB, or run with `--output-dir /Volumes/<external>/stage2_v2` and copy the two `ic_calibration.json` files there first.
- **Runner memory:** each worker uses < 300 MB. The main process holds the run-key set of the open output file, about 221 bytes per key, so ≈ 2.2 GB for the largest file (shapley/policy). This fits in 8 GB, but leave other applications closed.
- **Analysis memory: risk.**
  - Loading the 9.7M-row `shapley_policy.csv` or the 7.65M-row policy files into pandas will likely need 6–10 GB.
  - Recommended: analyse on a ≥ 16 GB machine, or add memory-lean loading (column subset and categorical dtypes) before analysis.
  - This is an engineering change, not a design change, and it is not yet implemented.

## 7. Checkpoint recovery, determinism, Stage 1 (item 7)

- **Checkpoint recovery:** all 14 scenario/layer pathways pass interrupted-run + torn-row + resume = uninterrupted run (with three policy replicates), plus a real `SIGKILL` test, a no-op second resume, and manifest-mismatch refusal.
- **Determinism:** two independent bounded runs in separate processes produced byte-identical `primary_policy.csv` (1 worker vs 3 workers) and `shapley_policy.csv`.
- **Stage 1:** 18/18 checksums `OK` (`provenance/stage1_frozen_inputs.sha256`). `git diff fb192f1 HEAD` on Stage 1 paths is empty.
- **Calibration:** held-out IC calibrations were refreshed because the YAML hash changed. The p\* values are unchanged.

## 8. Remaining scientific limitations (separate from technical readiness)

1. **Random placement is near-null by construction.** Model, prompt, and relevance effects on reach are mediated by mean RESHARE propensity. Role attribution is informative mainly under the sharer-hub and sharer-periphery placements.
2. **Heterogeneity contrasts have near-zero policy sensitivity.** They are reported with conservative intervals whenever the variance component is at the boundary.
3. **Stage 1 limits:**
   - only 10 post clusters (8 topics), so percentile intervals under-cover;
   - exploratory, not preregistered;
   - lexical relevance manipulation;
   - no reproducible re-collection;
   - one RESHARE high−low cell significant after Holm correction.
4. **Policy uncertainty dominates simulation precision.** For model contrasts, policy SE ≈ 11 vs graph SE ≈ 1.5 (reach units). More simulation cannot substitute for more Stage 1 posts.
5. **Approximations:**
   - additive combination of graph and policy components;
   - policy effect estimated on 5 panel graphs per stratum;
   - sensitivity scenarios other than the topic-cluster bootstrap are conditional on the plug-in policies.
6. **IC comparator:**
   - reach-matched p\* is fixed at the plug-in policy (not re-fitted per draw) and is not an independent baseline;
   - the independent grid is reported separately;
   - LT is uncalibrated;
   - no ground truth, so no realism or superiority claims.

## 9. Execution plan (requires your explicit authorization)

**Totals:** 27,831,960 runs; ≈ 2.0 single-core hours (≈ 20–30 min with `--workers 6`); ≈ 7.5 GB of CSV; ≥ 20 GB free disk required; analysis on ≥ 16 GB RAM recommended.

1. **Storage.** Free ≥ 20 GB, or choose an external output directory and set `OUT`:
   ```sh
   OUT=results/stage2_v2        # or OUT=/Volumes/<external>/stage2_v2
   mkdir -p "$OUT/sensitivity/directed_er"
   cp results/stage2_v2/ic_calibration.json "$OUT/" 2>/dev/null || true
   cp results/stage2_v2/sensitivity/directed_er/ic_calibration.json "$OUT/sensitivity/directed_er/" 2>/dev/null || true
   ```
2. **Authorize** (investigator only): set `execution.full_experiment_authorized: true` in `config/stage2/main_protocol_v2.yaml` and commit it. The config hash changes, so re-run both calibrations:
   ```sh
   PYTHONPATH=src ./.venv/bin/python src/run_stage2_v2.py
   PYTHONPATH=src ./.venv/bin/python src/run_stage2_v2.py --stage calibrate --output-dir "$OUT"
   PYTHONPATH=src ./.venv/bin/python src/run_stage2_v2.py --stage calibrate --scenario directed_er --output-dir "$OUT"
   ```
3. **Launch the preregistered stages.** Each command is also its own resume command: re-running it after an interruption continues where it stopped.
   ```sh
   for L in graph policy; do PYTHONPATH=src ./.venv/bin/python src/run_stage2_v2.py --stage primary --layer $L --workers 6 --output-dir "$OUT"; done
   for L in graph policy; do PYTHONPATH=src ./.venv/bin/python src/run_stage2_v2.py --stage shapley --layer $L --workers 6 --output-dir "$OUT"; done
   ```
4. **Launch the sensitivity scenarios** (resumable the same way):
   ```sh
   for S in smoothed_policies ic_grid lt_grid interests_2 interests_4 seed_fraction_0.01 seed_fraction_0.05 directed_er shapley_mean_matched; do
     PYTHONPATH=src ./.venv/bin/python src/run_stage2_v2.py --stage sensitivity --scenario $S --layer graph --workers 6 --output-dir "$OUT"; done
   PYTHONPATH=src ./.venv/bin/python src/run_stage2_v2.py --stage sensitivity --scenario bootstrap_topic_clusters --layer policy --workers 6 --output-dir "$OUT"
   ```
5. **Analyse** (≥ 16 GB RAM recommended for the policy layers):
   ```sh
   PYTHONPATH=src ./.venv/bin/python src/analyze_stage2_v2.py --output-dir "$OUT"
   for S in smoothed_policies ic_grid lt_grid interests_2 interests_4 seed_fraction_0.01 seed_fraction_0.05 directed_er shapley_mean_matched; do
     PYTHONPATH=src ./.venv/bin/python src/analyze_stage2_v2.py --output-dir "$OUT" --scenario $S --layer graph; done
   PYTHONPATH=src ./.venv/bin/python src/analyze_stage2_v2.py --output-dir "$OUT" --scenario bootstrap_topic_clusters --layer policy
   ```
6. **Close out:** re-verify the Stage 1 checksums and commit the manifests and analysis tables (not the multi-GB CSVs) or archive them separately:
   ```sh
   grep -v '^#' provenance/stage1_frozen_inputs.sha256 | shasum -a 256 -c -
   ```

**Recovery after any interruption:** re-run the same command. A torn last row is repaired, existing rows are skipped, and a changed config, code, or calibration is refused. Do not edit result files by hand.


## 10. Final pre-launch resource check (8 GB RAM, ~21.9 GB free)

**10.1 Disk on the actual output volume.** `results/` lives on `/System/Volumes/Data`, not on the read-only system volume `/`.
- Free space: 21.9 GB.
- A 64 MB write + fsync + delete test in `results/stage2_v2/` succeeded.
- Planned output is ≈ 7.5 GB of CSV; the analysis tables are a few MB.
- Expected free space after a complete run: ≈ 12–14 GB, before any macOS swap growth.

**10.2 Disk monitoring (new).** The runner checks free space before a stage (pending rows × 320 B plus a floor) and again before every unit write. It stops cleanly with exit code 3, keeping all complete units, and the same command resumes.
- The launcher sets the floor to 5 GB (`--min-free-gb`), leaving room for macOS to grow swap files on the same volume.
- Tested: refusal before writing, and pending-row accounting.

**10.3 Memory pressure (measured).**
- At idle, free RAM is ≈ 70 MB, swap use is ≈ 8.3 GB of 9.2 GB, the compressor is active, and there are steady swap-ins of ≈ 30 MB per 5 s. Swap-outs are ≈ 0.
- The pressure comes from other applications (Claude, Chrome, VS Code), not from this project.

**10.4 Runner memory (measured on real full-size units).**
- **Resume no longer holds any run keys in memory.** It streams the output file and verifies that it is an exact prefix of the deterministic schedule. This checks order, uniqueness, and that there are no foreign or extra rows; out-of-order rows are refused (tested).
- Streaming scan of the full 9.72M-row file: **38 MB peak**, 44 s.
- Peak total RSS for main process plus workers: 48 MB (1 worker), 218 MB (3), 338 MB (6).
- The launcher defaults to 4 workers.

**10.5 Analysis memory (measured at full scale).**
- **Engineering changes (analysis only, no design change):**
  - only the needed columns are loaded;
  - categorical and 32-bit dtypes are converted per 250k-row chunk and unified with `union_categoricals`;
  - the primary frames are freed before Shapley;
  - the Shapley policy layer is streamed in unit-preserving chunks;
  - Shapley is vectorized, and checked equal to the loop oracle (< 1e-9).
- **Staged stress tests** on synthetic files with the real schedule, keys, and schema, random outcomes, deleted after each stage:

| Scale | Rows | Analysis peak RSS | Wall time |
|---|---|---|---|
| 2% | 1.25M | 350 MB (before optimizations) | 220 s |
| 10% | 2.64M | 491 MB (before optimizations) | 264 s |
| 25% | 5.25M | 834 MB → **392 MB** after optimizations | 273 s |
| **100%** | **18,273,600** | **982 MB** (watchdog limit 2.5 GB; sampled max 907 MB) | 535 s |

- The full-scale test kept a 10 GB disk reserve (16 GiB free at its peak). Swap free went from 966 MB to 859 MB, which is not material.
- **Not tested at full scale:** the sensitivity analyses. The largest, `bootstrap_topic_clusters` (7.65M rows), uses the same code path as the primary policy layer, which was verified at full scale. The others are each ≤ 0.7M rows.

**10.6 Integrity.**
- 98/98 tests pass, including recovery for all 14 pathways, the real-SIGKILL resume, and the streaming-resume refusal tests.
- Stage 1 checksums: 18/18 OK, and there is no Stage 1 diff since `fb192f1`.
- `config/stage2/main_protocol_v2.yaml` is unchanged since the Amendment C commit `ff4de07` (SHA-256 `6be86691…`).
- Both IC calibrations are valid for the current config.

**10.7 Conditions for a safe run on this Mac.**
1. Quit memory-heavy applications (browser, editor) before launching. Peak usage is < 1 GB for analysis and < 0.4 GB for simulation, but the machine is already swapping.
2. Use the launcher defaults: 4 workers and a 5 GB disk floor.
3. Keep the Mac awake and on power. About 0.5–0.8 h of simulation with 4 workers, plus about 10–20 min of analysis.

**10.8 Launch / resume command (after authorization).** Set `execution.full_experiment_authorized: true` in `config/stage2/main_protocol_v2.yaml` and commit it. Then run the same command to launch, and again to resume after any interruption:

```sh
./launch_stage2_v2.sh results/stage2_v2 4 5
```

The launcher verifies Stage 1 and the plan, then refuses unless authorized. It re-fits the IC calibrations only if they are stale, runs all four preregistered stage-layers and the ten sensitivity scenarios in order, and re-verifies Stage 1 at the end. Analysis afterwards:

```sh
PYTHONPATH=src ./.venv/bin/python src/analyze_stage2_v2.py --output-dir results/stage2_v2
```

**10.9 Remaining blockers.**
- The investigator's authorization: the flag change plus an explicit go-ahead.
- The launcher's authorized branch has not been executed end to end, by instruction. Each of its sub-commands is individually tested.
