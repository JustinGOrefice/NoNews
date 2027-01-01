"""Final scores from football-data.org's free tier, written up and published like the other
leagues' (results.py), with no classifier call:

- The Premier League's (#74), for readers who follow one of the clubs. The editorial policy keeps
  feed reports of league games out of Sports for everyone, so these are the only league results a
  club's fans get.
- The Champions League's knockout rounds (#404), from the play-offs in February to the final, for
  every reader, like the other leagues' playoffs.

What to know about the service:

- The free tier: both competitions among others, scores "delayed" (by how long, it doesn't say),
  10 requests a minute with a key from a free registration, sent as X-Auth-Token. One request a
  run for each: the Premier League's finished matches from two days back to today, and in the
  knockout rounds' months the Champions League's whole season, since a second leg can't be told
  without the first. After an outage, both look back over it, up to a week more
  (pipeline._results_days).
- A score's fullTime counts a shootout's goals too: the 2026 final, 1-1 and 4-3 on penalties, is
  given as 5-4 (read with NoNews's key, 2026-12-26).
- Its terms (on the registration page, 2018): an app that shows the data must credit it with
  ATTRIBUTION where readers see it (the app does, on each score); club crests are their
  owners', so none is used; a key serves one application and may not be kept in an open
  source repository (it lives in the server's deploy/.env). If NoNews ever cancels, the scores
  stored from it may no longer be shown.
- Clubs are named as teams.official_club names them, so a follow from a story matches.

Written from the API's documentation (docs.football-data.org, v4). The Premier League's scores have
come in since 2026-12-22, and the Champions League's fields were read from last season's answer.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Any

import httpx

from .classify import Verdict
from .fetch import RawArticle, clean_text, http_client
from .results import HTTP_TIMEOUT_S, RESULTS_EVERY, scored
from .sources import RESULTS_LEAGUES, Source
from .teams import official_club

log = logging.getLogger(__name__)

API = "https://api.football-data.org/v4"
HOMEPAGE = "https://www.football-data.org/"
# Their terms, 7.1: "Football data provided by the Football-Data.org API", in a visible place.
ATTRIBUTION = "Football data provided by the Football-Data.org API"
COMPETITIONS = {"premier-league": "PL", "champions-league": "CL"}
# Scores come in late on the free tier: each run looks back this far before the days asked for.
DELAY_MARGIN = timedelta(days=1)
WHY = "A Premier League result for a club you follow."
WHY_KNOCKOUT = "A Champions League knockout result, shown to every reader."
# The Champions League's knockout stages, as the API names them, and one tie of each. The league
# phase isn't here: like a regular season's, its games aren't for everyone.
KNOCKOUT_STAGES = {
    "PLAYOFFS": "knockout play-off",
    "LAST_16": "round of 16 tie",
    "QUARTER_FINALS": "quarter-final",
    "SEMI_FINALS": "semi-final",
    "FINAL": "final",
}
# The months (UTC) those can be played in. No request is made when none of the days asked about is
# in them: the league phase ends in January, and the qualifying rounds, with play-offs of their own,
# are in July and August.
KNOCKOUT_MONTHS = frozenset({2, 3, 4, 5, 6})
LEGS = 2  # every knockout tie but the final is played home and away


class UnexpectedAnswerError(ValueError):
    """An answer that isn't the competition's matches."""


class FootballData:
    name = "football-data"
    leagues = frozenset(COMPETITIONS)
    every = RESULTS_EVERY
    failures_wait = False
    catches_up = True

    def __init__(self, api_key: str, http: httpx.Client | None = None) -> None:
        self.http = http or http_client(HTTP_TIMEOUT_S)
        self.headers = {"X-Auth-Token": api_key}  # in a header, never the URL

    def finals(self, source: Source, days: list[date]) -> list[tuple[RawArticle, Verdict]]:
        """The league's matches finished on these days (UTC) or the one before, written up.
        Raises httpx.HTTPError when the service fails (a 429 included: asked again next run),
        and UnexpectedAnswerError for an answer that isn't its matches."""
        if source.postseason:
            return self._knockouts(source, days)
        params = {
            "dateFrom": (min(days) - DELAY_MARGIN).isoformat(),
            # The API may leave out matches on dateTo itself (its changelog says so): a day on.
            "dateTo": (max(days) + timedelta(days=1)).isoformat(),
            "status": "FINISHED",
        }
        written = [write_up(source, m) for m in self._matches(source, params)]
        return [w for w in written if w]

    def _knockouts(self, source: Source, days: list[date]) -> list[tuple[RawArticle, Verdict]]:
        """The knockout matches finished on these days or the one before, for every reader."""
        if not any(d.month in KNOCKOUT_MONTHS for d in days):
            return []
        # The whole season, named by the year it started in, so that both legs of a tie are here.
        matches = self._matches(source, {"season": str(max(days).year - 1)})
        first, last = min(days) - DELAY_MARGIN, max(days)
        out = []
        for match in matches:
            when = _when(match.get("utcDate"))
            if when and first <= when.date() <= last:
                written = write_up_knockout(source, match, matches)
                if written:
                    out.append(written)
        return out

    def _matches(self, source: Source, params: dict[str, str]) -> list[dict[str, Any]]:
        code = COMPETITIONS[source.league or ""]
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
        return [m for m in matches if isinstance(m, dict)]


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


@dataclass(frozen=True)
class Score:
    """A knockout match's score: its goals, extra time's included and a shootout's not."""

    home: int
    away: int
    extra_time: bool = False
    penalties: tuple[int, int] | None = None  # home, away


def write_up_knockout(
    source: Source, match: dict[str, Any], season: list[dict[str, Any]]
) -> tuple[RawArticle, Verdict] | None:
    """A finished Champions League knockout match as an article and its verdict, or None to skip
    it: not a knockout stage, not finished, or missing its clubs, score, time or id. A second
    leg's says who goes through, from the first leg's score in `season`: a club can win on the
    night and still go out."""
    stage = KNOCKOUT_STAGES.get(str(match.get("stage")))
    if stage is None or match.get("status") != "FINISHED" or match.get("id") is None:
        return None
    home, away = _club(match.get("homeTeam")), _club(match.get("awayTeam"))
    score, when = _score(match), _when(match.get("utcDate"))
    if not (home and away) or score is None or when is None:
        return None
    legs = _legs(match, season)
    leg = legs.index(match) + 1 if len(legs) == LEGS else None
    total = _aggregate(match, score, legs[0]) if leg == LEGS else None
    final = match.get("stage") == "FINAL"
    # Who the match sends through, or makes champion. A first leg decides nothing.
    decider = (score.home, score.away) if final else total
    decided = score.penalties or decider
    if not _adds_up(score.penalties, decider):
        # Whatever its status says, part of the score is wrong or not in yet: read again next run.
        log.warning("football-data.org match %s is finished but its score isn't", match["id"])
        return None
    winner, loser = (home, away) if decided and decided[0] > decided[1] else (away, home)

    played = when.date()
    day = f"{played:%B} {played.day}"
    # The title has every number the write-up depends on: a change to one is what corrects it
    # (store._correct_score), extra time and the first leg's score included.
    title = f"Champions League {played.isoformat()}: {home} {score.home}-{score.away} {away}"
    if score.extra_time:
        title += " after 120 minutes"
    summary = _on_the_night(home, away, score, day, neutral=final)
    summary += f" in {_whose(leg, final=final)} Champions League {stage}."
    champions = " to win the Champions League" if final else ""
    if score.penalties:
        shootout = _high_low(score.penalties)
        headline = f"{winner} beat {loser} {shootout} on penalties{champions}"
        level = f"The tie was level at {total[0]}-{total[1]} on aggregate, and " if total else ""
        through = champions or " to go through"
        summary += f" {level}{winner} won the penalty shootout {shootout}{through}."
        title += f" ({score.penalties[0]}-{score.penalties[1]} on penalties)"
    elif total:
        headline = f"{winner} beat {loser} {_high_low(total)} on aggregate"
        summary += f" {winner} go through {_high_low(total)} on aggregate."
    elif score.home == score.away:
        headline = f"{home} and {away} draw {score.home}-{score.away}"
    else:
        won, lost = (home, away) if score.home > score.away else (away, home)
        headline = f"{won} beat {lost} {_high_low((score.home, score.away))}{champions}"
    if total:
        title += f" ({total[0]}-{total[1]} on aggregate)"
    return scored(
        source,
        key=f"football-data/{source.league}/{match['id']}",
        url=HOMEPAGE,
        title=title,
        headline=headline,
        summary=summary,
        when=when,
        teams=[home, away],
        why=WHY_KNOCKOUT,
        league="club-soccer",  # the policy's league for club competitions
    )


def _adds_up(penalties: tuple[int, int] | None, decider: tuple[int, int] | None) -> bool:
    """Whether a match ended as its score says: a shootout has a winner and follows a level score
    (the tie's or the final's, when known), and without one that score isn't level."""
    if penalties and penalties[0] == penalties[1]:
        return False
    return decider is None or (decider[0] == decider[1]) == (penalties is not None)


def _on_the_night(home: str, away: str, score: Score, day: str, *, neutral: bool) -> str:
    """The match itself: "Arsenal beat Chelsea 2-1 after extra time at home on March 10"."""
    extra = " after extra time" if score.extra_time else ""
    if score.home == score.away:
        return f"{home} and {away} drew {score.home}-{score.away}{extra} on {day}"
    won_home = score.home > score.away
    winner, loser = (home, away) if won_home else (away, home)
    where = "" if neutral else " at home" if won_home else " away"
    goals = _high_low((score.home, score.away))
    return f"{winner} beat {loser} {goals}{extra}{where} on {day}"


def _whose(leg: int | None, *, final: bool) -> str:
    """Which match of a stage: "the" final, or the first or second leg of the clubs' own tie."""
    if final:
        return "the"
    return f"the {'first' if leg == 1 else 'second'} leg of their" if leg else "their"


def _high_low(goals: tuple[int, int]) -> str:
    return f"{max(goals)}-{min(goals)}"


def _score(match: dict[str, Any]) -> Score | None:
    """A knockout match's score, or None when part of it is missing. fullTime counts a shootout's
    goals too, so a match that had one is added up from its parts."""
    score = match.get("score") or {}
    duration = score.get("duration")
    if duration == "PENALTY_SHOOTOUT":
        regular, extra = _goals(score.get("regularTime")), _goals(score.get("extraTime"))
        penalties = _goals(score.get("penalties"))
        if regular is None or extra is None or penalties is None:
            return None
        return Score(regular[0] + extra[0], regular[1] + extra[1], True, penalties)
    full = _goals(score.get("fullTime"))
    if full is None or duration not in {"REGULAR", "EXTRA_TIME"}:
        return None
    return Score(*full, extra_time=duration == "EXTRA_TIME")


def _goals(part: object) -> tuple[int, int] | None:
    home, away = (part.get("home"), part.get("away")) if isinstance(part, dict) else (None, None)
    return (home, away) if isinstance(home, int) and isinstance(away, int) else None


def _club_id(match: dict[str, Any], side: str) -> object:
    team = match.get(side)
    return team.get("id") if isinstance(team, dict) else None


def _legs(match: dict[str, Any], season: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The matches of this one's tie, first leg first: the same two clubs in the same stage."""
    clubs = {_club_id(match, "homeTeam"), _club_id(match, "awayTeam")}
    if None in clubs:
        return [match]
    tie = [
        m
        for m in season
        if m.get("stage") == match.get("stage")
        and {_club_id(m, "homeTeam"), _club_id(m, "awayTeam")} == clubs
    ]
    return sorted(tie, key=lambda m: str(m.get("utcDate")))


def _aggregate(
    match: dict[str, Any], score: Score, first_leg: dict[str, Any]
) -> tuple[int, int] | None:
    """The tie's goals after its second leg, for this match's home and away clubs, or None when
    the first leg has no final score."""
    first = _score(first_leg) if first_leg.get("status") == "FINISHED" else None
    if first is None:
        return None
    if _club_id(first_leg, "homeTeam") == _club_id(match, "homeTeam"):
        return score.home + first.home, score.away + first.away
    return score.home + first.away, score.away + first.home


def _club(team: object) -> str:
    """A club's name as teams.official_club writes it, from its name or short name."""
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
