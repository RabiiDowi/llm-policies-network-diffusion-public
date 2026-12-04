"""Exact four-role Shapley values (protocol §7; decision D7).

Players are the four behavioural roles. v(S) = expected reach when roles in S use their
Stage 1 policy and roles outside S use the reference policy (primary: non-resharing).
With four players all 2^4 coalitions are evaluated, so no permutation sampling is used.
Shapley values are linear in v, so per-unit values can be averaged and bootstrapped.
"""

import itertools
from math import factorial

from .agents import ROLES


def coalition_label(coalition):
    return "+".join(role for role in ROLES if role in coalition)


def all_coalitions(players=ROLES):
    return [frozenset(c) for k in range(len(players) + 1) for c in itertools.combinations(players, k)]


def shapley_values(value, players=ROLES):
    """`value` maps frozenset coalition -> v(S) and must cover all 2^n coalitions."""
    n = len(players)
    missing = [c for c in all_coalitions(players) if c not in value]
    if missing:
        raise ValueError(f"Missing coalition values: {[coalition_label(c) for c in missing]}")
    phi = {}
    for player in players:
        others = [p for p in players if p != player]
        total = 0.0
        for k in range(n):
            weight = factorial(k) * factorial(n - k - 1) / factorial(n)
            for subset in itertools.combinations(others, k):
                s = frozenset(subset)
                total += weight * (value[s | {player}] - value[s])
        phi[player] = total
    return phi


def efficiency_gap(phi, value, players=ROLES):
    return sum(phi.values()) - (value[frozenset(players)] - value[frozenset()])
