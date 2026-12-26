"""A paused source (#389): not fetched, its stories hidden wherever a reader could get them, and
nothing of theirs sent to Claude. The stories stay in the database for when it resumes."""

import sqlite3
from contextlib import closing
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from nonews import pipeline
from nonews.api import create_app
from nonews.fetch import RawArticle
from nonews.merge import group_stories
from nonews.sources import ALL_SOURCES_BY_ID, PAUSED_SOURCES, SOURCES, SOURCES_BY_ID
from nonews.tagger import Tags
from tests import outlets
from tests.conftest import NOW
from tests.test_merge import FakeMatcher, add

pytestmark = pytest.mark.skipif(not PAUSED_SOURCES, reason="no source is paused")
PAUSED = next((s.id for s in PAUSED_SOURCES if not s.scope), "")
HEADLINE = "Kenya declares itself free of Ebola"


@pytest.fixture
def api(store):
    return TestClient(create_app(store))


def feed(api, section="decisions", **params):
    return api.get(f"/v1/feed/{section}", params=params).json()


def test_paused_outlets_are_not_listed_as_sources(api):
    paused = {s.outlet or s.name for s in PAUSED_SOURCES}
    assert paused == {
        "BBC",
        "NPR",
        "RNZ: Politics",
        "RTÉ News: Politics",
        "Quanta Magazine",
        "Science News",
        "Good News Network",
        "CBC News: Politics",
        "ABC News (Australia): Politics",
        "Knowable Magazine",
        "Reasons to be Cheerful",
    }
    assert not {s.outlet or s.name for s in SOURCES} & paused  # every feed of theirs
    listed = {s["id"] for s in api.get("/v1/sources").json()}
    for source in PAUSED_SOURCES:
        assert source not in SOURCES  # what an ingest fetches
        assert source.id not in SOURCES_BY_ID
        assert source.id not in listed
        assert ALL_SOURCES_BY_ID[source.id] is source  # stored articles still name it


@pytest.mark.parametrize("source", PAUSED_SOURCES, ids=lambda s: s.id)
def test_its_stories_are_in_no_feed_and_their_page_says_why(store, api, source):
    section = source.leaning_category
    add(store, "shown", "example-news", "Senate passes farm bill", category=section)
    add(store, "hidden", source.id, HEADLINE, 1, category=section)
    for region in ({}, {"region": source.scope or "gb"}):
        page = feed(api, section, **region)
        assert [i["id"] for i in page["items"]] == ["shown"]
        assert page["newest_story_at"] == NOW.isoformat()  # not the hidden one's, an hour later
    assert api.get("/v1/articles/shown").status_code == 200
    # Not a silent removal: the page says the source is paused, with none of NoNews's rewrite
    # (#422). Feedback and reports are for stories readers can read.
    paused = api.get("/v1/articles/hidden")
    assert paused.status_code == 200
    body = paused.json()
    assert body["state"] == "paused"
    assert body["source"]["id"] == source.id
    assert body["url"] == "https://example.org/hidden"
    assert body["retracted"] is False
    assert set(body) == {"id", "source_id", "url", "published_at", "category", "state"} | {
        "retracted",
        "source",
        "day",
    }
    assert HEADLINE not in paused.text  # the headline, summary and why it matters are NoNews's
    report = {"reason": "factual_error", "note": ""}
    assert api.post("/v1/articles/hidden/reports", json=report).status_code == 404
    assert api.post("/v1/articles/hidden/feedback", json={"kind": "useful"}).status_code == 404


def test_a_story_of_its_that_was_never_published_has_no_page(store, api):
    waiting = RawArticle("waiting", PAUSED, "https://example.org/waiting", HEADLINE, "", NOW)
    store.add_raw([waiting], NOW)
    assert store.paused("waiting") is None
    assert api.get("/v1/articles/waiting").status_code == 404
    assert api.get("/v1/articles/nothing").status_code == 404


def test_a_retracted_story_of_its_says_it_was_retracted(store, api):
    add(store, "hidden", PAUSED, HEADLINE)
    store.retract("hidden", "Wrong country.", NOW)
    body = api.get("/v1/articles/hidden").json()
    assert (body["state"], body["retracted"]) == ("paused", True)
    assert "Wrong country." not in str(body)  # the note is shown again once the source is back


def test_an_unpaused_story_is_not_shown_as_paused(store):
    add(store, "shown", "example-news", "Senate passes farm bill")
    assert store.paused("shown") is None


def test_the_paused_sources_are_listed_for_saved_copies(api):
    assert api.get("/v1/sources/paused").json() == [s.id for s in PAUSED_SOURCES]


def test_a_story_other_outlets_carried_is_led_by_one_of_them(store, api):
    add(store, "hidden", PAUSED, HEADLINE, substance=5)  # it would lead: the most substantive
    add(store, "npr", "example-news", HEADLINE, 1)
    add(store, "pbs", "example-herald", HEADLINE + ", officials say", 2)
    for aid in ("hidden", "npr", "pbs"):
        store.set_story(aid, "hidden")
    [story] = feed(api)["items"]
    assert (story["id"], [o["id"] for o in story["also"]]) == ("npr", ["pbs"])
    assert [o["id"] for o in api.get("/v1/articles/pbs").json()["also"]] == ["npr"]


@pytest.mark.parametrize("source", ["example-news", outlets.COUNTRY_FEEDS[0].id])
@pytest.mark.parametrize("dated", [True, False])
def test_its_headline_doesnt_make_another_outlets_copy_a_duplicate(
    store, source, dated, monkeypatch
):
    outlets.list_country_feeds(monkeypatch)  # a country's feed: none is on the list (#404)
    add(store, "hidden", PAUSED, HEADLINE)
    copy = RawArticle("copy", source, "https://example.org/c", HEADLINE, "", NOW, dated=dated)
    assert store.add_raw([copy], NOW) == 1  # or readers would get neither


def test_its_corrections_are_hidden_and_its_stories_not_counted(store, api):
    add(store, "shown", "example-news", "Senate passes farm bill")
    add(store, "hidden", PAUSED, HEADLINE)
    for aid in ("shown", "hidden"):
        store.correct(aid, "Fixed the date.", {"summary": "New wording."}, NOW)
    assert [c["article_id"] for c in api.get("/v1/corrections").json()] == ["shown"]
    assert store.report_rate(NOW - timedelta(days=1)) == (0, 1)
    assert len(store.balance_rows(NOW - timedelta(days=1))) == 1


def test_nothing_of_its_goes_to_claude(store):
    add(store, "old", PAUSED, HEADLINE)
    waiting = RawArticle("new", PAUSED, "https://example.org/new", "Vote held", "", NOW)
    store.add_raw([waiting], NOW)
    report = pipeline.IngestReport()
    assert pipeline._screen(store, store.pending(50, NOW), report, None) == []  # the classifier
    assert store.untagged(NOW - timedelta(days=1), 10) == []  # the tagger
    assert store.needing_documents(NOW) == []  # the document finder


def test_its_stories_are_not_compared_with_other_outlets(store):
    add(store, "grouped", PAUSED, HEADLINE)
    store.set_story("grouped", "grouped")  # before the pause
    add(store, "npr", "example-news", HEADLINE + " after 42 days", 1)
    add(store, "ungrouped", PAUSED, HEADLINE + " with no new cases", 2)
    matcher = FakeMatcher(answer=0)
    assert group_stories(store, matcher) == (0, 0)
    assert matcher.calls == []  # each call sends Claude both stories
    assert [j.item.id for j in store.needing_documents(NOW + timedelta(hours=3))] == ["npr"]


def test_its_stories_stay_in_the_database(store):
    add(store, "hidden", PAUSED, HEADLINE)
    assert store.get("hidden") is None
    with closing(sqlite3.connect(store.path)) as conn:
        kept = conn.execute("SELECT id, status, headline, retracted_at FROM articles").fetchall()
    assert kept == [("hidden", "included", HEADLINE, None)]


def test_its_verdicts_stay_out_of_the_topic_reject_rates(store):
    add(store, "shown", "example-news", "Council adopts water budget")
    add(store, "hidden", PAUSED, HEADLINE)
    tags = Tags(topics=["health"], decided_by="none", advances="neither", body="other")
    for aid in ("shown", "hidden"):
        store.save_tags(aid, tags, "tag-model")
    assert store.topic_rows(NOW - timedelta(days=30)) == [(True, ["health"])]
