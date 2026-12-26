"""The day each story is shown on (#380): a date with no time behind it is sent as a day."""

from datetime import UTC, date, datetime

import pytest
from fastapi.testclient import TestClient

from nonews.api import create_app, newest_story
from nonews.classify import Verdict
from nonews.fetch import RawArticle
from nonews.results import LEAGUES, write_up
from nonews.sources import SOURCES_BY_ID
from nonews.story_day import story_day
from tests.conftest import NOW
from tests.fakes import verdict_json

DEC_21 = date(2026, 12, 21)


@pytest.mark.parametrize(
    ("source_id", "published_at", "day"),
    [
        # The Federal Register dates an issue at midnight in Washington, in winter and summer.
        ("federal-register-significant", "2026-12-21T05:00:00+00:00", DEC_21),
        ("federal-register-significant", "2026-07-06T04:00:00+00:00", date(2026, 7, 6)),
        ("federal-register-significant", "2026-12-21T13:45:00+00:00", None),
        # New Zealand's Department of Conservation: midnight there, in summer and winter time.
        ("doc-nz", "2026-12-20T11:00:00+00:00", DEC_21),
        ("doc-nz", "2026-07-05T12:00:00+00:00", date(2026, 7, 6)),
        ("doc-nz", "2026-12-23T21:00:00+00:00", None),  # 10 am there: a real time
        # Knowable's date-only stories have the day of the month as their seconds.
        ("knowable", "2026-12-21T00:00:21+00:00", DEC_21),
        ("knowable", "2026-12-21T15:35:01+00:00", None),
        # A few seconds past midnight, or 05:00, is a real time from anyone else.
        ("bbc-world", "2026-12-21T00:00:21+00:00", None),
        ("npr-politics", "2026-12-21T05:00:00+00:00", None),
        # Laws, council votes and regulations come with a date only: midnight UTC (#167).
        ("oh-legislature", "2026-12-21T00:00:00+00:00", DEC_21),
        ("houston-council", "2026-12-21T00:00:00+00:00", DEC_21),
        ("ie-oireachtas", "2026-12-21T00:00:00+00:00", DEC_21),
        ("au-instruments", "2026-12-21T00:00:00+00:00", DEC_21),
        ("a-retired-source", "2026-12-21T00:00:00+00:00", DEC_21),
        # Anyone else's story at exactly midnight UTC is a real time (#428): 7 pm in New York.
        ("npr-politics", "2026-12-21T00:00:00+00:00", None),
        ("ca-parliament", "2026-12-21T00:00:00+00:00", None),
        ("gb-legislation", "2026-12-21T00:00:00+00:00", None),
        # Games: the day the league lists them on.
        ("results-nba", "2026-12-22T00:00:00+00:00", DEC_21),  # 7 pm in New York
        ("results-nba", "2026-12-22T03:30:00+00:00", DEC_21),  # 7:30 pm in Los Angeles
        ("results-nfl", "2026-12-21T18:00:00+00:00", DEC_21),
        ("results-premier-league", "2026-12-21T20:00:00+00:00", DEC_21),
    ],
)
def test_the_day_of_a_story(source_id, published_at, day):
    assert story_day(source_id, datetime.fromisoformat(published_at)) == day


@pytest.mark.parametrize(
    ("given", "day"),
    [({"date": "2026-12-21", "datetime": "2026-12-22T00:00:00.000Z"}, "December 21"),
     ({"date": "2026-12-21"}, "December 21")],
)  # fmt: skip
def test_a_score_s_day_is_the_one_its_summary_names(given, day):
    game = {
        "id": 1,
        "status": "Final",
        "postseason": False,
        "home_team": {"full_name": "New York Knicks"},
        "visitor_team": {"full_name": "Cleveland Cavaliers"},
        "home_team_score": 101,
        "visitor_team_score": 110,
        **given,
    }
    article, written = write_up(SOURCES_BY_ID["results-nba"], "nba", LEAGUES["nba"], game)
    assert f"on {day}." in written.summary
    assert story_day(article.source_id, article.published_at) == DEC_21


VERDICT = Verdict.model_validate_json(verdict_json())


def _publish(store, aid, source_id, published_at, late=()):
    """`late`: when NoNews got it and last polled its source, if it was posted late."""
    raw = RawArticle(aid, source_id, f"https://example.org/{aid}", f"Rule {aid}", "", published_at)
    assert store.add_raw([raw], *(late or [published_at])) == 1
    store.save_verdict(aid, VERDICT, "test-policy", "test-model")


def test_stories_and_their_other_versions_carry_their_day(store):
    _publish(store, "rule", "federal-register-significant", datetime(2026, 12, 21, 5, tzinfo=UTC))
    _publish(store, "news", "example-news", datetime(2026, 12, 21, 14, 2, tzinfo=UTC))
    api = TestClient(create_app(store))
    days = {a["id"]: a["day"] for a in api.get("/v1/feed/decisions").json()["items"]}
    assert days == {"rule": "2026-12-21", "news": None}
    assert api.get("/v1/articles/rule").json()["day"] == "2026-12-21"
    store.set_story("news", "rule")
    for aid, other in (("rule", None), ("news", "2026-12-21")):
        assert [o["day"] for o in api.get(f"/v1/articles/{aid}").json()["also"]] == [other]


def test_the_newest_story_carries_its_day(store):
    assert newest_story(store, NOW) == {"newest_story_at": None, "newest_story_day": None}
    _publish(store, "rule", "federal-register-significant", datetime(2026, 12, 1, 5, tzinfo=UTC))
    assert newest_story(store, NOW) == {
        "newest_story_at": "2026-12-01T05:00:00+00:00",
        "newest_story_day": "2026-12-01",
    }


def test_a_newest_story_listed_late_has_no_day(store):
    """Listed when NoNews got it (#168), which is a real time, not its meeting's date."""
    got = datetime(2026, 12, 1, 15, 30, tzinfo=UTC)
    polled = datetime(2026, 12, 1, 15, tzinfo=UTC)
    _publish(store, "law", "oh-legislature", datetime(2026, 11, 20, tzinfo=UTC), (got, polled))
    assert newest_story(store, NOW) == {
        "newest_story_at": got.isoformat(),
        "newest_story_day": None,
    }
