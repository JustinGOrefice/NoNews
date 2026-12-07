"""End-to-end ingest runs with the network and Claude replaced by fakes."""

import json
import sys

import anthropic
import httpx

from nonews import backends, cli, pipeline
from nonews.classify import Classifier
from nonews.sources import SOURCES_BY_ID
from tests.conftest import NOW
from tests.fakes import FakeClient

TWO_SOURCES = (SOURCES_BY_ID["npr-politics"], SOURCES_BY_ID["quanta"])


def _fake_fetch(raw_articles):
    def fetch(source, now):
        if source.id == "quanta":
            raise TimeoutError("feed timed out")
        return raw_articles

    return fetch


def test_one_broken_feed_does_not_stop_the_others(store, raw_articles, monkeypatch):
    monkeypatch.setattr(pipeline, "fetch_source", _fake_fetch(raw_articles))
    report = pipeline.run_ingest(store, Classifier(FakeClient()), sources=TWO_SOURCES)
    assert report.fetched == 2
    assert report.new == 2
    assert report.included == 1
    assert report.source_errors == {"quanta": "TimeoutError: feed timed out"}
    [failing] = store.failing_sources()  # for `nonews sources`, until it next works
    assert (failing["source_id"], failing["last_error"]) == (
        "quanta",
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
    monkeypatch.setattr(
        sys, "argv", ["nonews", "--db", str(tmp_path / "cli.db"), "ingest", "--fetch-only"]
    )
    cli.main()
    report = json.loads(capsys.readouterr().out)
    assert report["new"] == 2
    assert "quanta" in report["source_errors"]


def test_tagger_runs_after_classification(store, raw_articles, monkeypatch):
    from tests.test_tagger import FakeTagger

    monkeypatch.setattr(pipeline, "fetch_source", _fake_fetch(raw_articles))
    tagger = FakeTagger()
    report = pipeline.run_ingest(
        store, Classifier(FakeClient()), sources=TWO_SOURCES, tagger=tagger
    )
    assert report.tagged == len(tagger.seen) == report.included + report.rejected
