"""End-to-end ingest runs with the network and Claude replaced by fakes."""

import json
import sys
import time

import anthropic
import httpx

from nonews import backends, cli, pipeline
from nonews.classify import Classifier
from nonews.fetch import RawArticle
from nonews.sources import SOURCES_BY_ID
from tests.conftest import NOW
from tests.fakes import FakeClient, published_at

BROKEN = "federal-register-significant"  # a real one: the command reads the real list
TWO_SOURCES = (SOURCES_BY_ID["example-news"], SOURCES_BY_ID[BROKEN])


def _fake_fetch(raw_articles):
    def fetch(source, now):
        if source.id == BROKEN:
            raise TimeoutError("feed timed out")
        return published_at(now, raw_articles)

    return fetch


def test_one_broken_feed_does_not_stop_the_others(store, raw_articles, monkeypatch):
    monkeypatch.setattr(pipeline, "fetch_source", _fake_fetch(raw_articles))
    report = pipeline.run_ingest(store, Classifier(FakeClient()), sources=TWO_SOURCES)
    assert report.fetched == 2
    assert report.new == 2
    assert report.included == 1
    assert report.source_errors == {BROKEN: "TimeoutError: feed timed out"}
    [failing] = store.failing_sources()  # for `nonews sources`, until it next works
    assert (failing["source_id"], failing["last_error"]) == (
        BROKEN,
        "TimeoutError: feed timed out",
    )


def test_fetch_only_skips_classification(store, raw_articles, monkeypatch):
    monkeypatch.setattr(pipeline, "fetch_source", _fake_fetch(raw_articles))
    report = pipeline.run_ingest(store, None, sources=TWO_SOURCES)
    assert report.new == 2
    assert store.stats() == {"pending": 2}


def test_rate_limit_leaves_articles_for_next_run(store, raw_articles):
    class RateLimitedClient(FakeClient):
        def _create(self, **kwargs):
            request = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
            raise anthropic.RateLimitError(
                "rate limited", response=httpx.Response(429, request=request), body=None
            )

    store.add_raw(raw_articles, NOW)
    report = pipeline.IngestReport()
    pipeline.classify_pending(store, Classifier(RateLimitedClient()), 50, report)
    assert report.included == 0
    assert len(store.pending(50)) == 1  # still pending, not marked failed


def test_cli_fetch_only_prints_report(tmp_path, raw_articles, monkeypatch, capsys):
    monkeypatch.setattr(pipeline, "fetch_source", _fake_fetch(raw_articles))
    monkeypatch.setattr(backends, "make_city_fetcher", lambda: None)  # no live Legistar calls
    monkeypatch.setattr(backends, "make_national_law_fetcher", lambda: None)  # nor parliaments
    monkeypatch.setattr(backends, "make_regulation_fetcher", lambda: None)  # nor gazettes
    monkeypatch.setattr(
        sys, "argv", ["nonews", "--db", str(tmp_path / "cli.db"), "ingest", "--fetch-only"]
    )
    cli.main()
    report = json.loads(capsys.readouterr().out)
    assert report["new"] == 2
    assert BROKEN in report["source_errors"]


def test_tagger_runs_after_classification(store, raw_articles, monkeypatch):
    from tests.test_tagger import FakeTagger

    monkeypatch.setattr(pipeline, "fetch_source", _fake_fetch(raw_articles))
    tagger = FakeTagger()
    report = pipeline.run_ingest(
        store, Classifier(FakeClient()), sources=TWO_SOURCES, tagger=tagger
    )
    assert report.tagged == len(tagger.seen) == report.included + report.rejected


class StopError(Exception):
    pass


def test_after_a_stop_unstarted_calls_are_cancelled_and_running_ones_kept():
    """#174: every call was submitted up front, so a rate limit still let them all run."""
    import threading
    from concurrent.futures import ThreadPoolExecutor

    second_started, stop_seen, started = threading.Event(), threading.Event(), []

    def work(n):
        started.append(n)
        if n == 0:
            second_started.wait(5)
            raise StopError
        if n == 1:
            second_started.set()
        stop_seen.wait(5)  # like a real call, still running when the stop cancels the rest
        return n

    stops = []

    def on_stop(e):
        stops.append(e)
        stop_seen.set()

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(work, n) for n in range(10)]
        results = list(pipeline._until_stopped(futures, (StopError,), on_stop))
    assert len(stops) == 1
    assert 1 in results  # answered after the stop, and paid for: kept
    # A freed worker may pick up one more call before the cancel lands, never all ten.
    assert len(started) <= 3
    assert set(results) <= {1, 2}


def test_a_rate_limit_stops_the_calls_still_queued(store):
    class LimitedClassifier:
        model, workers = "claude-opus-5-5", 1

        def __init__(self):
            self.calls = 0

        def classify(self, article, source):
            self.calls += 1
            if self.calls > 1:
                time.sleep(0.2)  # a real call takes a while; the cancel lands meanwhile
            request = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
            raise anthropic.RateLimitError(
                "rate limited", response=httpx.Response(429, request=request), body=None
            )

    articles = [
        RawArticle(f"a{n}", "example-news", f"https://example.org/a{n}", f"Bill {n}", "", NOW)
        for n in range(8)
    ]
    store.add_raw(articles, NOW)
    classifier = LimitedClassifier()
    report = pipeline.IngestReport()
    pipeline.classify_pending(store, classifier, 50, report)
    assert classifier.calls <= 2  # was 8: each queued call still went out
    assert report.failed == 0
    assert len(store.pending(50)) == 8


def test_a_rate_limited_tagger_stops_the_calls_still_queued(store):
    from tests.test_tagger import FakeTagger, save, verdict

    class OneAtATime(FakeTagger):
        workers = 1

        def tag(self, article, source, section):
            if self.seen:
                time.sleep(0.2)  # a real call takes a while; the cancel lands meanwhile
            return super().tag(article, source, section)

    ids = [f"d{n}" for n in range(6)]
    for aid in ids:
        save(store, aid, verdict(), tagged=False)
    tagger = OneAtATime(limited=set(ids))
    report = pipeline.IngestReport()
    pipeline.tag_pending(store, tagger, NOW, report)
    assert len(tagger.seen) <= 2  # was 6
    assert report.tagged == 0
