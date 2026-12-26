"""A database of known stories for the app's end-to-end tests (app/e2e/).

    uv run python -m tests.e2e.seed path/to/nonews.db

Story times are relative to now, so the app's "last 3 days" window always holds the recent ones.
Replaces any database at the path.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path

from nonews.classify import Verdict
from nonews.fetch import RawArticle
from nonews.store import Store


@dataclass
class Story:
    id: str
    source_id: str
    headline: str
    hours_ago: float
    category: str = "decisions"
    topics: list[str] = field(default_factory=list)
    regions: list[str] = field(default_factory=list)
    leagues: list[str] = field(default_factory=list)


# The app's tests (app/e2e/stories.ts) refer to these by id and headline.
STORIES = (
    Story(
        "farm-bill",
        "pbs-newshour-politics",
        "Senate passes farm bill renewing crop insurance",
        2,
        topics=["food", "economy"],
        regions=["us"],
    ),
    Story(
        "illinois-insulin",
        "il-legislature",
        "Illinois HB 96: Caps insulin copays at $35 a month",
        5,
        topics=["health"],
        regions=["us-il"],
    ),
    Story(
        # A city the app offers: one that gets no decisions for now isn't (sources.on_hold).
        "chicago-fees",
        "chicago-council",
        "Chicago City Council caps late fees on water bills",
        6,
        topics=["economy"],
        regions=["us-il"],
    ),
    Story(
        "court-ruling",
        "pbs-newshour-politics",
        "Supreme Court upholds federal wetlands rule",
        8,
        topics=["courts", "environment"],
        regions=["us"],
    ),
    Story(
        "water-bill",
        "pbs-newshour-politics",
        "House approves water infrastructure bill",
        5 * 24,  # older than the feed's window: behind "Show earlier stories"
        topics=["environment"],
        regions=["us"],
    ),
    Story(
        "sleep-study",
        "the-conversation",
        "How sleep clears waste from the brain",
        1,
        category="deep_dives",
        topics=["health", "science"],
    ),
    Story(
        "mars-rock",
        "nasa",
        "Rover finds layered rock on Mars",
        3,
        category="deep_dives",
        topics=["space", "science"],
    ),
    Story(
        "reef-recovery",
        "un-news",  # Good News's two outlets are paused
        "Coral reef recovers after fishing pause",
        4,
        category="good_news",
        topics=["environment"],
    ),
    Story(
        "marathon-record",
        "un-news",  # no sports outlet is on the list while NPR and the BBC are paused
        "Runner sets course record at city marathon",
        6,
        category="sports",
        leagues=["athletics"],
    ),
)

CORRECTED = "court-ruling"
CORRECTION_NOTE = "The vote was 6-3, not 5-4."


def seed(path: Path, now: datetime | None = None) -> Store:
    now = now or datetime.now(UTC)
    for suffix in ("", "-wal", "-shm"):
        Path(f"{path}{suffix}").unlink(missing_ok=True)
    store = Store(path)
    for s in STORIES:
        published = now - timedelta(hours=s.hours_ago)
        url = f"https://example.org/{s.id}"
        store.add_raw([RawArticle(s.id, s.source_id, url, s.headline, "", published)], published)
        verdict = Verdict(
            include=True,
            category=s.category,  # type: ignore[arg-type]
            reject_reason="none",
            neutral_headline=s.headline,
            summary=f"{s.headline}. A summary for the end-to-end tests.",
            why_it_matters="It shows the tests a whole story.",
            substance=4,
            sensationalism=1,
            topics=s.topics,  # type: ignore[arg-type]
            leagues=s.leagues,  # type: ignore[arg-type]
            teams=[],
            regions=s.regions,
        )
        store.save_verdict(s.id, verdict, "e2e", "seed")
    store.correct(
        CORRECTED,
        CORRECTION_NOTE,
        {"summary": "The Supreme Court upheld the federal wetlands rule, 6-3."},
        now,
    )
    return store


if __name__ == "__main__":
    seed(Path(sys.argv[1]))
