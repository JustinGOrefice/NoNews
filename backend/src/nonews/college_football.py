"""Final scores of the College Football Playoff from College Football Data's free tier (#461), for
every reader, written up and published like the other leagues' playoffs (results.py), with no
classifier call.

The playoff only, from the first round in December to the final in January. The regular season and
the other bowls aren't read.

What to know about the service:

- The free tier: 1,000 calls a month with a key from a free registration, sent as a Bearer token.
  The terms tie a key to a person and forbid a second account for more calls, so NoNews shares the
  owner's with SportsTools, whose script stops while 450 are left. One request every two hours
  (EVERY), failed ones included, in December and January only, is at most 372 a month. Each
  answer is the season's whole playoff, 11 games. The basketball tournament's scores use the same
  allowance, in March and April (college_basketball.py).
- It doesn't say how soon a finished game gets its score, so each run looks back over LOOK_BACK.
  That costs nothing: the games are in the same answer.
- Its terms (https://collegefootballdata.com/terms, read 2026-12-26) allow an app to show the data,
  commercial or not. A credit is "appreciated but not required", and the app gives one
  (ATTRIBUTION). The key stays on the server and is never published. The terms give no rights to
  logos, so none are used.
- Teams are named as the service names them, by school: "Ohio State", "Texas A&M".

Written from the API's published definition (https://api.collegefootballdata.com/api-docs.json) and
checked against its real answer for the 2025 season's 11 games, both on 2026-12-26.
"""

from __future__ import annotations

import logging
from datetime import UTC, date, datetime, timedelta
from typing import Any

import httpx

from .classify import Verdict
from .fetch import RawArticle, clean_text, http_client
from .football_data import UnexpectedAnswerError
from .results import HTTP_TIMEOUT_S, SCHEDULE_OFFSET, WHY_PLAYOFFS, scored
from .sources import Source

log = logging.getLogger(__name__)

API = "https://api.collegefootballdata.com"
SERVICE = "College Football Data"
HOMEPAGE = "https://collegefootballdata.com/"
ATTRIBUTION = "Data provided by CollegeFootballData.com"  # the words its terms suggest
LEAGUE = "college-football"
COMPETITION = "cfp"  # the College Football Playoff, the one playoff the API knows
# The months (UTC) the playoff can have games in. Outside them no request is made.
PLAYOFF_MONTHS = frozenset({12, 1})
SEASON_STARTS = 8  # August: a season is named by the year it starts in, so January's is last year's
LOOK_BACK = timedelta(days=7)
EVERY = timedelta(hours=2)
# The rounds, as the API names them: how the headline ends, and the summary's words for the game.
ROUNDS = {
    "first_round": (
        "in the College Football Playoff",
        "in the first round of the College Football Playoff",
    ),
    "quarterfinal": ("in a College Football Playoff quarterfinal",) * 2,
    "semifinal": ("in a College Football Playoff semifinal",) * 2,
    "championship": (
        "to win the national championship",
        "in the College Football Playoff final, to win the national championship",
    ),
}
# The bowls that host quarterfinals and semifinals. The API gives a name to games that aren't bowls
# too ("College Football Playoff First Round Game"), so a bowl is known by these.
BOWLS = ("Rose", "Sugar", "Orange", "Cotton", "Peach", "Fiesta")


class CollegeFootball:
    name = "college-football-data"
    leagues = frozenset({LEAGUE})
    every = EVERY
    failures_wait = True
    catches_up = False  # LOOK_BACK does

    def __init__(self, api_key: str, http: httpx.Client | None = None) -> None:
        self.http = http or http_client(HTTP_TIMEOUT_S)
        self.headers = {"Authorization": f"Bearer {api_key}"}  # in a header, never the URL

    def finals(self, source: Source, days: list[date]) -> list[tuple[RawArticle, Verdict]]:
        """The playoff games finished on these days (UTC) or in the week before, written up, and
        none outside the playoff's months. Raises httpx.HTTPError when the service fails, and
        UnexpectedAnswerError for an answer that isn't a list of games."""
        if not any(d.month in PLAYOFF_MONTHS for d in days):
            return []
        first, last = min(days) - LOOK_BACK, max(days)
        out = []
        params: dict[str, str | int] = {"year": season(last), "competition": COMPETITION}
        for game in read_games(self.http, f"{API}/games", self.headers, params, SERVICE):
            when = start_time(game.get("startDate"))
            if when and first <= when.date() <= last:
                written = write_up(source, game)
                if written:
                    out.append(written)
        return out


def read_games(
    http: httpx.Client,
    url: str,
    headers: dict[str, str],
    params: dict[str, str | int],
    service: str,
) -> list[dict[str, Any]]:
    """The games in the service's answer. College Basketball Data answers in the same way
    (college_basketball.py). Raises httpx.HTTPError when the request fails, and
    UnexpectedAnswerError for an answer that isn't a list."""
    resp = http.get(url, headers=headers, params=params)
    resp.raise_for_status()
    try:
        body = resp.json()
    except ValueError as e:
        raise UnexpectedAnswerError(f"{service} answered no JSON") from e
    if not isinstance(body, list):
        raise UnexpectedAnswerError(f"{service}'s answer isn't a list of games")
    return [g for g in body if isinstance(g, dict)]


def season(day: date) -> int:
    """The season a day falls in, as the API names it: January 2027 is in the 2026 season."""
    return day.year if day.month >= SEASON_STARTS else day.year - 1


def write_up(source: Source, game: dict[str, Any]) -> tuple[RawArticle, Verdict] | None:
    """A finished playoff game as an article and its verdict, or None to skip it: not finished, not
    marked as the playoff's, in a round this doesn't know, or missing its teams, score, time or id.
    The request asks for the playoff only; if the API ever ignored that, another game still
    wouldn't reach every reader."""
    playoff = game.get("playoff")
    if not isinstance(playoff, dict) or playoff.get("competition") != COMPETITION:
        return None
    words = ROUNDS.get(str(playoff.get("round")))
    if words is None or game.get("completed") is not True or game.get("id") is None:
        return None
    home, away = clean_text(game.get("homeTeam"), 80), clean_text(game.get("awayTeam"), 80)
    home_points, away_points = game.get("homePoints"), game.get("awayPoints")
    when = start_time(game.get("startDate"))
    if not (home and away) or when is None:
        return None
    if not (isinstance(home_points, int) and isinstance(away_points, int)):
        return None
    if home_points == away_points:
        # Overtime goes on until someone wins, so the score isn't in yet: read again next run.
        log.warning("%s game %s is finished but its score is level", SERVICE, game["id"])
        return None
    won_home = home_points > away_points
    winner, loser = (home, away) if won_home else (away, home)
    score = f"{max(home_points, away_points)}-{min(home_points, away_points)}"
    # Every playoff game is played in the United States, and listed by the date there.
    played = (when - SCHEDULE_OFFSET).date()
    in_headline, in_summary = words
    summary = f"{winner} beat {loser} {score}"
    if game.get("neutralSite") is False:  # the first round is played at the higher seed's stadium
        summary += " at home" if won_home else " on the road"
    elif bowl := _bowl(playoff.get("bowlName")):
        summary += f" at the {bowl}"
    summary += f" on {played:%B} {played.day} {in_summary}. Final score."
    return scored(
        source,
        key=f"{CollegeFootball.name}/{LEAGUE}/{game['id']}",
        url=HOMEPAGE,
        title=f"College Football Playoff {played.isoformat()}: "
        f"{away} {away_points} at {home} {home_points}",
        headline=f"{winner} beat {loser} {score} {in_headline}",
        summary=summary,
        when=when,
        teams=[home, away],
        why=WHY_PLAYOFFS,
    )


def _bowl(raw: object) -> str | None:
    """The bowl a game was played as, without a sponsor's name, or None when it isn't one of
    BOWLS: the first round and the final aren't bowls."""
    words = clean_text(str(raw or ""), 200).split()
    found = [b for b in BOWLS if b in words]
    return f"{found[0]} Bowl" if len(found) == 1 else None


def start_time(raw: object) -> datetime | None:
    """A game's start in UTC, or None when the service gives no readable one."""
    try:
        when = datetime.fromisoformat(str(raw or "").replace("Z", "+00:00"))
    except ValueError:
        return None
    return when if when.tzinfo else when.replace(tzinfo=UTC)
