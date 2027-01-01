"""Final scores from BALLDONTLIE: the regular season for readers who follow one of the teams,
and the playoffs for everyone.

The editorial policy keeps feed recaps of regular-season games out of the Sports section for
everyone; postseason games, records and milestones are significant. A fan's own team's
regular-season games come from here: complete and factual, written from the score with no
classifier call, and shown only to readers who follow one of the teams (/v1/feed/sports/results;
the app filters to its teams on the device).

Playoff games come from here too (#404), written up the same way and shown to everyone in the
main feed, since no feed carries them while BBC Sport and NPR Sports are paused (#389). They're
asked for only in the months a league's postseason can have games (`playoff_months`).

The free tier covers these four leagues, at 5 requests a minute. Docs: https://docs.balldontlie.io/
The Premier League's and the Champions League's come from football-data.org instead
(football_data.py, #74, #404), the College Football Playoff's from College Football Data
(college_football.py, #461), and the men's NCAA basketball tournament's from College Basketball
Data (college_basketball.py, #464).
"""

from __future__ import annotations

import hashlib
import logging
import time
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Any, Protocol

import httpx

from .classify import Verdict
from .fetch import RawArticle, clean_text, http_client
from .sources import RESULTS_LEAGUES, Source
from .teams import TEAMS

log = logging.getLogger(__name__)

API = "https://api.balldontlie.io"
HOMEPAGE = "https://www.balldontlie.io/"
HTTP_TIMEOUT_S = 30
PER_PAGE = 100  # the most the API returns at once
# Per list of games asked for. A full NBA or MLB slate over two days fits in one, the longest
# catch-up after an outage (pipeline.RESULTS_GAP_MAX) in two, and an NFL season (272) in three.
MAX_PAGES = 3
# 5 requests a minute on the free tier. A 429 waits once, then fails until the next run.
REQUEST_GAP_S = 13.0
RATE_LIMIT_WAIT_S = 60.0
WHY = "A regular-season result for a team you follow."
WHY_PLAYOFFS = "A playoff result, shown to every reader."
# All four leagues play in North America and list games by the local date. A start time in UTC
# minus 5 hours gives that date: an evening game at 00:00-03:00 UTC belongs to the day before.
SCHEDULE_OFFSET = timedelta(hours=5)


# How often each source is asked, unless its service's allowance is too small for that.
RESULTS_EVERY = timedelta(hours=1)


class ResultsReader(Protocol):
    """A service's final scores: BALLDONTLIE's leagues, football-data.org's, College Football
    Data's, or College Basketball Data's."""

    name: str  # the service: its polls' key, and each score's classified_by
    leagues: frozenset[str]  # the leagues it has, as sources name them (Source.league)
    every: timedelta  # each source is asked at most this often
    # Whether a failed request waits that long too, not only until the next run: for a service
    # with a monthly allowance, which a long failure could otherwise use up.
    failures_wait: bool
    # Whether it's asked for the days an outage missed too (pipeline.RESULTS_GAP_MAX). Not a reader
    # that looks back a week by itself, in an answer that holds the whole season: a longer window
    # would only make it ask for longer after its season ends.
    catches_up: bool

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
    # The request filter for postseason games only (#404), and the months (UTC) the league's
    # postseason can have games in. No request is made when none of the days asked about is in them.
    playoffs: tuple[str, str | int]
    playoff_months: frozenset[int]
    # The playoff rounds normally played at one of the two teams' own stadiums, by the game's
    # `week`, in a league whose others aren't (#486). None: all of them are.
    home_weeks: frozenset[int] | None = None
    # The request filter for one season's games, in a league that plays some away from the home
    # team's own stadium, such as the NFL's games abroad (#486). The season's schedule shows which.
    # None: every game is taken to be at the home team's.
    season: str | None = None


LEAGUES: dict[str, LeagueApi] = {
    "nba": LeagueApi(
        "/v1/games",
        "home_team",
        "visitor_team",
        "full_name",
        ("home_team_score",),
        ("visitor_team_score",),
        ("season_type", "regular"),  # not preseason, ist (the NBA Cup final), playin, playoffs
        ("season_type", "playoffs"),  # not the play-in or the NBA Cup final
        frozenset({4, 5, 6}),
    ),
    "nfl": LeagueApi(
        "/nfl/v1/games",
        "home_team",
        "visitor_team",
        "full_name",
        ("home_team_score",),
        ("visitor_team_score",),
        ("season_types[]", 2),  # 1 preseason, 2 regular season, 3 postseason
        ("season_types[]", 3),
        frozenset({1, 2}),  # wild card weekend to the Super Bowl
        # The wild card round, the divisional round and the conference championships. The Super
        # Bowl comes after them (week 5 in February 2026's real answer), at a stadium picked years
        # ahead. That can turn out to be the listed home team's own, so the week decides, not the
        # stadium. The service has no field that says a site is neutral (its published definition,
        # read 2027-01-01).
        home_weeks=frozenset({1, 2, 3}),
        season="seasons[]",
    ),
    "wnba": LeagueApi(
        "/wnba/v1/games",
        "home_team",
        "visitor_team",
        "full_name",
        ("home_score",),
        ("away_score",),
        ("season_type", 2),  # 2 regular season, 3 postseason
        ("season_type", 3),
        frozenset({9, 10}),
    ),
    "mlb": LeagueApi(
        "/mlb/v1/games",
        "home_team",
        "away_team",
        "display_name",
        ("home_team_data", "runs"),
        ("away_team_data", "runs"),
        ("season_type", "regular"),  # not spring_training or postseason
        ("season_type", "postseason"),
        frozenset({9, 10, 11}),
    ),
}


class BallDontLie:
    name = "balldontlie"
    leagues = frozenset(LEAGUES)
    every = RESULTS_EVERY
    failures_wait = False
    catches_up = True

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
        self.stadiums: dict[tuple[str, int], dict[str, str]] = {}  # by league and season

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
        """The league's games that finished on these days, written up: its regular season,
        or for a postseason source its playoffs, and none outside `playoff_months`.
        Raises httpx.HTTPError when the service fails (a 429 included: retried next run)."""
        league = source.league or ""
        api = LEAGUES[league]
        games: list[tuple[RawArticle, Verdict]] = []
        if source.postseason and not any(d.month in api.playoff_months for d in days):
            return games
        kind = api.playoffs if source.postseason else api.regular
        for game in self._games(api, *(("dates[]", d.isoformat()) for d in days), kind):
            neutral = is_final(game) and self._neutral(source, league, api, game)
            written = write_up(source, league, api, game, neutral=neutral)
            if written:
                games.append(written)
        return games

    def _games(self, api: LeagueApi, *filters: tuple[str, str | int]) -> Iterator[dict[str, Any]]:
        """The league's games that match, page by page."""
        cursor: Any = None
        for _ in range(MAX_PAGES):
            params: list[tuple[str, str | int | float | bool | None]] = [*filters]
            params.append(("per_page", PER_PAGE))
            if cursor is not None:
                params.append(("cursor", cursor))
            body = self._get(api.path, httpx.QueryParams(params))
            yield from body.get("data", [])
            cursor = (body.get("meta") or {}).get("next_cursor")
            if cursor is None:
                break

    def _neutral(self, source: Source, league: str, api: LeagueApi, game: dict[str, Any]) -> bool:
        """Whether a game wasn't at the home team's own stadium, or that can't be told (#486): the
        Super Bowl, the NFL's games abroad, and one moved by a storm or a fire."""
        if source.postseason and api.home_weeks and game.get("week") not in api.home_weeks:
            return True
        if api.season is None:
            return False
        season: int | None = game.get("season")
        venue: str | None = game.get("venue")
        if season is None or not venue:
            return True
        if (league, season) not in self.stadiums:  # asked once a run: the reader is made for it
            self.stadiums[league, season] = {}
            try:
                schedule = self._games(api, (api.season, season), api.regular)
                self.stadiums[league, season] = own_stadiums(api, schedule)
            except httpx.HTTPError as e:  # the scores matter more than who was at home
                log.warning("%s scores written without home or road: no schedule: %s", league, e)
        return self.stadiums[league, season].get(_dig(game, (api.home, api.name))) != venue


def own_stadiums(api: LeagueApi, schedule: Iterable[dict[str, Any]]) -> dict[str, str]:
    """Each team's own stadium: where the season's schedule puts more than half of its home games.
    Told from the schedule, since stadiums change their names and teams their stadiums. In 2026's
    this left out the nine games abroad and no other (read 2027-01-01, #486)."""
    at: defaultdict[str, Counter[str | None]] = defaultdict(Counter)
    for game in schedule:
        at[_dig(game, (api.home, api.name))][game.get("venue")] += 1
    own = {}
    for team, venues in at.items():
        venue, games = venues.most_common(1)[0]
        if venue and games * 2 > venues.total():
            own[team] = venue
    return own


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


def _postseason(game: dict[str, Any]) -> bool:
    """True for a game marked as the postseason. A game's type decides, so the NBA's play-in
    and NBA Cup final are left out even when they're also flagged `postseason`; the flag only
    when it gives no type. A game marked neither way is skipped: in a month with regular-season
    games too, a filter the API ignored would otherwise publish them to everyone."""
    kind = game.get("season_type")
    if kind is not None:
        return str(kind).lower() in {"playoffs", "postseason", "3"}
    return game.get("postseason") is True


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
    """The date the game was played, as the league lists it. The NBA gives it as `date`; the
    others give only the start time in UTC."""
    try:
        return date.fromisoformat(str(game.get("date") or ""))
    except ValueError:
        return (when - SCHEDULE_OFFSET).date()


NFL_CLUBS = frozenset(name for name, _, _ in TEAMS["nfl"])


def _between_clubs(source: Source, league: str, home: str, away: str) -> bool:
    """False for an NFL playoff game whose sides aren't both clubs: the Pro Bowl, should the
    service's playoff filter ever let it through (#486). It didn't in February 2026."""
    if not source.postseason or league != "nfl" or {home, away} <= NFL_CLUBS:
        return True
    log.warning("NFL playoff game skipped: %s and %s aren't both clubs", away, home)
    return False


def write_up(
    source: Source, league: str, api: LeagueApi, game: dict[str, Any], *, neutral: bool = False
) -> tuple[RawArticle, Verdict] | None:
    """A finished game as an article and its verdict, or None to skip it: a regular-season
    game for a results source, a playoff game for a postseason one. The request asks for that
    kind only; a game that says it's of another type is skipped all the same. One at a `neutral`
    site is written without "at home" or "on the road"."""
    if not is_final(game):
        return None
    if source.postseason:
        if not _postseason(game):
            return None
    elif game.get("postseason") or not _regular(game):
        return None
    home = clean_text(_dig(game, (api.home, api.name)), 80)
    away = clean_text(_dig(game, (api.away, api.name)), 80)
    home_score, away_score = _dig(game, api.home_score), _dig(game, api.away_score)
    when = _when(game)
    if not (home and away and isinstance(home_score, int) and isinstance(away_score, int)):
        return None
    if when is None or game.get("id") is None or not _between_clubs(source, league, home, away):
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
        where = "" if neutral else " at home" if won_home else " on the road"
        summary = f"The {winner} beat the {loser} {high}-{low}{where} on {day}."
    summary += f" {label} {'playoffs' if source.postseason else 'regular season'}, final score."
    return scored(
        source,
        key=f"balldontlie/{league}/{game['id']}",
        url=HOMEPAGE,
        title=f"{label} {played.isoformat()}: {away} {away_score} at {home} {home_score}",
        headline=headline,
        summary=summary,
        when=when,
        teams=[home, away],
        why=WHY_PLAYOFFS if source.postseason else WHY,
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
    league: str | None = None,
) -> tuple[RawArticle, Verdict]:
    """A final score as an article and its verdict: published as it is, with no classifier.
    `key` names the game at its service, for the article's id. The date and score in `title`
    make it unique, so add_raw's headline check never mistakes two meetings of the same teams
    for one story. `league` is the policy's league for the story, when it isn't the source's."""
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
            "leagues": [league or source.league],  # checked against the policy's league list
            "teams": teams,
            "regions": [],
        }
    )
    return article, verdict
