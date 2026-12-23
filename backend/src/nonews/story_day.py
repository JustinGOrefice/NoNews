"""The day a story is from, for stories whose time isn't a moment to show in the reader's zone.

The app shows a story's time as a date in the reader's time zone. That's wrong for a date with no
time behind it: signed on December 4 and sent as midnight UTC, a law would read December 3 in the
Americas (#167). Each source writes such a date its own way, so the server, which knows the
source, says the day, and the app shows it as it is (#380)."""

from __future__ import annotations

from datetime import UTC, date, datetime, time
from zoneinfo import ZoneInfo

from .results import LEAGUES, SCHEDULE_OFFSET
from .sources import ALL_SOURCES_BY_ID

FEDERAL_REGISTER = "federal-register-significant"
KNOWABLE = "knowable"
_WASHINGTON = ZoneInfo("America/New_York")


def story_day(source_id: str, published_at: datetime) -> date | None:
    """The calendar day to show for a story, or None when its time is a real one."""
    when = published_at.astimezone(UTC)
    source = ALL_SOURCES_BY_ID.get(source_id)
    if source and source.league:
        # The day the league lists the game on, which is the day its summary names: a 7 pm tip-off
        # in New York is midnight UTC. Leagues elsewhere (football_data.py) go by the UTC day.
        return (when - SCHEDULE_OFFSET if source.league in LEAGUES else when).date()
    if source_id == FEDERAL_REGISTER:  # an issue's date, as midnight in Washington
        local = when.astimezone(_WASHINGTON)
        if local.time() == time(0):
            return local.date()
    if source_id == KNOWABLE and (when.hour, when.minute) == (0, 0):
        return when.date()  # its date-only stories are a few seconds past midnight UTC
    return when.date() if when.time() == time(0) else None
