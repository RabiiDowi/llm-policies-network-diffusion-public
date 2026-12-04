# Stage 2 Benchmark Feasibility: RoleSimLLM

**Audit date:** 2026-11-27  
**Decision:** Do not claim a reproduction or direct head-to-head benchmark at this time. Treat RoleSimLLM as related work; build a clearly labeled RoleSim-inspired adaptation only after its full specification is available, alongside conventional diffusion baselines.

## Executive summary

RoleSimLLM is a 2026 role-based LLM social-propagation framework. Search-indexed descriptions (the primary article methods were inaccessible) characterize it as using an LLM role simulator to generate behavior distributions for roles and a graph-based interaction module that integrates those distributions with users' dynamic neighborhoods. Search-indexed summaries report experiments on two real-world datasets and name Sina Weibo and Twitter. These are high-level claims, not enough to reproduce the experiment.

The article is closed access in the sources checked. The supplied anonymous artifact URL currently reports that the repository is expired, so its files, license, dependency list, exact model prompts, network preprocessing, action taxonomy, baselines, and metric definitions could not be inspected. Exact RoleSimLLM network/state/transition details are therefore **unknown**, not inferred from the title or secondary search snippets.

Our Stage 1 data are different in kind: 72 empirical multinomial policies indexed by model × our four behavioral roles × prompt style × baseline/high/low relevance. Each cell has 200 observations. These are action propensities for a fixed exposure decision, not a network model, edge-transmission law, or dynamic neighborhood policy. A fair *adaptation study* is feasible; faithful reproduction and a paper-faithful head-to-head are not currently feasible.

## 1. What can and cannot be established about RoleSimLLM

| Aspect | Supported from available sources | Not verifiable without article methods/code |
|---|---|---|
| Publication | Jiaxing Zheng, Changqing Li, Peng Wu, and Liang X. Pan; *Information Processing & Management*, 63(5), article 104689, 2026; DOI 10.1016/j.ipm.2026.104689. | Full methods, appendices, hyperparameters, supplementary material. |
| Main design | Role-based LLM-driven agents; an LLM role simulator generates behavior distributions; a graph-based interaction module combines these with dynamic neighborhoods. | Exact role inventory, role assignment method, user-state variables, prompt text, distribution parameterization, sampling frequency, update equations. |
| Network | A graph and changing/dynamic neighborhoods are part of the described framework. | Directedness, edge semantics/weights, exposure selection, propagation schedule, stopping rule, seeding, and whether the graph is a social-follow or observed diffusion graph. |
| Agent states/actions | Role traits and neighborhood context affect simulated behavior, according to the indexed description. | Exact action classes and state transitions. In particular, it is not established whether the paper has IGNORE/ENGAGE/RESHARE equivalents. |
| Probability mechanism | Role-conditioned behavior distributions are reported at a conceptual level. | Whether generated once or per exposure, how they depend on local state, how individual heterogeneity is sampled, calibration, and randomness handling. |
| Data | Indexed publisher text identifies two real-world datasets and names Sina Weibo and Twitter. | Dataset identifiers, collection windows, sample sizes, licenses, preprocessing, train/test splits, graph construction, and whether both platforms supply topology and cascade traces. |
| Evaluation | The indexed description says experiments assess effectiveness and efficiency. | Exact baselines, metrics, definitions, statistical procedures, and numerical results. These are not asserted here. |
| Dependencies | The approach uses LLMs and graph-based simulation. | Language, packages, model/provider/version, weights, API requirements, compute, license, and reproducible environment. |
| Code | Supplied link: [anonymous artifact RoleSimLLM-D67B](https://anonymous.4open.science/r/RoleSimLLM-D67B/). At audit time, the page said “The repository is expired.” | Source, commit, README, requirements, license, data-access scripts, and executable reproduction. |

The supplied artifact page is an important reproducibility blocker: the audit could not inspect source code. The publisher landing page returned a 403/captcha; OpenAlex and Semantic Scholar report no open PDF/abstract; the Elsevier text-mining endpoint did not provide accessible methods text. Search-index snippets support only the limited high-level statements above. The snippets are not treated as an authoritative substitute for the unavailable methods section.

## 2. Published baselines and evaluation metrics

### What was in RoleSimLLM

The exact baseline names and metric definitions **could not be verified** from the accessible article record or expired anonymous source. The article's reference metadata includes related work such as S3, Gensim, OASIS, and CasFlow, but a citation in a bibliography does not establish that a method was evaluated as a baseline. No method is labeled an actual RoleSimLLM baseline in this report.

### Baselines recommended for our own adaptation

These are proposed comparators, not claims about RoleSimLLM's experiments:

1. **Stage 1 conditional policy (primary behavioral arm):** sample IGNORE/ENGAGE/RESHARE from the raw empirical policy for model × role × prompt × relevance.
2. **Stage 1 baseline arm:** use the measured role/prompt/model distribution without personal context. Do not mix it into high/low policies.
3. **Role-only empirical policy:** marginalize the Stage 1 contextual observations over relevance using a predeclared weighting rule; this tests the incremental relevance signal.
4. **Global empirical action-rate control:** one pooled action distribution, ignoring roles and relevance.
5. **Independent Cascade (IC):** conventional stochastic forwarding comparator; fit or set edge transmission probabilities using training data or a declared sensitivity grid, never test cascades.
6. **Linear Threshold (LT):** conventional threshold comparator with a fixed, documented weight and threshold-generation procedure. Treat as a distinct model, not as action-policy-equivalent to IC.

Kempe, Kleinberg, and Tardos formalized and generalized the Independent Cascade and Linear Threshold models for influence maximization in *Maximizing the Spread of Influence through a Social Network* (KDD 2003; DOI 10.1145/956750.956769). The IC model originates with Goldenberg, Libai & Muller (2001, *Marketing Letters* 12:211–223) and the threshold model with Granovetter (1978, *American Journal of Sociology* 83:1420–1443). (Attribution corrected 2026-11-27.) Their source problem is influence maximization; using IC/LT here is a conventional diffusion-mechanism baseline, not a claim that the original paper evaluated this social-simulation task.

## 3. Compatibility with our 72 conditional policies

Stage 1 has 3 LLMs × 4 roles × 2 prompts × 3 policy conditions = **72 cells**, each with **n=200**. The raw counts/probabilities are preserved in `analysis/stage1_main_v1/action_probabilities.csv` and `policies_raw.json`; smoothed sensitivity estimates are separate. Our role labels are viewer, socializer, sharer, and debater. Our model responses use the mutually exclusive actions IGNORE, ENGAGE, and RESHARE.

| Dimension | RoleSimLLM, as presently verifiable | Stage 1 policy table | Compatibility |
|---|---|---|---|
| Behavioral unit | Role-level behavior distributions integrated with graph/dynamic-neighborhood context. | Per-exposure categorical action probabilities. | Conceptually related; not parameter-identical. |
| Roles | Role-based; exact taxonomy unavailable. | Viewer/socializer/sharer/debater with fixed descriptions. | No exact role mapping established. |
| Conditional inputs | Dynamic neighborhoods are reported; other inputs unknown. | Model, role, prompt, and baseline/high/low personal-relevance condition. | Stage 1 adds explicit model/prompt and stable-interest relevance dimensions. |
| Network propagation | Graph-based interaction module is reported; transition semantics unknown. | No network propagation in Stage 1. | Must be separately specified for Stage 2. |
| Action space | Exact paper action labels unavailable. | IGNORE, ENGAGE, RESHARE. | Only a proposed semantic mapping is possible: IGNORE=no visible action; ENGAGE=visible non-forwarding action; RESHARE=forwarding. Not an established equivalence. |
| Probability source | Role simulator-generated distributions, per indexed description. | Empirical response frequencies from 14,400 collected decisions. | Both are distributions, but one is generated by a different mechanism and the other is measured from this experiment. |
| Inference | Dynamic graph context apparently matters. | At exposure, select a stored policy by role/model/prompt and whether topic matches stable interests. | Adaptable, but not a reproduction. |

`ENGAGE` is explicitly defined in our prompt as a visible reaction/discussion without distributing the post; `RESHARE` distributes it. Thus the defensible Stage 2 mapping is: all three actions are recorded as outcomes, but **only RESHARE creates new post exposures**. ENGAGE can be an observable side event, not an activation, unless a separately justified interaction mechanism is preregistered. Mapping ENGAGE to propagation would inflate cascade reach and would not follow our Stage 1 operational definition.

Relevance is also not a neighborhood state. It is determined from an agent's stable interests and the post's annotated topic. Dynamic exposure/neighborhood effects belong in Stage 2's network layer, separate from the Stage 1 action policy.

## 4. Reproducibility and dependency assessment

**Direct reproduction: currently not feasible.** The missing paper methods and inaccessible artifact prevent confirmation of the model, exact prompts, network files, agent-state schema, propagation algorithm, baselines, metrics, dependency versions, data license, and run commands. The paper's closed-access status and the expired anonymous repository preclude an honest code-level reproduction audit. Do not recreate presumed RoleSimLLM details from search summaries.

**A local adaptation: feasible, but should be named explicitly.** Our adaptation can combine the verified Stage 1 policies with a transparent network simulator. It should not be called a RoleSimLLM reproduction, and any comparison should say “Stage 1 policy diffusion versus conventional baselines; RoleSimLLM motivates role-conditioned distributions.” If the authors restore public source and full methods later, perform a version-specific reproduction audit first.

## 5. Proposed fair Stage 2 evaluation (design only; no implementation)

### 5.1 Freeze the environment before comparing policies

- Select and archive one directed graph plus a data dictionary. A documented public option is SNAP's Higgs Twitter event data, which provides a follower/social graph and separate retweet, reply, and mention networks. Its documentation warns that edge direction depends on the propagation interpretation; explicitly orient follower and retweet edges, and keep graph layers separate.
- If using an induced subgraph, publish the sampling rule, node/edge counts, connected-component rule, and exact node mapping. Do not imply this is RoleSimLLM's Twitter dataset.
- Fix and publish seed nodes, post/topic assignments, agent-role assignments, interest profiles, and exposure schedule. Use common random numbers (the same per-replicate seeds) across methods.
- Use the same graph, initial seeds, posts, exposure eligibility, horizon, tie handling, and stopping rule for every policy and conventional baseline.
- Give agents stable interests and roles. Determine high/low relevance from the fixed topic taxonomy. Keep baseline as its own no-personal-context arm.


### 5.2 Methods to compare

| Label | Method | Purpose |
|---|---|---|
| P1 | Raw Stage 1 conditional policy; only RESHARE forwards. | Primary LLM/prompt → behavioral action policy. |
| P2 | Same raw policies, but relevance condition marginalized (predeclared weights). | Isolate value of explicit contextual relevance. |
| P3 | Role/model/prompt baseline policy, ignoring personal interests. | Test personalized-context contribution against the Stage 1 baseline arm. |
| P4 | One global empirical action distribution. | Ablation for role/model/context structure. |
| B1 | Independent Cascade, with edge probabilities estimated only on training cascades or swept over a declared range. | Classical stochastic propagation reference. |
| B2 | Linear Threshold, with fixed threshold/edge-weight generation and sensitivity analysis. | Threshold-aggregation reference. |
| R-inspired | Role-conditioned stochastic policies + dynamic neighborhood inputs, only if article/code later clarifies the missing mechanism. | Clearly labeled adaptation, not RoleSimLLM reproduction. |

Do not tune any method against the evaluation cascades. If no independent observed diffusion traces are available for this project, state that the comparison is a mechanistic simulation study and use declared parameter sweeps rather than claiming predictive validation.

### 5.3 Metrics

Report distributions over paired graph/seed replicates, with confidence intervals from the replicate level (not each node treated as an independent replicate):

- **Reach:** unique exposed nodes / eligible population; also report count.
- **Cascade size:** unique exposed nodes, explicitly stating whether initial seeds are included.
- **Cascade depth:** maximum shortest-path propagation time from a seed, with the time-step convention stated.
- **Resharing:** total RESHARE events, unique resharing agents, and reshare fraction among exposed agents.
- **Cascade duration:** time steps to extinction or censoring at a fixed horizon.
- **Branching:** new exposures per reshare event and proportion of resharing events producing at least one new exposure.
- **Variability:** replicate mean/median, standard deviation, interquartile range, and percentile intervals; use paired differences across common seeds.
- **Optional structure outcomes:** reach by role, role-level cascade-size contribution, and concentration of exposure across roles.


For role-level Shapley attribution, define the value function in advance (recommended: expected unique reach at fixed horizon). Define coalitions by the role policy being enabled versus replaced with a stated reference policy; compute all $2^4$ coalitions with common replicate seeds. Report Monte Carlo uncertainty and do not interpret attribution as a causal human effect. Avoid attributing changes to a role unless the coalition intervention is explicit.

### 5.4 Smoothing and uncertainty

Primary runs should sample from raw empirical probabilities. Run smoothing only as a separate sensitivity arm, for example a Jeffreys Dirichlet prior with $\alpha=0.5$ pseudocount per action, and label the parameter. Preserve Stage 1 raw counts and zero cells. Separately propagate policy uncertainty by drawing each conditional policy vector from a Dirichlet posterior based on its counts; do not conflate this with replicate-to-replicate simulation variability.


## 6. Risks

1. **Benchmark overclaim:** the direct article methods and source cannot be inspected; do not call the adaptation a reproduction.
2. **Action-semantic mismatch:** ENGAGE is non-forwarding in our operationalization; only RESHARE should expand reach.
3. **Different role taxonomies:** no validated mapping from our four roles to RoleSimLLM roles is available.
4. **Dataset mismatch:** “Weibo” and “Twitter” are only platform names in the indexed summary; exact source datasets, graph layers, collection periods, and licensing are unknown.
5. **Selection and leakage:** fitting baseline parameters or selecting seeds on the test cascades would invalidate head-to-head comparisons.
6. **Network effect confounding:** topology, edge direction, exposure ordering, and post ranking can dominate action policies; freeze these across methods.
7. **Policy uncertainty:** a cell's empirical action probabilities are Stage 1 estimates, not ground-truth human propensities. Smoothing changes probabilities and must remain a named sensitivity condition.
8. **Scale mismatch:** Stage 1 covers ten neutral posts and 20 repeats per exact scenario; it does not estimate arbitrary topic/content effects or social influence from neighbors.
9. **Shapley ambiguity:** role attribution is undefined until the coalition intervention and outcome value are specified.
10. **Data and license constraints:** confirm redistribution/use rights for any selected graph and event dataset before a benchmark release.

## 7. Final recommendation

**Recommendation: use another baseline for the executable benchmark; retain RoleSimLLM as related work and a future adaptation target.** Do not attempt direct reproduction while the anonymous repository is expired and the article methods are not inspectable. The proposed Stage 2 study can fairly compare the Stage 1 empirical policy with role-agnostic/marginalized policy ablations and classical IC/LT mechanisms on the same archived graphs, seed sets, exposure process, and random seeds. Call the role/neighborhood hybrid a “RoleSimLLM-inspired adaptation” only after explicitly documenting its new rules.

Before any simulator code is written, confirm: (a) the graph dataset and edge direction, (b) the exact meaning of exposure, (c) whether ENGAGE remains non-propagating, (d) role/profile assignment and interest sampling, (e) seed-node and horizon protocol, (f) baseline parameter fitting/sweep, and (g) the Shapley coalition value function. This task made no changes to Stage 1, its probabilities, prompts, or code and made no API calls.

## Sources and access notes

- Zheng, J., Li, C., Wu, P., & Pan, L. (2026). *RoleSimLLM: Towards large-scale and comprehensive social propagation simulation via role-based LLM-driven agents*. Information Processing & Management, 63(5), 104689. [DOI](https://doi.org/10.1016/j.ipm.2026.104689). Bibliographic metadata verified with [Crossref](https://api.crossref.org/works/10.1016/j.ipm.2026.104689) and [OpenAlex](https://api.openalex.org/works/https://doi.org/10.1016/j.ipm.2026.104689); full article was not accessible in this audit.
- [Supplied anonymous RoleSimLLM artifact](https://anonymous.4open.science/r/RoleSimLLM-D67B/). Checked 2026-11-27; repository page reported expired.
- [Kempe, Kleinberg, & Tardos (2003), DOI 10.1145/956750.956769](https://doi.org/10.1145/956750.956769), foundational influence-maximization work on Independent Cascade and Linear Threshold models.
- [SNAP Higgs Twitter Dataset](https://snap.stanford.edu/data/higgs-twitter.html), documented network layers and activity timestamps; candidate data source for a reproducible adaptation, not claimed to be RoleSimLLM's dataset.
- Search-indexed publisher text was used only for the high-level framework description and the Weibo/Twitter names. Exact baseline methods, metrics, and dependencies remain unverified.
