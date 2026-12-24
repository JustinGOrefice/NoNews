from dataclasses import replace
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from nonews import pipeline
from nonews.api import create_app
from nonews.classify import Classifier
from nonews.fetch import RawArticle
from nonews.sources import HELD_SOURCE_IDS, SOURCES_BY_ID, us_local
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


def _copy(article, aid, source_id=None, when=NOW):
    url = f"https://example.org/{aid}"
    return RawArticle(aid, source_id or article.source_id, url, article.title, "", when)


def test_a_syndicated_headline_counts_only_within_a_week(store, raw_articles):
    """#161: any stored headline, of any age, used to block a new article with the same title."""
    first = raw_articles[0]
    assert store.add_raw([first], NOW) == 1
    assert (
        store.add_raw([_copy(first, "syndicated", "example-herald", NOW + timedelta(days=3))], NOW)
        == 0
    )
    assert store.add_raw([_copy(first, "a-year-on", when=NOW + timedelta(days=365))], NOW) == 1
    assert store.add_raw([_copy(first, "a-year-before", when=NOW - timedelta(days=365))], NOW) == 1


def test_an_undated_copy_matches_the_headline_at_any_age(store, raw_articles):
    """#161 review: an undated entry's date is the fetch time, so a copy still in its feed
    more than a week after the original would fall outside the window."""
    first = raw_articles[0]
    assert store.add_raw([first], NOW) == 1
    later = NOW + timedelta(days=8)
    undated = replace(_copy(first, "undated", "example-herald", later), dated=False)
    assert store.add_raw([undated], later) == 0


def test_laws_are_matched_on_their_id_not_their_title(store):
    def law(aid, when):
        title = "Texas HB 1: General Appropriations Bill"
        url = f"https://capitol.texas.gov/{aid}"
        return RawArticle(aid, "tx-legislature", url, title, "", when)

    assert store.add_raw([law("tx-2025-hb1", NOW)], NOW) == 1
    assert store.add_raw([law("tx-2027-hb1", NOW + timedelta(days=2))], NOW) == 1  # next session
    assert store.add_raw([law("tx-2027-hb1", NOW + timedelta(days=2))], NOW) == 0  # same id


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
    assert item["source"]["name"] == "Example News"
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


def test_sources_lists_every_active_source_and_who_sees_it(store):
    """The app's About tab says stories come only from this list (#381)."""
    listed = {s["id"]: s for s in TestClient(create_app(store)).get("/v1/sources").json()}
    assert set(listed) == set(SOURCES_BY_ID)  # and not ESPN, which is retired
    # Cities that get nothing for now (#283) are listed but not offered in the city picker.
    assert {i for i, s in listed.items() if not s["offered"]} == HELD_SOURCE_IDS
    assert listed["ca-parliament"] == {
        "id": "ca-parliament",
        "name": "Parliament of Canada",
        "kind": "primary",
        "homepage": "https://www.parl.ca/legisinfo/en/bills",
        "scope": "ca",
        "league": None,
        "postseason": False,
        "outlet": "Parliament of Canada",
        "licence": None,
        "offered": True,
    }
    everyones = listed["federal-register-significant"]
    assert (everyones["scope"], everyones["league"]) == (None, None)
    assert listed["results-premier-league"]["league"] == "premier-league"
    # The app (lib/sources.ts) tells legislatures and councils from other local sources by id.
    local = {s["id"].rsplit("-", 1)[1] for s in listed.values() if us_local(s["scope"])}
    assert local == {"legislature", "council"}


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


@pytest.mark.parametrize(
    ("category", "scores", "shown"),  # scores: substance, sensationalism
    [
        ("decisions", (3, 4), True),  # a bill became law behind a loud headline (#337)
        ("decisions", (2, 1), False),
        ("good_news", (3, 2), True),
        ("good_news", (3, 3), False),
        ("deep_dives", (2, 1), False),
        ("sports", (2, 2), True),  # a transfer, a first-round win (#336)
        ("sports", (1, 1), False),
        ("sports", (2, 3), False),
    ],
)
def test_each_section_has_its_own_bar(store, raw_articles, category, scores, shown):
    from tests.fakes import verdict_json

    answer = verdict_json(category=category, substance=scores[0], sensationalism=scores[1])
    _ingest(store, raw_articles, FakeClient(answer))
    items = TestClient(create_app(store)).get(f"/v1/feed/{category}").json()["items"]
    assert bool(items) == shown


def test_sports_section_is_served(store, raw_articles):
    from tests.fakes import verdict_json

    _ingest(store, raw_articles, FakeClient(verdict_json(category="sports")))
    api = TestClient(create_app(store))
    assert len(api.get("/v1/feed/sports").json()["items"]) == 1
    assert api.get("/v1/feed/decisions").json()["items"] == []
