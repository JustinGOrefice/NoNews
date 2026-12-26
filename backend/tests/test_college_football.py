"""The College Football Playoff's final scores from College Football Data (#461). Its answers here
are made up, in the shape of its real answer for the 2025 season (read with the owner's key on
2026-12-26), whose 11 games the reader wrote up right."""

from datetime import UTC, date, datetime, timedelta

import httpx
import pytest
from fastapi.testclient import TestClient

from nonews import pipeline
from nonews.api import create_app
from nonews.college_football import (
    ATTRIBUTION,
    HOMEPAGE,
    CollegeFootball,
    season,
    write_up,
)
from nonews.football_data import UnexpectedAnswerError
from nonews.results import WHY_PLAYOFFS
from nonews.sources import SOURCES_BY_ID
from nonews.story_day import story_day
from tests.conftest import NOW

CFP = SOURCES_BY_ID["playoffs-college-football"]
NEW_YEAR = [date(2027, 1, 1), date(2027, 1, 2)]


def game(gid, home, away, home_points, away_points, **extra):
    """A playoff game as the API gives it, less most of the fields nothing reads."""
    playoff = {
        "competition": "cfp",
        "format": "twelve_team_2025",
        "round": "quarterfinal",
        "roundName": "Quarterfinal",
        "bracketSlot": "QF1",
        "homeSeed": 1,
        "awaySeed": 8,
        "bowlName": "Rose Bowl",
        **extra.pop("playoff", {}),
    }
    return {
        "id": gid,
        "season": 2026,
        "week": 1,
        "seasonType": "postseason",
        "startDate": "2027-01-01T21:00:00.000Z",
        "startTimeTBD": False,
        "completed": True,
        "neutralSite": True,
        "homeTeam": home,
        "homePoints": home_points,
        "awayTeam": away,
        "awayPoints": away_points,
        "notes": None,
        "playoff": playoff,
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
    return CollegeFootball("t0ken", http), requests


def test_a_playoff_game_is_written_up_for_every_reader():
    reader, requests = service([game(7, "Ohio State", "Oregon", 41, 21)])
    [(article, verdict)] = reader.finals(CFP, NEW_YEAR)
    [request] = requests
    assert request.url.path == "/games"
    assert dict(request.url.params) == {"year": "2026", "competition": "cfp"}
    assert request.headers["authorization"] == "Bearer t0ken"
    assert "t0ken" not in str(request.url)
    assert (article.source_id, article.url) == ("playoffs-college-football", HOMEPAGE)
    assert article.title == "College Football Playoff 2027-01-01: Oregon 21 at Ohio State 41"
    assert verdict.neutral_headline == (
        "Ohio State beat Oregon 41-21 in a College Football Playoff quarterfinal"
    )
    assert verdict.summary == (
        "Ohio State beat Oregon 41-21 at the Rose Bowl on January 1 in a College Football Playoff "
        "quarterfinal. Final score."
    )
    assert verdict.why_it_matters == WHY_PLAYOFFS
    assert (verdict.category, verdict.leagues) == ("sports", ["college-football"])
    assert verdict.teams == ["Ohio State", "Oregon"]


@pytest.mark.parametrize(
    ("extra", "headline", "summary"),
    [
        (
            {
                "playoff": {"round": "first_round", "bowlName": f"{CFP.name} First Round Game"},
                "neutralSite": False,
            },
            "Texas A&M beat Miami 10-3 in the College Football Playoff",
            "Texas A&M beat Miami 10-3 on the road on January 1 in the first round of the College "
            "Football Playoff. Final score.",
        ),
        (
            {"playoff": {"round": "semifinal", "bowlName": "Capital One Orange Bowl"}},
            "Texas A&M beat Miami 10-3 in a College Football Playoff semifinal",
            "Texas A&M beat Miami 10-3 at the Orange Bowl on January 1 in a College Football "
            "Playoff semifinal. Final score.",
        ),
        (
            {
                "playoff": {
                    "round": "championship",
                    "bowlName": f"{CFP.name} National Championship Presented by AT&T",
                }
            },
            "Texas A&M beat Miami 10-3 to win the national championship",
            "Texas A&M beat Miami 10-3 on January 1 in the College Football Playoff final, to win "
            "the national championship. Final score.",
        ),
    ],
)
def test_each_round_is_named(extra, headline, summary):
    _, verdict = write_up(CFP, game(1, "Miami", "Texas A&M", 3, 10, **extra))
    assert verdict.neutral_headline == headline
    assert verdict.summary == summary


def test_a_first_round_game_won_by_its_host_was_at_home():
    host = game(1, "Oregon", "Tulane", 30, 7, neutralSite=False, playoff={"round": "first_round"})
    _, verdict = write_up(CFP, host)
    assert verdict.summary.startswith("Oregon beat Tulane 30-7 at home on January 1 in the first")


@pytest.mark.parametrize(
    "changed",
    [
        {"playoff": None},  # another bowl
        {"playoff": {"competition": "fcs", "round": "quarterfinal"}},
        {"playoff": {"competition": "cfp", "round": "play_in"}},  # a round this doesn't know
        {"completed": False},
        {"homePoints": None},
        {"homePoints": 21},  # level: overtime isn't in yet
        {"homeTeam": None},
        {"startDate": "soon"},
        {"id": None},
    ],
)
def test_what_is_not_a_finished_playoff_game_is_skipped(changed):
    whole = game(1, "Ohio State", "Oregon", 41, 21)
    assert write_up(CFP, whole) is not None
    assert write_up(CFP, {**whole, **changed}) is None


def test_an_evening_game_is_on_its_day_in_the_united_states():
    """8 pm in New York is the next day in UTC. The summary, the title and the app's date agree."""
    late = game(1, "Ohio State", "Oregon", 41, 21, startDate="2027-01-02T01:00:00.000Z")
    article, verdict = write_up(CFP, late)
    assert "on January 1 in" in verdict.summary
    assert "2027-01-01" in article.title
    assert story_day(article.source_id, article.published_at) == date(2027, 1, 1)


def test_a_score_can_come_in_up_to_a_week_late():
    games = [
        game(1, "Ohio State", "Oregon", 41, 21, startDate="2026-12-24T20:00:00Z"),
        game(2, "Georgia", "Indiana", 17, 20, startDate="2026-12-25T20:00:00Z"),
        game(3, "Texas", "Miami", 17, 20, startDate="2027-01-03T20:00:00Z"),  # not played yet
    ]
    reader, _ = service(games)
    written = reader.finals(CFP, NEW_YEAR)
    assert [v.teams for _, v in written] == [["Georgia", "Indiana"]]


@pytest.mark.parametrize(
    ("day", "year"),
    [(date(2026, 12, 18), 2026), (date(2027, 1, 25), 2026), (date(2027, 12, 17), 2027)],
)
def test_a_season_is_named_by_the_year_it_starts_in(day, year):
    assert season(day) == year


@pytest.mark.parametrize(
    ("day", "asked"),
    [
        (date(2026, 11, 30), 0),
        (date(2026, 12, 1), 1),
        (date(2027, 1, 31), 1),
        (date(2027, 2, 2), 0),
    ],
)
def test_it_is_asked_for_only_in_december_and_january(day, asked):
    reader, requests = service([])
    assert reader.finals(CFP, [day]) == []
    assert len(requests) == asked


@pytest.mark.parametrize("body", ["<html>", {"message": "nothing here"}])
def test_an_answer_that_is_not_a_list_of_games_is_an_error(body):
    reader, _ = service(body)
    with pytest.raises(UnexpectedAnswerError):
        reader.finals(CFP, NEW_YEAR)


def test_a_refused_key_is_reported_as_the_sources_error(store):
    reader, _ = service({"message": "Unauthorized"}, status=401)
    report = pipeline.IngestReport()
    pipeline.fetch_results(store, [reader], report, datetime(2027, 1, 2, 6, tzinfo=UTC))
    assert list(report.source_errors) == ["playoffs-college-football"]


@pytest.mark.parametrize("status", [200, 500])
def test_a_months_requests_leave_room_for_the_keys_other_user(store, status):
    """1,000 calls a month, and SportsTools stops while 450 are left: a worker that ran every 30
    minutes all January asks 372 times, even when every request fails."""
    reader, requests = service([game(7, "Ohio State", "Oregon", 41, 21)], status)
    start = datetime(2027, 1, 1, tzinfo=UTC)
    for half_hours in range(31 * 48):
        now = start + timedelta(minutes=30 * half_hours)
        pipeline.fetch_results(store, [reader], pipeline.IngestReport(), now)
    assert len(requests) == 31 * 12 < 450
    assert store.stats() == ({"included": 1} if status == httpx.codes.OK else {})


def test_playoff_scores_are_in_the_main_feed_and_corrected_there(store):
    api = TestClient(create_app(store))
    for hours, points in enumerate([21, 24]):
        played = game(7, "Ohio State", "Oregon", 41, points, startDate=NOW.isoformat())
        written = write_up(CFP, played)
        store.add_results([written], NOW + timedelta(hours=hours), CollegeFootball.name)
    [item] = api.get("/v1/feed/sports").json()["items"]
    assert item["headline"].startswith("Ohio State beat Oregon 41-24 in a College")
    assert item["corrected"]
    assert item["source"]["name"] == "College Football Playoff"
    assert item["source"]["league"] == "college-football"
    assert item["source"]["postseason"] is True
    assert item["classified_by"] == "college-football-data"
    assert store.pending(10) == []


def test_the_credit_is_the_one_the_app_shows():
    from pathlib import Path

    app = Path(__file__).parents[2] / "app" / "src" / "lib" / "api.ts"
    assert f"'{ATTRIBUTION}'" in app.read_text(encoding="utf-8")
