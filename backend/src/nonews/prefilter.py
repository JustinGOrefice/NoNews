"""Cheap, transparent keyword prefilter that runs before the LLM.

It only rejects headlines that are obviously celebrity/entertainment/drama, so
we don't pay to classify them. Anything ambiguous goes to the classifier. The
list is intentionally short and conservative: a false reject here is silent,
so err on the side of letting the classifier decide.
"""

from __future__ import annotations

import re

_PATTERNS: dict[str, tuple[str, ...]] = {
    "celebrity": (
        r"\bcelebrit(y|ies)\b",
        r"\bred carpet\b",
        r"\bkardashian",
        r"\bmet gala\b",
        r"\bbox office\b",
        r"\breality (tv|star|show)\b",
        r"\binfluencer\b",
        r"\bpaparazzi\b",
        r"\bwardrobe malfunction\b",
    ),
    "drama_conflict": (
        r"(?<!grand )\bslams?\b(?! dunk)",
        r"\bclaps? back\b",
        r"\bfeud\b",
        r"\bmeltdown\b",
        r"\bdestroys?\b",
        r"\beviscerates?\b",
        r"\bshade\b",
        r"\bspat\b",
    ),
    "sensational": (
        r"\byou won'?t believe\b",
        r"\bshocking\b",
        r"\bjaw-dropping\b",
        r"\bbombshell\b",
        r"\bgoes viral\b",
    ),
}

_COMPILED = {
    reason: re.compile("|".join(pats), re.IGNORECASE) for reason, pats in _PATTERNS.items()
}
REASONS = frozenset(_PATTERNS)  # the reject reasons this prefilter gives


def prefilter_reason(title: str) -> str | None:
    """Return a reject reason if the headline is clearly out of scope, else None."""
    for reason, pattern in _COMPILED.items():
        if pattern.search(title):
            return reason
    return None
