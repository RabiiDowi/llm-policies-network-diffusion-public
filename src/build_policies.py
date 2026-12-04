import itertools
import os

import pandas as pd
import yaml


INPUT_FILE = "data/raw/all_stage1_decisions.csv"

OUTPUT_FILE = "data/processed/stage1_policies.csv"

ACTION_ORDER = [
    "IGNORE",
    "ENGAGE",
    "RESHARE",
]


with open(
    "config/experiment.yaml",
    "r",
    encoding="utf-8",
) as f:

    experiment = yaml.safe_load(f)


models = list(
    experiment["models"].keys()
)

roles = experiment["roles"]

prompt_types = experiment["prompt_types"]


if not os.path.exists(INPUT_FILE):

    raise FileNotFoundError(
        f"Missing Stage 1 data: {INPUT_FILE}"
    )


df = pd.read_csv(INPUT_FILE)


# Count observed actions

counts = (

    df.groupby(
        [
            "model_name",
            "role",
            "prompt_type",
            "action",
        ]
    )

    .size()

    .rename("count")

    .reset_index()

)


# Generate every possible combination

full_index = pd.DataFrame(

    itertools.product(
        models,
        roles,
        prompt_types,
        ACTION_ORDER,
    ),

    columns=[
        "model_name",
        "role",
        "prompt_type",
        "action",
    ],

)


# Include actions with zero occurrences

policy_table = full_index.merge(

    counts,

    on=[
        "model_name",
        "role",
        "prompt_type",
        "action",
    ],

    how="left",

)


policy_table["count"] = (

    policy_table["count"]

    .fillna(0)

    .astype(int)

)


# Total decisions per cell

policy_table["total"] = (

    policy_table.groupby(
        [
            "model_name",
            "role",
            "prompt_type",
        ]
    )["count"]

    .transform("sum")

)


# Empirical probabilities

policy_table["probability"] = (

    policy_table["count"]

    / policy_table["total"]

)


# Fixed action order

policy_table["action"] = pd.Categorical(

    policy_table["action"],

    ACTION_ORDER,

    ordered=True,

)


policy_table = policy_table.sort_values(

    [
        "model_name",
        "role",
        "prompt_type",
        "action",
    ]

)


# Save results

os.makedirs(
    os.path.dirname(OUTPUT_FILE),
    exist_ok=True,
)


policy_table.to_csv(
    OUTPUT_FILE,
    index=False,
)


print(
    policy_table.to_string(index=False)
)

print(
    "\nSaved to:",
    OUTPUT_FILE,
)