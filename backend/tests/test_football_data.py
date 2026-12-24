"""The Premier League's final scores from football-data.org (#74). Its answers here are made up,
in the shape its v4 documentation gives (docs.football-data.org, read 2026-12-21): the API
needs a key, which the owner registers for, so none could be read from here."""

from datetime import UTC, date, datetime, timedelta

import httpx
import pytest
from fastapi.testclient import TestClient

from nonews import pipeline
from nonews.api import create_app
from nonews.football_data import (
    ATTRIBUTION,
    HOMEPAGE,
    FootballData,
    UnexpectedAnswerError,
    write_up,
)
from nonews.sources import SOURCES_BY_ID
from nonews.teams import official_teams
from tests.conftest import NOW
from tests.test_results import FakeResults

PL = SOURCES_BY_ID["results-premier-league"]
DAYS = [date(2026, 12, 19), date(2026, 12, 20)]


def club(name, short):
    return {"id": hash(name) % 1000, "name": name, "shortName": short, "tla": short[:3].upper()}


def match(mid, home, away, home_goals, away_goals, **extra):
    """A match as the API gives it (v4 Match): clubs by their names there."""
    return {
        "id": mid,
        "utcDate": "2026-12-20T15:00:00Z",
        "status": "FINISHED",
        "matchday": 17,
        "stage": "REGULAR_SEASON",
        "homeTeam": club(*home),
        "awayTeam": club(*away),
        "score": {
            "winner": "DRAW" if home_goals == away_goals else "HOME_TEAM",
            "duration": "REGULAR",
            "fullTime": {"home": home_goals, "away": away_goals},
            "halfTime": {"home": 0, "away": 0},
        },
        **extra,
    }


UNITED = ("Manchester United FC", "Man United")
BOURNEMOUTH = ("AFC Bournemouth", "Bournemouth")
SPURS = ("Tottenham Hotspur FC", "Tottenham")
HULL = ("Hull City AFC", "Hull")


def service(body, status=200):
    """A client whose API answers `body`, and the requests it got."""
    requests = []

    def handler(request):
        requests.append(request)
        if isinstance(body, str):
            return httpx.Response(status, text=body)
        return httpx.Response(status, json=body)

    return FootballData("t0ken", httpx.Client(transport=httpx.MockTransport(handler))), requests


def test_finished_matches_become_scores_under_the_clubs_names():
    reader, requests = service({"matches": [match(501, UNITED, BOURNEMOUTH, 2, 1)]})
    [(article, verdict)] = reader.finals(PL, DAYS)
    [request] = requests
    assert str(request.url).startswith("https://api.football-data.org/v4/competitions/PL/matches?")
    # A day back for the free tier's delay; a day on, in case dateTo itself is left out.
    assert dict(request.url.params) == {
        "dateFrom": "2026-12-18",
        "dateTo": "2026-12-21",
        "status": "FINISHED",
    }
    assert request.headers["X-Auth-Token"] == "t0ken"
    assert "t0ken" not in str(request.url)
    assert verdict.neutral_headline == "Manchester United beat Bournemouth 2-1"
    assert verdict.summary == (
        "Manchester United beat Bournemouth 2-1 at home on December 20. "
        "Premier League, final score."
    )
    assert verdict.why_it_matters == "A Premier League result for a club you follow."
    assert (verdict.category, verdict.leagues) == ("sports", ["premier-league"])
    assert verdict.teams == ["Manchester United", "Bournemouth"]
    assert article.title == "Premier League 2026-12-20: Manchester United 2-1 Bournemouth"
    assert (article.source_id, article.url) == ("results-premier-league", HOMEPAGE)
    assert article.published_at == datetime(2026, 12, 20, 15, tzinfo=UTC)


def test_an_away_win_and_a_draw_are_written_as_such():
    away_win = write_up(PL, match(1, SPURS, HULL, 0, 3))
    draw = write_up(PL, match(2, HULL, SPURS, 1, 1))
    assert away_win is not None
    assert draw is not None
    assert away_win[1].neutral_headline == "Hull City beat Tottenham Hotspur 3-0"
    assert away_win[1].summary.startswith("Hull City beat Tottenham Hotspur 3-0 away on")
    assert draw[1].neutral_headline == "Hull City and Tottenham Hotspur draw 1-1"
    assert draw[1].summary.startswith("Hull City and Tottenham Hotspur drew 1-1 on December 20.")
    assert away_win[0].id != draw[0].id


@pytest.mark.parametrize(
    "change",
    [
        {"status": "AWARDED"},  # decided off the pitch
        {"status": "IN_PLAY"},
        {"score": {"fullTime": {"home": None, "away": None}}},
        {"homeTeam": {"id": 1}},
        {"awayTeam": None},
        {"utcDate": "Saturday"},
        {"id": None},
    ],
)
def test_a_match_not_finished_or_missing_a_part_is_skipped(change):
    assert write_up(PL, {**match(3, UNITED, SPURS, 1, 0), **change}) is None


def test_a_club_s_short_name_is_used_when_it_has_no_name():
    m = match(4, UNITED, SPURS, 1, 0)
    m["awayTeam"] = {"shortName": "Spurs"}
    written = write_up(PL, m)
    assert written is not None
    assert written[1].teams == ["Manchester United", "Tottenham Hotspur"]


def test_a_story_s_clubs_are_named_as_the_scores_name_them():
    """A reader follows a club from a story: the follow matches only the scores' exact name."""
    scores = [
        write_up(PL, match(5, UNITED, BOURNEMOUTH, 2, 1)),
        write_up(PL, match(6, SPURS, HULL, 0, 0)),
    ]
    names = {team for s in scores if s for team in s[1].teams}
    stories = official_teams(
        ["Man Utd", "AFC Bournemouth", "Spurs", "Hull City AFC"], ["premier-league"]
    )
    assert set(stories) == names
    # A cup tie between clubs is tagged as other club soccer: the same names.
    assert official_teams(["Man United"], ["club-soccer"]) == ["Manchester United"]
    # On an NBA story, "Spurs" is still San Antonio's.
    assert official_teams(["Spurs"], ["nba"]) == ["San Antonio Spurs"]


@pytest.mark.parametrize("body", ["<html>", {"errorCode": 400}, {"matches": "none"}, []])
def test_an_answer_that_is_not_the_matches_is_unexpected(body):
    reader, _ = service(body)
    with pytest.raises(UnexpectedAnswerError):
        reader.finals(PL, DAYS)


def test_an_error_answer_raises():
    reader, _ = service({"message": "Your API token is invalid."}, status=403)
    with pytest.raises(httpx.HTTPStatusError):
        reader.finals(PL, DAYS)


def test_the_attribution_is_their_terms_wording():
    assert ATTRIBUTION == "Football data provided by the Football-Data.org API"


class FakeFootball:
    name = "football-data"
    leagues = frozenset({"premier-league"})

    def __init__(self, status=None):
        self.status, self.calls = status, []

    def finals(self, source, days):
        self.calls.append(source.id)
        if self.status:
            request = httpx.Request("GET", "https://api.football-data.org/v4/competitions/PL")
            response = httpx.Response(self.status, request=request)
            raise httpx.HTTPStatusError("failed", request=request, response=response)
        return [write_up(source, match(7, UNITED, SPURS, 2, 2, utcDate=NOW.isoformat()))]


def test_each_service_reads_its_own_leagues_and_its_rate_limit_stops_only_them(store):
    football, basketball = FakeFootball(status=429), FakeResults()
    report = pipeline.IngestReport()
    pipeline.fetch_results(store, [football, basketball], report, NOW)
    assert football.calls == ["results-premier-league"]
    assert [c[0] for c in basketball.calls] == [
        "results-nba",
        "results-nfl",
        "results-mlb",
        "results-wnba",
        "playoffs-nba",
        "playoffs-nfl",
        "playoffs-mlb",
        "playoffs-wnba",
    ]
    assert list(report.source_errors) == ["results-premier-league"]
    assert report.results == 1  # the NBA game

    football = FakeFootball()
    basketball.calls.clear()
    later = NOW + timedelta(minutes=30)
    pipeline.fetch_results(store, [football, basketball], pipeline.IngestReport(), later)
    assert (football.calls, basketball.calls) == (["results-premier-league"], [])

    api = TestClient(create_app(store))
    since = (NOW - timedelta(days=1)).isoformat()
    items = api.get(
        "/v1/feed/sports/results", params={"leagues": ["premier-league"], "since": since}
    ).json()["items"]
    [item] = items
    assert item["headline"] == "Manchester United and Tottenham Hotspur draw 2-2"
    assert item["classified_by"] == "football-data"
    assert item["source"]["league"] == "premier-league"
    assert item["source"]["homepage"] == HOMEPAGE


def test_fetch_new_reads_scores_only_from_the_services_it_is_given(store, monkeypatch):
    monkeypatch.setattr(pipeline, "fetch_all", lambda *a, **k: None)
    report = pipeline.IngestReport()
    pipeline.fetch_new(store, report)
    assert report.results == 0
    football = FakeFootball()
    pipeline.fetch_new(store, report, results=[football])
    assert (football.calls, report.results) == (["results-premier-league"], 1)
