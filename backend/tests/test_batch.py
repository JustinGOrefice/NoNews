from nonews import classify, pipeline
from nonews.classify import Classifier
from tests.conftest import NOW
from tests.fakes import FakeBatchClient, review_json, verdict_json


def _classifier(client, **kwargs):
    c = Classifier(client, batch=True, **kwargs)
    c.sleep = lambda _: None
    return c


def test_batch_is_off_by_default():
    assert Classifier(FakeBatchClient()).batch is False


def test_one_batch_classifies_every_article(raw_articles, source):
    client = FakeBatchClient(polls=3)
    out = _classifier(client).classify_batch([(a, source) for a in raw_articles])
    assert set(out) == {a.id for a in raw_articles}
    assert all(v.include for v in out.values())
    [requests] = client.batches
    params = requests[0]["params"]
    assert "fallbacks" not in params  # batches reject it
    assert "betas" not in params
    assert params["system"][0]["cache_control"] == {"type": "ephemeral"}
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


def test_a_batch_that_runs_too_long_is_canceled(raw_articles, source, monkeypatch):
    monkeypatch.setattr(classify, "BATCH_TIMEOUT_S", -1)
    client = FakeBatchClient(polls=None)
    out = _classifier(client).classify_batch([(raw_articles[0], source)])
    assert out == {}
    assert client.canceled == ["b0"]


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
