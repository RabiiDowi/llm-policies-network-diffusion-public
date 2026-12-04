"""One-request Qwen diagnostic with OpenRouter reasoning disabled.

This is opt-in because a completion request may incur charges. It prints only
final response content and usage metadata, never private reasoning content.
"""

import argparse
import os
import sys

import yaml
from dotenv import load_dotenv
from openai import APIError, OpenAI

from validate_output import validate_action


MODEL_NAME = "qwen"


def load_test_inputs():
    with open("config/experiment.yaml", "r", encoding="utf-8") as file:
        experiment = yaml.safe_load(file)
    with open("config/roles.yaml", "r", encoding="utf-8") as file:
        roles = yaml.safe_load(file)
    with open("config/prompts.yaml", "r", encoding="utf-8") as file:
        prompts = yaml.safe_load(file)
    with open("config/posts.yaml", "r", encoding="utf-8") as file:
        posts = yaml.safe_load(file)["posts"]

    model_id = experiment["models"][MODEL_NAME]["id"]
    prompt = prompts["concise"].format(
        role_description=roles["viewer"]["description"],
        post_text=posts[0],
    )
    return model_id, prompt


def _get_field(value, name):
    if isinstance(value, dict):
        return value.get(name)
    return getattr(value, name, None)


def report_completion(response):
    choice = response.choices[0]
    message = choice.message
    content = message.content or ""
    usage = response.usage
    completion_details = _get_field(usage, "completion_tokens_details")
    reasoning_tokens = _get_field(completion_details, "reasoning_tokens")
    reasoning_fields_present = any(
        _get_field(message, field)
        for field in ("reasoning", "reasoning_details")
    )
    action = validate_action(content)

    print(f"Raw final response: {content!r}")
    print(f"Finish reason: {choice.finish_reason!r}")
    print(f"Prompt tokens: {_get_field(usage, 'prompt_tokens')!r}")
    print(f"Completion tokens: {_get_field(usage, 'completion_tokens')!r}")
    print(f"Total tokens: {_get_field(usage, 'total_tokens')!r}")
    print(f"Reasoning tokens: {reasoning_tokens!r}")
    print(f"Validated action: {action}")

    if reasoning_fields_present or (reasoning_tokens is not None and reasoning_tokens > 0):
        print(
            "Reasoning setting status: the response contains evidence that "
            "reasoning was still generated; the provider may have ignored "
            "reasoning={\"enabled\": false}. Private reasoning was not printed."
        )
    else:
        print(
            "Reasoning setting status: no reasoning usage/content was reported. "
            "The response alone cannot prove the provider honored the setting."
        )
    return action


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Send exactly one Qwen3.5 completion request with OpenRouter "
            "reasoning disabled; charges may apply."
        )
    )
    parser.add_argument(
        "--confirm-api-costs",
        action="store_true",
        help="Explicitly authorize the single Qwen completion request.",
    )
    args = parser.parse_args()
    if not args.confirm_api_costs:
        parser.error(
            "No request sent. Rerun with --confirm-api-costs only after "
            "authorizing any applicable charge."
        )

    load_dotenv()
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        raise RuntimeError("OPENROUTER_API_KEY is not set; no request was sent.")

    model_id, prompt = load_test_inputs()
    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=api_key,
        max_retries=0,
        timeout=30.0,
    )

    print(f"Requesting {MODEL_NAME}: {model_id}")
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
            extra_body={"reasoning": {"enabled": False}},
        )
    except APIError as error:
        status_code = getattr(error, "status_code", None)
        if status_code in (400, 422):
            print(
                "Request rejected (HTTP status indicates an invalid request); "
                "the provider may not accept the reasoning setting. "
                "Error details omitted.",
                file=sys.stderr,
            )
        else:
            print(
                f"Request failed ({type(error).__name__}, HTTP {status_code!r}); "
                "provider acceptance of the reasoning setting is unconfirmed. "
                "Error details omitted.",
                file=sys.stderr,
            )
        return 1

    report_completion(response)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
