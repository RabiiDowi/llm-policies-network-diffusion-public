import csv
import os
import yaml

from openai import RateLimitError, APIError

from model_clients.openrouter_client import (
    get_inference_parameters,
    get_model_response,
)
from validate_output import validate_action


OUTPUT_FILE = "data/raw/all_stage1_decisions.csv"
ATTEMPT_FILE = "data/raw/all_stage1_attempts.csv"
MAX_ATTEMPTS_PER_DECISION = 5


FIELDS = [
    "model_name",
    "model_id",
    "role",
    "prompt_type",
    "post_id",
    "post_text",
    "repetition",
    "attempt_id",
    "raw_response",
    "action",
]

ATTEMPT_FIELDS = FIELDS + ["is_valid"]


def ensure_parent(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)


def append_row(path, fields, row):

    ensure_parent(path)

    exists = (
        os.path.exists(path)
        and os.path.getsize(path) > 0
    )

    with open(
        path,
        "a",
        newline="",
        encoding="utf-8",
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=fields,
        )

        if not exists:
            writer.writeheader()

        writer.writerow(row)


def load_existing_results():

    if not os.path.exists(OUTPUT_FILE):
        return []

    with open(
        OUTPUT_FILE,
        "r",
        newline="",
        encoding="utf-8",
    ) as f:

        return list(csv.DictReader(f))


# Load configurations

with open(
    "config/experiment.yaml",
    "r",
    encoding="utf-8",
) as f:

    experiment = yaml.safe_load(f)


with open(
    "config/roles.yaml",
    "r",
    encoding="utf-8",
) as f:

    roles = yaml.safe_load(f)


with open(
    "config/prompts.yaml",
    "r",
    encoding="utf-8",
) as f:

    prompts = yaml.safe_load(f)


with open(
    "config/posts.yaml",
    "r",
    encoding="utf-8",
) as f:

    posts = yaml.safe_load(f)["posts"]


models = experiment["models"]

role_names = experiment["roles"]

prompt_types = experiment["prompt_types"]

FINAL_DECISIONS_PER_CELL = int(
    experiment["final_decisions_per_cell"]
)


# Balanced post repetitions

if FINAL_DECISIONS_PER_CELL % len(posts) != 0:

    raise ValueError(
        "final_decisions_per_cell must be divisible "
        "by number of posts."
    )


REPETITIONS_PER_POST = (
    FINAL_DECISIONS_PER_CELL // len(posts)
)


# Load checkpoint

results = load_existing_results()

completed = {

    (
        row["model_name"],
        row["role"],
        row["prompt_type"],
        int(row["post_id"]),
        int(row["repetition"]),
    )

    for row in results

}


print(
    "Existing valid decisions loaded:",
    len(results),
)

print("Maximum attempts per decision:", MAX_ATTEMPTS_PER_DECISION)


# Main experiment

for model_name, model_info in models.items():

    model_id = model_info["id"]
    print(
        f"Model request configuration: model_id={model_id} | "
        f"parameters={get_inference_parameters(model_id)}"
    )

    for role_name in role_names:

        role_description = roles[role_name]["description"]

        for prompt_type in prompt_types:

            print("\n" + "=" * 70)

            print(
                f"MODEL: {model_name} | "
                f"ROLE: {role_name} | "
                f"PROMPT: {prompt_type}"
            )

            print("=" * 70)

            for post_index, post_text in enumerate(
                posts,
                start=1,
            ):

                for repetition in range(
                    1,
                    REPETITIONS_PER_POST + 1,
                ):

                    key = (
                        model_name,
                        role_name,
                        prompt_type,
                        post_index,
                        repetition,
                    )

                    # Skip completed decisions

                    if key in completed:
                        continue

                    prompt = prompts[prompt_type].format(
                        role_description=role_description,
                        post_text=post_text,
                    )

                    for attempt_count in range(
                        1,
                        MAX_ATTEMPTS_PER_DECISION + 1,
                    ):

                        print(
                            f"{model_name} | "
                            f"{role_name} | "
                            f"{prompt_type} | "
                            f"Post {post_index}/{len(posts)} | "
                            f"Rep {repetition}/{REPETITIONS_PER_POST} | "
                            f"Attempt {attempt_count}"
                        )

                        try:

                            raw_response = get_model_response(
                                model_id=model_id,
                                prompt=prompt,
                            )

                        except RateLimitError:

                            print(
                                "Rate limit reached. "
                                "Progress is checkpointed."
                            )

                            raise SystemExit

                        except APIError as error:

                            status_code = getattr(error, "status_code", None)

                            print(
                                f"API error ({type(error).__name__}, "
                                f"HTTP {status_code!r})."
                            )

                            if status_code in (400, 401, 403, 404, 422):
                                print(
                                    "Non-retryable API error; stopping to avoid "
                                    "repeating a permanently unavailable model."
                                )
                                raise SystemExit(3)

                            if attempt_count == MAX_ATTEMPTS_PER_DECISION:
                                print(
                                    "API retry limit reached. Existing progress "
                                    "is checkpointed; rerun to resume."
                                )
                                raise SystemExit(4)

                            continue

                        action = validate_action(
                            raw_response
                        )

                        base = {

                            "model_name": model_name,

                            "model_id": model_id,

                            "role": role_name,

                            "prompt_type": prompt_type,

                            "post_id": post_index,

                            "post_text": post_text,

                            "repetition": repetition,

                            "attempt_id": attempt_count,

                            "raw_response": raw_response,

                            "action": action,

                        }

                        # Log every model response

                        append_row(
                            ATTEMPT_FILE,
                            ATTEMPT_FIELDS,
                            {
                                **base,
                                "is_valid": action != "INVALID",
                            },
                        )

                        # Retry invalid responses

                        if action == "INVALID":

                            print(
                                "Invalid response. Retrying..."
                                if attempt_count < MAX_ATTEMPTS_PER_DECISION
                                else "Invalid response; attempt limit reached."
                            )

                            if attempt_count == MAX_ATTEMPTS_PER_DECISION:
                                raise SystemExit(5)

                            continue

                        # Save valid decision

                        append_row(
                            OUTPUT_FILE,
                            FIELDS,
                            base,
                        )

                        results.append(base)

                        completed.add(key)

                        print(
                            "Action:",
                            action,
                        )

                        print(
                            "Total saved:",
                            len(results),
                        )

                        break

                    else:
                        raise SystemExit(5)


print("\nStage 1 experiment complete.")

print(
    "Total valid decisions:",
    len(results),
)

print(
    "Expected:",
    len(models)
    * len(role_names)
    * len(prompt_types)
    * FINAL_DECISIONS_PER_CELL,
)

print(
    "Saved to:",
    OUTPUT_FILE,
)