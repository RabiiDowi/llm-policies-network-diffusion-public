"""Stage 1 policies for Stage 2 v2: plug-in, post-cluster bootstrap, smoothed (protocol §5, amendment S2).

Stage 1 files are opened read-only. Draw 0 is the exported raw policy (verified equal
to the counts rebuilt from decisions.csv). Draws b >= 1 resample the 10 Stage 1 posts
with replacement; one post vector per draw is shared across every model, role, prompt,
and condition, preserving the paired Stage 1 structure.

Limitation (documented, not fixable by more draws): with 10 post clusters the percentile
bootstrap under-covers; intervals derived from it are approximate.
"""

import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from .streams import stream

ACTIONS = ("IGNORE", "ENGAGE", "RESHARE")
CONDITIONS = ("baseline", "high", "low")
DECISIONS = Path("data/raw/stage1_main_v1/decisions.csv")
RAW_POLICIES = Path("analysis/stage1_main_v1/policies_raw.json")
SMOOTHED_POLICIES = Path("analysis/stage1_main_v1/policies_smoothed.json")


def file_sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_post_counts(path=DECISIONS):
    """post_id -> (model, role, prompt, condition) -> Counter(action)."""
    counts = defaultdict(lambda: defaultdict(Counter))
    with Path(path).open("r", newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            condition = "baseline" if row["experimental_arm"] == "baseline" else row["relevance_condition"]
            if condition not in CONDITIONS or row["action"] not in ACTIONS:
                raise ValueError(f"Unexpected Stage 1 row: {condition}, {row['action']}")
            key = (row["model_name"], row["role"], row["prompt_type"], condition)
            counts[int(row["post_id"])][key][row["action"]] += 1
    return {post: dict(cells) for post, cells in counts.items()}


def _probabilities(counter):
    total = sum(counter[a] for a in ACTIONS)
    return {a: counter[a] / total for a in ACTIONS}


class PolicyDraw:
    """Counts and probabilities for every (model, role, prompt, condition) cell."""

    def __init__(self, draw, cell_counts, label):
        self.draw = draw
        self.label = label
        self.counts = {key: Counter({a: c[a] for a in ACTIONS}) for key, c in cell_counts.items()}
        self.table = {key: _probabilities(c) for key, c in self.counts.items()}

    def get(self, model, role, prompt, condition):
        key = (model, role, prompt, condition)
        if key not in self.table:
            raise KeyError(f"Missing Stage 1 policy cell: {key}")
        return self.table[key]

    def pooled(self):
        """Unweighted mean of the cell probabilities. Every Stage 1 cell has n = 200 in the
        plug-in draw, so for raw policies this equals pooled counts / 14,400 exactly; it also
        defines the pooled arm consistently for smoothed and topic-cluster policies."""
        cells = list(self.table.values())
        return {a: sum(c[a] for c in cells) / len(cells) for a in ACTIONS}

    def digest(self):
        payload = json.dumps(sorted((list(k), [v[a] for a in ACTIONS]) for k, v in self.counts.items()))
        return hashlib.sha256(payload.encode()).hexdigest()


def plugin_draw(post_counts, raw_policies_path=RAW_POLICIES):
    total = defaultdict(Counter)
    for cells in post_counts.values():
        for key, counter in cells.items():
            total[key].update(counter)
    draw = PolicyDraw(0, total, "plugin_raw")
    exported = json.loads(Path(raw_policies_path).read_text(encoding="utf-8"))["policies"]
    if len(exported) != len(draw.table):
        raise ValueError("Exported policy count differs from rebuilt counts")
    for policy in exported:
        key = (policy["model"], policy["role"], policy["prompt"], policy["relevance_condition"])
        for action in ACTIONS:
            if draw.counts[key][action] != policy["action_counts"][action]:
                raise ValueError(f"Rebuilt counts differ from exported policy for {key}")
            if abs(draw.table[key][action] - policy["probabilities"][action]) > 1e-12:
                raise ValueError(f"Rebuilt probability differs from exported policy for {key}")
    return draw


def bootstrap_posts(draw, posts):
    """Primary (approved) scheme: resample the 10 posts with replacement."""
    rng = stream("policy_bootstrap", draw=int(draw))
    return [rng.choice(posts) for _ in posts]


def bootstrap_topic_posts(draw, post_topic):
    """Sensitivity scheme: resample the 8 topic clusters with replacement and include every
    post of each selected topic (posts 1/7 and 2/10 share topics and move together)."""
    topics = sorted(set(post_topic.values()))
    members = {t: sorted(p for p, pt in post_topic.items() if pt == t) for t in topics}
    rng = stream("policy_bootstrap", draw=int(draw), cluster="topic")
    return [post for _ in topics for post in members[rng.choice(topics)]]


def bootstrap_draw(post_counts, draw, cluster="post", post_topic=None):
    """One shared resampled post multiset per draw, applied to every model, role, prompt and
    condition, so dependence between conditions (and cells) induced by posts is preserved."""
    if draw < 1:
        raise ValueError("Bootstrap draws start at 1; draw 0 is the plug-in policy")
    if cluster == "post":
        sampled = bootstrap_posts(draw, sorted(post_counts))
    elif cluster == "topic":
        if post_topic is None:
            raise ValueError("Topic-cluster bootstrap needs the post -> topic map")
        sampled = bootstrap_topic_posts(draw, post_topic)
    else:
        raise ValueError(f"Unknown bootstrap cluster: {cluster}")
    total = defaultdict(Counter)
    for post in sampled:
        for key, counter in post_counts[post].items():
            total[key].update(counter)
    draw_obj = PolicyDraw(draw, total, f"{cluster}_cluster_bootstrap")
    draw_obj.sampled_posts = tuple(sampled)
    return draw_obj


def smoothed_draw(path=SMOOTHED_POLICIES):
    """Jeffreys-smoothed sensitivity policies (probabilities only; counts kept raw)."""
    exported = json.loads(Path(path).read_text(encoding="utf-8"))["policies"]
    cells = {}
    for policy in exported:
        key = (policy["model"], policy["role"], policy["prompt"], policy["relevance_condition"])
        cells[key] = Counter(policy["action_counts"])
    draw = PolicyDraw(-1, cells, "jeffreys_smoothed_sensitivity")
    for policy in exported:
        key = (policy["model"], policy["role"], policy["prompt"], policy["relevance_condition"])
        draw.table[key] = {a: float(policy["probabilities"][a]) for a in ACTIONS}
    return draw
