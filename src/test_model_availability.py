"""One completion request per configured Ministral and Qwen model.

This test is intentionally opt-in because inference requests may incur charges.
It does not write experiment data or retry requests.
"""

import argparse
import os
import sys

import yaml
from dotenv import load_dotenv
from openai import APIError, OpenAI

from validate_output import validate_action


MODEL_NAMES = ("mistral", "qwen")


def load_test_inputs():
    with open("config/experiment.yaml", "r", encoding="utf-8") as file:
        experiment = yaml.safe_load(file)
    with open("config/roles.yaml", "r", encoding="utf-8") as file:
        roles = yaml.safe_load(file)
    with open("config/prompts.yaml", "r", encoding="utf-8") as file:
        prompts = yaml.safe_load(file)
    with open("config/posts.yaml", "r", encoding="utf-8") as file:
        posts = yaml.safe_load(file)["posts"]

    models = experiment["models"]
    missing = [name for name in MODEL_NAMES if name not in models]
    if missing:
        raise ValueError(f"Missing model configuration: {missing}")

    prompt = prompts["concise"].format(
        role_description=roles["viewer"]["description"],
        post_text=posts[0],
    )
    return models, prompt


def report_completion(model_name, response):
    choice = response.choices[0]
    message = choice.message
    content = message.content or ""
    action = validate_action(content)
    usage = response.usage
    completion_tokens = getattr(usage, "completion_tokens", None)
    completion_details = getattr(usage, "completion_tokens_details", None)
    reasoning_tokens = getattr(completion_details, "reasoning_tokens", None)

    print(f"Raw response ({model_name}): {content!r}")
    print(f"Finish reason ({model_name}): {choice.finish_reason!r}")
    print(f"Completion tokens ({model_name}): {completion_tokens!r}")
    print(f"Reasoning tokens ({model_name}): {reasoning_tokens!r}")
    print(
        f"Reasoning content present ({model_name}): "
        f"{bool(getattr(message, 'reasoning', None) or getattr(message, 'reasoning_details', None))}"
    )
    print(f"Validated action ({model_name}): {action}")
    return action


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Send exactly one completion request to each configured Ministral "
            "and Qwen model (two requests total; charges may apply)."
        )
    )
    parser.add_argument(
        "--confirm-api-costs",
        action="store_true",
        help="Explicitly authorize the two completion requests.",
    )
    args = parser.parse_args()
    if not args.confirm_api_costs:
        parser.error(
            "No requests sent. Rerun with --confirm-api-costs only after "
            "authorizing any applicable charges."
        )

    load_dotenv()
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        raise RuntimeError("OPENROUTER_API_KEY is not set; no request was sent.")

    models, prompt = load_test_inputs()
    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=api_key,
        max_retries=0,
        timeout=30.0,
    )

    failures = 0
    for model_name in MODEL_NAMES:
        model_id = models[model_name]["id"]
        print(f"Requesting {model_name}: {model_id}")
        try:
            response = client.chat.completions.create(
                model=model_id,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "Return only one final action from this exact set: "
                            "IGNORE, ENGAGE, RESHARE. Do not explain your reasoning."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.7,
                max_tokens=300,
            )
            action = report_completion(model_name, response)
            print(f"Completion succeeded; strict action validation: {'PASS' if action != 'INVALID' else 'FAIL'}.")
        except APIError as error:
            failures += 1
            print(
                f"Completion failed for {model_name}: "
                f"{type(error).__name__} (details omitted).",
                file=sys.stderr,
            )

    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
