"""Local items are classified only while a reader asks for their region (#116, #227). What's
noted is the scope and the day: nothing about the reader."""

import sqlite3
import threading
from contextlib import closing
from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient

from nonews import pipeline
from nonews.api import WantedScopes, create_app
from nonews.classify import SavedBatch, Verdict
from nonews.fetch import RawArticle
from nonews.store import BACKLOG, WANTED_FOR, local_scopes
from tests.conftest import NOW
from tests.fakes import verdict_json


def add(store, aid, source_id, when=NOW):
    store.add_raw([RawArticle(aid, source_id, f"https://example.org/{aid}", aid, "", when)], when)


def pending_ids(store, limit=50, now=NOW):
    return [a.id for a in store.pending(limit, now)]


def test_local_scopes_are_what_a_reader_in_the_region_reads():
    assert local_scopes("us-oh-columbus") == {"us-oh", "us-oh-columbus"}
    assert local_scopes("us-oh") == {"us-oh"}
    # The nation and countries without their own sources yet unlock nothing; nor does nonsense.
    for region in ("us", "in", "nz", "zz-qq", None):
        assert local_scopes(region) == set()
    # Countries with their own national sources (#218) unlock them.
    for country in ("gb", "ca", "au", "ie"):
        assert local_scopes(country) == {country}


def test_a_wanted_scope_lasts_its_window_and_then_is_forgotten(store):
    store.want({"us-oh", "not-a-scope"}, NOW)
    assert store.wanted_scopes(NOW) == {"us-oh"}  # only real scopes are kept
    assert store.wanted_scopes(NOW + WANTED_FOR) == {"us-oh"}
    assert store.wanted_scopes(NOW + WANTED_FOR + timedelta(days=1)) == set()
    # A later note clears days past the window from the table, not only from the answer.
    store.want({"us-tx"}, NOW + WANTED_FOR + timedelta(days=1))
    with closing(sqlite3.connect(store.path)) as conn:
        assert conn.execute("SELECT scope, day FROM wanted_scopes").fetchall() == [
            ("us-tx", (NOW + WANTED_FOR + timedelta(days=1)).date().isoformat())
        ]


def test_the_table_holds_only_a_scope_and_a_day(store):
    with closing(sqlite3.connect(store.path)) as conn:
        columns = [r[1] for r in conn.execute("PRAGMA table_info(wanted_scopes)")]
    assert columns == ["scope", "day"]


def test_a_law_no_one_reads_waits_and_takes_no_place(store):
    add(store, "national", "example-news", NOW - timedelta(hours=1))
    add(store, "ohio-law", "oh-legislature")  # newer, so it would come first
    assert pending_ids(store, limit=1) == ["national"]
    assert pending_ids(store) == ["national"]

    store.want({"us-oh"}, NOW)
    assert pending_ids(store) == ["national", "ohio-law"]  # national first (#424)
    assert pending_ids(store, limit=1) == ["national"]
    # Past the local share of the daily budget, the wanted law waits again.
    assert [a.id for a in store.pending(50, NOW, local=False)] == ["national"]


def test_a_city_reader_also_wants_their_state(store):
    add(store, "ohio-law", "oh-legislature")
    add(store, "columbus", "columbus-council")
    add(store, "texas-law", "tx-legislature")
    store.want(local_scopes("us-oh-columbus"), NOW)
    assert set(pending_ids(store)) == {"ohio-law", "columbus"}


def test_a_new_reader_gets_only_the_backlog_window(store):
    add(store, "recent", "oh-legislature", NOW - BACKLOG + timedelta(days=1))
    add(store, "old", "oh-legislature", NOW - BACKLOG - timedelta(days=1))
    store.want({"us-oh"}, NOW)
    assert pending_ids(store) == ["recent"]  # "old" stays pending, unclassified


def test_an_article_in_a_paid_batch_is_always_pending(store):
    """A batch's answers are already paid for: their articles must be there to collect them."""
    add(store, "ohio-law", "oh-legislature")
    store.save_batch(SavedBatch("batch-1", "classify", ["ohio-law"], NOW))
    assert pending_ids(store) == ["ohio-law"]


def test_a_published_local_story_the_source_revised_is_always_reclassified(store):
    """Until it is, it's out of the feed and its page says "updating": no reader or age
    condition may hold it back."""
    then = NOW - BACKLOG - timedelta(days=10)
    add(store, "ohio-law", "oh-legislature", then)
    store.save_verdict("ohio-law", Verdict.model_validate_json(verdict_json()), "v1", "fake")
    revised = RawArticle(
        "ohio-law", "oh-legislature", "https://example.org/ohio-law", "Revised", "", then
    )
    assert store.apply_source_updates([revised], NOW) == 1
    assert store.wanted_scopes(NOW) == set()  # no Ohio reader, and the law is long past BACKLOG
    assert pending_ids(store) == ["ohio-law"]


class Classifier:
    model = "fake"
    workers = 1

    def __init__(self):
        self.seen = []

    def classify(self, article, source):
        self.seen.append(article.id)


class Screen:
    def __init__(self):
        self.seen = []

    def significant(self, article):
        self.seen.append(article.id)
        return True


def test_ingest_neither_screens_nor_classifies_an_unread_law(store):
    add(store, "ohio-law", "oh-legislature")
    classifier, screen = Classifier(), Screen()
    report = pipeline.IngestReport()
    pipeline.classify_pending(store, classifier, 50, report, screen)  # type: ignore[arg-type]
    assert (classifier.seen, screen.seen) == ([], [])
    assert store.stats() == {"pending": 1}
    with closing(sqlite3.connect(store.path)) as conn:
        assert conn.execute("SELECT attempts FROM articles").fetchone() == (0,)


def test_the_feed_notes_the_reader_s_scopes_once_a_day(store, monkeypatch):
    calls = []
    real_want = store.want
    monkeypatch.setattr(
        store, "want", lambda scopes, now: (calls.append(scopes), real_want(scopes, now))
    )
    api = TestClient(create_app(store))
    for params in ({}, {"region": "us"}, {"region": "in"}):
        assert api.get("/v1/feed/decisions", params=params).status_code == 200
    assert calls == []  # no local scope asked for: nothing noted

    for _ in range(3):
        assert api.get("/v1/feed/decisions", params={"region": "us-oh-columbus"}).status_code == 200
    assert calls == [{"us-oh", "us-oh-columbus"}]  # once, not per request
    assert api.get("/v1/feed/sports", params={"region": "us-oh"}).status_code == 200
    assert len(calls) == 1  # Ohio was already noted today
    assert store.wanted_scopes(datetime.now(UTC)) == {"us-oh", "us-oh-columbus"}


def test_the_feed_is_served_when_noting_fails(store, monkeypatch):
    def locked(scopes, now):
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(store, "want", locked)
    api = TestClient(create_app(store))
    assert api.get("/v1/feed/decisions", params={"region": "us-oh"}).status_code == 200


class SlowStore:
    """A store whose write waits until released, as when ingest holds the database."""

    def __init__(self, fail=False):
        self.calls, self.fail = [], fail
        self.started, self.release = threading.Event(), threading.Event()

    def want(self, scopes, now):
        self.calls.append(scopes)
        self.started.set()
        assert self.release.wait(5)
        if self.fail:
            raise sqlite3.OperationalError("database is locked")


def test_a_slow_write_holds_up_no_other_feed_request():
    store = SlowStore()
    wanted = WantedScopes(store)  # type: ignore[arg-type]
    first = threading.Thread(target=wanted.note, args=("us-oh", NOW))
    first.start()
    assert store.started.wait(5)
    # While that write waits: a national reader and another Ohio reader go straight through.
    others = [
        threading.Thread(target=wanted.note, args=(region, NOW)) for region in ("us", "us-oh")
    ]
    for t in others:
        t.start()
        t.join(1)
        assert not t.is_alive()
    store.release.set()
    first.join(5)
    assert store.calls == [{"us-oh"}]


def test_a_failed_write_is_tried_again_by_the_next_request():
    store = SlowStore(fail=True)
    store.release.set()
    wanted = WantedScopes(store)  # type: ignore[arg-type]
    wanted.note("us-oh", NOW)
    wanted.note("us-oh", NOW)
    assert store.calls == [{"us-oh"}, {"us-oh"}]
