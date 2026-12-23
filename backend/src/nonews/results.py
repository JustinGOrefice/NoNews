"""Regular-season final scores from BALLDONTLIE, for readers who follow one of the teams.

The editorial policy keeps feed recaps of regular-season games out of the Sports section for
everyone; postseason games, records and milestones still come through the feeds. A fan's own
team's games come from here instead: complete and factual, written from the score with no
classifier call, and shown only to readers who follow one of the teams (/v1/feed/sports/results;
the app filters to its teams on the device).

The free tier covers these four leagues, at 5 requests a minute. Docs: https://docs.balldontlie.io/
The Premier League's come from football-data.org instead (football_data.py, #74).
"""

from __future__ import annotations

import hashlib
import logging
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Any, Protocol

import httpx

from .classify import Verdict
from .fetch import RawArticle, clean_text, http_client
from .sources import RESULTS_LEAGUES, Source

log = logging.getLogger(__name__)

API = "https://api.balldontlie.io"
HOMEPAGE = "https://www.balldontlie.io/"
HTTP_TIMEOUT_S = 30
PER_PAGE = 100  # the most the API returns at once
MAX_PAGES = 3  # per league per run; a full NBA or MLB slate over two days fits in one
# 5 requests a minute on the free tier. A 429 waits once, then fails until the next run.
REQUEST_GAP_S = 13.0
RATE_LIMIT_WAIT_S = 60.0
WHY = "A regular-season result for a team you follow."
# All four leagues play in North America and list games by the local date. A start time in UTC
# minus 5 hours gives that date: an evening game at 00:00-03:00 UTC belongs to the day before.
SCHEDULE_OFFSET = timedelta(hours=5)


class ResultsReader(Protocol):
    """A service's final scores: BALLDONTLIE's leagues, or football-data.org's."""

    name: str  # the service: its polls' key, and each score's classified_by
    leagues: frozenset[str]  # the RESULTS_LEAGUES it has

    def finals(self, source: Source, days: list[date]) -> list[tuple[RawArticle, Verdict]]:
        """The league's games that finished on these days (UTC), written up. Raises
        httpx.HTTPError when the service fails."""


@dataclass(frozen=True)
class LeagueApi:
    """Where a league's games are, and how its fields are named."""

    path: str
    home: str
    away: str
    name: str  # the team's full name, e.g. "Boston Celtics"
    home_score: tuple[str, ...]  # path to the score in the game object
    away_score: tuple[str, ...]
    # The request filter for regular-season games only (#184). Each league names it its own
    # way. Without it MLB returns spring training, and the NBA its play-in and NBA Cup final.
    regular: tuple[str, str | int]


LEAGUES: dict[str, LeagueApi] = {
    "nba": LeagueApi(
        "/v1/games",
        "home_team",
        "visitor_team",
        "full_name",
        ("home_team_score",),
        ("visitor_team_score",),
        ("season_type", "regular"),  # not preseason, ist (the NBA Cup final), playin, playoffs
    ),
    "nfl": LeagueApi(
        "/nfl/v1/games",
        "home_team",
        "visitor_team",
        "full_name",
        ("home_team_score",),
        ("visitor_team_score",),
        ("season_types[]", 2),  # 1 preseason, 2 regular season, 3 postseason
    ),
    "wnba": LeagueApi(
        "/wnba/v1/games",
        "home_team",
        "visitor_team",
        "full_name",
        ("home_score",),
        ("away_score",),
        ("season_type", 2),  # 2 regular season, 3 postseason
    ),
    "mlb": LeagueApi(
        "/mlb/v1/games",
        "home_team",
        "away_team",
        "display_name",
        ("home_team_data", "runs"),
        ("away_team_data", "runs"),
        ("season_type", "regular"),  # not spring_training or postseason
    ),
}


class BallDontLie:
    name = "balldontlie"
    leagues = frozenset(LEAGUES)

    def __init__(
        self,
        api_key: str,
        http: httpx.Client | None = None,
        gap_s: float = REQUEST_GAP_S,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.http = http or http_client(HTTP_TIMEOUT_S)
        # The key goes in a header, never a URL. BALLDONTLIE takes it bare, with no "Bearer".
        self.headers = {"Authorization": api_key}
        self.gap_s, self.sleep = gap_s, sleep
        self.last: float | None = None  # monotonic time of the last request

    def _get(self, path: str, params: httpx.QueryParams) -> dict[str, Any]:
        for attempt in range(2):
            if self.last is not None:
                self.sleep(max(0.0, self.last + self.gap_s - time.monotonic()))
            self.last = time.monotonic()
            resp = self.http.get(f"{API}{path}", headers=self.headers, params=params)
            if resp.status_code != httpx.codes.TOO_MANY_REQUESTS or attempt:
                break
            log.info("BALLDONTLIE rate limit; waiting %ss", RATE_LIMIT_WAIT_S)
            self.sleep(RATE_LIMIT_WAIT_S)
        resp.raise_for_status()
        body: dict[str, Any] = resp.json()
        return body

    def finals(self, source: Source, days: list[date]) -> list[tuple[RawArticle, Verdict]]:
        """The league's regular-season games that finished on these days, written up.
        Raises httpx.HTTPError when the service fails (a 429 included: retried next run)."""
        league = source.league or ""
        api = LEAGUES[league]
        games: list[tuple[RawArticle, Verdict]] = []
        cursor: Any = None
        for _ in range(MAX_PAGES):
            params: list[tuple[str, str | int | float | bool | None]] = [
                ("dates[]", d.isoformat()) for d in days
            ]
            params += [api.regular, ("per_page", PER_PAGE)]
            if cursor is not None:
                params.append(("cursor", cursor))
            body = self._get(api.path, httpx.QueryParams(params))
            for game in body.get("data", []):
                written = write_up(source, league, api, game)
                if written:
                    games.append(written)
            cursor = (body.get("meta") or {}).get("next_cursor")
            if cursor is None:
                break
        return games


def is_final(game: dict[str, Any]) -> bool:
    """Leagues report a finished game differently: "final", "Final", "STATUS_FINAL", "post"."""
    state = str(game.get("status_state") or "").lower()
    status = str(game.get("status") or "").lower()
    return state in {"final", "post"} or status.startswith("final") or status == "status_final"


def _regular(game: dict[str, Any]) -> bool:
    """False for a game marked as preseason, spring training, an exhibition or the
    postseason. Leagues give the type as a word ("regular") or a number (2); most games
    don't give it at all."""
    kind = game.get("season_type")
    return kind is None or str(kind).lower() in {"regular", "2"}


def _dig(game: dict[str, Any], path: tuple[str, ...]) -> Any:
    value: Any = game
    for key in path:
        value = value.get(key) if isinstance(value, dict) else None
    return value


def _when(game: dict[str, Any]) -> datetime | None:
    """The game's start, or noon UTC on its day when only the date is given: late enough that
    SCHEDULE_OFFSET doesn't move it to the day before, as it would midnight (story_day.py)."""
    raw = str(game.get("datetime") or game.get("date") or "")
    try:
        if len(raw) <= len("2026-12-04"):
            day = date.fromisoformat(raw)
            return datetime(day.year, day.month, day.day, 12, tzinfo=UTC)
        when = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None
    return when if when.tzinfo else when.replace(tzinfo=UTC)


def game_day(game: dict[str, Any], when: datetime) -> date:
    """The date the game was played, as the league lists it. NBA and WNBA give it as `date`;
    NFL and MLB give only the start time in UTC."""
    try:
        return date.fromisoformat(str(game.get("date") or ""))
    except ValueError:
        return (when - SCHEDULE_OFFSET).date()


def write_up(
    source: Source, league: str, api: LeagueApi, game: dict[str, Any]
) -> tuple[RawArticle, Verdict] | None:
    """A finished regular-season game as an article and its verdict, or None to skip it.
    Postseason games are left to the feeds, which every reader sees. The request asks for the
    regular season only; a game that says it's of another type is skipped all the same."""
    if game.get("postseason") or not is_final(game) or not _regular(game):
        return None
    home = clean_text(_dig(game, (api.home, api.name)), 80)
    away = clean_text(_dig(game, (api.away, api.name)), 80)
    home_score, away_score = _dig(game, api.home_score), _dig(game, api.away_score)
    when = _when(game)
    if not (home and away and isinstance(home_score, int) and isinstance(away_score, int)):
        return None
    if when is None or game.get("id") is None:
        return None
    label = RESULTS_LEAGUES[league]
    played = game_day(game, when)
    day = f"{played:%B} {played.day}"
    if home_score == away_score:
        headline = f"{home} and {away} tie {home_score}-{away_score}"
        summary = f"The {home} and the {away} tied {home_score}-{away_score} on {day}."
    else:
        won_home = home_score > away_score
        winner, loser = (home, away) if won_home else (away, home)
        high, low = max(home_score, away_score), min(home_score, away_score)
        headline = f"{winner} beat {loser} {high}-{low}"
        where = "at home" if won_home else "on the road"
        summary = f"The {winner} beat the {loser} {high}-{low} {where} on {day}."
    summary += f" {label} regular season, final score."
    return scored(
        source,
        key=f"balldontlie/{league}/{game['id']}",
        url=HOMEPAGE,
        title=f"{label} {played.isoformat()}: {away} {away_score} at {home} {home_score}",
        headline=headline,
        summary=summary,
        when=when,
        teams=[home, away],
    )


def scored(  # noqa: PLR0913 - the parts of a write-up, keyword-only
    source: Source,
    *,
    key: str,
    url: str,
    title: str,
    headline: str,
    summary: str,
    when: datetime,
    teams: list[str],
    why: str = WHY,
) -> tuple[RawArticle, Verdict]:
    """A final score as an article and its verdict: published as it is, with no classifier.
    `key` names the game at its service, for the article's id. The date and score in `title`
    make it unique, so add_raw's headline check never mistakes two meetings of the same teams
    for one story."""
    article = RawArticle(
        id=hashlib.sha256(key.encode()).hexdigest()[:16],
        source_id=source.id,
        url=url,
        title=title,
        description=summary,
        published_at=when,
    )
    verdict = Verdict.model_validate(
        {
            "include": True,
            "category": "sports",
            "reject_reason": "none",
            "neutral_headline": headline,
            "summary": summary,
            "why_it_matters": why,
            "substance": 3,
            "sensationalism": 1,
            "topics": [],
            "leagues": [source.league],  # checked against the policy's league list
            "teams": teams,
            "regions": [],
        }
    )
    return article, verdict
