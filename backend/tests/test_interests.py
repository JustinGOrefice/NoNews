"""Interest tags (topics, leagues, teams, regions) and the feed's time window."""

from datetime import timedelta

from fastapi.testclient import TestClient

from nonews.api import create_app
from nonews.classify import Verdict
from nonews.fetch import RawArticle
from nonews.interests import clean_names, clean_regions
from tests.conftest import NOW
from tests.test_merge import add


def test_tags_reach_the_feed_and_the_story_page(store):
    article = RawArticle("g1", "espn", "https://example.org/g1", "Celtics win title", "", NOW)
    store.add_raw([article], NOW)
    verdict = Verdict(
        include=True,
        category="sports",
        reject_reason="none",
        neutral_headline="Celtics win the NBA title",
        summary="The Celtics won the final.",
        why_it_matters="It is the team's first title in years.",
        substance=4,
        sensationalism=1,
        topics=[],
        leagues=["nba"],
        teams=["Boston Celtics"],
        regions=["us"],
    )
    store.save_verdict("g1", verdict, "test", "test-model")
    api = TestClient(create_app(store))
    [item] = api.get("/v1/feed/sports").json()["items"]
    page = api.get("/v1/articles/g1").json()
    for story in (item, page):
        assert (story["topics"], story["leagues"]) == ([], ["nba"])
        assert (story["teams"], story["regions"]) == (["Boston Celtics"], ["us"])


def test_since_limits_the_feed_to_recent_days(store):
    for n, title in enumerate(
        ["Senate passes farm bill", "Court upholds rule", "Agency sets limit"]
    ):
        add(store, f"s{n}", "npr-politics", title, hours=-24 * 2 * n)  # now, 2 and 4 days ago
    api = TestClient(create_app(store))
    since = (NOW - timedelta(days=3)).isoformat().replace("+00:00", "Z")  # as a browser sends it
    recent = api.get("/v1/feed/decisions", params={"since": since}).json()
    assert [i["id"] for i in recent["items"]] == ["s0", "s1"]
    assert recent["next_cursor"] is None
    older = api.get("/v1/feed/decisions", params={"before": "2026-12-01T00:00:00+00:00"})
    assert older.status_code == 200
    assert api.get("/v1/feed/decisions", params={"since": "yesterday"}).status_code == 422


def test_untagged_stories_from_before_the_tags_still_load(store):
    add(store, "old", "npr-politics", "Council adopts budget")
    with store._conn() as conn:
        conn.execute("UPDATE articles SET leagues = NULL, teams = NULL, regions = NULL")
    [item] = TestClient(create_app(store)).get("/v1/feed/decisions").json()["items"]
    assert (item["leagues"], item["teams"], item["regions"]) == ([], [], [])


def test_cleaning_region_codes_and_team_names():
    assert clean_regions([" GB ", "gb", "usa", "us-tx", "eu", "fr", "de"]) == [
        "gb",
        "us-tx",
        "eu",
        "fr",
    ]
    assert clean_names(["", "  ", "England", "ENGLAND"]) == ["England"]
