import yaml

with open("config/roles.yaml", "r") as file:
    roles = yaml.safe_load(file)

for role_name, role_data in roles.items():
    print(f"\nROLE: {role_name}")
    print(role_data["description"])