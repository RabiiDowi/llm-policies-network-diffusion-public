# Contextual Pilot V2: Final Statistical Validation

**Status:** Offline exploratory validation complete. No OpenRouter requests were made.  
**Data:** `data/raw/contextual_pilot_v2/decisions.csv` and `attempts.csv` only.  
**Configuration hash:** `ea16940c3b8a3b4c90d0a9600a93f4dd7722f41690a95908379692a4e6188270`

## Executive conclusion

V2 is internally balanced and reproduces a large, systematic high-versus-low relevance effect. Across the pilot, interaction (ENGAGE or RESHARE) rises from 38.33% under low relevance to 83.54% under high relevance; the unadjusted high-minus-low difference is 45.21 percentage points. The largest model effects occur for Mistral (+41.88 pp) and Qwen (+42.50 pp), while Llama is sensitive too (+28.12 pp). A conservative post-cluster bootstrap, treating each of the ten shared posts as the resampling unit, places all model high-minus-low interaction differences above zero.

The evidence supports freezing V2 as an **exploratory Stage 1 protocol** with the same design, but not as an evidence-confirmed statement about human behavior or as a completed confirmatory experiment. It should be frozen as the implemented baseline for the next Stage 1/2 planning cycle, while preserving repeated measurements and the matched-post structure.

## 1. Experimental integrity

| Check | Result |
|---|---|
| Valid decisions | 1,440; unique decision keys 1,440; no duplicates |
| Experimental condition | Baseline 480; high relevance 480; low relevance 480 |
| Models | Llama 480; Mistral 480; Qwen 480 |
| Roles | Viewer 360; socializer 360; sharer 360; debater 360 |
| Prompt strategies | Concise 720; detailed 720 |
| Posts | 144 observations per post |
| Configuration hash | One hash for all 1,440 decisions and 1,443 attempts |
| Model IDs | Llama `meta-llama/llama-3.1-8b-instruct`; Mistral `mistralai/ministral-8b-2512`; Qwen `qwen/qwen3.5-9b` |
| Invalid attempts | 3; invalid-response rate 3/1,443 = 0.208% |
| API errors | 0; API-error rate 0/1,443 = 0.0% |

The 1,443 attempt rows reflect 1,440 valid decisions plus three invalid model attempts. API errors are excluded from the invalid-response numerator and denominator. No V1 rows or V1 hashes were loaded.

Inference parameters were consistent: Llama/Mistral used temperature 0.7 and max_tokens 300; Qwen used the same values plus `extra_body.reasoning.enabled=false`. Baselines correctly had no profile; all 960 contextual decisions had profile fields.

## 2. Action distributions

### Overall and by experimental condition

| Condition | N | IGNORE | ENGAGE | RESHARE |
|---|---:|---:|---:|---:|
| Overall | 1,440 | 32.57% | 45.90% | 21.53% |
| Baseline | 480 | 27.29% | 47.92% | 24.79% |
| High relevance | 480 | 16.46% | 60.00% | 23.54% |
| Low relevance | 480 | 53.96% | 29.79% | 16.25% |

Baseline is much closer to high relevance than to low relevance for some action shares, particularly ENGAGE. However, a baseline may not be causally interpretable as a neutral average of high and low profiles; it is retained as a separate design arm.

### Distribution by model

| Model | Baseline I/E/R | High I/E/R | Low I/E/R |
|---|---|---|---|
| Llama | 21.25 / 50.63 / 28.13 | 25.00 / 50.00 / 25.00 | 53.13 / 30.63 / 16.25 |
| Mistral | 32.50 / 46.25 / 21.25 | 13.75 / 68.75 / 17.50 | 55.63 / 33.75 / 10.63 |
| Qwen | 28.13 / 46.88 / 25.00 | 10.63 / 61.25 / 28.13 | 53.13 / 25.00 / 21.88 |

I/E/R denotes IGNORE / ENGAGE / RESHARE percentages.

### Distribution by role

| Role | IGNORE | ENGAGE | RESHARE |
|---|---:|---:|---:|
| Viewer | 71.67% | 23.06% | 5.28% |
| Socializer | 13.61% | 83.06% | 3.33% |
| Sharer | 8.89% | 15.83% | 75.28% |
| Debater | 36.11% | 61.67% | 2.22% |

Role concentration is substantial. Viewer mostly ignores, socializer mostly engages, and sharer mostly resharing. Debater is concentrated on ENGAGE less strongly and is a less extreme role policy.

### Distribution by prompt strategy

| Prompt | IGNORE | ENGAGE | RESHARE |
|---|---:|---:|---:|
| Concise | 36.81% | 42.92% | 20.28% |
| Detailed | 28.33% | 48.89% | 22.78% |

## 3. High-versus-low relevance

Interaction is defined as ENGAGE or RESHARE.

| Group | High interaction | Low interaction | High-minus-low | JSD, bits | Post-cluster bootstrap 95% CI |
|---|---:|---:|---:|---:|---:|
| Llama | 75.00% | 46.88% | +28.12 pp | 0.0611 | +20.63 to +35.62 pp |
| Mistral | 86.25% | 44.38% | +41.88 pp | 0.1478 | +30.00 to +55.00 pp |
| Qwen | 89.38% | 46.88% | +42.50 pp | 0.1711 | +33.13 to +51.88 pp |
| Viewer | 55.00% | 10.00% | +45.00 pp | 0.1797 | +30.83 to +57.50 pp |
| Socializer | 95.83% | 66.67% | +29.17 pp | 0.1144 | +14.17 to +45.83 pp |
| Sharer | 100.00% | 80.83% | +19.17 pp | 0.1072 | +9.17 to +30.83 pp |
| Debater | 83.33% | 26.67% | +56.67 pp | 0.2496 | +46.67 to +65.83 pp |
| Concise | 75.83% | 43.33% | +32.50 pp | 0.0822 | +22.92 to +42.50 pp |
| Detailed | 91.25% | 48.75% | +42.50 pp | 0.1715 | +34.17 to +51.25 pp |

The post-cluster intervals resample the ten posts and preserve the matched high/low arms within each sampled post. They are exploratory uncertainty estimates, not a confirmatory hypothesis test or population inference.

### Matched-scenario interpretation

Within each model-role-prompt-post-repetition cell, high and low profiles differ only in the focal interest/replacement interest. The observed high-minus-low differences therefore isolate the contextual profile contrast in a matched design. Because each post contributes only two observations per repetition for a given comparison cell and only ten posts are shared across conditions, post-level clustering is more appropriate than treating all 1,440 rows as independent participant responses.

## 4. Baseline versus contextual behavior

A baseline-versus-contextual comparison pools high and low contextual arms:

- Baseline: 27.29% IGNORE, 47.92% ENGAGE, 24.79% RESHARE.
- Contextual: 35.21% IGNORE, 44.90% ENGAGE, 19.90% RESHARE.

The pooled contextual distribution is strongly confounded by the opposite high/low contrast and should not be treated as a single policy estimate. The high/low contrast is the primary analysis target.

Within-scenario repeated observations are limited to two repetitions. The existing within-post analysis identifies entropy and distinct actions observed for these pairs, but two observations cannot produce a stable independent within-scenario variability estimate. Differences should be aggregated across posts and clustered at the post level.

## 5. Sensitivity assessment

**Most sensitive models:**

1. Qwen: largest interaction sensitivity (+42.50 pp), and largest full-distribution JSD (0.1711 bits).
2. Mistral: nearly identical interaction sensitivity (+41.88 pp), JSD 0.1478 bits.
3. Llama: meaningful sensitivity (+28.12 pp), but smaller than Mistral/Qwen.

Sensitivity rankings here describe this pilot's conditional action changes, not general model quality or real-world behavioral validity.

**Prompt effects:** Detailed prompting produces a larger relevance effect than concise prompting (+42.50 pp versus +32.50 pp). The detailed and concise intervals overlap strongly. Thus detailed prompting is directionally associated with stronger sensitivity, but V2 does not establish a statistically confirmed prompt-selection rule.

**Role effects:** Debater shows the largest interaction contrast (+56.67 pp), followed by viewer (+45.00 pp). Sharer is already highly interactive under low relevance, leaving less headroom for a relevance effect. Socializer remains highly interactive in both relevance conditions.

## 6. Limitations

- This is an LLM-conditioned repeated-measures simulation, not empirical evidence about human behavior.
- The ten posts are not independent populations; they are shared stimuli and should be clustered in inference.
- Two repetitions per scenario provide limited within-scenario sampling variability.
- Model IDs, provider routing, stochastic generation, and future provider updates can change reproducibility.
- Bootstrap intervals are descriptive repeated-sampling intervals for this fixed pilot, not confirmatory false-positive-controlled tests.
- No pre-registered confirmatory outcome or multiplicity-adjusted test was specified.
- Action concentration is a policy feature, not evidence of correctness or balance.
- JSD and concentration do not imply realism, fairness, calibration, or social benefit.

## 7. Freeze recommendation

**Recommended: freeze V2 as the Stage 1 protocol, conditionally.**

Reasons:

- The design has exact 480-per-arm balance and exact 1,440 unique decisions.
- Configuration and model IDs are consistent.
- There are no duplicates or API errors.
- Invalid responses are rare (0.208%).
- The matched high/low relevance contrast is large and materially reproducible across model and role subgroups.
- Post-cluster uncertainty estimates exclude zero for the model, role, and prompt relevance contrasts.

Before irreversible freeze, preserve this report and the V2 output directory, and treat future revisions as V3 rather than silently overwriting V2. For confirmatory Stage 1 work, preregister one primary outcome (for example, matched high-minus-low interaction proportion), cluster inference by post, and limit confirmatory role/model subgroup comparisons with multiplicity control.

## 8. Stage 2 network diffusion integration

A Stage 2 agent should carry a stable interest set and behavioral role rather than repeatedly rerolling relevance from the prompt. At each diffusion step:

1. Match the agent's stable interests against the post topic.
2. Compute high relevance when the topic matches a focal interest and low relevance otherwise.
3. Select the action probability distribution using the agent's model, role, prompt strategy, and relevance policy.
4. Use V2 only as an empirical policy prior; do not copy deterministic concentrations or assume it represents human behavior.
5. Add network mechanisms outside the action policy: exposure probability, neighbor influence, feed ranking, seeding, repeat sharing, and decay.
6. Model repeated posts and agents with explicit agent, post, and model random effects or multilevel uncertainty.

A practical representation is:

```text
P(agent action | model, role, prompt, stable interests, post topic)
```

This distribution should be estimated from matched contextual observations and can be sampled to initialize Stage 2, while remaining separate from graph diffusion dynamics. Baseline and high/low arms should not be mixed without an explicit network exposure baseline.

## Derived artifacts

- `analysis/contextual_pilot_v2/action_distributions.csv`
- `analysis/contextual_pilot_v2/relevance_summary.csv`
- `analysis/contextual_pilot_v2/post_cluster_bootstrap.csv`
- `analysis/contextual_pilot_v2/integrity.json`
- `analysis/contextual_pilot_v2/descriptive_cluster_bootstrap.json`
