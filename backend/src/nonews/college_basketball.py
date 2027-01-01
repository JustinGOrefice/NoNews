"""Final scores of the NCAA men's basketball tournament ("March Madness") from College Basketball
Data's free tier (#464), for every reader, written up and published like the other playoffs
(results.py), with no classifier call.

From the Sweet 16 to the final: 15 games. The whole tournament had 67 up to 2026 and has 75 from
2027, 32 of them in two days, which would crowd everything else out of Sports. The regular season,
the conference tournaments and the NIT aren't read.

What to know about the service:

- It's the sister site of College Football Data (college_football.py), with the same key and terms,
  and one allowance for both: 1,000 calls a month, which NoNews also shares with SportsTools. One
  request every two hours (EVERY), failed ones included, from March 20 to April 16 only, is at most
  192 a month, and none in the football playoff's months. Each answer is the whole tournament.
- A game's round is only in a line of text (`gameNotes`), such as "NCAA Men's Basketball
  Championship - East Region - Sweet 16". Its start has changed ("Men's Basketball Championship" up
  to 2025), so a game is known by the round's name at the end, the same in 2022, 2025 and 2026. A
  round this doesn't know is logged, in case the names change too.
- It doesn't say how soon a finished game gets its score, so each run looks back over LOOK_BACK.
- Its terms (https://collegebasketballdata.com/terms, read 2026-12-26) allow an app to show the
  data, commercial or not. A credit is "appreciated but not required", and the app gives one
  (ATTRIBUTION).
- It covers men's basketball only, as far as its documentation shows.

Written from the API's published definition (https://api.collegebasketballdata.com/api-docs.json)
and checked against its real answers for the 2022, 2025 and 2026 tournaments, both on 2026-12-26.
"""

from __future__ import annotations

import logging
import re
from datetime import date
from typing import Any

import httpx

from .classify import Verdict
from .college_football import EVERY, LOOK_BACK, read_games, start_time
from .fetch import RawArticle, clean_text, http_client
from .results import HTTP_TIMEOUT_S, SCHEDULE_OFFSET, scored
from .sources import Source

log = logging.getLogger(__name__)

API = "https://api.collegebasketballdata.com"
SERVICE = "College Basketball Data"
HOMEPAGE = "https://collegebasketballdata.com/"
ATTRIBUTION = "Data provided by CollegeBasketballData.com"  # the words its terms suggest
LEAGUE = "college-basketball"
WHY = "A result from the last rounds of the men's NCAA tournament, shown to every reader."
TOURNAMENT = "NCAA"  # not "NIT" or another
CHAMPIONSHIP = "Men's Basketball Championship"  # in every one of the tournament's game notes
# The days (UTC, month and day) to ask about. Each run asks about yesterday too, so the last
# requests are on April 16. The Sweet 16 starts between March 22 and 28 and the final is played by
# April 8, so this leaves a late score its week (LOOK_BACK).
OPENS, CLOSES = (3, 20), (4, 15)
# The rounds shown, as the API names them: how the headline ends, and the summary's words.
ROUNDS = {
    "Sweet 16": (
        "in the Sweet 16 of the men's NCAA tournament",
        "in the Sweet 16 of the NCAA men's basketball tournament",
    ),
    "Elite 8": (
        "to reach the Final Four of the men's NCAA tournament",
        "in the Elite Eight of the NCAA men's basketball tournament, to reach the Final Four",
    ),
    "Final Four": (
        "in the Final Four of the men's NCAA tournament",
        "in the Final Four of the NCAA men's basketball tournament, to reach the final",
    ),
    "National Championship": (
        "to win the men's college basketball championship",
        "in the final of the NCAA men's basketball tournament, to win the national championship",
    ),
}
# Left out on purpose, so not logged as unknown. The API has called these "First Four", "1st Round"
# and "2nd Round"; from 2027 the NCAA calls the first of them the Opening Round.
EARLIER_ROUNDS = re.compile(r"First Four|Opening Round|(1st|2nd|First|Second) Round")


class CollegeBasketball:
    name = "college-basketball-data"
    leagues = frozenset({LEAGUE})
    every = EVERY
    failures_wait = True
    catches_up = False  # LOOK_BACK does

    def __init__(self, api_key: str, http: httpx.Client | None = None) -> None:
        self.http = http or http_client(HTTP_TIMEOUT_S)
        self.headers = {"Authorization": f"Bearer {api_key}"}  # in a header, never the URL

    def finals(self, source: Source, days: list[date]) -> list[tuple[RawArticle, Verdict]]:
        """The games from the Sweet 16 on that finished on these days (UTC) or in the week before,
        written up, and none outside OPENS to CLOSES. Raises httpx.HTTPError when the service
        fails, and UnexpectedAnswerError for an answer that isn't a list of games."""
        if not any(OPENS <= (d.month, d.day) <= CLOSES for d in days):
            return []
        first, last = min(days) - LOOK_BACK, max(days)
        # A season is named by the year it ends in, which is the tournament's.
        params: dict[str, str | int] = {"season": last.year, "tournament": TOURNAMENT}
        out = []
        for game in read_games(self.http, f"{API}/games", self.headers, params, SERVICE):
            when = start_time(game.get("startDate"))
            if when and first <= when.date() <= last:
                written = write_up(source, game)
                if written:
                    out.append(written)
        return out


def write_up(source: Source, game: dict[str, Any]) -> tuple[RawArticle, Verdict] | None:
    """A finished game as an article and its verdict, or None to skip it: not finished, not the
    men's NCAA tournament's, in a round that isn't shown, or missing its teams, score, time or id.
    The request asks for the tournament only; if the API ever ignored that, another game still
    wouldn't reach every reader."""
    notes = clean_text(game.get("gameNotes"), 200)
    ours = game.get("tournament") == TOURNAMENT and CHAMPIONSHIP in notes.replace("\u2019", "'")
    if not ours or game.get("status") != "final" or game.get("id") is None:
        return None
    name = notes.rpartition(" - ")[2]
    words = ROUNDS.get(name)
    if words is None:
        if not EARLIER_ROUNDS.search(name):
            log.warning("%s game %s is in an unknown round: %s", SERVICE, game["id"], notes)
        return None
    home, away = clean_text(game.get("homeTeam"), 80), clean_text(game.get("awayTeam"), 80)
    home_points, away_points = game.get("homePoints"), game.get("awayPoints")
    when = start_time(game.get("startDate"))
    if not (home and away and isinstance(home_points, int) and isinstance(away_points, int)):
        return None
    if when is None:
        return None
    if home_points == away_points:
        # Overtime goes on until someone wins, so the score isn't in yet: read again next run.
        log.warning("%s game %s is finished but its score is level", SERVICE, game["id"])
        return None
    winner, loser = (home, away) if home_points > away_points else (away, home)
    score = f"{max(home_points, away_points)}-{min(home_points, away_points)}"
    # Every game is played in the United States, and listed by the date there.
    played = (when - SCHEDULE_OFFSET).date()
    in_headline, in_summary = words
    return scored(
        source,
        key=f"{CollegeBasketball.name}/{LEAGUE}/{game['id']}",
        url=HOMEPAGE,
        title=f"NCAA men's basketball tournament {played.isoformat()}: "
        f"{away} {away_points}, {home} {home_points}",
        headline=f"{winner} beat {loser} {score} {in_headline}",
        summary=f"{winner} beat {loser} {score} on {played:%B} {played.day} {in_summary}. "
        "Final score.",
        when=when,
        teams=[home, away],
        why=WHY,
    )
