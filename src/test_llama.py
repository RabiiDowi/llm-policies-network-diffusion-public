import yaml
from model_clients.openrouter_client import get_model_response

MODEL_ID = "openrouter/free"

POST_TEXT = "A community library plans to open a new reading area next month."

with open("config/roles.yaml", "r") as file:
    roles = yaml.safe_load(file)

with open("config/prompts.yaml", "r") as file:
    prompts = yaml.safe_load(file)

role_name = "sharer"
prompt_type = "concise"

role_description = roles[role_name]["description"]

prompt = prompts[prompt_type].format(
    role_description=role_description,
    post_text=POST_TEXT
)

print("Calling model...")

response = get_model_response(
    model_id=MODEL_ID,
    prompt=prompt
)

print("Model:", MODEL_ID)
print("Role:", role_name)
print("Prompt:", prompt_type)
print("Response repr:", repr(response))
print("Finished.")