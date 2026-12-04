# Stage 2 Architecture and Experimental Protocol

**Status:** Offline architecture and smoke implementation only.  
**Stage 1:** Untouched; `data/raw/stage1_main_v1/` and `analysis/stage1_main_v1/` are read-only inputs.

## 1. Objective and scope

Stage 2 compares four behavioral arm families on fixed, offline networks:

1. Homogeneous fixed-probability agents.
2. Role-only LLM-derived policies.
3. Context-aware LLM-derived policies.
4. Conventional Independent Cascade (IC) and threshold-based diffusion comparators.

Paid LLM/API calls are not allowed. All agent decisions are sampled offline from exported Stage 1 frequencies. RoleSimLLM remains related work only; it is not modeled or claimed reproduced.

## 2. Q1 and conventional baselines

The preferred methodological comparison is the open Scientific Reports article *Heterogeneous update processes shape information cascades in social networks* (2025). It distinguishes eager/simple spreaders from threshold/complex spreaders and studies placement and threshold effects.

This is an adaptation, not a direct reproduction:

- IC uses the standard failed-attempt-once exposure rule and a fixed per-edge activation probability.
- Linear Threshold (LT) uses a node threshold and counts active incoming neighbors. Unlike IC, activation depends on accumulated exposure fraction and is checked synchronously each round.
- The Q1-related terminology is retained as adaptation labels: random placement and threshold sensitivity are represented as configurable threshold arms.
- Article-specific network parameters, placement rules, and inferred cascade values are not assumed without a separate source review and preregistration.

## 3. Network and fair-comparison protocol

The planned main design uses three synthetic directed-network families—Erdős–Rényi, scale-free, and modular—at 100, 500, and 1,000 nodes, with 100 repetitions per arm/configuration. These values are architecture defaults for later authorization, not a run.

For every repetition:

- generate and archive one directed network;
- assign roles and policy variants once;
- select the same 10 initial seeds;
- archive the seed set, adjacency list, agent assignments, and all RNG states;
- run paired arms against exactly those fixed objects.

The only random differences across policy arms are stochastic draws. Common random number streams can be enabled by using the same arm-level seed and a stable per-node/per-round stream. IC edge success can be pre-sampled once and reused across eligible arms only where the exposure and attempt semantics match.

## 4. Post relevance assignment

Relevance is determined strictly from `config/agent_profiles_contextual.yaml` and `config/contextual_posts.yaml`:

- baseline: ignore profile interests and use the exported baseline policy;
- high: assign the post's configured focal interest to the agent profile;
- low: assign the configured replacement interest and keep the two backgrounds unchanged.

For post $p$, the exact pair is `profile_pairs[p]`. High relevance occurs only when `post.topic == focal_interest`; low relevance occurs only when `focal_interest` is replaced by `replacement_interest`. The topic/relevance label is never sent as a prompt override; the policy table lookup uses the resulting `baseline/high/low` condition.

## 5. Policy loading

The primary policy source is `analysis/stage1_main_v1/policies_raw.json` (`data_type=raw_empirical`). `policies_smoothed.json` is optional sensitivity input only and must be labeled `smoothed_sensitivity`.

Policy keys are:

`(model, role, prompt, relevance_condition)`

Role-only lookup uses baseline for every exposure, ignoring post relevance. Context-aware lookup uses `baseline` for no-context exposure and `high` or `low` for contextual exposure. The engine validates all probabilities and sums before sampling.

Supported model names are `llama`, `ministral`, and `qwen`; roles are `viewer`, `socializer`, `sharer`, and `debater`; prompt styles are `concise` and `detailed`.

## 6. Agent state and update schedule

Each agent has:

- fixed role, model, prompt style, and contextual relevance condition;
- one exposure set per post;
- first-exposure and last-exposure timestamps;
- action history;
- active/reshared status;
- depth equal to the minimum reshare propagation depth;
- an optional threshold value for LT comparison.

A node is exposed when a neighbor reshares or a conventional model successfully activates it. Initial seeds are exposed and active/reshared at round zero with depth zero; they are not counted as sampled RESHARE decisions or as an activation attempt. An exposure only increases the local exposure record. It does not activate or reshare immediately in the LLM-policy arms unless a reshare action is sampled for that node in the next synchronous round.

Each round:

1. snapshot newly exposed or seeded nodes;
2. sample one action once for each newly exposed node;
3. IGNORE and ENGAGE produce no new exposures;
4. RESHARE exposes unique unseen outgoing neighbors, records depth, and creates resharing count;
5. stop when no node newly enters reshare state or `max_rounds` is reached.

An already active resharing node does not reshare repeatedly for the same post. ENGAGE never propagates.

## 7. Conventional mechanics

**Independent Cascade adaptation:** Every directed edge has probability $p$. At first activation, each node gets one attempt to activate each outgoing neighbor. An unsuccessful attempt is never repeated. Newly activated nodes become active at the next round and attempt once after activation.

**Linear Threshold adaptation:** Each node begins inactive and has threshold $	au \\in [0.20,0.50]$. If the fraction of active incoming neighbors reaches $	au$, the node activates. This implementation has no Stage 1 action sampling; activation itself is reshare-equivalent for propagation. Edge weights can later be documented and preregistered; the smoke design uses equal incoming-neighbor weights summing to one.

## 8. Metrics

For each completed simulation:

- reach/exposed_count: unique nodes exposed at least once, including initial seeds;
- cascade_size/propagating_count: unique nodes active or resharing/activated, including initial seeds;
- resharing_count: new propagation events after time zero, excluding initial seeds;
- maximum and mean depth;
- rounds to stop;
- diffusion variability: across-repetition standard deviation and interquartile range for reach, resharing count, and cascade size.

## 9. Adaptation claims

The fixed IC and LT mechanics are conventional model adaptations. The Stage 1 policy arms are original adaptations to the network setting. The Q1 article motivates heterogeneous eager/threshold placements and tunable thresholds but is not reproduced as a full specification. RoleSimLLM is excluded from the arms until its source and methods become available.

## 10. Main-run gating

No full network experiment is included. A CLI or runner may support a future `--run-main` flag, but only after protocol review. The present implementation exports no Stage 1 files and performs no network/API calls.