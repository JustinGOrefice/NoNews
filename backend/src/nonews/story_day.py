"""The day a story is from, for stories whose time isn't a moment to show in the reader's zone.

The app shows a story's time as a date in the reader's time zone. That's wrong for a date with no
time behind it: signed on December 4 and sent as midnight UTC, a law would read December 3 in the
Americas (#167). Each source writes such a date its own way, so the server, which knows the
source, says the day, and the app shows it as it is (#380)."""

from __future__ import annotations

from datetime import UTC, date, datetime, time
from zoneinfo import ZoneInfo

from . import college_basketball, college_football
from .results import LEAGUES, SCHEDULE_OFFSET
from .sources import ALL_SOURCES_BY_ID, CITY_SOURCES, REGULATION_SOURCES, STATE_SOURCES

KNOWABLE = "knowable"
# Leagues that list games by the date in North America, not the UTC day.
AMERICAN_LEAGUES = frozenset({*LEAGUES, college_football.LEAGUE, college_basketball.LEAGUE})
# Sources that send a date with no time as midnight where they are: a Federal Register issue in
# Washington, and most of New Zealand's Department of Conservation releases, whose midnight is
# still the day before in UTC.
MIDNIGHT_AT = {
    "federal-register-significant": ZoneInfo("America/New_York"),
    "doc-nz": ZoneInfo("Pacific/Auckland"),
}
# Sources whose records give a date only, which their readers send as midnight UTC: state laws
# (states.py), council decisions (cities.py and the minutes readers), Australia's and Ireland's
# Acts (national_laws._midnight) and both countries' regulations (regulations.py). Canada's and
# the UK's Acts come with a real time (#428).
DATE_ONLY_SOURCE_IDS: frozenset[str] = frozenset(
    {
        *(s.id for s in (*STATE_SOURCES, *CITY_SOURCES, *REGULATION_SOURCES)),
        "au-legislation",
        "ie-oireachtas",
    }
)


def story_day(source_id: str, published_at: datetime) -> date | None:
    """The calendar day to show for a story, or None when its time is a real one."""
    when = published_at.astimezone(UTC)
    source = ALL_SOURCES_BY_ID.get(source_id)
    if source and source.league:
        # The day the league lists the game on, which is the day its summary names: a 7 pm tip-off
        # in New York is midnight UTC. Leagues elsewhere (football_data.py) go by the UTC day.
        return (when - SCHEDULE_OFFSET if source.league in AMERICAN_LEAGUES else when).date()
    if zone := MIDNIGHT_AT.get(source_id):
        local = when.astimezone(zone)
        if local.time() == time(0):
            return local.date()
    if source_id == KNOWABLE and (when.hour, when.minute) == (0, 0):
        return when.date()  # its date-only stories are a few seconds past midnight UTC
    # Only a source known to send dates as midnight gets its time read as a date: a story from
    # anyone else at 00:00:00 UTC is a real time (#428). A source no longer on any list is
    # read as before, as only stories stored from it then are left.
    if source_id in DATE_ONLY_SOURCE_IDS or source is None:
        return when.date() if when.time() == time(0) else None
    return None
