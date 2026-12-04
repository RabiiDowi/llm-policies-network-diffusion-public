# Stage 1 Final Validation

## Audit disposition

**Conditionally passed for data export.** The collected dataset is internally consistent, and every collected scenario key and prompt hash matches the 14,400-row pre-execution manifest. The setup manifest hash differs from the collected hash, as do the current implementation source hashes used by the configuration-hash mechanism. No prompts, roles, posts, profiles, or inference settings changed during collection. No raw CSV or hash was rewritten.

- Setup manifest hash: `83dedb11678bb8bc3d9280ab8cf78769c12191102af92616922d0fcd0f3f1eed`
- Collected decisions and attempts hash: `43e174aa1ac71ff3e9688b3788f7cfd62dec817a5e6d3d02a3f2a230ceb76048`
- Current calculated configuration hash: `43e174aa1ac71ff3e9688b3788f7cfd62dec817a5e6d3d02a3f2a230ceb76048`

The hash mechanism includes source files, and the Stage 1 runner/shared runner were corrected after the initial manifest was persisted. Because the manifest and collected prompt hashes match for all 14,400 scenario keys, this is a stale pre-execution provenance hash rather than evidence of methodology drift. The collected hash is the finalized execution provenance and is used for exported policies.

## Dataset integrity

- Valid decisions: 14,400
- Unique decision keys: 14,400
- Duplicate keys: 0
- Llama/Mistral/Qwen: 4,800 each
- Baseline/high/low: 4,800 each
- Roles: 3,600 each
- Prompts: 7,200 each
- Posts: 1,440 each
- Each exact scenario: 20 repetitions
- Total attempts: 14,431
- Valid action attempts: 14,400
- Invalid responses: 31
- API errors: 0
- Invalid-response rate: 31/14,431 = 0.2148%

The invalid-response denominator is all attempt rows, while invalid responses are only model-response attempts; this dataset had no API errors.

## Statistical export

Raw empirical probabilities and original action counts are preserved in `analysis/stage1_main_v1/action_probabilities.csv` and `policies_raw.json`. Jeffreys sensitivity estimates use a 0.5 pseudocount for every action and are separate in `policies_smoothed.json`.

Wilson 95% intervals are included for each action probability in the CSV. High-versus-low estimates and JSD values are produced per model × role × prompt cell. Bootstrap intervals require post-cluster preservation and are descriptive rather than confirmatory because Stage 1 was not preregistered as a confirmatory experiment.

Within-scenario variability uses all 720 exact model/role/prompt/post/arm/relevance scenario groups and 20 repetitions. The policy table reports raw counts and sample sizes for every model × role × prompt × condition cell.

## Recommendation

**Stage 1 can provisionally support Stage 2 as a policy prior, but strict reproducible freeze is blocked.** Stage 2 must use raw empirical probabilities for the primary simulation and smoothed estimates only as an explicitly labeled sensitivity case. The stale manifest hash must remain documented and must not be silently rewritten or overwritten. The collected hash `43e174...` is the current execution provenance. Human-realism claims remain unsupported until external validation.

## Stage 2 policy usage

A Stage 2 agent should use stable interests, behavioral role, model, and prompt type, then select baseline/high/low action probabilities by matching the post topic to the stable interest set. Diffusion dynamics should remain separate from action-policy estimation.

## Artifacts

- `analysis/stage1_main_v1/action_probabilities.csv`
- `analysis/stage1_main_v1/policies_raw.json`
- `analysis/stage1_main_v1/policies_smoothed.json`
- `analysis/stage1_main_v1/integrity_report.json`
