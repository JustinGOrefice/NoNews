"""The men's NCAA tournament's final scores from College Basketball Data (#464). Its answers here
are made up, in the shape of its real answers for the 2022, 2025 and 2026 tournaments (read with
the owner's key on 2026-12-26), whose last 15 games each the reader wrote up right."""

import logging
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from nonews import college_football, pipeline
from nonews.api import create_app
from nonews.college_basketball import (
    ATTRIBUTION,
    HOMEPAGE,
    WHY,
    CollegeBasketball,
    write_up,
)
from nonews.football_data import UnexpectedAnswerError
from nonews.sources import SOURCES_BY_ID
from nonews.story_day import story_day
from tests.conftest import NOW

MADNESS = SOURCES_BY_ID["playoffs-college-basketball"]
SWEET_16 = [date(2027, 3, 26), date(2027, 3, 27)]


def note(ending, start="NCAA Men's Basketball Championship"):
    return f"{start} - {ending}"


def game(gid, home, away, home_points, away_points, **extra):
    """A tournament game as the API gives it, less most of the fields nothing reads."""
    return {
        "id": gid,
        "season": 2027,
        "seasonType": "postseason",
        "tournament": "NCAA",
        "gameType": "TRNMNT",
        "gameNotes": note("East Region - Sweet 16"),
        "startDate": "2027-03-26T23:10:00.000Z",
        "startTimeTbd": False,
        "neutralSite": True,
        "status": "final",
        "homeTeam": home,
        "homeSeed": 1,
        "homePoints": home_points,
        "awayTeam": away,
        "awaySeed": 4,
        "awayPoints": away_points,
        **extra,
    }


def service(body, status=200):
    """A client whose API answers `body`, and the requests it got."""
    requests = []

    def handler(request):
        requests.append(request)
        if isinstance(body, str):
            return httpx.Response(status, text=body)
        return httpx.Response(status, json=body)

    http = httpx.Client(transport=httpx.MockTransport(handler))
    return CollegeBasketball("t0ken", http), requests


def test_a_tournament_game_is_written_up_for_every_reader():
    reader, requests = service([game(7, "Duke", "St. John's", 80, 75)])
    [(article, verdict)] = reader.finals(MADNESS, SWEET_16)
    [request] = requests
    assert (request.url.host, request.url.path) == ("api.collegebasketballdata.com", "/games")
    assert dict(request.url.params) == {"season": "2027", "tournament": "NCAA"}
    assert request.headers["authorization"] == "Bearer t0ken"
    assert "t0ken" not in str(request.url)
    assert (article.source_id, article.url) == ("playoffs-college-basketball", HOMEPAGE)
    assert article.title == "NCAA men's basketball tournament 2027-03-26: St. John's 75, Duke 80"
    assert verdict.neutral_headline == (
        "Duke beat St. John's 80-75 in the Sweet 16 of the men's NCAA tournament"
    )
    assert verdict.summary == (
        "Duke beat St. John's 80-75 on March 26 in the Sweet 16 of the NCAA men's basketball "
        "tournament. Final score."
    )
    assert verdict.why_it_matters == WHY
    assert (verdict.category, verdict.leagues) == ("sports", ["college-basketball"])
    assert verdict.teams == ["Duke", "St. John's"]


@pytest.mark.parametrize(
    ("ending", "headline", "summary"),
    [
        (
            "Midwest Region - Elite 8",
            "to reach the Final Four of the men's NCAA tournament",
            "in the Elite Eight of the NCAA men's basketball tournament, to reach the Final Four",
        ),
        (
            "Final Four",
            "in the Final Four of the men's NCAA tournament",
            "in the Final Four of the NCAA men's basketball tournament, to reach the final",
        ),
        (
            "National Championship",
            "to win the men's college basketball championship",
            "in the final of the NCAA men's basketball tournament, to win the national "
            "championship",
        ),
    ],
)
def test_each_round_is_named(ending, headline, summary):
    _, verdict = write_up(MADNESS, game(1, "Duke", "UConn", 72, 73, gameNotes=note(ending)))
    assert verdict.neutral_headline == f"UConn beat Duke 73-72 {headline}"
    assert verdict.summary == f"UConn beat Duke 73-72 on March 26 {summary}. Final score."


@pytest.mark.parametrize(
    "start", ["Men's Basketball Championship", "NCAA Men\u2019s Basketball Championship"]
)
def test_the_round_is_found_however_the_note_starts(start):
    """Up to 2025 the notes didn't start with "NCAA"."""
    older = game(1, "Duke", "UConn", 72, 73, gameNotes=note("South Region - Sweet 16", start))
    assert write_up(MADNESS, older) is not None


@pytest.mark.parametrize(
    "ending",
    [
        "South Region - First Four",
        "South Region - Opening Round",  # its name from 2027, when the field grows to 76 teams
        "West Region - 1st Round",
        "East Region - 2nd Round",
    ],
)
def test_the_first_rounds_are_left_out(ending, caplog):
    assert write_up(MADNESS, game(1, "Duke", "UConn", 72, 73, gameNotes=note(ending))) is None
    assert not caplog.records


def test_a_round_with_a_new_name_is_logged(caplog):
    """Otherwise a change in the notes' wording would drop the scores without a trace."""
    renamed = game(9, "Duke", "UConn", 72, 73, gameNotes=note("East Region - Regional Semifinal"))
    with caplog.at_level(logging.WARNING):
        assert write_up(MADNESS, renamed) is None
    assert "game 9 is in an unknown round" in caplog.text


@pytest.mark.parametrize(
    "changed",
    [
        {"tournament": "NIT"},
        {"tournament": None},
        {"gameNotes": None},
        {"gameNotes": "NCAA Women's Basketball Championship - East Region - Sweet 16"},
        {"status": "in_progress"},
        {"status": "scheduled"},
        {"homePoints": None},
        {"homePoints": 75},  # level: overtime isn't in yet
        {"homeTeam": None},
        {"startDate": "soon"},
        {"id": None},
    ],
)
def test_what_is_not_a_finished_tournament_game_is_skipped(changed):
    whole = game(1, "Duke", "St. John's", 80, 75)
    assert write_up(MADNESS, whole) is not None
    assert write_up(MADNESS, {**whole, **changed}) is None


def test_an_evening_game_is_on_its_day_in_the_united_states():
    """10:35 pm in New York is the next day in UTC. The summary, title and app's date agree."""
    late = game(1, "Tennessee", "Iowa State", 76, 62, startDate="2027-03-27T02:35:00.000Z")
    article, verdict = write_up(MADNESS, late)
    assert "on March 26 in" in verdict.summary
    assert "2027-03-26" in article.title
    assert story_day(article.source_id, article.published_at) == date(2027, 3, 26)


def test_a_score_can_come_in_up_to_a_week_late():
    games = [
        game(1, "Duke", "Iowa", 80, 75, startDate="2027-03-18T20:00:00Z"),
        game(2, "Texas", "Purdue", 77, 79, startDate="2027-03-19T20:00:00Z"),
        game(3, "Miami", "Kansas", 50, 76, startDate="2027-03-28T20:00:00Z"),  # not played yet
    ]
    reader, _ = service(games)
    written = reader.finals(MADNESS, SWEET_16)
    assert [v.teams for _, v in written] == [["Texas", "Purdue"]]


@pytest.mark.parametrize(
    ("day", "asked"),
    [
        (date(2027, 3, 19), 0),
        (date(2027, 3, 20), 1),
        (date(2027, 4, 15), 1),
        (date(2027, 4, 17), 0),
        (date(2027, 1, 1), 0),
    ],
)
def test_it_is_asked_for_only_around_the_last_rounds(day, asked):
    reader, requests = service([])
    assert reader.finals(MADNESS, [day]) == []
    assert len(requests) == asked


@pytest.mark.parametrize("body", ["<html>", {"message": "nothing here"}])
def test_an_answer_that_is_not_a_list_of_games_is_an_error(body):
    reader, _ = service(body)
    with pytest.raises(UnexpectedAnswerError, match="College Basketball Data"):
        reader.finals(MADNESS, SWEET_16)


def test_a_refused_key_is_reported_as_the_sources_error(store):
    reader, _ = service({"message": "Unauthorized"}, status=401)
    report = pipeline.IngestReport()
    pipeline.fetch_results(store, [reader], report, datetime(2027, 3, 27, 6, tzinfo=UTC))
    assert list(report.source_errors) == ["playoffs-college-basketball"]


@pytest.mark.parametrize("status", [200, 500])
def test_a_months_requests_leave_room_for_the_keys_other_user(store, status):
    """1,000 calls a month for both sites, and SportsTools stops while 450 are left: a worker that
    ran every 30 minutes through March and April asks at most 192 times in either, even when every
    request fails."""
    reader, requests = service([game(7, "Duke", "St. John's", 80, 75)], status)
    start, asked = datetime(2027, 3, 1, tzinfo=UTC), {3: 0, 4: 0}
    for half_hours in range(61 * 48):
        now = start + timedelta(minutes=30 * half_hours)
        before = len(requests)
        pipeline.fetch_results(store, [reader], pipeline.IngestReport(), now)
        asked[now.month] += len(requests) - before
    assert asked == {3: 12 * 12, 4: 16 * 12}  # March 20 to 31, then April 1 to 16
    assert store.stats() == ({"included": 1} if status == httpx.codes.OK else {})


def test_the_two_college_readers_never_use_the_shared_allowance_in_the_same_month():
    asked = set()
    for month in range(1, 13):
        reader, requests = service([])
        reader.finals(MADNESS, [date(2027, month, d) for d in range(1, 29)])
        asked |= {month} if requests else set()
    assert asked == {3, 4}
    assert not asked & college_football.PLAYOFF_MONTHS


def test_tournament_scores_are_in_the_main_feed_and_corrected_there(store):
    api = TestClient(create_app(store))
    for hours, points in enumerate([75, 76]):
        played = game(7, "Duke", "St. John's", 80, points, startDate=NOW.isoformat())
        written = write_up(MADNESS, played)
        store.add_results([written], NOW + timedelta(hours=hours), CollegeBasketball.name)
    [item] = api.get("/v1/feed/sports").json()["items"]
    assert item["headline"].startswith("Duke beat St. John's 80-76 in the Sweet 16")
    assert item["corrected"]
    assert item["source"]["name"] == "NCAA men's basketball tournament"
    assert item["source"]["league"] == "college-basketball"
    assert item["source"]["postseason"] is True
    assert item["classified_by"] == "college-basketball-data"
    assert store.pending(10) == []


def test_the_credit_is_the_one_the_app_shows():
    app = Path(__file__).parents[2] / "app" / "src" / "lib" / "api.ts"
    assert f"'{ATTRIBUTION}'" in app.read_text(encoding="utf-8")
