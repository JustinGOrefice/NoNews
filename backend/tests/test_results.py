"""Final scores from BALLDONTLIE: the regular season for followers of the teams, the playoffs
for everyone (#404)."""

from dataclasses import replace
from datetime import UTC, date, datetime, timedelta

import httpx
import pytest
from fastapi.testclient import TestClient

from nonews import backends, pipeline
from nonews.api import create_app
from nonews.college_basketball import CollegeBasketball
from nonews.college_football import CollegeFootball
from nonews.fetch import RawArticle
from nonews.football_data import COMPETITIONS, FootballData
from nonews.merge import group_stories
from nonews.results import (
    LEAGUES,
    MAX_PAGES,
    PER_PAGE,
    RESULTS_EVERY,
    WHY_PLAYOFFS,
    BallDontLie,
    is_final,
    own_stadiums,
    write_up,
)
from nonews.sources import POSTSEASON_SOURCES, RESULTS_SOURCES, SOURCES_BY_ID
from nonews.teams import TEAMS
from tests.conftest import NOW
from tests.test_merge import add

NBA = SOURCES_BY_ID["results-nba"]
NBA_PLAYOFFS = SOURCES_BY_ID["playoffs-nba"]
DAYS = [date(2026, 12, 1), date(2026, 12, 2)]


def team(name):
    return {"full_name": name, "display_name": name}


def nba_game(gid, home, away, home_score, away_score, **extra):
    return {
        "id": gid,
        "date": "2026-12-01",
        "datetime": "2026-12-02T00:30:00.000Z",
        "status": "Final",
        "postseason": False,
        "home_team": team(home),
        "visitor_team": team(away),
        "home_team_score": home_score,
        "visitor_team_score": away_score,
        **extra,
    }


def home_game(home, venue):
    """One game of a season's schedule."""
    return {"home_team": team(home), "venue": venue}


def balldontlie(pages):
    """A client whose API answers with `pages` (one list of games per page)."""
    requests = []

    def handler(request):
        requests.append(request)
        page = len(requests) - 1
        meta = {"next_cursor": page + 1} if page + 1 < len(pages) else {}
        return httpx.Response(200, json={"data": pages[page], "meta": meta})

    client = BallDontLie(
        "secret", httpx.Client(transport=httpx.MockTransport(handler)), sleep=lambda s: None
    )
    return client, requests


def with_schedule(games, schedule):
    """A client whose API answers a request for a season with `schedule`, page by page, and any
    other with `games`."""
    requests = []

    def handler(request):
        requests.append(request)
        if "seasons[]" not in request.url.params:
            return httpx.Response(200, json={"data": games, "meta": {}})
        start = int(request.url.params.get("cursor", 0))
        end = start + int(request.url.params["per_page"])
        meta = {"next_cursor": end} if end < len(schedule) else {}
        return httpx.Response(200, json={"data": schedule[start:end], "meta": meta})

    http = httpx.Client(transport=httpx.MockTransport(handler))
    return BallDontLie("secret", http, sleep=lambda s: None), requests


def test_final_regular_season_games_are_written_up():
    client, requests = balldontlie(
        [
            [
                nba_game(1, "Boston Celtics", "New York Knicks", 112, 104),
                nba_game(2, "Utah Jazz", "Denver Nuggets", 99, 120),
                nba_game(3, "Miami Heat", "Orlando Magic", 0, 0, status="7:30 pm ET"),
                nba_game(4, "Phoenix Suns", "Dallas Mavericks", 101, 99, postseason=True),
            ],
            [nba_game(5, "Chicago Bulls", "Detroit Pistons", 90, 88)],
        ]
    )
    games = client.finals(NBA, DAYS)
    assert [v.neutral_headline for _, v in games] == [
        "Boston Celtics beat New York Knicks 112-104",
        "Denver Nuggets beat Utah Jazz 120-99",
        "Chicago Bulls beat Detroit Pistons 90-88",
    ]
    article, verdict = games[0]
    # Played on December 1 (the league's date), though it started after midnight UTC.
    assert article.title == "NBA 2026-12-01: New York Knicks 104 at Boston Celtics 112"
    assert article.published_at == datetime(2026, 12, 2, 0, 30, tzinfo=UTC)
    assert verdict.summary == (
        "The Boston Celtics beat the New York Knicks 112-104 at home on December 1. "
        "NBA regular season, final score."
    )
    assert "on the road" in games[1][1].summary
    assert (verdict.category, verdict.leagues, verdict.teams) == (
        "sports",
        ["nba"],
        ["Boston Celtics", "New York Knicks"],
    )
    assert len({a.id for a, _ in games}) == 3
    # The key goes in the header, bare; both days in one request; then the next page.
    assert requests[0].headers["Authorization"] == "secret"
    assert "secret" not in str(requests[0].url)
    assert requests[0].url.path == "/v1/games"
    assert requests[0].url.params.get_list("dates[]") == ["2026-12-01", "2026-12-02"]
    assert requests[0].url.params["season_type"] == "regular"
    assert "cursor" not in requests[0].url.params
    assert requests[1].url.params["cursor"] == "1"


def test_each_league_reads_its_own_fields():
    mlb = {
        "id": 9,
        "date": "2026-07-04T23:05:00Z",
        "status": "STATUS_FINAL",
        "postseason": False,
        "home_team": {"display_name": "Chicago Cubs"},
        "away_team": {"display_name": "St. Louis Cardinals"},
        "home_team_data": {"runs": 3},
        "away_team_data": {"runs": 5},
    }
    _, verdict = write_up(SOURCES_BY_ID["results-mlb"], "mlb", LEAGUES["mlb"], mlb)
    assert verdict.neutral_headline == "St. Louis Cardinals beat Chicago Cubs 5-3"
    assert "on July 4." in verdict.summary  # an afternoon start: the same day
    nfl = {
        "id": 3,
        "date": "2026-12-04T01:15:00.000Z",  # Thursday night, 8:15 pm Eastern
        "status": "Final",
        "postseason": False,
        "home_team": team("Los Angeles Rams"),
        "visitor_team": team("Kansas City Chiefs"),
        "home_team_score": 10,
        "visitor_team_score": 17,
    }
    article, verdict = write_up(SOURCES_BY_ID["results-nfl"], "nfl", LEAGUES["nfl"], nfl)
    assert article.title == "NFL 2026-12-03: Kansas City Chiefs 17 at Los Angeles Rams 10"
    assert "on the road on December 3." in verdict.summary
    wnba = {
        "id": 7,
        "date": "2026-08-01",
        "status_state": "final",
        "home_team": team("Las Vegas Aces"),
        "visitor_team": team("Seattle Storm"),
        "home_score": 80,
        "away_score": 80,
    }
    article, verdict = write_up(SOURCES_BY_ID["results-wnba"], "wnba", LEAGUES["wnba"], wnba)
    assert verdict.neutral_headline == "Las Vegas Aces and Seattle Storm tie 80-80"
    assert article.published_at == datetime(2026, 8, 1, 12, tzinfo=UTC)  # date only: noon UTC


@pytest.mark.parametrize(
    ("league", "param", "value"),
    [
        ("nba", "season_type", "regular"),
        ("nfl", "season_types[]", "2"),
        ("wnba", "season_type", "2"),
        ("mlb", "season_type", "regular"),
    ],
)
def test_each_league_asks_for_the_regular_season_only(league, param, value):
    """#184: MLB's default answer includes spring training."""
    client, requests = balldontlie([[]])
    client.finals(SOURCES_BY_ID[f"results-{league}"], DAYS)
    assert requests[0].url.params.get_list(param) == [value]


@pytest.mark.parametrize("kind", ["spring_training", "preseason", "postseason", 1, 3])
def test_a_game_of_another_season_type_is_skipped(kind):
    game = nba_game(1, "Boston Celtics", "New York Knicks", 112, 104, season_type=kind)
    assert write_up(NBA, "nba", LEAGUES["nba"], game) is None


@pytest.mark.parametrize("kind", ["regular", "Regular", 2])
def test_a_regular_season_game_says_so_or_not(kind):
    game = nba_game(1, "Boston Celtics", "New York Knicks", 112, 104, season_type=kind)
    assert write_up(NBA, "nba", LEAGUES["nba"], game) is not None


@pytest.mark.parametrize(
    ("game", "final"),
    [
        ({"status": "Final"}, True),
        ({"status": "Final/OT"}, True),
        ({"status": "STATUS_FINAL"}, True),
        ({"status_state": "post"}, True),
        ({"status": "In Progress", "status_state": "in"}, False),
        ({"status": "2026-12-02T00:30:00Z"}, False),
    ],
)
def test_is_final(game, final):
    assert is_final(game) is final


@pytest.mark.parametrize(
    "change",
    [
        {"home_team": {}},  # no team name
        {"home_team_score": None},
        {"date": "soon", "datetime": None},
        {"id": None},
    ],
)
def test_incomplete_games_are_skipped(change):
    game = nba_game(1, "Boston Celtics", "New York Knicks", 112, 104) | change
    assert write_up(NBA, "nba", LEAGUES["nba"], game) is None


def test_rate_limit_waits_once_then_fails():
    answers = [429, 200, 429, 429]
    waits = []

    def handler(request):
        status = answers.pop(0)
        return httpx.Response(status, json={"data": [], "meta": {}} if status == 200 else {})

    client = BallDontLie(
        "k", httpx.Client(transport=httpx.MockTransport(handler)), gap_s=0, sleep=waits.append
    )
    assert client.finals(NBA, DAYS) == []
    assert 60.0 in waits
    with pytest.raises(httpx.HTTPStatusError):
        client.finals(NBA, DAYS)


def test_requests_are_spaced_out():
    waits = []
    client = BallDontLie(
        "k",
        httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, json={}))),
        sleep=waits.append,
    )
    client.finals(NBA, DAYS)
    client.finals(NBA, DAYS)
    assert len(waits) == 1
    assert 12 < waits[0] <= 13


class FakeResults:
    name = "balldontlie"
    leagues = frozenset(LEAGUES)
    every = RESULTS_EVERY
    failures_wait = False
    catches_up = True

    def __init__(self, fail_on=(), status=500):
        self.fail_on, self.status, self.calls = set(fail_on), status, []

    def finals(self, source, days):
        self.calls.append((source.id, days))
        if source.id in self.fail_on:
            request = httpx.Request("GET", "https://api.balldontlie.io/v1/games")
            response = httpx.Response(self.status, request=request)
            raise httpx.HTTPStatusError("failed", request=request, response=response)
        if source.id != "results-nba":
            return []
        game = nba_game(1, "Boston Celtics", "New York Knicks", 112, 104)
        return [write_up(source, "nba", LEAGUES["nba"], game)]


def test_fetch_stores_results_hourly_and_stops_at_the_rate_limit(store):
    results = FakeResults(fail_on={"results-nfl"})
    report = pipeline.IngestReport()
    pipeline.fetch_results(store, [results], report, NOW)
    assert (report.fetched, report.results) == (1, 1)
    assert list(report.source_errors) == ["results-nfl"]
    assert results.calls[0] == ("results-nba", [date(2026, 12, 1), date(2026, 12, 2)])
    # Stored as published, its own story, with no classifier call.
    assert store.pending(10) == []
    assert store.ungrouped() == []
    assert store.stats() == {"included": 1}

    results.calls.clear()
    pipeline.fetch_results(store, [results], pipeline.IngestReport(), NOW + timedelta(minutes=30))
    assert [c[0] for c in results.calls] == ["results-nfl"]  # only the failed league is due

    limited = FakeResults(fail_on={"results-nba"}, status=429)
    later = NOW + RESULTS_EVERY
    again = pipeline.IngestReport()
    pipeline.fetch_results(store, [limited], again, later)
    assert [c[0] for c in limited.calls] == ["results-nba"]  # the limit stops the rest
    assert "results-nba" not in {f["source_id"] for f in store.failing_sources()}
    pipeline.fetch_results(store, [results], again, later + RESULTS_EVERY)
    assert again.results == 0  # a game already stored is not stored twice


class ByDate(FakeResults):
    """Answers as the service does: with the finished games listed on the days asked for. One
    game a day, an evening one in the Americas, so it ends at 3:30 UTC the day after."""

    def __init__(self, first, days):
        super().__init__()
        self.now, self.games = NOW, []
        for n in range(days):
            played = first + timedelta(days=n)
            start = datetime.combine(played + timedelta(days=1), datetime.min.time(), UTC)
            self.games.append(
                nba_game(
                    n, "Boston Celtics", "New York Knicks", 100 + n, 90,
                    date=played.isoformat(), datetime=(start + timedelta(minutes=30)).isoformat(),
                )
            )  # fmt: skip

    def finals(self, source, days):
        self.calls.append((source.id, days))
        if source.id in self.fail_on:
            raise httpx.ConnectError("down")
        if source.id != "results-nba":
            return []
        asked = {d.isoformat() for d in days}
        over = (self.now - timedelta(hours=3)).isoformat()
        games = [g for g in self.games if g["date"] in asked and g["datetime"] <= over]
        return [write_up(source, "nba", LEAGUES["nba"], g) for g in games]

    def poll(self, store, now):
        self.now, report = now, pipeline.IngestReport()
        pipeline.fetch_results(store, [self], report, now)
        return report.results


def asked_days(results, source="results-nba"):
    return [days for s, days in results.calls if s == source][-1]


@pytest.mark.parametrize("down", ["service", "worker"])
def test_scores_missed_in_an_outage_are_read_afterwards(store, down):
    """#487: a league was only ever asked for yesterday and today."""
    results = ByDate(date(2026, 11, 30), 6)
    start = NOW + timedelta(hours=4)  # 4:00 UTC on December 2: December 1's game is over
    assert results.poll(store, start) == 1

    if down == "service":
        results.fail_on = {"results-nba"}
        for hours in range(6, 73, 6):
            assert results.poll(store, start + timedelta(hours=hours)) == 0
        results.fail_on = set()
    back = start + timedelta(hours=73)
    assert results.poll(store, back) == 3  # the games of December 2, 3 and 4
    assert asked_days(results) == [date(2026, 12, d) for d in range(1, 6)]

    # Then yesterday and today again.
    assert results.poll(store, back + RESULTS_EVERY) == 0
    assert asked_days(results) == [date(2026, 12, 4), date(2026, 12, 5)]


def test_a_catch_up_goes_back_a_week_at_most(store):
    results = FakeResults()
    store.fetch_ok("results-nba", NOW - timedelta(days=30))
    pipeline.fetch_results(store, [results], pipeline.IngestReport(), NOW)
    days = asked_days(results)
    assert (days[0], days[-1], len(days)) == (date(2026, 11, 25), date(2026, 12, 2), 8)
    # MLB plays at most 15 games a day, and a few more when it makes up postponed ones.
    assert len(days) * 20 <= MAX_PAGES * PER_PAGE


def test_a_reader_that_looks_back_by_itself_is_asked_as_usual(store):
    """The college readers' answers hold the whole season, and share a monthly allowance."""
    results = FakeResults()
    results.catches_up = False
    store.fetch_ok("results-nba", NOW - timedelta(days=5))
    pipeline.fetch_results(store, [results], pipeline.IngestReport(), NOW)
    assert asked_days(results) == [date(2026, 12, 1), date(2026, 12, 2)]
    assert not CollegeFootball.catches_up
    assert not CollegeBasketball.catches_up


def test_a_league_that_never_answered_counts_from_its_first_failure(store):
    results = FakeResults(fail_on={"results-nba"})
    pipeline.fetch_results(store, [results], pipeline.IngestReport(), NOW)
    assert asked_days(results) == [date(2026, 12, 1), date(2026, 12, 2)]  # never asked before
    results.fail_on.clear()
    pipeline.fetch_results(store, [results], pipeline.IngestReport(), NOW + timedelta(days=3))
    assert asked_days(results) == [date(2026, 12, d) for d in range(1, 6)]


def test_results_reach_only_readers_who_ask_and_stay_out_of_everything_else(store):
    game = nba_game(1, "Boston Celtics", "New York Knicks", 112, 104, datetime=NOW.isoformat())
    store.add_results([write_up(NBA, "nba", LEAGUES["nba"], game)], NOW, "balldontlie")
    add(store, "s1", "espn", "Celtics clinch the title", category="sports", hours=1)
    api = TestClient(create_app(store))

    sports = api.get("/v1/feed/sports").json()["items"]
    assert [i["id"] for i in sports] == ["s1"]  # never in the main feed

    def results(**params):
        return api.get("/v1/feed/sports/results", params=params)

    since = (NOW - timedelta(days=1)).isoformat()
    [item] = results(leagues=["nba", "mlb", "curling"], since=since).json()["items"]
    assert item["headline"] == "Boston Celtics beat New York Knicks 112-104"
    assert item["teams"] == ["Boston Celtics", "New York Knicks"]
    assert item["classified_by"] == "balldontlie"
    assert item["source"]["kind"] == "results"
    assert item["source"]["league"] == "nba"
    assert results(leagues=["mlb"], since=since).json()["items"] == []
    assert results(leagues=["nba"], since=(NOW + timedelta(hours=1)).isoformat()).json() == {
        "items": [],
        "next_cursor": None,
    }
    assert results().status_code == 422  # leagues are required
    assert store.results(["curling"]) == []
    assert api.get(f"/v1/articles/{item['id']}").json()["headline"] == item["headline"]

    # Not counted as stories published, never a merge candidate.
    assert store.report_rate(NOW - timedelta(days=1)) == (0, 1)
    assert [
        i.id for i in store.included_between(NOW - timedelta(days=1), NOW + timedelta(days=1))
    ] == ["s1"]


def test_a_corrected_final_score_replaces_the_old_one_as_a_public_correction(store):
    def poll(game, when):
        return store.add_results([write_up(NBA, "nba", LEAGUES["nba"], game)], when, "balldontlie")

    game = nba_game(1, "Boston Celtics", "New York Knicks", 112, 104, datetime=NOW.isoformat())
    gid = write_up(NBA, "nba", LEAGUES["nba"], game)[0].id
    assert poll(game, NOW) == 1
    assert poll(game, NOW) == 0  # the next poll gives the same score: nothing changes
    article, verdict = write_up(NBA, "nba", LEAGUES["nba"], game)
    reworded = replace(article, description="The Celtics won.")  # new wording, same score
    assert store.add_results([(reworded, verdict)], NOW, "balldontlie") == 0
    assert store.get(gid)["corrections"] == []
    other = nba_game(2, "Utah Jazz", "Denver Nuggets", 99, 120, datetime=NOW.isoformat())
    assert poll(other, NOW) == 1
    assert [g["corrected"] for g in store.results(["nba"])] == [False, False]

    later = NOW + timedelta(hours=1)
    assert poll({**game, "visitor_team_score": 114}, later) == 0  # the service corrects it
    item = store.get(gid)
    assert item["headline"] == "New York Knicks beat Boston Celtics 114-112"
    assert item["summary"].startswith("The New York Knicks beat the Boston Celtics 114-112")
    [correction] = item["corrections"]
    assert correction["kind"] == "source_correction"
    assert correction["before"]["headline"] == "Boston Celtics beat New York Knicks 112-104"
    assert store.stats() == {"included": 2}
    # Its card says "Corrected" among the followers' scores too (#488).
    params = {"leagues": ["nba"], "since": NOW.isoformat()}
    answer = TestClient(create_app(store)).get("/v1/feed/sports/results", params=params).json()
    assert {g["id"]: g["corrected"] for g in answer["items"]} == {
        gid: True,
        write_up(NBA, "nba", LEAGUES["nba"], other)[0].id: False,
    }

    # A score the editor retracted stays as it was.
    store.retract(gid, "wrong game", later)
    poll({**game, "visitor_team_score": 116}, later)
    assert store.get(gid)["headline"] == "New York Knicks beat Boston Celtics 114-112"


def test_a_busy_few_days_of_scores_can_all_be_read_page_by_page(store):
    """A full page has a cursor for the games after it, so a followed team's game is never cut
    off when the window holds more games than a page."""
    teams = [("Boston Celtics", "New York Knicks"), ("Utah Jazz", "Denver Nuggets")]
    games = [
        nba_game(
            n, *teams[n % 2], 100 + n, 90, datetime=(NOW - timedelta(hours=n // 2)).isoformat()
        )
        for n in range(1, 6)
    ]  # games 2 and 3 share a time, as games 4 and 5 do
    store.add_results([write_up(NBA, "nba", LEAGUES["nba"], g) for g in games], NOW, "balldontlie")
    api = TestClient(create_app(store))
    since = (NOW - timedelta(days=1)).isoformat()

    seen, before, pages = [], None, 0
    while True:
        params = {"leagues": ["nba"], "since": since, "limit": 2}
        if before:
            params["before"] = before
        page = api.get("/v1/feed/sports/results", params=params).json()
        seen += [i["id"] for i in page["items"]]
        pages += 1
        before = page["next_cursor"]
        if before is None:
            break
    everything = [i["id"] for i in store.results(["nba"], since=since)]
    assert len(everything) == len(games)
    assert seen == everything  # newest first, each game once
    assert pages == 3  # 2, 2 and the last 1

    # A bare time also works: the games before it.
    earlier = (NOW - timedelta(minutes=30)).isoformat()
    params = {"leagues": ["nba"], "since": since, "before": earlier}
    assert [i["id"] for i in api.get("/v1/feed/sports/results", params=params).json()["items"]] == (
        everything[1:]
    )
    params["before"] = "not a time"
    assert api.get("/v1/feed/sports/results", params=params).status_code == 422


def test_a_pending_result_is_never_classified(store):
    store.add_raw([RawArticle("r1", "results-nba", "https://x.org", "NBA game", "", NOW)], NOW)
    report = pipeline.IngestReport()
    assert pipeline._screen(store, store.pending(10), report, None) == []
    assert store.stats() == {"rejected": 1}


def test_results_never_join_a_story(store):
    game = nba_game(1, "Boston Celtics", "New York Knicks", 112, 104, datetime=NOW.isoformat())
    store.add_results([write_up(NBA, "nba", LEAGUES["nba"], game)], NOW, "balldontlie")
    add(store, "s1", "espn", "Boston Celtics beat New York Knicks 112-104", category="sports")
    assert group_stories(store, None) == (0, 0)


def test_results_sources_are_the_free_leagues():
    assert [s.league for s in RESULTS_SOURCES] == ["nba", "nfl", "mlb", "wnba", "premier-league"]
    read = {s.league for s in (*RESULTS_SOURCES, *POSTSEASON_SOURCES)}
    college = CollegeFootball.leagues | CollegeBasketball.leagues
    assert set(LEAGUES) | set(COMPETITIONS) | college == read
    assert all(s.scope is None and s.kind == "results" for s in RESULTS_SOURCES)
    assert SOURCES_BY_ID["results-nba"].homepage == "https://www.balldontlie.io/"
    assert SOURCES_BY_ID["results-premier-league"].homepage == "https://www.football-data.org/"


def test_backends_build_each_results_fetcher_only_with_its_key(monkeypatch):
    assert backends.make_results_fetchers() == []
    monkeypatch.setenv("BALLDONTLIE_API_KEY", "k")
    assert [type(r) for r in backends.make_results_fetchers()] == [BallDontLie]
    monkeypatch.setenv("FOOTBALL_DATA_API_KEY", "t")
    assert [type(r) for r in backends.make_results_fetchers()] == [BallDontLie, FootballData]
    monkeypatch.delenv("BALLDONTLIE_API_KEY")
    assert [type(r) for r in backends.make_results_fetchers()] == [FootballData]
    monkeypatch.setenv("CFBD_API_KEY", "c")
    college = [CollegeFootball, CollegeBasketball]  # one key for both
    assert [type(r) for r in backends.make_results_fetchers()] == [FootballData, *college]


def test_an_unexpected_answer_fails_that_league_only(store):
    """#164: an unguarded .json() on a non-JSON answer used to end the ingest."""

    class NotJson(FakeResults):
        def finals(self, source, days):
            if source.id == "results-nfl":
                self.calls.append((source.id, days))
                raise ValueError("not JSON")
            return super().finals(source, days)

    results = NotJson()
    report = pipeline.IngestReport()
    pipeline.fetch_results(store, [results], report, NOW)
    assert report.results == 1  # the NBA game, beside the NFL failure
    assert list(report.source_errors) == ["results-nfl"]
    results.calls.clear()
    pipeline.fetch_results(store, [results], pipeline.IngestReport(), NOW + timedelta(minutes=30))
    assert results.calls == []  # waits its usual hour


# Playoff scores, for everyone (#404)


def test_postseason_sources_are_the_playoffs_and_the_champions_league():
    assert [s.id for s in POSTSEASON_SOURCES] == [
        "playoffs-nba",
        "playoffs-nfl",
        "playoffs-mlb",
        "playoffs-wnba",
        "playoffs-champions-league",  # football-data.org's
        "playoffs-college-football",  # College Football Data's
        "playoffs-college-basketball",  # College Basketball Data's
    ]
    assert all(s.postseason and s.kind == "results" and s.scope is None for s in POSTSEASON_SOURCES)
    assert not any(s.postseason for s in RESULTS_SOURCES)
    assert {s.league for s in POSTSEASON_SOURCES} == {
        *LEAGUES,
        "champions-league",
        "college-football",
        "college-basketball",
    }


def test_a_playoff_game_is_written_up_for_everyone():
    game = nba_game(1, "Boston Celtics", "New York Knicks", 112, 104, postseason=True)
    article, verdict = write_up(NBA_PLAYOFFS, "nba", LEAGUES["nba"], game)
    assert article.source_id == "playoffs-nba"
    assert verdict.neutral_headline == "Boston Celtics beat New York Knicks 112-104"
    assert verdict.summary == (
        "The Boston Celtics beat the New York Knicks 112-104 at home on December 1. "
        "NBA playoffs, final score."
    )
    assert verdict.why_it_matters == WHY_PLAYOFFS
    # The same game from the regular-season source is skipped, and the other way round.
    assert write_up(NBA, "nba", LEAGUES["nba"], game) is None
    regular = nba_game(2, "Utah Jazz", "Denver Nuggets", 99, 120)
    assert write_up(NBA_PLAYOFFS, "nba", LEAGUES["nba"], regular) is None


# One real answer to each league's playoff filter, read with NoNews's key on 2026-12-26 (#423), less
# the fields nothing reads. The NFL's `venue` was left out then and is filled in here: the Panthers'
# own stadium. Only MLB's games name a season_type. The NBA's answer covered the
# play-in's days as well (April 14 to 17) and had no game before April 18.
FINAL = {"postseason": True, "status_state": "final"}
REAL_PLAYOFF_GAMES = {
    "nba": {
        **FINAL,
        "id": 21681592,
        "date": "2026-04-18",
        "datetime": "2026-04-19T00:30:00.000Z",
        "season": 2025,
        "status": "Final",
        "home_team": {"full_name": "Los Angeles Lakers"},
        "visitor_team": {"full_name": "Houston Rockets"},
        "home_team_score": 107,
        "visitor_team_score": 98,
    },
    "nfl": {
        **FINAL,
        "id": 1256288,
        "date": "2026-01-10T21:30:00.000Z",
        "season": 2025,
        "week": 1,
        "venue": "Bank of America Stadium",
        "status": "Final",
        "home_team": {"full_name": "Carolina Panthers"},
        "visitor_team": {"full_name": "Los Angeles Rams"},
        "home_team_score": 31,
        "visitor_team_score": 34,
    },
    "wnba": {
        **FINAL,
        "id": 1392662,
        "date": "2026-09-27T18:00:00.000Z",
        "season": 2026,
        "status": "post",
        "home_team": {"full_name": "Minnesota Lynx"},
        "visitor_team": {"full_name": "New York Liberty"},
        "home_score": 75,
        "away_score": 91,
    },
    "mlb": {
        **FINAL,
        "id": 15457178,
        "date": "2026-09-29T21:00:00.000Z",
        "season": 2026,
        "season_type": "postseason",
        "status": "STATUS_FINAL",
        "home_team": {"display_name": "Houston Astros"},
        "away_team": {"display_name": "Chicago White Sox"},
        "home_team_data": {"runs": 3},
        "away_team_data": {"runs": 6},
    },
}


@pytest.mark.parametrize(
    ("league", "summary"),
    [
        ("nba", "The Los Angeles Lakers beat the Houston Rockets 107-98 at home on April 18. NBA"),
        (
            "nfl",
            "The Los Angeles Rams beat the Carolina Panthers 34-31 on the road on January 10. NFL",
        ),
        (
            "wnba",
            "The New York Liberty beat the Minnesota Lynx 91-75 on the road on September 27. WNBA",
        ),
        (
            "mlb",
            "The Chicago White Sox beat the Houston Astros 6-3 on the road on September 29. MLB",
        ),
    ],
)
def test_a_playoff_game_as_the_service_gives_it(league, summary):
    game = REAL_PLAYOFF_GAMES[league]
    day = date.fromisoformat(game["date"][:10])
    client, _ = with_schedule([game], [home_game("Carolina Panthers", "Bank of America Stadium")])
    source = SOURCES_BY_ID[f"playoffs-{league}"]
    [(article, verdict)] = client.finals(source, [day, day + timedelta(days=1)])
    assert verdict.summary == f"{summary} playoffs, final score."
    assert article.source_id == source.id
    # The same game is never a regular-season score as well.
    assert write_up(SOURCES_BY_ID[f"results-{league}"], league, LEAGUES[league], game) is None


NFL = SOURCES_BY_ID["results-nfl"]
NFL_PLAYOFFS = SOURCES_BY_ID["playoffs-nfl"]


@pytest.mark.parametrize(
    ("week", "where"),
    [(1, " on the road"), (2, " on the road"), (3, " on the road"), (4, ""), (5, ""), (None, "")],
)
def test_the_super_bowl_is_written_without_home_or_road(week, where):
    """#486: every reader gets it, even at the listed home team's own stadium. February 2026's was
    week 5 in the service's real answer, which had no week 4."""
    game = {**REAL_PLAYOFF_GAMES["nfl"], "week": week, "date": "2027-02-14T23:30:00.000Z"}
    client, requests = with_schedule([game], [home_game("Carolina Panthers", game["venue"])])
    [(_, verdict)] = client.finals(NFL_PLAYOFFS, [date(2027, 2, 14)])
    assert len(requests) == (2 if where else 1)  # its week is enough: no schedule needed
    assert verdict.summary == (
        f"The Los Angeles Rams beat the Carolina Panthers 34-31{where} on February 14. "
        "NFL playoffs, final score."
    )


def test_a_regular_season_week_keeps_its_home_team():
    game = {**REAL_PLAYOFF_GAMES["nfl"], "week": 17, "postseason": False}
    client, _ = with_schedule([game], [home_game("Carolina Panthers", game["venue"])])
    [(_, verdict)] = client.finals(NFL, DAYS)
    assert "34-31 on the road on January 10. NFL regular season" in verdict.summary


def nfl_game(home, venue, **extra):
    game = {**REAL_PLAYOFF_GAMES["nfl"], "season": 2026, "week": 9, "postseason": False}
    return {**game, "home_team": team(home), "venue": venue, **extra}


# 2026's games abroad, as the service gave them on 2027-01-01 (#486): the visitors, the home team
# and the stadium.
ABROAD = [
    ("San Francisco 49ers", "Los Angeles Rams", "Melbourne Cricket Ground"),
    ("Baltimore Ravens", "Dallas Cowboys", "Maracanã Stadium"),
    ("Indianapolis Colts", "Washington Commanders", "Tottenham Hotspur Stadium"),
    ("Philadelphia Eagles", "Jacksonville Jaguars", "Tottenham Hotspur Stadium"),
    ("Houston Texans", "Jacksonville Jaguars", "Wembley Stadium"),
    ("Pittsburgh Steelers", "New Orleans Saints", "Stade de France"),
    ("Cincinnati Bengals", "Atlanta Falcons", "Santiago Bernabéu"),
    ("New England Patriots", "Detroit Lions", "FC Bayern Munich Stadium"),
    ("Minnesota Vikings", "San Francisco 49ers", "Estadio Banorte"),
]


def nfl_schedule():
    """A season, in three pages: every team's 8 home games, the ones abroad among them."""
    games = [home_game(home, venue) for _, home, venue in ABROAD]
    for name, _, _ in TEAMS["nfl"]:
        abroad = sum(home == name for _, home, _ in ABROAD)
        games += [home_game(name, f"{name} Stadium")] * (8 - abroad)
    return games


@pytest.mark.parametrize("won_home", [True, False])
@pytest.mark.parametrize(("away", "home", "venue"), ABROAD)
def test_an_nfl_game_abroad_is_written_without_home_or_road(away, home, venue, won_home):
    """#486: the other games of the same teams keep the words."""
    score = {"home_team_score": 24 if won_home else 17, "visitor_team_score": 20}
    abroad = nfl_game(home, venue, id=1, visitor_team=team(away), **score)
    at_home = nfl_game(home, f"{home} Stadium", id=2, visitor_team=team(away), **score)
    client, requests = with_schedule([abroad, at_home], nfl_schedule())
    [(_, first), (_, second)] = client.finals(NFL, DAYS)
    who = f"The {home} beat the {away} 24-20" if won_home else f"The {away} beat the {home} 20-17"
    assert first.summary == f"{who} on January 10. NFL regular season, final score."
    where = "at home" if won_home else "on the road"
    assert second.summary == f"{who} {where} on January 10. NFL regular season, final score."
    # The schedule is asked for once, whole, and only the regular season's.
    assert len(requests) == 1 + 3
    for request in requests[1:]:
        assert request.url.params.get_list("seasons[]") == ["2026"]
        assert request.url.params.get_list("season_types[]") == ["2"]
        assert "dates[]" not in request.url.params


def test_an_nfl_playoff_game_moved_to_another_stadium_says_neither():
    moved = nfl_game("Buffalo Bills", "Ford Field", week=1, postseason=True)
    client, requests = with_schedule([moved], nfl_schedule())
    [(_, verdict)] = client.finals(NFL_PLAYOFFS, [date(2027, 1, 10)])
    assert "beat the Buffalo Bills 34-31 on January 10. NFL playoffs" in verdict.summary
    # In the same run, the regular season's source has the schedule already.
    client.finals(NFL, [date(2027, 1, 10)])
    assert len(requests) == 1 + 3 + 1


def test_the_nfl_schedule_is_asked_for_only_once_a_game_is_over():
    playing = nfl_game("Buffalo Bills", "Ford Field", status="3rd", status_state="in_progress")
    client, requests = with_schedule([playing], nfl_schedule())
    assert client.finals(NFL, DAYS) == []
    assert len(requests) == 1


@pytest.mark.parametrize(
    ("change", "schedule"),
    [
        ({"venue": None}, nfl_schedule()),
        ({"venue": ""}, nfl_schedule()),
        ({"season": None}, nfl_schedule()),
        ({}, []),
        ({"venue": None}, []),
    ],
)
def test_an_nfl_game_whose_stadium_cant_be_told_says_neither(change, schedule):
    game = {**nfl_game("Buffalo Bills", "Buffalo Bills Stadium"), **change}
    client, _ = with_schedule([game], schedule)
    [(_, verdict)] = client.finals(NFL, DAYS)
    assert "beat the Buffalo Bills 34-31 on January 10." in verdict.summary


@pytest.mark.parametrize(
    ("venues", "own"),
    [
        (["Lumen Field"] * 7 + ["Wembley Stadium"], "Lumen Field"),
        (["Lumen Field"] * 4 + ["Wembley Stadium"] * 4, None),  # half isn't enough
        (["Lumen Field"] * 3 + [None] * 5, None),  # a schedule with most stadiums still missing
        ([None] * 8, None),
    ],
)
def test_a_teams_own_stadium_has_more_than_half_its_home_games(venues, own):
    schedule = [home_game("Seattle Seahawks", venue) for venue in venues]
    assert own_stadiums(LEAGUES["nfl"], schedule).get("Seattle Seahawks") == own


@pytest.mark.parametrize("failing_page", [None, "100"])
def test_a_schedule_that_cant_be_read_costs_the_words_not_the_scores(failing_page, caplog):
    games = [nfl_game("Buffalo Bills", "Buffalo Bills Stadium", id=n) for n in (1, 2)]
    asked = []

    def handler(request):
        if "seasons[]" not in request.url.params:
            return httpx.Response(200, json={"data": games})
        asked.append(request.url.params.get("cursor"))
        if asked[-1] == failing_page:
            return httpx.Response(500)
        return httpx.Response(200, json={"data": nfl_schedule(), "meta": {"next_cursor": 100}})

    http = httpx.Client(transport=httpx.MockTransport(handler))
    written = BallDontLie("secret", http, sleep=lambda s: None).finals(NFL, DAYS)
    assert ["34-31 on January 10." in verdict.summary for _, verdict in written] == [True, True]
    assert asked == [None, "100"][: 2 if failing_page else 1]  # not again for the second game
    assert "nfl scores written without home or road" in caplog.text


def test_the_pro_bowl_is_not_a_playoff_game(caplog):
    game = {
        **REAL_PLAYOFF_GAMES["nfl"],
        "home_team": {"full_name": "NFC"},
        "visitor_team": {"full_name": "AFC"},
    }
    assert write_up(NFL_PLAYOFFS, "nfl", LEAGUES["nfl"], game) is None
    assert "AFC and NFC aren't both clubs" in caplog.text


@pytest.mark.parametrize(
    ("kind", "kept"),
    [("playoffs", True), ("postseason", True), (3, True), ("playin", False), ("ist", False)],
)
def test_a_playoff_source_keeps_only_postseason_games(kind, kept):
    game = nba_game(1, "Boston Celtics", "New York Knicks", 112, 104, season_type=kind)
    del game["postseason"]
    assert (write_up(NBA_PLAYOFFS, "nba", LEAGUES["nba"], game) is not None) is kept
    # A game's type decides, even when it's also marked postseason.
    game["postseason"] = True
    assert (write_up(NBA_PLAYOFFS, "nba", LEAGUES["nba"], game) is not None) is kept


def test_a_playoff_source_skips_a_game_marked_neither_way():
    game = nba_game(1, "Boston Celtics", "New York Knicks", 112, 104)
    del game["postseason"]
    assert write_up(NBA_PLAYOFFS, "nba", LEAGUES["nba"], game) is None


@pytest.mark.parametrize(
    ("league", "param", "value", "month"),
    [
        ("nba", "season_type", "playoffs", 5),
        ("nfl", "season_types[]", "3", 1),
        ("wnba", "season_type", "3", 9),
        ("mlb", "season_type", "postseason", 10),
    ],
)
def test_each_league_asks_for_its_playoffs_only_in_their_months(league, param, value, month):
    source = SOURCES_BY_ID[f"playoffs-{league}"]
    client, requests = balldontlie([[]])
    assert client.finals(source, DAYS) == []  # December: no league's playoffs
    assert requests == []
    days = [date(2027, month, 1), date(2027, month, 2)]
    client.finals(source, days)
    assert requests[0].url.params.get_list(param) == [value]


def test_playoff_scores_are_in_the_main_feed_for_everyone(store):
    game = nba_game(1, "Boston Celtics", "New York Knicks", 112, 104, postseason=True)
    game["datetime"] = NOW.isoformat()
    store.add_results([write_up(NBA_PLAYOFFS, "nba", LEAGUES["nba"], game)], NOW, "balldontlie")
    api = TestClient(create_app(store))
    [item] = api.get("/v1/feed/sports").json()["items"]
    assert item["headline"] == "Boston Celtics beat New York Knicks 112-104"
    assert item["source"]["league"] == "nba"
    assert item["source"]["postseason"] is True
    # Not among the followers' scores, and never sent to the classifier or merged.
    since = (NOW - timedelta(days=1)).isoformat()
    params = {"leagues": ["nba"], "since": since}
    assert api.get("/v1/feed/sports/results", params=params).json() == {
        "items": [],
        "next_cursor": None,
    }
    assert store.pending(10) == []
    assert store.included_between(NOW - timedelta(days=1), NOW + timedelta(days=1)) == []
    # Nor do they count as the newest story, which /health watches for a stalled classifier.
    assert store.newest_listed(NOW) is None
