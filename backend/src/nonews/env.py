"""Settings read from the environment that both the worker and the API use."""

from __future__ import annotations

import os


def flag(name: str, *, default: bool) -> bool:
    """An on/off setting: "1" is on, "0" is off, unset or empty is the default.

    Anything else is an error, so a value like "true" or "yes" stops the program at start
    rather than quietly reading as off.
    """
    value = os.environ.get(name, "").strip()
    if not value:
        return default
    if value not in ("0", "1"):
        raise ValueError(f"{name} must be 0 or 1, got {value!r}")
    return value == "1"


def hours(name: str, *, default: float) -> float:
    """A length of time in hours, more than 0: unset or empty is the default. Anything else,
    such as "3h" or "0", is an error, so a mistyped value stops the program at start."""
    value = os.environ.get(name, "").strip()
    if not value:
        return default
    try:
        number = float(value)
    except ValueError:
        number = -1.0
    if not 0 < number < float("inf"):  # also rejects nan
        raise ValueError(f"{name} must be a number of hours above 0, got {value!r}")
    return number
