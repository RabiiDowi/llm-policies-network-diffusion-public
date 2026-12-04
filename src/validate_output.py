VALID_ACTIONS = ("IGNORE", "ENGAGE", "RESHARE")


def validate_action(response: str) -> str:
    """
    Accept only an exact action label.

    Allowed:
    IGNORE
    ENGAGE
    RESHARE

    Reject explanations, punctuation, and multiple actions.
    """

    if not response:
        return "INVALID"

    cleaned = response.strip().upper()

    if cleaned in VALID_ACTIONS:
        return cleaned

    return "INVALID"