import csv
import os
import sys

from collections import Counter, defaultdict

import yaml

from openai import APIError, RateLimitError

from model_clients.openrouter_client import (
    get_inference_parameters,
    get_model_response,
)
from validate_output import validate_action


VALID_OUTPUT = "data/raw/smoke_test_v3_valid.csv"
ATTEMPT_OUTPUT = "data/raw/smoke_test_v3_attempts.csv"

REPETITIONS_PER_POST = 1

MAX_ATTEMPTS_PER_DECISION = 5


VALID_FIELDS = [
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

ATTEMPT_FIELDS = VALID_FIELDS + ["is_valid"]


def ensure_parent(path):

    os.makedirs(
        os.path.dirname(path),
        exist_ok=True,
    )


def load_rows(path):

    if not os.path.exists(path):
        return []

    with open(
        path,
        "r",
        newline="",
        encoding="utf-8",
    ) as f:

        return list(
            csv.DictReader(f)
        )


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


def main():

    # Load configuration files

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


    # Validate experiment configuration

    missing_roles = [
        r for r in role_names
        if r not in roles
    ]

    missing_prompts = [
        p for p in prompt_types
        if p not in prompts
    ]

    if missing_roles or missing_prompts:

        raise ValueError(
            f"Missing config entries. "
            f"roles={missing_roles}, "
            f"prompts={missing_prompts}"
        )


    if len(posts) != 10:

        raise ValueError(
            f"Smoke protocol expects exactly 10 posts; "
            f"found {len(posts)}"
        )


    # Resume existing smoke test

    valid_rows = load_rows(VALID_OUTPUT)

    completed = {

        (
            r["model_name"],
            r["role"],
            r["prompt_type"],
            int(r["post_id"]),
            int(r["repetition"]),
        )

        for r in valid_rows

    }


    expected = (
        len(models)
        * len(role_names)
        * len(prompt_types)
        * len(posts)
        * REPETITIONS_PER_POST
    )


    print(
        f"Smoke test target: "
        f"{expected} valid decisions"
    )

    print(
        f"Already completed: "
        f"{len(completed)}"
    )


    # Iterate through all conditions

    for model_name, model_info in models.items():

        model_id = model_info["id"]
        print(
            f"Model request configuration: model_id={model_id} | "
            f"parameters={get_inference_parameters(model_id)}"
        )

        for role_name in role_names:

            role_description = (
                roles[role_name]["description"]
            )

            for prompt_type in prompt_types:

                for post_id, post_text in enumerate(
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
                            post_id,
                            repetition,
                        )

                        if key in completed:
                            continue


                        prompt = prompts[prompt_type].format(
                            role_description=role_description,
                            post_text=post_text,
                        )


                        for attempt_id in range(
                            1,
                            MAX_ATTEMPTS_PER_DECISION + 1,
                        ):

                            print(
                                f"{model_name} | "
                                f"{role_name} | "
                                f"{prompt_type} | "
                                f"post {post_id}/10 | "
                                f"rep {repetition} | "
                                f"attempt {attempt_id}"
                            )


                            try:

                                raw = get_model_response(
                                    model_id=model_id,
                                    prompt=prompt,
                                )

                            except RateLimitError:

                                print(
                                    "Rate limit reached. "
                                    "Progress is checkpointed; "
                                    "rerun to resume."
                                )

                                return 2


                            except APIError as exc:

                                status_code = getattr(exc, "status_code", None)

                                print(
                                    f"API error ({type(exc).__name__}, "
                                    f"HTTP {status_code!r})."
                                )

                                if status_code in (400, 401, 403, 404, 422):
                                    print(
                                        "Non-retryable API error; stopping to "
                                        "avoid repeating a permanently unavailable model."
                                    )
                                    return 3

                                if (
                                    attempt_id
                                    == MAX_ATTEMPTS_PER_DECISION
                                ):
                                    print("API retry limit reached; stopping.")
                                    return 3

                                continue


                            action = validate_action(raw)


                            base = {

                                "model_name": model_name,

                                "model_id": model_id,

                                "role": role_name,

                                "prompt_type": prompt_type,

                                "post_id": post_id,

                                "post_text": post_text,

                                "repetition": repetition,

                                "attempt_id": attempt_id,

                                "raw_response": raw,

                                "action": action,

                            }


                            # Record every response

                            append_row(

                                ATTEMPT_OUTPUT,

                                ATTEMPT_FIELDS,

                                {
                                    **base,
                                    "is_valid": action != "INVALID",
                                },

                            )


                            if action == "INVALID":

                                print(
                                    f"INVALID: {raw!r}"
                                )

                                continue


                            # Save valid response

                            append_row(

                                VALID_OUTPUT,

                                VALID_FIELDS,

                                base,

                            )


                            completed.add(key)
                          
                            print(
                                f"Action: {action} | "
                                f"completed "
                                f"{len(completed)}/{expected}"
                            )


                            break


                        else:

                            print(
                                "Too many invalid responses "
                                "for one decision; "
                                "stopping for inspection."
                            )

                            return 4


    summarize(expected)

    return 0


def summarize(expected):

    valid = load_rows(VALID_OUTPUT)

    attempts = load_rows(ATTEMPT_OUTPUT)


    print(
        "\n=== SMOKE TEST SUMMARY ==="
    )


    print(
        f"Valid decisions: "
        f"{len(valid)}/{expected}"
    )


    print(
        f"Total attempts: "
        f"{len(attempts)}"
    )


    invalid = sum(
        1
        for r in attempts
        if r.get("action") == "INVALID"
    )


    rate = (
        invalid / len(attempts)
        if attempts
        else 0.0
    )


    print(
        f"Invalid attempts: "
        f"{invalid} ({rate:.2%})"
    )


    # Action distribution by condition

    by_cell = defaultdict(Counter)


    for r in valid:

        key = (
            r["model_name"],
            r["role"],
            r["prompt_type"],
        )

        by_cell[key][r["action"]] += 1


    print(
        "\nAction counts by model × role × prompt:"
    )


    deterministic_cells = []


    for cell in sorted(by_cell):

        counts = by_cell[cell]

        total = sum(counts.values())


        print(

            f"{cell}: "

            + ", ".join(

                f"{a}={counts[a]}"

                for a in (
                    "IGNORE",
                    "ENGAGE",
                    "RESHARE",
                )

            )

        )


        if (
            total >= 10
            and max(
                counts.values(),
                default=0,
            ) == total
        ):

            deterministic_cells.append(cell)


    if deterministic_cells:

        print(
            "\nWARNING: cells with one action "
            "across all 10 smoke posts:"
        )

        for cell in deterministic_cells:

            print(
                " -",
                cell,
            )

    else:

        print(
            "\nNo cell was fully deterministic "
            "across its 10 smoke posts."
        )


if __name__ == "__main__":

    sys.exit(main())