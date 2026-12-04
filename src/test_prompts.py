import yaml

with open("config/roles.yaml", "r") as file:
    roles = yaml.safe_load(file)

with open("config/prompts.yaml", "r") as file:
    prompts = yaml.safe_load(file)

post_text = "A community library plans to open a new reading area next month."

role_name = "sharer"
role_description = roles[role_name]["description"]

for prompt_name, template in prompts.items():
    final_prompt = template.format(
        role_description=role_description,
        post_text=post_text
    )

    print("\n" + "=" * 60)
    print(prompt_name.upper())
    print("=" * 60)
    print(final_prompt)