import csv
import os
import random
import yaml

from openai import APIError, RateLimitError

from model_clients.openrouter_client import (
    get_inference_parameters,
    get_model_response,
)
from validate_output import validate_action


MODEL_ID = "openrouter/free"
ROLE_NAME = "sharer"
PROMPT_TYPE = "concise"
TARGET_VALID_DECISIONS = 20
MAX_ATTEMPTS_PER_DECISION = 5
OUTPUT_FILE = "data/raw/pilot_sharer_concise.csv"
FIELDS = [
    "decision_id",
    "attempt_id",
    "model",
    "role",
    "prompt_type",
    "post_text",
    "raw_response",
    "action",
]


with open("config/roles.yaml", "r") as file:
    roles = yaml.safe_load(file)

with open("config/prompts.yaml", "r") as file:
    prompts = yaml.safe_load(file)

with open("config/posts.yaml", "r") as file:
    posts = yaml.safe_load(file)["posts"]


role_description = roles[ROLE_NAME]["description"]

output_exists = os.path.exists(OUTPUT_FILE) and os.path.getsize(OUTPUT_FILE) > 0
if output_exists:
    with open(OUTPUT_FILE, "r", newline="", encoding="utf-8") as file:
        existing_rows = list(csv.DictReader(file))
else:
    existing_rows = []

valid_count = len(existing_rows)
attempt_count = max(
    (int(row.get("attempt_id", 0)) for row in existing_rows),
    default=0,
)

print(
    f"Model request configuration: model_id={MODEL_ID} | "
    f"parameters={get_inference_parameters(MODEL_ID)}"
)
print(f"Existing valid decisions loaded: {valid_count}")

with open(OUTPUT_FILE, "a", newline="", encoding="utf-8") as file:
    writer = csv.DictWriter(file, fieldnames=FIELDS)
    if not output_exists:
        writer.writeheader()

    while valid_count < TARGET_VALID_DECISIONS:
        post_text = random.choice(posts)
        prompt = prompts[PROMPT_TYPE].format(
            role_description=role_description,
            post_text=post_text,
        )

        for decision_attempt in range(1, MAX_ATTEMPTS_PER_DECISION + 1):
            attempt_count += 1
            print(
                f"Attempt {attempt_count} | "
                f"Valid {valid_count}/{TARGET_VALID_DECISIONS} | "
                f"Decision attempt {decision_attempt}/{MAX_ATTEMPTS_PER_DECISION}"
            )

            try:
                raw_response = get_model_response(
                    model_id=MODEL_ID,
                    prompt=prompt,
                )
            except RateLimitError:
                print("Rate limit reached. Stopping pilot safely.")
                raise SystemExit(2)
            except APIError as error:
                status_code = getattr(error, "status_code", None)
                print(
                    f"API error ({type(error).__name__}, "
                    f"HTTP {status_code!r})."
                )
                if status_code in (400, 401, 403, 404, 422):
                    print(
                        "Non-retryable API error; stopping to avoid repeating "
                        "a permanently unavailable model."
                    )
                    raise SystemExit(3)
                if decision_attempt == MAX_ATTEMPTS_PER_DECISION:
                    print("API retry limit reached; stopping pilot.")
                    raise SystemExit(4)
                continue

            action = validate_action(raw_response)
            if action == "INVALID":
                print(
                    "Invalid response; retrying."
                    if decision_attempt < MAX_ATTEMPTS_PER_DECISION
                    else "Invalid response; attempt limit reached."
                )
                if decision_attempt == MAX_ATTEMPTS_PER_DECISION:
                    raise SystemExit(5)
                continue

            valid_count += 1
            writer.writerow({
                "decision_id": valid_count,
                "attempt_id": attempt_count,
                "model": MODEL_ID,
                "role": ROLE_NAME,
                "prompt_type": PROMPT_TYPE,
                "post_text": post_text,
                "raw_response": raw_response,
                "action": action,
            })
            file.flush()
            print("Post:", post_text)
            print("Action:", action)
            break

print("\nPilot complete.")
print("Valid decisions:", valid_count)
print("Total attempts:", attempt_count)
print("Saved to:", OUTPUT_FILE)