# Design note: contextual Stage 1 policies and future diffusion

This note proposes an interface for a future Stage 2; it does not implement or
revise Stage 2, network diffusion, or four-role Shapley attribution.

## Candidate policy representation

Stage 1 should retain empirical action probabilities conditional on model,
behavioral role, prompt condition, post topic, and user-interest relevance. A
future agent record would include stable interests; a post would carry a
controlled topic label. At exposure time, Stage 2 could derive whether the
post topic matches an agent's interests and use the corresponding
context-conditioned action distribution. `RESHARE` would then create exposures
according to the already-defined network propagation rule, while `ENGAGE` and
`IGNORE` would not forward the post unless the approved diffusion protocol says
otherwise.

## Data and interface changes Stage 2 would likely require

- **Individual interests:** yes, stored as stable attributes on synthetic
  agents and crossed independently with behavioral role.
- **Post topic metadata:** yes, with a deterministic topic taxonomy shared
  between Stage 1 posts and Stage 2 content.
- **Context-conditioned action probabilities:** yes, estimated from validated
  contextual Stage 1 decisions, with uncertainty retained rather than reducing
  the data to a single modal action.
- **Policy lookup/sampling:** yes. Lookup would use agent model/role/prompt
  policy plus the post topic/relevance condition at each exposure. Sampling
  would draw from the relevant action distribution; missing/uncertain cells
  need a predeclared fallback and sensitivity analysis.

The current project has a policy-table builder but no network diffusion or
Shapley implementation. The new pilot's outputs should not be fed into Stage 2
until the network propagation semantics, policy lookup, uncertainty treatment,
and how to aggregate over profile interests are approved. Four-role Shapley
attribution would additionally require a defined diffusion outcome and a
coalition-value function; contextual agent interests alone do not define either.
