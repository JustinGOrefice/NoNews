"""#424: readers' requests decide which local scopes are classified (#116), so local work gets
only a share of the daily budget, and national stories keep the rest."""

from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from nonews import pipeline
from nonews.api import create_app
from nonews.classify import Classifier
from nonews.costs import DEFAULT_LOCAL_SHARE, Usage, local_share
from nonews.fetch import RawArticle
from nonews.sources import SOURCES_BY_ID
from nonews.store import SCOPES
from tests.fakes import FakeClient

NEWS_ONLY = (SOURCES_BY_ID["example-news"],)
ONE_CALL = Usage(input=100, cache_read=3800, output=200)


@pytest.mark.parametrize(
    ("value", "share"),
    [(None, DEFAULT_LOCAL_SHARE), ("", DEFAULT_LOCAL_SHARE), ("0.25", 0.25), ("0", 0), ("1", 1)],
)
def test_the_local_share_setting(monkeypatch, value, share):
    if value is None:
        monkeypatch.delenv("NONEWS_LOCAL_SHARE", raising=False)
    else:
        monkeypatch.setenv("NONEWS_LOCAL_SHARE", value)
    assert local_share() == share


@pytest.mark.parametrize("value", ["half", "-0.1", "1.5", "nan"])
def test_a_bad_local_share_stops_the_ingest(monkeypatch, value):
    monkeypatch.setenv("NONEWS_LOCAL_SHARE", value)
    with pytest.raises(ValueError, match="NONEWS_LOCAL_SHARE"):
        local_share()


def _spend(store, dollars):
    store.add_usage("classify", "claude-opus-5-5", ONE_CALL, dollars, datetime.now(UTC))


def _national_and_local(store, monkeypatch):
    """A national story to fetch, and an Ohio law with a reader in Ohio."""
    now = datetime.now(UTC)
    national = RawArticle("n1", "example-news", "https://example.org/n1", "Farm bill", "", now)
    monkeypatch.setattr(pipeline, "fetch_source", lambda source, when: [national])
    url = "https://legislature.ohio.gov/oh1"
    law = RawArticle("oh1", "oh-legislature", url, "Ohio HB 96: Caps insulin copays", "", now)
    store.add_raw([law], now)
    store.want({"us-oh"}, now)


def _ingest(store, **budget):
    classifier = Classifier(FakeClient(), review=False)
    return pipeline.run_ingest(store, classifier, sources=NEWS_ONLY, **budget)


def _status(store, article_id):
    with store._conn() as conn:
        row = conn.execute("SELECT status FROM articles WHERE id = ?", (article_id,)).fetchone()
    return row["status"]


def _pending(store):
    return {a.id for a in store.pending(50, datetime.now(UTC))}


def test_past_the_local_share_local_articles_wait_and_national_ones_go_on(store, monkeypatch):
    _national_and_local(store, monkeypatch)
    _spend(store, 1.0)  # half of $2 spent: local work's share is used up
    report = _ingest(store, budget=2.0, local_share=0.5)
    assert report.local_over_budget
    assert not report.over_budget
    assert report.included == 1
    assert _status(store, "n1") == "included"
    assert _pending(store) == {"oh1"}  # waiting for tomorrow, not failed


def test_under_the_local_share_both_are_classified(store, monkeypatch):
    _national_and_local(store, monkeypatch)
    _spend(store, 0.99)
    report = _ingest(store, budget=2.0, local_share=0.5)
    assert not report.local_over_budget
    assert report.included == 2
    assert _pending(store) == set()


@pytest.mark.parametrize("budget", [{}, {"budget": None, "local_share": 0.0}])
def test_without_a_budget_there_is_no_share(store, monkeypatch, budget):
    _national_and_local(store, monkeypatch)
    _spend(store, 100.0)
    report = _ingest(store, **budget)
    assert not report.local_over_budget
    assert report.included == 2


def test_a_share_of_one_is_the_whole_budget(store, monkeypatch):
    _national_and_local(store, monkeypatch)
    _spend(store, 1.99)
    report = _ingest(store, budget=2.0, local_share=1.0)
    assert not report.local_over_budget
    assert report.included == 2


def test_over_the_whole_budget_nothing_is_classified(store, monkeypatch):
    _national_and_local(store, monkeypatch)
    _spend(store, 2.0)
    report = _ingest(store, budget=2.0, local_share=0.5)
    assert report.over_budget
    assert report.included == 0
    assert _pending(store) == {"n1", "oh1"}


def test_a_request_for_every_region_cannot_stop_national_stories(store, monkeypatch):
    """The review's case: one anonymous request per region marks every local scope wanted.
    Local work then stops at its share, and national stories still have the rest."""
    api = TestClient(create_app(store))
    for scope in sorted(SCOPES):
        assert api.get("/v1/feed/decisions", params={"region": scope}).status_code == 200
    assert store.wanted_scopes(datetime.now(UTC)) == set(SCOPES)
    _national_and_local(store, monkeypatch)
    _spend(store, 1.5)
    report = _ingest(store, budget=2.0, local_share=0.5)
    assert _status(store, "n1") == "included"
    assert "oh1" in _pending(store)
    assert report.local_over_budget
