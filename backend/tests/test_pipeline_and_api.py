from fastapi.testclient import TestClient

from nonews import pipeline
from nonews.api import create_app
from nonews.classify import Classifier
from tests.conftest import NOW
from tests.fakes import FakeClient, stopped_json


def _ingest(store, raw_articles, client):
    store.add_raw(raw_articles, NOW)
    report = pipeline.IngestReport()
    pipeline.classify_pending(store, Classifier(client), 50, report)
    return report


def test_prefilter_skips_llm_and_verdicts_are_stored(store, raw_articles):
    client = FakeClient()
    report = _ingest(store, raw_articles, client)
    assert report.prefiltered == 1
    assert report.included == 1
    assert len(client.requests) == 1  # the celebrity feud never reached Claude
    assert store.stats() == {"included": 1, "rejected": 1}


def test_a_short_rejection_stores_the_decision_alone(store, raw_articles):
    text, stop = stopped_json("trivial")
    report = _ingest(store, raw_articles, FakeClient(text, stop_sequence=stop))
    assert (report.rejected, report.included, report.failed) == (1, 0, 0)
    with store._conn() as conn:
        [row] = conn.execute(
            "SELECT * FROM articles WHERE policy_version != 'prefilter'"
        ).fetchall()
    assert (row["status"], row["category"], row["reject_reason"]) == ("rejected", "none", "trivial")
    assert (row["policy_version"], row["classified_by"]) == (
        pipeline.POLICY_VERSION,
        "claude-opus-5-5",
    )
    assert row["attempts"] == 1
    assert (row["headline"], row["summary"], row["substance"], row["topics"]) == (None,) * 4
    # It was judged by the classifier, so the balance tagger still counts it.
    assert [a.id for a, _, _ in store.untagged(NOW.replace(year=2026, month=1), 50)] == [row["id"]]
    assert store.pending(50) == []


def test_duplicate_urls_and_titles_are_skipped(store, raw_articles):
    assert store.add_raw(raw_articles, NOW) == 2
    assert store.add_raw(raw_articles, NOW) == 0


def test_failed_classification_retries_then_gives_up(store, raw_articles):
    for _ in range(3):
        _ingest(store, raw_articles, FakeClient(text="garbage"))
    assert store.stats()["failed"] == 1
    assert store.pending(50) == []


def test_api_serves_feed_with_source_info(store, raw_articles):
    _ingest(store, raw_articles, FakeClient())
    api = TestClient(create_app(store))

    body = api.get("/v1/feed/decisions").json()
    assert len(body["items"]) == 1
    item = body["items"][0]
    assert item["headline"] == "City council adopts 2027 water budget"
    assert item["source"]["name"] == "NPR Politics"
    assert "original_title" not in item  # only the neutral rewrite is exposed

    assert api.get(f"/v1/articles/{item['id']}").status_code == 200
    assert api.get("/v1/feed/good_news").json()["items"] == []
    assert api.get("/v1/feed/celebrity").status_code == 422
    assert api.get("/v1/articles/nope").status_code == 404


def test_story_answers_may_be_reused_briefly_and_errors_not_at_all(store, raw_articles):
    _ingest(store, raw_articles, FakeClient())
    api = TestClient(create_app(store))
    story = api.get("/v1/feed/decisions").json()["items"][0]["id"]
    brief, long = "public, max-age=60", "public, max-age=86400"
    for path, policy in [
        ("/v1/feed/decisions", brief),
        ("/v1/feed/decisions?since=2026-12-01T12:00:00Z&region=us-oh", brief),
        ("/v1/feed/sports/results?leagues=nba", brief),
        (f"/v1/articles/{story}", brief),
        ("/v1/corrections", brief),
        ("/v1/sources", long),  # changes only with a release
    ]:
        answer = api.get(path)
        assert (answer.status_code, answer.headers.get("cache-control")) == (200, policy), path
    for answer in [
        api.get("/v1/articles/nope"),  # 404: the story may appear on the next ingest
        api.get("/v1/feed/celebrity"),  # 422
        api.get("/health"),  # uptime checks must reach the server
        api.post(f"/v1/articles/{story}/reports", json={"reason": "other"}),
    ]:
        assert "cache-control" not in answer.headers, answer.request.url


def test_the_apps_refresh_parameter_changes_nothing(store, raw_articles):
    """A pull to refresh adds `_` with the time, so no cache on the phone has an answer (#109)."""
    _ingest(store, raw_articles, FakeClient())
    api = TestClient(create_app(store))
    for path in ("/v1/feed/decisions?limit=5", "/v1/feed/sports/results?leagues=nba"):
        plain, fresh = api.get(path), api.get(f"{path}&_=1765055000000")
        assert (fresh.status_code, fresh.json()) == (200, plain.json()), path


def test_low_substance_stories_are_hidden(store, raw_articles):
    from tests.fakes import verdict_json

    _ingest(store, raw_articles, FakeClient(verdict_json(substance=2)))
    assert TestClient(create_app(store)).get("/v1/feed/decisions").json()["items"] == []


def test_sports_section_is_served(store, raw_articles):
    from tests.fakes import verdict_json

    _ingest(store, raw_articles, FakeClient(verdict_json(category="sports")))
    api = TestClient(create_app(store))
    assert len(api.get("/v1/feed/sports").json()["items"]) == 1
    assert api.get("/v1/feed/decisions").json()["items"] == []


def test_sports_sources_are_registered():
    from nonews.sources import SOURCES

    sports = [s for s in SOURCES if s.leaning_category == "sports"]
    assert {s.id for s in sports} == {"bbc-sport", "npr-sports"}
