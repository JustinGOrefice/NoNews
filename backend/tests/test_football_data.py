"""Final scores from football-data.org: the Premier League's (#74) and the Champions League's
knockout rounds (#404). Its answers here are made up, in the shape its v4 documentation gives
(docs.football-data.org, read 2026-12-21), except FINAL_2026, which is a real one: the API needs a
key, which only the server has."""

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
    write_up_knockout,
)
from nonews.results import RESULTS_EVERY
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
    every = RESULTS_EVERY
    failures_wait = False
    catches_up = True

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


# The Champions League's knockout rounds, for everyone (#404)

CL = SOURCES_BY_ID["playoffs-champions-league"]
# The 2026 final as the API gave it to NoNews's key on 2026-12-26, less the fields nothing reads.
FINAL_2026 = {
    "id": 552096,
    "utcDate": "2026-05-30T16:00:00Z",
    "status": "FINISHED",
    "matchday": None,
    "stage": "FINAL",
    "homeTeam": {"id": 524, "name": "Paris Saint-Germain FC", "shortName": "PSG", "tla": "PSG"},
    "awayTeam": {"id": 57, "name": "Arsenal FC", "shortName": "Arsenal", "tla": "ARS"},
    "score": {
        "winner": "HOME_TEAM",
        "duration": "PENALTY_SHOOTOUT",
        "fullTime": {"home": 5, "away": 4},
        "halfTime": {"home": 0, "away": 1},
        "regularTime": {"home": 1, "away": 1},
        "extraTime": {"home": 0, "away": 0},
        "penalties": {"home": 4, "away": 3},
    },
}
ARSENAL = {"id": 57, "name": "Arsenal FC"}
BAYERN = {"id": 5, "name": "FC Bayern München"}
MADRID = {"id": 86, "name": "Real Madrid CF"}


def played(home_goals, away_goals, extra=None, penalties=None):
    """A match's score as the API gives it: fullTime adds up all of its parts."""
    parts = {"regularTime": (home_goals, away_goals), "extraTime": extra, "penalties": penalties}
    given = [p for p in parts.values() if p]
    score = {
        "duration": "PENALTY_SHOOTOUT" if penalties else "EXTRA_TIME" if extra else "REGULAR",
        "fullTime": {"home": sum(p[0] for p in given), "away": sum(p[1] for p in given)},
    }
    if extra:
        score |= {k: {"home": p[0], "away": p[1]} for k, p in parts.items() if p}
    return score


def tie(first, second, stage="LAST_16", home=ARSENAL, away=BAYERN):
    """Both legs of a tie: `home` plays the first at home."""
    leg = {"status": "FINISHED", "stage": stage}
    return [
        {**leg, "id": 1, "utcDate": "2027-03-10T20:00:00Z", "homeTeam": home, "awayTeam": away}
        | {"score": first},
        {**leg, "id": 2, "utcDate": "2027-03-17T20:00:00Z", "homeTeam": away, "awayTeam": home}
        | {"score": second},
    ]


def knockout(match, season=None):
    written = write_up_knockout(CL, match, season or [match])
    assert written is not None
    article, verdict = written
    return verdict.neutral_headline, verdict.summary, article.title


def test_the_2026_final_is_its_score_and_not_the_shootout_s_goals():
    reader, requests = service({"matches": [FINAL_2026]})
    [(article, verdict)] = reader.finals(CL, [date(2026, 5, 30), date(2026, 5, 31)])
    assert requests[0].url.path == "/v4/competitions/CL/matches"
    # The season is named by the year it began in; all of it, so that a tie's first leg is here.
    assert dict(requests[0].url.params) == {"season": "2025"}
    assert verdict.neutral_headline == (
        "Paris Saint-Germain beat Arsenal 4-3 on penalties to win the Champions League"
    )
    assert verdict.summary == (
        "Paris Saint-Germain and Arsenal drew 1-1 after extra time on May 30 in the Champions "
        "League final. Paris Saint-Germain won the penalty shootout 4-3 to win the Champions "
        "League."
    )
    assert verdict.why_it_matters == "A Champions League knockout result, shown to every reader."
    assert (verdict.category, verdict.leagues) == ("sports", ["club-soccer"])
    assert verdict.teams == ["Paris Saint-Germain", "Arsenal"]
    assert article.title == (
        "Champions League 2026-05-30: Paris Saint-Germain 1-1 Arsenal after 120 minutes "
        "(4-3 on penalties)"
    )
    assert (article.source_id, article.url) == ("playoffs-champions-league", HOMEPAGE)


def test_a_final_won_in_play_names_the_champion_and_no_home_club():
    final = {**FINAL_2026, "score": played(1, 1, extra=(0, 1))}
    assert knockout(final)[:2] == (
        "Arsenal beat Paris Saint-Germain 2-1 to win the Champions League",
        "Arsenal beat Paris Saint-Germain 2-1 after extra time on May 30 in the Champions "
        "League final.",
    )


def test_a_first_leg_says_it_decides_nothing_yet():
    first, second = tie(played(2, 1), None)
    second |= {"status": "TIMED", "score": {"duration": "REGULAR", "fullTime": {"home": None}}}
    assert knockout(first, [first, second])[:2] == (
        "Arsenal beat Bayern Munich 2-1",
        "Arsenal beat Bayern Munich 2-1 at home on March 10 in the first leg of their Champions "
        "League round of 16 tie.",
    )
    first["score"] = played(0, 0)
    assert knockout(first, [first, second])[:2] == (
        "Arsenal and Bayern Munich draw 0-0",
        "Arsenal and Bayern Munich drew 0-0 on March 10 in the first leg of their Champions "
        "League round of 16 tie.",
    )


def test_a_second_leg_says_who_goes_through_even_when_they_lost_on_the_night():
    first, second = tie(played(3, 0), played(2, 1), stage="QUARTER_FINALS")
    assert knockout(second, [second, first]) == (
        "Arsenal beat Bayern Munich 4-2 on aggregate",
        "Bayern Munich beat Arsenal 2-1 at home on March 17 in the second leg of their Champions "
        "League quarter-final. Arsenal go through 4-2 on aggregate.",
        "Champions League 2027-03-17: Bayern Munich 2-1 Arsenal (2-4 on aggregate)",
    )


def test_a_tie_won_in_extra_time():
    first, second = tie(played(1, 0), played(1, 0, extra=(1, 0)), stage="SEMI_FINALS")
    assert knockout(second, [first, second])[:2] == (
        "Bayern Munich beat Arsenal 2-1 on aggregate",
        "Bayern Munich beat Arsenal 2-0 after extra time at home on March 17 in the second leg of "
        "their Champions League semi-final. Bayern Munich go through 2-1 on aggregate.",
    )


def test_a_second_leg_on_penalties_is_level_on_aggregate_not_on_the_night():
    second_score = played(1, 0, extra=(0, 0), penalties=(2, 4))
    first, second = tie(played(1, 0), second_score, stage="PLAYOFFS")
    assert knockout(second, [first, second]) == (
        "Arsenal beat Bayern Munich 4-2 on penalties",
        "Bayern Munich beat Arsenal 1-0 after extra time at home on March 17 in the second leg of "
        "their Champions League knockout play-off. The tie was level at 1-1 on aggregate, and "
        "Arsenal won the penalty shootout 4-2 to go through.",
        "Champions League 2027-03-17: Bayern Munich 1-0 Arsenal after 120 minutes "
        "(2-4 on penalties) (1-1 on aggregate)",
    )


def test_a_second_leg_without_the_first_s_score_says_only_what_it_knows():
    first, second = tie({"duration": "REGULAR", "fullTime": {}}, played(2, 1))
    night = "Bayern Munich beat Arsenal 2-1 at home on March 17 in"
    assert knockout(second, [first, second])[:2] == (
        "Bayern Munich beat Arsenal 2-1",
        f"{night} the second leg of their Champions League round of 16 tie.",
    )
    assert knockout(second)[:2] == (  # the first leg isn't in the answer at all
        "Bayern Munich beat Arsenal 2-1",
        f"{night} their Champions League round of 16 tie.",
    )


def test_a_tie_with_the_same_home_club_twice_and_one_with_no_club_ids():
    first, second = tie(played(3, 0), played(2, 1))
    second |= {"homeTeam": ARSENAL, "awayTeam": BAYERN}
    assert knockout(second, [first, second])[0] == "Arsenal beat Bayern Munich 5-1 on aggregate"
    for leg in (first, second):
        leg["homeTeam"] = {"name": "Arsenal FC"}  # which matches are one tie can't be told
    assert knockout(second, [first, second])[0] == "Arsenal beat Bayern Munich 2-1"


def test_a_tie_is_two_clubs_in_one_stage():
    """The same clubs met in the league phase, and the other clubs of this round are here too."""
    first, second = tie(played(3, 0), played(2, 1))
    league_phase = {**first, "id": 3, "stage": "LEAGUE_STAGE", "utcDate": "2026-10-20T19:00:00Z"}
    others = [m | {"id": m["id"] + 10} for m in tie(played(5, 0), played(5, 0), home=MADRID)]
    headline, summary, _ = knockout(second, [league_phase, *others, first, second])
    assert headline == "Arsenal beat Bayern Munich 4-2 on aggregate"
    assert "the second leg" in summary


@pytest.mark.parametrize(
    "change",
    [
        {"stage": "LEAGUE_STAGE"},  # like a regular season's games: not for everyone
        {"stage": "PLAYOFF_ROUND_1"},
        {"stage": None},
        {"status": "IN_PLAY"},
        {"status": "AWARDED"},
        {"id": None},
        {"utcDate": None},
        {"homeTeam": None},
        {"awayTeam": {"id": None, "name": None}},  # a tie not drawn yet
        {"score": None},
        {"score": played(1, 1)},  # a final can't end level
        {"score": played(1, 1, extra=(1, 1))},
        {"score": played(1, 1, extra=(0, 0), penalties=(3, 3))},
        {"score": played(2, 1, extra=(0, 0), penalties=(3, 4))},  # a shootout, but not level
        {"score": {"duration": "PENALTY_SHOOTOUT", "fullTime": {"home": 5, "away": 4}}},
        {"score": {"fullTime": {"home": 5, "away": 4}}},  # with or without a shootout's goals?
    ],
)
def test_a_match_undecided_or_missing_a_part_is_skipped(change):
    match = {**FINAL_2026, **change}
    assert write_up_knockout(CL, match, [match]) is None


def test_a_second_leg_is_skipped_when_its_aggregate_and_its_end_disagree():
    for second_score in (
        played(1, 0),  # level, and no shootout
        played(2, 0, extra=(0, 0), penalties=(4, 2)),  # a shootout, and not level
    ):
        first, second = tie(played(1, 0), second_score)
        assert write_up_knockout(CL, second, [first, second]) is None


def test_only_the_days_asked_for_are_written_up_and_the_one_before():
    first, second = tie(played(3, 0), played(2, 1))
    for days, ids in [
        ([date(2027, 3, 9)], []),
        ([date(2027, 3, 10), date(2027, 3, 11)], ["2027-03-10"]),
        ([date(2027, 3, 11), date(2027, 3, 12)], ["2027-03-10"]),
        ([date(2027, 3, 12)], []),
        ([date(2027, 3, 16), date(2027, 3, 17)], ["2027-03-17"]),
    ]:
        reader, requests = service({"matches": [first, second]})
        titles = [article.title for article, _ in reader.finals(CL, days)]
        assert [t.split()[2].rstrip(":") for t in titles] == ids
        assert requests[0].url.params["season"] == "2026"


@pytest.mark.parametrize(
    ("day", "asked"),
    [
        (date(2027, 1, 31), 0),
        (date(2027, 2, 1), 1),
        (date(2027, 6, 30), 1),
        (date(2027, 7, 27), 0),  # the qualifying rounds
        (date(2027, 12, 8), 0),
    ],
)
def test_the_champions_league_is_asked_for_only_in_the_knockout_rounds_months(day, asked):
    reader, requests = service({"matches": []})
    assert reader.finals(CL, [day]) == []
    assert len(requests) == asked


def test_knockout_scores_are_in_the_main_feed_and_not_the_followers(store):
    match = {**FINAL_2026, "utcDate": NOW.isoformat()}
    store.add_results([write_up_knockout(CL, match, [match])], NOW, "football-data")
    api = TestClient(create_app(store))
    [item] = api.get("/v1/feed/sports").json()["items"]
    assert item["headline"].startswith("Paris Saint-Germain beat Arsenal 4-3 on penalties")
    assert item["source"]["name"] == "Champions League knockout rounds"
    assert item["source"]["league"] == "champions-league"
    assert item["source"]["postseason"] is True
    assert item["leagues"] == ["club-soccer"]
    since = (NOW - timedelta(days=1)).isoformat()
    params = {"leagues": ["premier-league"], "since": since}
    assert api.get("/v1/feed/sports/results", params=params).json()["items"] == []
    assert store.pending(10) == []


def test_a_corrected_first_leg_corrects_the_second_leg_s_score_too(store):
    """The aggregate is in the title, which is what a correction is told by."""
    first, second = tie(played(3, 0), played(2, 1))
    second["utcDate"] = NOW.isoformat()
    first["utcDate"] = (NOW - timedelta(days=7)).isoformat()
    store.add_results([write_up_knockout(CL, second, [first, second])], NOW, "football-data")
    first["score"] = played(2, 0)
    later = NOW + timedelta(hours=1)
    store.add_results([write_up_knockout(CL, second, [first, second])], later, "football-data")
    api = TestClient(create_app(store))
    [item] = api.get("/v1/feed/sports").json()["items"]
    assert item["headline"] == "Arsenal beat Bayern Munich 3-2 on aggregate"
    corrections = api.get("/v1/corrections").text
    assert "Arsenal beat Bayern Munich 4-2 on aggregate" in corrections
    # True of the second leg too, whose own score is as it was.
    assert "The score service corrected a score in this story." in corrections


def test_a_match_corrected_to_have_had_extra_time_says_so(store):
    first, second = tie(played(1, 0), played(3, 0))
    second["utcDate"] = NOW.isoformat()
    for hours, score in enumerate([played(3, 0), played(1, 0, extra=(2, 0))]):
        second["score"] = score
        written = write_up_knockout(CL, second, [first, second])
        store.add_results([written], NOW + timedelta(hours=hours), "football-data")
    [item] = TestClient(create_app(store)).get("/v1/feed/sports").json()["items"]
    assert item["summary"].startswith("Bayern Munich beat Arsenal 3-0 after extra time at home")
