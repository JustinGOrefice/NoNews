"""What readers can follow: a fixed list of topics and sports, plus region codes.

The classifier picks topics and leagues from these lists (they are enums in its output
schema), so the app's interest picker and the stories always use the same words. Teams are
free-form names, followed from a story. Personalization only reorders a section's stories;
it never hides one (see the Personalization wiki page).
"""

from __future__ import annotations

import re
from typing import Literal

Topic = Literal[
    "economy",
    "work",
    "health",
    "science",
    "space",
    "environment",
    "energy",
    "technology",
    "courts",
    "elections",
    "government",
    "security",
    "immigration",
    "education",
    "housing",
    "transportation",
    "public-safety",
    "rights",
    "consumers",
    "food",
    "world",
    "community",
    "culture",
]

TOPIC_LABELS: dict[str, str] = {
    "economy": "Economy & business",
    "work": "Jobs & work",
    "health": "Health",
    "science": "Science",
    "space": "Space",
    "environment": "Environment & climate",
    "energy": "Energy",
    "technology": "Technology",
    "courts": "Courts & law",
    "elections": "Elections & voting",
    "government": "Government & budgets",
    "security": "Defense & security",
    "immigration": "Immigration",
    "education": "Education",
    "housing": "Housing",
    "transportation": "Transportation",
    "public-safety": "Public safety",
    "rights": "Civil rights",
    "consumers": "Consumers & money",
    "food": "Food & farming",
    "world": "World affairs",
    "community": "Communities",
    "culture": "Culture & history",
}

# Leagues where one fits, otherwise the sport.
League = Literal[
    "nfl",
    "nba",
    "wnba",
    "mlb",
    "nhl",
    "mls",
    "nwsl",
    "college-football",
    "college-basketball",
    "premier-league",
    "club-soccer",
    "international-soccer",
    "tennis",
    "golf",
    "motorsport",
    "cricket",
    "rugby",
    "olympics",
    "athletics",
    "cycling",
    "other-sports",
]

LEAGUE_LABELS: dict[str, str] = {
    "nfl": "NFL",
    "nba": "NBA",
    "wnba": "WNBA",
    "mlb": "MLB",
    "nhl": "NHL",
    "mls": "MLS",
    "nwsl": "NWSL",
    "college-football": "College football",
    "college-basketball": "College basketball",
    "premier-league": "Premier League",
    "club-soccer": "Other club soccer",
    "international-soccer": "International soccer",
    "tennis": "Tennis",
    "golf": "Golf",
    "motorsport": "Motorsport",
    "cricket": "Cricket",
    "rugby": "Rugby",
    "olympics": "Olympics",
    "athletics": "Track & field",
    "cycling": "Cycling",
    "other-sports": "Other sports",
}

# A country's ISO 3166-1 code ("us", "gb"), a U.S. state ("us-oh"), or "eu".
REGION = re.compile(r"[a-z]{2}(-[a-z]{2})?")
MAX_TAGS = 4


def clean_regions(codes: list[str]) -> list[str]:
    """Lowercase, valid, unique region codes, at most MAX_TAGS."""
    out: list[str] = []
    for c in codes:
        code = c.strip().lower()
        if REGION.fullmatch(code) and code not in out:
            out.append(code)
    return out[:MAX_TAGS]


def clean_names(names: list[str]) -> list[str]:
    """Team names with spacing tidied and duplicates dropped, at most MAX_TAGS."""
    out: list[str] = []
    for n in names:
        name = " ".join(n.split())
        if name and name.casefold() not in {o.casefold() for o in out}:
            out.append(name)
    return out[:MAX_TAGS]
