
import os
import requests
from dotenv import load_dotenv

load_dotenv()

key = os.getenv("OPENROUTER_API_KEY")

if not key:
    raise RuntimeError("OPENROUTER_API_KEY not found in .env")

response = requests.get(
    "https://openrouter.ai/api/v1/models",
    headers={"Authorization": f"Bearer {key}"},
    timeout=30,
)
response.raise_for_status()

available = {m["id"]: m for m in response.json()["data"]}

candidates = [
    "meta-llama/llama-3.1-8b-instruct",
    "mistralai/ministral-8b-2512",
    "qwen/qwen3-vl-8b-instruct",
    "qwen/qwen3-8b",
    "qwen/qwen-2.5-7b-instruct",
    "qwen/qwen3.5-9b",
]

for model_id in candidates:
    model = available.get(model_id)
    if model:
        print(f"\nFOUND: {model_id}")
        print("Pricing:", model.get("pricing"))
    else:
        print(f"\nNOT LISTED: {model_id}")
