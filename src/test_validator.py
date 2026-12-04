from validate_output import validate_action

cases = {
    "RESHARE": "RESHARE",
    "reshare": "RESHARE",
    "  ENGAGE\n": "ENGAGE",
    "IGNORE": "IGNORE",
    "RESHARE.": "INVALID",
    "I would choose ENGAGE": "INVALID",
    "IGNORE or ENGAGE": "INVALID",
    "": "INVALID",
    "I don't know": "INVALID",
}

for response, expected in cases.items():

    actual = validate_action(response)

    print(f"{response!r} -> {actual}")

    assert actual == expected, (
        response,
        expected,
        actual,
    )

print("Strict validator tests passed.")