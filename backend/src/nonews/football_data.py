"""The Premier League's final scores from football-data.org's free tier (#74), for readers who
follow one of the clubs: written up and published like the other leagues' (results.py), with no
classifier call. The editorial policy keeps feed reports of league games out of Sports for
everyone, so these are the only league results a club's fans get.

- The free tier: the Premier League among its competitions, scores "delayed" (by how long, it
  doesn't say), 10 requests a minute with a key from a free registration, sent as X-Auth-Token.
  One request a run: the competition's finished matches from three days back to today.
- Its terms (on the registration page, 2018): an app that shows the data must credit it with
  ATTRIBUTION where readers see it (the app does, on each score); club crests are their
  owners', so none is used; a key serves one application and may not be kept in an open
  source repository (it lives in the server's deploy/.env). If NoNews ever cancels, the scores
  stored from it may no longer be shown.
- Clubs are named as teams.CLUBS names them, so a follow from a story matches.

Written from the API's documentation (docs.football-data.org, v4) without a key, so tested on
made-up answers in its documented shape; the first real answers need checking once the key is
on the server (`nonews sources`, and a club's scores in the app).
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from typing import Any

import httpx

from .classify import Verdict
from .fetch import RawArticle, clean_text, http_client
from .results import HTTP_TIMEOUT_S, scored
from .sources import RESULTS_LEAGUES, Source
from .teams import official_club

API = "https://api.football-data.org/v4"
HOMEPAGE = "https://www.football-data.org/"
# Their terms, 7.1: "Football data provided by the Football-Data.org API", in a visible place.
ATTRIBUTION = "Football data provided by the Football-Data.org API"
COMPETITIONS = {"premier-league": "PL"}
# Scores come in late on the free tier: each run looks back this far before the days asked for.
DELAY_MARGIN = timedelta(days=1)
WHY = "A Premier League result for a club you follow."


class UnexpectedAnswerError(ValueError):
    """An answer that isn't the competition's matches."""


class FootballData:
    name = "football-data"
    leagues = frozenset(COMPETITIONS)

    def __init__(self, api_key: str, http: httpx.Client | None = None) -> None:
        self.http = http or http_client(HTTP_TIMEOUT_S)
        self.headers = {"X-Auth-Token": api_key}  # in a header, never the URL

    def finals(self, source: Source, days: list[date]) -> list[tuple[RawArticle, Verdict]]:
        """The league's matches finished on these days (UTC) or the one before, written up.
        Raises httpx.HTTPError when the service fails (a 429 included: asked again next run),
        and UnexpectedAnswerError for an answer that isn't its matches."""
        code = COMPETITIONS[source.league or ""]
        params = {
            "dateFrom": (min(days) - DELAY_MARGIN).isoformat(),
            # The API may leave out matches on dateTo itself (its changelog says so): a day on.
            "dateTo": (max(days) + timedelta(days=1)).isoformat(),
            "status": "FINISHED",
        }
        resp = self.http.get(
            f"{API}/competitions/{code}/matches", headers=self.headers, params=params
        )
        resp.raise_for_status()
        try:
            body = resp.json()
        except ValueError as e:
            raise UnexpectedAnswerError("football-data.org answered no JSON") from e
        matches = body.get("matches") if isinstance(body, dict) else None
        if not isinstance(matches, list):
            raise UnexpectedAnswerError("football-data.org's answer has no list of matches")
        out = []
        for match in matches:
            written = write_up(source, match) if isinstance(match, dict) else None
            if written:
                out.append(written)
        return out


def write_up(source: Source, match: dict[str, Any]) -> tuple[RawArticle, Verdict] | None:
    """A finished match as an article and its verdict, or None to skip it: not finished (an
    awarded match included), or missing its clubs, score, time or id."""
    if match.get("status") != "FINISHED" or match.get("id") is None:
        return None
    home, away = _club(match.get("homeTeam")), _club(match.get("awayTeam"))
    full_time = (match.get("score") or {}).get("fullTime") or {}
    home_goals, away_goals = full_time.get("home"), full_time.get("away")
    when = _when(match.get("utcDate"))
    if not (home and away and isinstance(home_goals, int) and isinstance(away_goals, int)):
        return None
    if when is None:
        return None
    label = RESULTS_LEAGUES[source.league or ""]
    # Kick-offs are from midday to 8 pm in England, so the day in UTC is England's day.
    played = when.date()
    day = f"{played:%B} {played.day}"
    if home_goals == away_goals:
        headline = f"{home} and {away} draw {home_goals}-{away_goals}"
        summary = f"{home} and {away} drew {home_goals}-{away_goals} on {day}."
    else:
        won_home = home_goals > away_goals
        winner, loser = (home, away) if won_home else (away, home)
        high, low = max(home_goals, away_goals), min(home_goals, away_goals)
        headline = f"{winner} beat {loser} {high}-{low}"
        where = "at home" if won_home else "away"
        summary = f"{winner} beat {loser} {high}-{low} {where} on {day}."
    summary += f" {label}, final score."
    return scored(
        source,
        key=f"football-data/{source.league}/{match['id']}",
        url=HOMEPAGE,
        title=f"{label} {played.isoformat()}: {home} {home_goals}-{away_goals} {away}",
        headline=headline,
        summary=summary,
        when=when,
        teams=[home, away],
        why=WHY,
    )


def _club(team: object) -> str:
    """A club's name as teams.CLUBS writes it, from its name or short name."""
    if not isinstance(team, dict):
        return ""
    name = clean_text(team.get("name") or team.get("shortName"), 80)
    return official_club(name) if name else ""


def _when(raw: object) -> datetime | None:
    try:
        when = datetime.fromisoformat(str(raw or "").replace("Z", "+00:00"))
    except ValueError:
        return None
    return when if when.tzinfo else when.replace(tzinfo=UTC)
