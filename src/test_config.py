import yaml

with open("config/experiment.yaml", "r") as file:
    config = yaml.safe_load(file)

print("Models:", config["models"])
print("Roles:", config["roles"])
print("Prompt types:", config["prompt_types"])
print("Actions:", config["actions"])