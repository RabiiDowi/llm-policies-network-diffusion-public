import json
import os
from datetime import datetime, timezone

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

api_key = os.getenv("OPENROUTER_API_KEY")

if not api_key:
    raise ValueError("OPENROUTER_API_KEY not found in .env")

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=api_key,
    max_retries=0,
    timeout=30.0,
)


REQUEST_METADATA_FILE = "data/raw/model_request_metadata.jsonl"
QWEN_35_MODEL_ID = "qwen/qwen3.5-9b"


def get_inference_parameters(model_id: str) -> dict:
    parameters = {
        "temperature": 0.7,
        "max_tokens": 300,
    }
    if model_id == QWEN_35_MODEL_ID:
        parameters["extra_body"] = {"reasoning": {"enabled": False}}
    return parameters


def _log_request_metadata(
    model_id: str,
    parameters: dict,
    metadata_file: str = REQUEST_METADATA_FILE,
) -> None:
    os.makedirs(os.path.dirname(metadata_file), exist_ok=True)
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "model_id": model_id,
        "inference_parameters": parameters,
    }
    with open(metadata_file, "a", encoding="utf-8") as file:
        file.write(json.dumps(record, sort_keys=True) + "\n")


def get_model_response(
    model_id: str,
    prompt: str,
    metadata_file: str = REQUEST_METADATA_FILE,
) -> str:
    parameters = get_inference_parameters(model_id)
    _log_request_metadata(model_id, parameters, metadata_file)
    response = client.chat.completions.create(
        model=model_id,
        messages=[
    {
        "role": "system",
        "content": (
            "Return only one final action from this exact set: "
            "IGNORE, ENGAGE, RESHARE. "
            "Do not explain your reasoning."
        )
    },
    {
        "role": "user",
        "content": prompt
    }
],
    **parameters,
    )

    message = response.choices[0].message


    if message.content is None:
        print("Warning: model returned no text content.")
        return ""

    return message.content.strip()