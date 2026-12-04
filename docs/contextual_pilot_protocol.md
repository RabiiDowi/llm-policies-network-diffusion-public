# Context-aware exploratory pilot protocol

This protocol is separate from the original Stage 1 configuration. It does not
change the original prompts, roles, posts, or final experiment design. The
runner requires explicit API-cost confirmation and writes only to
`data/raw/contextual_pilot/`.

## Controlled profile assignment

The role is configured independently of the personal-interest pair. For each
post, the runner creates a matched high/low pair and crosses that same pair
with every model, role, prompt type, and repetition. Within a pair, the role,
short personal background, social context, and two background interests are
identical. Only the single focal interest changes: the high profile receives
the post's annotated topic; the low profile receives an unrelated replacement
interest outside the post-topic taxonomy. The interests are displayed once in
the prompt. Pair-specific background hobbies are also outside that taxonomy.

The relevance rule is mechanical: a contextual scenario is **high** when its
focal interest matches the post topic and **low** when that one interest is
replaced. The relevance label is logged for analysis but never shown to the
model. The replacement and background terms are checked against the post-topic
taxonomy. Each role receives the same post-specific pairs, so interest
assignment is not stereotyped by role.

## Post-topic mapping

The contextual post file preserves the original post text and ordering. The
runner verifies this before constructing scenarios.

| Post ID | Annotated topic |
|---:|---|
| 1 | books and reading |
| 2 | local food businesses |
| 3 | university activities |
| 4 | community activities |
| 5 | public spaces |
| 6 | fitness |
| 7 | books and reading |
| 8 | photography |
| 9 | public transport |
| 10 | local food businesses |

Post 8 is classified by the workshop's primary subject (photography), not its
venue. Topic taxonomy choices remain a methodological assumption to review.

## Matched pilot matrix and request count

At the default two repetitions, there are 24 model × role × prompt cells. For
each cell:

| Arm | Scenarios per model × role × prompt cell |
|---|---:|
| Baseline (original role-only prompt) | 10 posts × 2 repetitions = 20 |
| Context-aware, high relevance | 10 posts × 1 matched high profile × 2 repetitions = 20 |
| Context-aware, low relevance | 10 posts × 1 matched low profile × 2 repetitions = 20 |
| **Total** | **60 requests** |

Across 3 models × 4 roles × 2 prompt styles, this is **1,440 first-attempt API
requests**: 480 baseline, 480 high-relevance contextual, and 480
low-relevance contextual. With the default five-attempt ceiling, the theoretical
maximum is 7,200 requests. Invalid responses and transient API failures count against the
same per-scenario attempt ceiling. Permanent HTTP errors stop the run. The
runner prints this complete matrix and count before making requests; a
`--repetitions` override recalculates both.

Each baseline scenario is matched on model, role, prompt type, post, and
repetition with the contextual profile scenarios. Model/arm/scenario execution
order is shuffled by a fixed seed (`20261120`) and logged as `design_order`.
The baseline prompt is the existing role-only prompt. Contextual concise and
detailed prompts use the same role, personal description, interests, neutral
feed context, post, and action definitions; detailed adds only neutral guidance.

## Interpretation limits

The pilot tests whether changing one focal interest to match the post topic changes
observed actions; it does not prove that the resulting distribution is more
realistic or human-like. Baseline/contextual differences also include longer
prompt wording and the explicit neutral-feed sentence. The high/low contrast
isolates the focal-interest text within each pair, but does not estimate effects
of other profile-background interests. Results are exploratory,
conditioned on this small, fixed, neutral post bank, and do not estimate
population-level human behavior. Action diversity is descriptive, not a quality
target. Use at least two repetitions for within-profile repeatability; the
runner's default is two. Review the topic taxonomy, profile wording, and
request/cost matrix before authorizing a run.
