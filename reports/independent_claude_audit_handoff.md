# Independent Claude Code Audit Handoff

**Date:** 2026-11-27
**Decision:** Implementation and offline audit work are complete. The full Stage 2 experiment is not authorized or executed.

## 1. Stage 1 frozen inputs

Primary Stage 1 sources:

- `data/raw/stage1_main_v1/decisions.csv`: 14,400 valid decisions.
- `data/raw/stage1_main_v1/attempts.csv`: valid/invalid/API attempt audit log.
- `data/raw/stage1_main_v1/design_manifest.csv`: frozen design manifest.
- `analysis/stage1_main_v1/policies_raw.json`: 72 raw empirical policies.
- `analysis/stage1_main_v1/policies_smoothed.json`: 72 optional Jeffreys-smoothed policies.
- `analysis/stage1_main_v1/action_probabilities.csv`: policy probability export.
- `config/stage1_main.yaml`: Stage 1 run configuration.
- `docs/stage1_main_v1_protocol.md`: Stage 1 protocol.
- `reports/stage1_final_validation.md`: Stage 1 validation report.

Known provenance limitation: the original setup/manifeset hash mismatch remains unresolved. The collected/current source hash differed from the original manifest hash. The manifest prompt hashes matched all decisions, but the exact precollection source snapshot corresponding to the original manifest hash could not be recovered. Auditor review should treat the collected policies as frozen exported Stage 1 outcomes without claiming exact original-source recovery.

Stage 1 is read-only for this audit. No dataset or policy file was modified during Stage 2 implementation.

## 2. Stage 2 architecture

Core files:

- `src/stage2_diffusion.py`: policies, action sampling, exposure/activation state, IC/LT and LLM propagation.
- `src/stage2_networks.py`: ER, directed WS, and directed BA generators.
- `src/stage2_runner.py`: variant enumeration, seed selection, network dispatch, and checkpoint utilities.
- `src/run_stage2_integration.py`: bounded 21-arm offline integration smoke.
- `src/run_stage2_main.py`: plan-only/guarded main launcher.
- `src/run_stage2_benchmark.py`: bounded computational benchmark.
- `src/stage2_q1_adaptation.py`: separately labeled Q1 heterogeneous-update adaptation.

Reports:

- `reports/stage2_architecture.md`
- `reports/stage2_preflight_validation.md`
- `reports/stage2_main_protocol.md`
- `reports/stage2_audit_readiness.md`
- `reports/stage2_q1_separate_protocol.md`

Machine configuration:

- `config/stage2/main_protocol_v1.yaml`
- `config/stage2/protocol.yaml`

## 3. Primary experimental matrix

Primary variants: 21.

- 1 pooled homogeneous empirical baseline.
- 6 role-only LLM variants: llama/mistral/qwen × concise/detailed.
- 12 context-aware variants: llama/mistral/qwen × concise/detailed × high/low.
- 1 conventional IC arm.
- 1 conventional LT arm.

Primary count:

`3 topologies × 2 sizes × 20 realizations × 10 posts × 10 repetitions × 21 variants = 252,000`.

Relevance is looked up from the frozen profile/post pairing. The exact short policy key is `mistral`, matching the exported Stage 1 JSON. Public provider naming can refer to the family as Ministral, but policy lookup must use `mistral`.

## 4. Diffusion mechanisms

### LLM-derived arms

A node receives one exposure and samples one Stage 1 action from the matching raw empirical multinomial. IGNORE and ENGAGE do not propagate. Only RESHARE exposes outgoing neighbors. Seeds are exposed and propagating at round zero but are excluded from new propagation-event counts.

### IC

Every directed edge target is exposed on an attempt. A successful target is activated and becomes a new propagation source. Failed edge targets are exposed but not activated. Each active source attempts each outgoing target once.

### LT

A node is exposed after at least one incoming neighbor activates. Equal incoming-neighbor weights sum to one. Activation occurs once the active-neighbor fraction reaches the node threshold.

### Q1 adaptation

The implementation copies or adapts only the broad mechanisms described in accessible Q1 text:

- Simple Spreaders copy a random neighbor.
- Threshold Spreaders activate when active-neighbor fraction reaches a threshold.
- role placement can be random or degree-associated.
- update order is random/asynchronous in spirit.

This is not exact Q1 reproduction. It does not reproduce all original graph ensembles, placement equations, seed schedules, stopping rules, threshold sweeps, assortativity/disassortativity construction, or output calibration.

## 5. Research references

- Stage 1: repository protocol and configuration; no external publication claim.
- Q1: *Heterogeneous update processes shape information cascades in social networks*, Scientific Reports, 2025, PMC12015441.
- RoleSimLLM: retained only as unavailable related work; no exact reproduction or direct head-to-head claim.

## 6. Validation commands

Run:

```sh
PYTHONPATH=src:. ./.venv/bin/python -m unittest discover -s tests -p 'test_stage2*.py' -v
PYTHONPATH=src:. ./.venv/bin/python src/run_stage2_integration.py
PYTHONPATH=src:. ./.venv/bin/python src/run_stage2_benchmark.py
PYTHONPATH=src:. ./.venv/bin/python src/run_stage2_main.py --plan-only
```

Recent validation:

- 19 Stage 2 tests passed.
- 21-arm integration smoke produced 63 rows = 21 variants × 3 repetitions.
- Integration CSV reproduced byte-for-byte across repeat execution.
- One graph and seed hash covered all integration rows.
- Reach >= cascade size held for every integration row.
- Checkpoint interruption/resume tests passed.
- No full experiment or paid API call occurred.

## 7. Known limitations

- The main runner is plan-gated and full streaming execution is not yet complete.
- The 252,000-run protocol has not been independently benchmarked end-to-end.
- Streaming CSV interruption/recovery in the actual main runner requires the pending paired-run implementation and larger regression test.
- ER, WS, and BA topology conventions require independent auditor review.
- WS direction assignment is implemented as reciprocal ring-lattice edges after rewiring; this differs from a directed ring lattice only in whether reverse edges are retained.
- ER and BA realizations are not enforced to be connected.
- Q1 adaptation is explicitly not exact reproduction.
- RoleSimLLM remains unavailable for reproduction.
- Stage 1 provenance has a hash mismatch limitation.
- Q1 and conventional LT should not be described as equivalent mechanisms.

## 8. Independent-audit checklist

Reviewers should verify:

- 21 variants are exactly represented and unique.
- policy keys use `llama`, `mistral`, and `qwen` exactly.
- high/low relevance is derived only from the Stage 1 profile/post pairing.
- all graph and seed objects are shared within paired runs.
- reach, cascade size, propagation events, and depth cannot be confused.
- IC failed attempts count exposure, not activation.
- LT threshold-failing nodes count exposure only after active-neighbor exposure.
- raw probabilities remain primary and smoothed policies remain sensitivity-only.
- the 252,000 count is not silently changed to a result-favorable subset.
- Q1 is separated from primary and not called reproduced.
- checkpoint output rows are unique and resume-clean.
- no Stage 1 file or paid API system is invoked.

## 9. Final status

Implementation is complete for an independent Claude Code methodology/code audit. Main-experiment authorization remains blocked until the paired runner, checkpoint implementation, benchmark extrapolation, protocol sign-off, and independent review are complete.