# Definitive Stage 1 Contextual-Policy Experiment Protocol

## Purpose

Estimate conditional action probabilities for a frozen contextual policy design with sufficient repetitions to identify rare/zero-frequency actions and high/low relevance effects. This is an independent main dataset, not a continuation or recomputation of V2.

## Frozen methodology

V2 prompts, role descriptions, matched interest profiles, replacement interests, neutral posts, and post-topic annotations are unchanged. V2 remains preserved in `data/raw/contextual_pilot_v2/`.

- 3 models
- 4 roles
- 2 prompt strategies
- 10 posts
- 3 conditions: baseline, contextual high relevance, contextual low relevance
- 20 repetitions per exact scenario
- 14,400 valid decisions
- Temperature 0.7
- Maximum 300 output tokens
- Qwen reasoning disabled
- Maximum five attempts per exact decision
- Strict exact `IGNORE`, `ENGAGE`, or `RESHARE` validation

## Primary hypotheses

1. High relevance will increase ENGAGE and/or RESHARE relative to matched low relevance.
2. Sensitivity will vary by model and role.
3. Detailed prompting may alter the magnitude of relevance sensitivity.
4. The 20-repetition design will reveal whether prior apparent zero-frequency action cells persist or become rare instead of zero.

All findings are exploratory unless preregistered confirmatory contrasts are named before collection. The design is not human-behavior validation.

## Execution and checkpoints

The runner is `src/run_stage1_main.py`. It writes only to:

- `data/raw/stage1_main_v1/design_manifest.csv`
- `data/raw/stage1_main_v1/decisions.csv`
- `data/raw/stage1_main_v1/attempts.csv`
- `data/raw/stage1_main_v1/request_metadata.jsonl`

The complete manifest is persisted before execution. Interleaved request order is deterministic with seed `20261123`.

A valid attempt is committed durably to `attempts.csv` before a valid decision is committed to `decisions.csv`. Resume rebuilds completed keys from decisions and valid attempts; it never retries a completed decision. Invalid attempts and API errors remain in the attempt log and consume the five-attempt ceiling.

Configuration hashes are validated on every resume. A different hash, duplicate completed key, malformed row, or non-sequential attempt checkpoint stops safely.

## Outcomes

Primary empirical frequencies are counts and proportions for IGNORE, ENGAGE, and RESHARE within model × role × prompt × relevance cells. Report raw frequencies separately from smoothed estimates.

For each multinomial cell, report:

- Wilson 95% intervals for binary interaction versus IGNORE as a stability check
- Multinomial Dirichlet/Jeffreys-smoothed probabilities
- The frequency of action cells with zero empirical counts
- Post-cluster high-minus-low differences

A fixed positive smoothing grid should include pseudocount 0 (raw only), 0.5 per action (Jeffreys), and 1 per action (Laplace). The raw and smoothed estimates must remain separate.

Repeated observations and shared posts require clustering/paired methods. Repetitions are not independent participants. For confirmatory inference, preregister a primary high-minus-low interaction outcome and cluster by post, with multiplicity control for model, role, and prompt subgroups.

## Launch command

Offline plan:

```sh
PYTHONPATH=src ./.venv/bin/python src/run_stage1_main.py --plan-only
```

Paid execution, only after explicit external authorization and cost review:

```sh
PYTHONPATH=src ./.venv/bin/python src/run_stage1_main.py --confirm-api-costs
```
