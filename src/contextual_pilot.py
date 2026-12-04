"""Pure design/configuration helpers for the isolated contextual pilot."""

import hashlib
import random
from collections import Counter
from pathlib import Path

import yaml


CONFIG_FILES = (
    "config/experiment.yaml",
    "config/roles.yaml",
    "config/prompts.yaml",
    "config/posts.yaml",
    "config/agent_profiles_contextual.yaml",
    "config/contextual_posts.yaml",
    "config/prompts_contextual.yaml",
    "src/contextual_pilot.py",
    "src/model_clients/openrouter_client.py",
    "src/validate_output.py",
    "src/run_contextual_pilot.py",
    "config/stage1_main.yaml",
    "src/run_stage1_main.py",
)
SOCIAL_CONTEXT = "This is an ordinary feed view, with no additional social cues or engagement information."
CONTEXTUAL_VERSION = "contextual-pilot-v3"
DESIGN_ORDER_SEED = 20261120


def _read_yaml(root, relative_path):
    with (Path(root) / relative_path).open("r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def _compute_config_hash(root):
    digest = hashlib.sha256()
    for relative_path in CONFIG_FILES:
        path = Path(root) / relative_path
        digest.update(relative_path.encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    digest.update(CONTEXTUAL_VERSION.encode("utf-8"))
    return digest.hexdigest()


def load_contextual_configuration(root="."):
    experiment = _read_yaml(root, "config/experiment.yaml")
    roles = _read_yaml(root, "config/roles.yaml")
    baseline_prompts = _read_yaml(root, "config/prompts.yaml")
    original_posts = _read_yaml(root, "config/posts.yaml")["posts"]
    profile_config = _read_yaml(root, "config/agent_profiles_contextual.yaml")
    contextual_post_config = _read_yaml(root, "config/contextual_posts.yaml")
    contextual_prompts_config = _read_yaml(root, "config/prompts_contextual.yaml")

    topic_posts = contextual_post_config["posts"]
    if len(original_posts) != len(topic_posts):
        raise ValueError("Contextual post metadata must cover every original post.")
    for index, (original, contextual) in enumerate(zip(original_posts, topic_posts), start=1):
        if contextual["post_id"] != index or contextual["text"] != original:
            raise ValueError(
                f"Contextual post {index} must preserve the original post text and ordering."
            )

    interest_labels = profile_config["interest_labels"]
    profile_pairs = profile_config["profile_pairs"]
    topic_by_post = {post["post_id"]: post["topic"] for post in topic_posts}
    if len(profile_pairs) != len(topic_posts):
        raise ValueError("Exactly one matched focal-interest pair is required per post.")
    pair_by_post = {}
    pair_ids = set()
    post_topics = set(topic_by_post.values())
    for pair in profile_pairs:
        required = {
            "pair_id", "post_id", "focal_interest", "replacement_interest",
            "background_interests", "personal_description",
        }
        missing = required - set(pair)
        if missing:
            raise ValueError(f"Matched profile pair missing fields: {sorted(missing)}")
        post_id = pair["post_id"]
        if post_id in pair_by_post or post_id not in topic_by_post:
            raise ValueError(f"Duplicate or unknown post ID in profile pairs: {post_id}")
        if pair["pair_id"] in pair_ids:
            raise ValueError(f"Duplicate matched profile pair ID: {pair['pair_id']}")
        pair_ids.add(pair["pair_id"])
        if pair["focal_interest"] != topic_by_post[post_id]:
            raise ValueError(f"Focal interest must match the annotated topic for post {post_id}.")
        if pair["focal_interest"] not in interest_labels:
            raise ValueError(f"Unknown focal interest: {pair['focal_interest']}")
        replacement = pair["replacement_interest"]
        if replacement in post_topics:
            raise ValueError(
                f"Replacement interest {replacement!r} is a topic in the post bank; "
                "it is not a suitable low-relevance contrast."
            )
        if replacement not in interest_labels:
            raise ValueError(f"Unknown replacement interest: {replacement}")
        backgrounds = pair["background_interests"]
        if len(backgrounds) != 2 or len(set(backgrounds)) != 2:
            raise ValueError("Each profile pair requires exactly two distinct background interests.")
        if pair["focal_interest"] in backgrounds or replacement in backgrounds:
            raise ValueError("Focal, replacement, and background interests must be distinct.")
        if any(topic in backgrounds for topic in post_topics):
            raise ValueError("Background interests must be outside the post-topic taxonomy.")
        if any(interest not in interest_labels for interest in backgrounds):
            raise ValueError("Every background interest needs a configured display label.")
        pair_by_post[post_id] = pair
    if set(pair_by_post) != set(topic_by_post):
        raise ValueError("Matched profile pairs must cover every post exactly once.")

    if set(experiment["roles"]) != set(roles):
        raise ValueError("Experiment roles and role-description configuration differ.")
    for prompt_type in experiment["prompt_types"]:
        if prompt_type not in baseline_prompts or prompt_type not in contextual_prompts_config:
            raise ValueError(f"Missing prompt type configuration: {prompt_type}")

    return {
        "experiment": experiment,
        "roles": roles,
        "baseline_prompts": baseline_prompts,
        "contextual_prompts": contextual_prompts_config,
        "profile_pairs": pair_by_post,
        "interest_labels": interest_labels,
        "topic_posts": topic_posts,
        "social_context": SOCIAL_CONTEXT,
        "config_hash": _compute_config_hash(root),
    }


def build_design_matrix(configuration, repetitions=1, shuffle_seed=DESIGN_ORDER_SEED):
    if repetitions < 1:
        raise ValueError("repetitions must be at least one")
    design = []
    experiment = configuration["experiment"]
    for model_name, model_info in experiment["models"].items():
        for role in experiment["roles"]:
            for prompt_type in experiment["prompt_types"]:
                for post in configuration["topic_posts"]:
                    pair = configuration["profile_pairs"][post["post_id"]]
                    for repetition in range(1, repetitions + 1):
                        design.append(
                            _scenario_row(
                                model_name=model_name,
                                model_id=model_info["id"],
                                role=role,
                                prompt_type=prompt_type,
                                post=post,
                                repetition=repetition,
                                arm="baseline",
                                config_hash=configuration["config_hash"],
                            )
                        )
                        for relevance in ("high", "low"):
                            focal = pair["focal_interest"] if relevance == "high" else pair["replacement_interest"]
                            interests = list(pair["background_interests"]) + [focal]
                            profile = {
                                "profile_id": f"{pair['pair_id']}_{relevance}",
                                "pair_id": pair["pair_id"],
                                "interest_set": pair["pair_id"],
                                "interests": interests,
                                "focal_interest": pair["focal_interest"],
                                "replacement_interest": pair["replacement_interest"],
                                "background_interests": list(pair["background_interests"]),
                                "personal_description": pair["personal_description"],
                            }
                            design.append(
                                _scenario_row(
                                    model_name=model_name,
                                    model_id=model_info["id"],
                                    role=role,
                                    prompt_type=prompt_type,
                                    post=post,
                                    repetition=repetition,
                                    arm="contextual",
                                    profile=profile,
                                    relevance=relevance,
                                    config_hash=configuration["config_hash"],
                                    interest_labels=configuration["interest_labels"],
                                )
                            )
    random.Random(shuffle_seed).shuffle(design)
    for order, scenario in enumerate(design, start=1):
        scenario["design_order"] = order
    return design


def _scenario_row(
    *, model_name, model_id, role, prompt_type, post, repetition, arm,
    config_hash, profile=None, relevance="not_applicable", interest_labels=None,
):
    interest_labels = interest_labels or {}
    interests = profile["interests"] if profile else []
    return {
        "model_name": model_name,
        "model_id": model_id,
        "role": role,
        "prompt_type": prompt_type,
        "profile_id": profile["profile_id"] if profile else "",
        "pair_id": profile["pair_id"] if profile else "",
        "interest_set": profile["interest_set"] if profile else "",
        "personal_description": profile["personal_description"] if profile else "",
        "focal_interest": interest_labels.get(profile["focal_interest"], "") if profile else "",
        "replacement_interest": interest_labels.get(profile["replacement_interest"], "") if profile else "",
        "background_interests": "; ".join(interest_labels[item] for item in profile["background_interests"]) if profile else "",
        "user_interests": "; ".join(interest_labels[item] for item in interests) if profile else "",
        "social_context": SOCIAL_CONTEXT if profile else "",
        "post_id": post["post_id"],
        "post_topic": post["topic"],
        "post_text": post["text"],
        "relevance_condition": relevance,
        "experimental_arm": arm,
        "repetition": repetition,
        "design_order": 0,
        "attempt_id": 0,
        "raw_response": "",
        "action": "",
        "is_valid": False,
        "error_type": "",
        "error_status": "",
        "inference_parameters": "",
        "config_hash": config_hash,
        "prompt_hash": "",
    }


def render_scenario_prompt(scenario, configuration):
    role_description = configuration["roles"][scenario["role"]]["description"]
    if scenario["experimental_arm"] == "baseline":
        template = configuration["baseline_prompts"][scenario["prompt_type"]]
        prompt = template.format(
            role_description=role_description,
            post_text=scenario["post_text"],
        )
    else:
        template = configuration["contextual_prompts"][scenario["prompt_type"]]
        prompt = template.format(
            role_description=role_description,
            personal_description=scenario["personal_description"],
            user_interests=scenario["user_interests"],
            social_context=configuration["social_context"],
            post_text=scenario["post_text"],
        )
    scenario["prompt_hash"] = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
    return prompt


def design_matrix_counts(design):
    return Counter(
        (row["model_name"], row["role"], row["prompt_type"], row["experimental_arm"], row["relevance_condition"])
        for row in design
    )


def validate_design_matching(design):
    """Verify role-independent matched focal-interest pairs and all other fixed factors."""
    grouped = {}
    contextual_blocks = set()
    baseline_blocks = set()
    for row in design:
        block = (
            row["model_name"], row["role"], row["prompt_type"],
            row["post_id"], row["repetition"],
        )
        if row["experimental_arm"] == "baseline":
            baseline_blocks.add(block)
            continue
        if row["experimental_arm"] != "contextual":
            raise ValueError(f"Unknown experimental arm: {row['experimental_arm']}")
        contextual_blocks.add(block)
        key = (row["model_name"], row["role"], row["prompt_type"], row["post_id"], row["repetition"], row["pair_id"])
        grouped.setdefault(key, []).append(row)

    if baseline_blocks != contextual_blocks:
        raise ValueError("Baseline and contextual arms are not matched on model/role/prompt/post/repetition.")

    for key, rows in grouped.items():
        pair = {row["relevance_condition"]: row for row in rows}
        if len(rows) != 2 or set(pair) != {"high", "low"}:
            raise ValueError(f"Matched focal-interest pair incomplete for {key}.")
        high, low = pair["high"], pair["low"]
        invariant_fields = (
            "model_name", "model_id", "role", "prompt_type", "pair_id", "interest_set",
            "personal_description", "background_interests", "social_context", "post_id",
            "post_topic", "post_text", "experimental_arm", "repetition",
            "inference_parameters", "config_hash",
        )
        for field in invariant_fields:
            if high[field] != low[field]:
                raise ValueError(f"Matched pair {key} differs in invariant field {field}.")
        if high["focal_interest"] != low["focal_interest"]:
            raise ValueError(f"Matched pair {key} does not share the focal topic.")
        if high["replacement_interest"] != low["replacement_interest"]:
            raise ValueError(f"Matched pair {key} does not share the replacement topic.")
        backgrounds = set(high["background_interests"].split("; "))
        high_interests = set(high["user_interests"].split("; "))
        low_interests = set(low["user_interests"].split("; "))
        expected_high = backgrounds | {high["focal_interest"]}
        expected_low = backgrounds | {low["replacement_interest"]}
        if high_interests != expected_high or low_interests != expected_low:
            raise ValueError(f"Matched pair {key} changes interests beyond the one focal item.")
        if high_interests & low_interests != backgrounds:
            raise ValueError(f"Matched pair {key} has unexpected shared/differing interests.")

    return True
