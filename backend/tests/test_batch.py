from dataclasses import replace
from datetime import timedelta

import anthropic
import httpx
import pytest

from nonews import classify, pipeline
from nonews.classify import REJECT_STOPS, Classifier, Rejection
from nonews.costs import Meter
from tests.conftest import NOW
from tests.fakes import FakeBatchClient, review_json, stopped_json, verdict_json


def _classifier(client, **kwargs):
    c = Classifier(client, batch=True, **kwargs)
    c.sleep = lambda _: None
    return c


def test_one_batch_classifies_every_article(raw_articles, source):
    client = FakeBatchClient(polls=3)
    out = _classifier(client).classify_batch([(a, source) for a in raw_articles])
    assert set(out) == {a.id for a in raw_articles}
    assert all(v.include for v in out.values())
    [requests] = client.batches
    params = requests[0]["params"]
    assert "fallbacks" not in params  # batches reject it
    assert "betas" not in params
    assert params["system"][0]["cache_control"] == {"type": "ephemeral", "ttl": "1h"}
    assert client.retrieves == 3
    assert client.requests == []  # no single calls


def test_refusals_are_retried_with_fallbacks(raw_articles, source):
    a = raw_articles[0]
    client = FakeBatchClient(answers=[{a.id: ("succeeded", "refusal", "")}])
    out = _classifier(client).classify_batch([(a, source)])
    assert out[a.id].include
    assert client.requests[0]["fallbacks"] == "default"


def test_errored_is_a_failure_and_canceled_stays_pending(raw_articles, source):
    a, b = raw_articles
    client = FakeBatchClient(answers=[{a.id: ("errored",), b.id: ("canceled",)}])
    out = _classifier(client).classify_batch([(a, source), (b, source)])
    assert out == {a.id: None}


def test_included_stories_are_reviewed_in_a_second_batch(raw_articles, source):
    a, b = raw_articles
    rejected = verdict_json(include=False, category="none", reject_reason="trivial")
    fixed = review_json([1], why_it_matters="Water rates rise 4%.")
    client = FakeBatchClient(
        answers=[
            {b.id: ("succeeded", "end_turn", rejected)},
            {a.id: ("succeeded", "end_turn", fixed)},
        ]
    )
    out = _classifier(client, review=True).classify_batch([(a, source), (b, source)])
    assert [r["custom_id"] for r in client.batches[1]] == [a.id]
    assert "Plain effect" in client.batches[1][0]["params"]["system"][0]["text"]
    assert out[a.id].why_it_matters == "Water rates rise 4%."
    assert not out[b.id].include


def test_a_batch_answer_ends_at_its_reject_reason(raw_articles, source):
    a, b = raw_articles
    text, stop = stopped_json("trivial")
    client = FakeBatchClient(answers=[{b.id: ("succeeded", "stop_sequence", text, stop)}])
    out = _classifier(client, review=True).classify_batch([(a, source), (b, source)])
    assert client.batches[0][0]["params"]["stop_sequences"] == REJECT_STOPS
    assert isinstance(out[b.id], Rejection)
    assert out[b.id].reject_reason == "trivial"
    assert [r["custom_id"] for r in client.batches[1]] == [a.id]  # only the included story
    assert "stop_sequences" not in client.batches[1][0]["params"]  # the review runs whole
    assert client.requests == []  # no single calls


def test_a_batch_answer_stopped_outside_its_decision_is_asked_again_whole(raw_articles, source):
    a = raw_articles[0]
    cut = ("succeeded", "stop_sequence", verdict_json()[:120], '"trivial"')
    client = FakeBatchClient(answers=[{a.id: cut}])
    out = _classifier(client).classify_batch([(a, source)])
    assert out[a.id].include
    [single] = client.requests
    assert "stop_sequences" not in single


def test_pipeline_uses_the_batch_and_leaves_unprocessed_articles_pending(
    store, raw_articles, source
):
    store.add_raw(raw_articles, NOW)
    pending = [a for a in store.pending(50) if not pipeline.prefilter_reason(a.title)]
    [kept] = pending
    client = FakeBatchClient(answers=[{kept.id: ("canceled",)}])
    report = pipeline.IngestReport()
    pipeline.classify_pending(store, _classifier(client), 50, report)
    assert len(client.batches) == 1
    assert (report.included, report.failed) == (0, 0)
    assert [a.id for a in store.pending(50)] == [kept.id]
    pipeline.classify_pending(store, _classifier(FakeBatchClient()), 50, report)
    assert report.included == 1
    assert store.pending(50) == []


class RestartedError(Exception):
    """The worker stopping mid-wait, as in a deploy."""


def _stopped_while_waiting(client, **kwargs):
    c = _classifier(client, **kwargs)

    def stop(_):
        raise RestartedError

    c.sleep = stop
    return c


def _two_pending(store, raw_articles):
    """The classifiable fixture article, and a newer one fetched after the batch went out."""
    store.add_raw(raw_articles, NOW)
    [kept] = [a for a in store.pending(50) if not pipeline.prefilter_reason(a.title)]
    return kept, _newer(kept, "later", "County opens a second recycling center")


def _newer(article, aid, title):
    return replace(
        article,
        id=aid,
        url=f"https://example.org/{aid}",
        title=title,
        published_at=article.published_at + timedelta(hours=1),
    )


def test_a_restart_while_classifying_collects_the_saved_batch(store, raw_articles):
    kept, later = _two_pending(store, raw_articles)
    client = FakeBatchClient(polls=2)  # the API outlives the worker
    with pytest.raises(RestartedError):
        pipeline.classify_pending(
            store, _stopped_while_waiting(client), 50, pipeline.IngestReport()
        )
    [saved] = store.saved_batches("classify")
    assert (saved.id, saved.custom_ids) == ("b0", [kept.id])

    store.add_raw([later], NOW)  # newer, and pending() would list it first
    assert [a.id for a in store.pending(1)] == [kept.id]  # the paid-for article comes first
    report = pipeline.IngestReport()
    pipeline.classify_pending(store, _classifier(client), 50, report)
    # The saved batch is collected; only the new article goes in a new one.
    assert [[r["custom_id"] for r in b] for b in client.batches] == [[kept.id], ["later"]]
    assert report.included == 2
    assert store.pending(50) == []
    assert store.saved_batches("classify") == []


def test_a_restart_while_reviewing_pays_for_nothing_twice(store, raw_articles):
    kept, later = _two_pending(store, raw_articles)
    refused = _newer(kept, "refused", "State adopts new rules for school buses")
    store.add_raw([later, refused], NOW)
    rejected = verdict_json(include=False, category="none", reject_reason="trivial")
    fixed = review_json([1], why_it_matters="Water rates rise 4%.")
    client = FakeBatchClient(
        answers=[
            {
                later.id: ("succeeded", "end_turn", rejected),
                refused.id: ("succeeded", "refusal", ""),
            },
            {kept.id: ("succeeded", "end_turn", fixed)},
        ],
        polls=2,
        texts=[verdict_json(), review_json()],  # the refusal's single classify and review calls
    )
    meter = Meter(store)
    first = _classifier(client, review=True, meter=meter)

    def stop_in_review(_):
        if len(client.batches) == 2:  # the review batch is out
            raise RestartedError

    first.sleep = stop_in_review
    with pytest.raises(RestartedError):
        pipeline.classify_pending(store, first, 50, pipeline.IngestReport())
    # Stored before the review wait: the rejection and the refusal's single-call verdict.
    assert [a.id for a in store.pending(50)] == [kept.id]
    assert store.get(refused.id)["headline"]
    assert len(client.requests) == 2
    assert [b.collected for b in store.saved_batches("classify")] == [True]
    assert [b.collected for b in store.saved_batches("review")] == [False]
    with store._conn() as conn:
        costed = conn.execute("SELECT count(*) FROM api_usage").fetchone()[0]

    pipeline.classify_pending(
        store, _classifier(client, review=True, meter=meter), 50, pipeline.IngestReport()
    )
    assert len(client.batches) == 2  # no batch sent again
    assert len(client.requests) == 2  # nor the refusal's single calls
    assert store.get(kept.id)["why_it_matters"] == "Water rates rise 4%."
    with store._conn() as conn:
        rows = conn.execute("SELECT task FROM api_usage WHERE id > ?", (costed,)).fetchall()
    assert [r["task"] for r in rows] == ["review"]  # only the review batch was costed now
    assert store.saved_batches("review") == []


def test_a_restart_while_storing_verdicts_collects_the_batch_again(store, raw_articles):
    _kept, later = _two_pending(store, raw_articles)
    store.add_raw([later], NOW)
    client = FakeBatchClient()
    save = store.save_verdict
    saved = []

    def save_one_then_stop(*args, **kwargs):
        if saved:
            raise RestartedError
        saved.append(args[0])
        save(*args, **kwargs)

    store.save_verdict = save_one_then_stop
    with pytest.raises(RestartedError):
        pipeline.classify_pending(store, _classifier(client), 50, pipeline.IngestReport())
    assert len(store.pending(50)) == 1
    assert [b.id for b in store.saved_batches("classify")] == ["b0"]  # kept until all stored

    del store.save_verdict
    report = pipeline.IngestReport()
    pipeline.classify_pending(store, _classifier(client), 50, report)
    assert report.included == 1
    assert len(client.batches) == 1
    assert store.pending(50) == []
    assert store.saved_batches("classify") == []


def test_a_saved_batch_that_is_gone_is_sent_again_next_run(store, raw_articles):
    _two_pending(store, raw_articles)
    client = FakeBatchClient(polls=2)
    with pytest.raises(RestartedError):
        pipeline.classify_pending(
            store, _stopped_while_waiting(client), 50, pipeline.IngestReport()
        )
    client.gone.add("b0")
    report = pipeline.IngestReport()
    pipeline.classify_pending(store, _classifier(client), 50, report)
    assert (report.included, report.failed) == (0, 0)  # left pending, not failed
    assert store.saved_batches("classify") == []
    pipeline.classify_pending(store, _classifier(client), 50, report)
    assert report.included == 1
    assert len(client.batches) == 2


def test_a_batch_that_runs_too_long_is_canceled_and_keeps_what_finished(
    store, raw_articles, monkeypatch
):
    monkeypatch.setattr(classify, "BATCH_TIMEOUT_S", -1)
    kept, later = _two_pending(store, raw_articles)
    store.add_raw([later], NOW)
    client = FakeBatchClient(answers=[{later.id: ("canceled",)}], polls=None, cancel_ends=True)
    report = pipeline.IngestReport()
    pipeline.classify_pending(store, _classifier(client, meter=Meter(store)), 50, report)
    assert client.canceled == ["b0"]
    assert report.included == 1  # finished before the cancel: paid for, so used
    assert store.get(kept.id)["headline"]
    assert [a.id for a in store.pending(50)] == [later.id]  # didn't run: stays pending
    with store._conn() as conn:
        rows = conn.execute("SELECT task FROM api_usage").fetchall()
    assert [r["task"] for r in rows] == ["classify"]  # the finished request is costed
    assert store.saved_batches("classify") == []


def test_a_cancellation_that_hangs_does_not_block_ingest(raw_articles, source, monkeypatch):
    monkeypatch.setattr(classify, "BATCH_TIMEOUT_S", -1)
    monkeypatch.setattr(classify, "CANCEL_POLLS", 3)
    client = FakeBatchClient(polls=None)  # never ends, even canceled
    out = _classifier(client).classify_batch([(raw_articles[0], source)])
    assert out == {}
    assert client.canceled == ["b0"]
    assert client.retrieves == 1 + 4  # the first look, the cancel's poll, then 3 more


def test_a_restart_while_canceling_collects_the_batch(store, raw_articles, monkeypatch):
    monkeypatch.setattr(classify, "BATCH_TIMEOUT_S", -1)
    _two_pending(store, raw_articles)
    client = FakeBatchClient(polls=None, cancel_ends=True)
    with pytest.raises(RestartedError):
        pipeline.classify_pending(
            store, _stopped_while_waiting(client), 50, pipeline.IngestReport()
        )
    assert [b.id for b in store.saved_batches("classify")] == ["b0"]  # still saved
    report = pipeline.IngestReport()
    pipeline.classify_pending(store, _classifier(client), 50, report)
    assert report.included == 1
    assert len(client.batches) == 1  # not sent again
    assert store.pending(50) == []


def test_a_failed_cancel_still_reads_the_batch_once_it_ends(raw_articles, source, monkeypatch):
    monkeypatch.setattr(classify, "BATCH_TIMEOUT_S", -1)
    client = FakeBatchClient(polls=3)
    request = httpx.Request("POST", "https://api.anthropic.com/v1/messages/batches/b0/cancel")

    def cancel(_):  # the batch was already ending
        raise anthropic.APIStatusError(
            "conflict", response=httpx.Response(409, request=request), body=None
        )

    client.messages.batches.cancel = cancel
    out = _classifier(client).classify_batch([(raw_articles[0], source)])
    assert out[raw_articles[0].id].include


def test_a_revision_fetched_while_the_batch_is_awaited_isnt_judged_from_the_old_text(
    store, raw_articles
):
    """#110: fetching carries on while a batch is awaited. A verdict for text the source has
    since revised isn't stored; the article is classified from the new text next run."""
    a, b = _two_pending(store, raw_articles)
    store.add_raw([b], NOW)
    classifier = _classifier(FakeBatchClient(polls=2))
    revised = replace(a, title="Council adopts water budget after recount")

    def fetch_meanwhile(_):
        store.apply_source_updates([revised], NOW)

    classifier.sleep = fetch_meanwhile
    report = pipeline.IngestReport()
    pipeline.classify_pending(store, classifier, 50, report)
    assert (report.included, report.revised_meanwhile) == (1, 1)  # b stored, a held back
    assert [p.title for p in store.pending(50)] == [revised.title]

    again = pipeline.IngestReport()
    pipeline.classify_pending(store, _classifier(FakeBatchClient()), 50, again)
    assert (again.included, again.revised_meanwhile) == (1, 0)
    assert store.pending(50) == []


def test_a_short_rejection_of_text_revised_while_the_batch_is_awaited_isnt_stored(
    store, raw_articles
):
    """The same holds for an answer that ended at its reject reason (classify.Rejection)."""
    a, b = _two_pending(store, raw_articles)
    store.add_raw([b], NOW)
    text, stop = stopped_json("trivial")
    answers = [{a.id: ("succeeded", "stop_sequence", text, stop)}]
    classifier = _classifier(FakeBatchClient(answers=answers, polls=2))
    revised = replace(a, title="Council adopts water budget after recount")

    def fetch_meanwhile(_):
        store.apply_source_updates([revised], NOW)

    classifier.sleep = fetch_meanwhile
    report = pipeline.IngestReport()
    pipeline.classify_pending(store, classifier, 50, report)
    assert (report.rejected, report.included, report.revised_meanwhile) == (0, 1, 1)
    assert [p.title for p in store.pending(50)] == [revised.title]


def _revised_after_a_restart(store, raw_articles, client, **kwargs):
    """A batch goes out, the worker stops, and a fetch takes in a revision of the article."""
    kept, _ = _two_pending(store, raw_articles)
    with pytest.raises(RestartedError):
        pipeline.classify_pending(
            store, _stopped_while_waiting(client, **kwargs), 50, pipeline.IngestReport()
        )
    revised = replace(kept, title="Council adopts water budget after recount")
    assert store.apply_source_updates([revised], NOW) == 1
    return revised


def test_a_saved_answer_isnt_used_for_an_article_revised_since(store, raw_articles):
    client = FakeBatchClient(polls=2)
    revised = _revised_after_a_restart(store, raw_articles, client)
    report = pipeline.IngestReport()
    pipeline.classify_pending(store, _classifier(client), 50, report)
    # Asked again, from the new text; the old batch is still read once, for its cost.
    assert [[r["custom_id"] for r in b] for b in client.batches] == [[revised.id], [revised.id]]
    assert revised.title in client.batches[1][0]["params"]["messages"][0]["content"]
    assert (report.included, report.revised_meanwhile) == (1, 0)
    assert store.pending(50) == []
    assert store.saved_batches("classify") == []


def test_a_revised_article_is_reviewed_again_too(store, raw_articles):
    """Stopped while its review was awaited: neither saved answer is for the new text."""
    kept, _ = _two_pending(store, raw_articles)
    client = FakeBatchClient(polls=2)
    first = _classifier(client, review=True)

    def stop_in_review(_):
        if len(client.batches) == 2:  # the review batch is out
            raise RestartedError

    first.sleep = stop_in_review
    with pytest.raises(RestartedError):
        pipeline.classify_pending(store, first, 50, pipeline.IngestReport())
    revised = replace(kept, title="Council adopts water budget after recount")
    store.apply_source_updates([revised], NOW)

    report = pipeline.IngestReport()
    pipeline.classify_pending(store, _classifier(client, review=True), 50, report)
    assert len(client.batches) == 4  # classify and review, both asked again
    for batch in client.batches[2:]:
        assert revised.title in batch[0]["params"]["messages"][0]["content"]
    assert report.included == 1
    assert store.saved_batches("classify") == store.saved_batches("review") == []


def test_a_batch_saved_before_fingerprints_is_used_as_it_is(store, raw_articles):
    client = FakeBatchClient(polls=2)
    _two_pending(store, raw_articles)
    with pytest.raises(RestartedError):
        pipeline.classify_pending(
            store, _stopped_while_waiting(client), 50, pipeline.IngestReport()
        )
    with store._conn() as conn:
        conn.execute("UPDATE batches SET sent = NULL")
    report = pipeline.IngestReport()
    pipeline.classify_pending(store, _classifier(client), 50, report)
    assert len(client.batches) == 1
    assert report.included == 1


def test_a_database_from_before_fingerprints_gains_the_column(tmp_path):
    import sqlite3
    from contextlib import closing

    from nonews.store import Store

    path = tmp_path / "old.db"
    with closing(sqlite3.connect(path)) as conn:
        conn.execute(
            "CREATE TABLE batches (id TEXT PRIMARY KEY, task TEXT NOT NULL, custom_ids TEXT "
            "NOT NULL, submitted_at TEXT NOT NULL, collected INTEGER NOT NULL DEFAULT 0)"
        )
        conn.execute(
            "INSERT INTO batches VALUES ('b0', 'classify', '[\"a\"]', ?, 0)", (NOW.isoformat(),)
        )
        conn.commit()
    [saved] = Store(path).saved_batches("classify")
    assert (saved.custom_ids, saved.sent) == (["a"], {})


# --- a failed poll or a broken results stream (#162) ---------------------------------------


class FlakyBatchClient(FakeBatchClient):
    """The first `failing_polls` retrieves raise a connection error; the first
    `broken_reads` results streams break after one result."""

    def __init__(self, failing_polls=0, broken_reads=0, **kwargs):
        super().__init__(**kwargs)
        self.failing_polls, self.broken_reads = failing_polls, broken_reads

    def _retrieve(self, batch_id):
        if self.failing_polls:
            self.failing_polls -= 1
            url = f"https://api.anthropic.com/v1/messages/batches/{batch_id}"
            raise anthropic.APIConnectionError(request=httpx.Request("GET", url))
        return super()._retrieve(batch_id)

    def _results(self, batch_id):
        results = super()._results(batch_id)
        if self.broken_reads:
            self.broken_reads -= 1
            yield next(results)
            raise httpx.RemoteProtocolError("peer closed connection")
        yield from results


def _usage_rows(store):
    with store._conn() as conn:
        return conn.execute("SELECT count(*) FROM api_usage").fetchone()[0]


def test_a_failed_poll_is_tried_again(store, raw_articles):
    """#162: one connection error while polling used to end the whole ingest."""
    _two_pending(store, raw_articles)
    client = FlakyBatchClient(failing_polls=1, polls=2)
    report = pipeline.IngestReport()
    pipeline.classify_pending(store, _classifier(client), 50, report)
    assert report.included == 1
    assert store.saved_batches("classify") == []


def test_polls_that_keep_failing_leave_the_batch_for_the_next_run(store, raw_articles):
    kept, _ = _two_pending(store, raw_articles)
    client = FlakyBatchClient(failing_polls=classify.POLL_FAILURES)
    report = pipeline.IngestReport()
    pipeline.classify_pending(store, _classifier(client), 50, report)  # doesn't raise
    assert (report.included, report.failed, report.classifier_error) == (0, 0, None)
    assert [b.id for b in store.saved_batches("classify")] == ["b0"]  # still saved
    assert [a.id for a in store.pending(50)] == [kept.id]

    pipeline.classify_pending(store, _classifier(client), 50, report)
    assert report.included == 1
    assert len(client.batches) == 1  # collected, not sent again
    assert store.saved_batches("classify") == []


def test_a_broken_results_stream_records_the_batch_cost_once(store, source):
    """#162: the results read before the break were priced, then priced again next run."""
    from nonews.fetch import RawArticle

    articles = [
        RawArticle(f"a{n}", source.id, f"https://example.org/a{n}", f"Council vote {n}", "", NOW)
        for n in range(3)
    ]
    store.add_raw(articles, NOW)
    client = FlakyBatchClient(broken_reads=1)
    meter = Meter(store)
    report = pipeline.IngestReport()
    pipeline.classify_pending(store, _classifier(client, review=False, meter=meter), 50, report)
    assert report.included == 0
    assert _usage_rows(store) == 0  # nothing priced from a partial read
    assert [b.id for b in store.saved_batches("classify")] == ["b0"]

    pipeline.classify_pending(store, _classifier(client, review=False, meter=meter), 50, report)
    assert report.included == 3
    assert _usage_rows(store) == 3  # one per request, once
    assert len(client.batches) == 1
