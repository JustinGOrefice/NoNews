"""Warming the prompt cache with one single call before a batch (#114). Off by default."""

from datetime import UTC, datetime, timedelta

import anthropic
import httpx
import pytest

from nonews import classify, pipeline
from nonews.classify import REJECT_STOPS, Classifier, ClassifierUnavailable, Rejection
from nonews.costs import Meter, Usage
from nonews.fetch import RawArticle
from tests.conftest import NOW
from tests.fakes import FakeBatchClient, review_json, stopped_json, verdict_json


def _articles(source, n=3):
    return [
        RawArticle(f"a{i}", source.id, f"https://example.org/a{i}", f"Council vote {i}", "", NOW)
        for i in range(n)
    ]


def _classifier(client, store=None, **kwargs):
    meter = Meter(store) if store is not None else None
    c = Classifier(client, batch=True, warm=True, meter=meter, **kwargs)
    c.sleep = lambda _: None
    return c


def _called(store, task, minutes_ago):
    """Record a call of the task as made this long ago."""
    at = datetime.now(UTC) - timedelta(minutes=minutes_ago)
    store.add_usage(task, "claude-opus-5-5", Usage(), 0.0, at)


def _usage(store):
    with store._conn() as conn:
        rows = conn.execute("SELECT task, batch FROM api_usage ORDER BY id").fetchall()
    return [(r["task"], r["batch"]) for r in rows]


def _batched(client):
    return [[r["custom_id"] for r in b] for b in client.batches]


def _error(cls, status):
    request = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
    return cls("no", response=httpx.Response(status, request=request), body=None)


class FailsFirst(FakeBatchClient):
    """The first single call raises `error`; later ones answer."""

    def __init__(self, error, **kwargs):
        super().__init__(**kwargs)
        self.error = error

    def _create(self, **kwargs):
        if not self.requests:
            self.requests.append(kwargs)
            raise self.error
        return super()._create(**kwargs)


class RefusesFirst(FakeBatchClient):
    """The first single call is refused; later ones answer."""

    def _create(self, **kwargs):
        message = super()._create(**kwargs)
        if len(self.requests) == 1:
            message.stop_reason = "refusal"
        return message


def test_warming_is_off_unless_asked_for(store, source):
    client = FakeBatchClient()
    c = Classifier(client, batch=True, meter=Meter(store))
    c.sleep = lambda _: None
    assert c.warm is classify.WARM is False
    out = c.classify_batch([(a, source) for a in _articles(source)])
    assert len(out) == 3
    assert client.requests == []  # no single call
    assert _batched(client) == [["a0", "a1", "a2"]]


def test_a_cold_cache_sends_the_first_request_alone_then_the_batch(store, source):
    client = FakeBatchClient()
    out = _classifier(client, store).classify_batch([(a, source) for a in _articles(source)])
    assert set(out) == {"a0", "a1", "a2"}
    assert all(v.include for v in out.values())
    [warm] = client.requests
    assert _batched(client) == [["a1", "a2"]]
    # The single call is the batch request as it is, so the batch reads what it wrote.
    in_batch = client.batches[0][0]["params"]
    assert set(warm) == set(in_batch)
    assert "fallbacks" not in warm
    assert "betas" not in warm
    for key in ("model", "max_tokens", "system", "output_config"):
        assert warm[key] == in_batch[key]
    assert warm["system"][0]["cache_control"] == {"type": "ephemeral", "ttl": "1h"}
    assert "Council vote 0" in warm["messages"][0]["content"]
    # Recorded as a single call, at the full price; the rest at the batch's half.
    assert _usage(store) == [("classify", 0), ("classify", 1), ("classify", 1)]


def test_a_warm_up_answer_that_ends_at_its_reject_reason_is_a_rejection(store, source):
    """With short rejections (#117) the warm-up call has the batch's stop sequences, and an
    answer they end is that article's rejection, as it would be from the batch."""
    text, stop = stopped_json("trivial")
    client = FakeBatchClient(text=text, stop_sequence=stop)
    c = _classifier(client, store, short_rejects=True)
    out = c.classify_batch([(a, source) for a in _articles(source)])
    [warm] = client.requests
    assert warm["stop_sequences"] == REJECT_STOPS
    assert warm["stop_sequences"] == client.batches[0][0]["params"]["stop_sequences"]
    assert isinstance(out["a0"], Rejection)
    assert out["a0"].reject_reason == "trivial"
    assert _batched(client) == [["a1", "a2"]]


@pytest.mark.parametrize(("minutes_ago", "warmed"), [(10, False), (49, False), (51, True)])
def test_only_a_call_older_than_50_minutes_leaves_the_cache_cold(
    store, source, minutes_ago, warmed
):
    _called(store, "classify", minutes_ago)
    client = FakeBatchClient()
    out = _classifier(client, store).classify_batch([(a, source) for a in _articles(source)])
    assert len(out) == 3
    assert len(client.requests) == int(warmed)
    assert len(client.batches[0]) == 3 - int(warmed)


def test_another_tasks_call_does_not_count(store, source):
    _called(store, "review", 5)
    client = FakeBatchClient()
    _classifier(client, store).classify_batch([(a, source) for a in _articles(source)])
    assert len(client.requests) == 1


def test_a_batch_of_one_is_not_warmed(store, source):
    client = FakeBatchClient()
    out = _classifier(client, store).classify_batch([(a, source) for a in _articles(source, 1)])
    assert len(out) == 1
    assert client.requests == []
    assert _batched(client) == [["a0"]]


def test_nothing_recorded_means_no_warming(source):
    """Without a meter (the eval) there is no record of the last call to go by."""
    client = FakeBatchClient()
    _classifier(client).classify_batch([(a, source) for a in _articles(source)])
    assert client.requests == []


def test_the_review_batch_is_warmed_the_same_way(store, source):
    fixed = review_json([1], why_it_matters="Water rates rise 4%.")
    client = FakeBatchClient(texts=[verdict_json(), fixed])
    out = _classifier(client, store, review=True).classify_batch(
        [(a, source) for a in _articles(source)]
    )
    classify_call, review_call = client.requests
    assert classify_call["system"][0]["text"] == classify.SYSTEM_PROMPT
    assert review_call["system"][0]["text"] == classify.REVIEW_PROMPT
    assert review_call["system"] == client.batches[1][0]["params"]["system"]
    assert review_call["output_config"] == client.batches[1][0]["params"]["output_config"]
    assert _batched(client) == [["a1", "a2"], ["a1", "a2"]]
    # The single review's correction is applied like a batch's.
    assert out["a0"].why_it_matters == "Water rates rise 4%."
    assert out["a1"].why_it_matters == "Residents' water rates are set by the budget."
    assert _usage(store) == [
        ("classify", 0),
        ("classify", 1),
        ("classify", 1),
        ("review", 0),
        ("review", 1),
        ("review", 1),
    ]


def test_a_recent_review_keeps_the_review_batch_whole(store, source):
    _called(store, "classify", 5)
    _called(store, "review", 5)
    client = FakeBatchClient()
    _classifier(client, store, review=True).classify_batch([(a, source) for a in _articles(source)])
    assert client.requests == []
    assert _batched(client) == [["a0", "a1", "a2"], ["a0", "a1", "a2"]]


def test_a_failed_warm_up_leaves_the_request_in_the_batch(store, source):
    client = FailsFirst(_error(anthropic.InternalServerError, 500))
    out = _classifier(client, store).classify_batch([(a, source) for a in _articles(source)])
    assert set(out) == {"a0", "a1", "a2"}
    assert all(v.include for v in out.values())
    assert _batched(client) == [["a0", "a1", "a2"]]
    assert _usage(store) == [("classify", 1)] * 3


def test_an_account_error_while_warming_stops_the_run(store, source):
    client = FailsFirst(_error(anthropic.AuthenticationError, 401))
    with pytest.raises(ClassifierUnavailable, match="401"):
        _classifier(client, store).classify_batch([(a, source) for a in _articles(source)])
    assert client.batches == []


def test_a_rate_limit_while_warming_is_left_to_the_pipeline(store, source):
    client = FailsFirst(_error(anthropic.RateLimitError, 429))
    with pytest.raises(anthropic.RateLimitError):
        _classifier(client, store).classify_batch([(a, source) for a in _articles(source)])
    assert client.batches == []


def test_a_refused_warm_up_is_asked_again_with_fallbacks(store, source):
    client = RefusesFirst()
    out = _classifier(client, store).classify_batch([(a, source) for a in _articles(source)])
    assert all(out[i].include for i in ("a0", "a1", "a2"))
    warm, retry = client.requests
    assert "fallbacks" not in warm
    assert retry["fallbacks"] == "default"
    assert _batched(client) == [["a1", "a2"]]


def test_requests_a_saved_batch_answers_are_not_warmed(store, source):
    """After a restart the saved batch is collected; only what is left over is new."""
    articles = _articles(source)
    store.add_raw(articles, NOW)
    client = FakeBatchClient(polls=2)
    stopped = _classifier(client, store)

    def stop(_):
        raise RuntimeError("restarted")

    stopped.sleep = stop
    with pytest.raises(RuntimeError):
        pipeline.classify_pending(store, stopped, 50, pipeline.IngestReport())
    [saved] = store.saved_batches("classify")
    [warmed] = {a.id for a in articles} - set(saved.custom_ids)
    assert len(client.requests) == 1

    report = pipeline.IngestReport()
    pipeline.classify_pending(store, _classifier(client, store), 50, report)
    # The request that was sent alone had no saved answer: it is asked again, in a batch of one.
    assert len(client.requests) == 1
    assert _batched(client)[1] == [warmed]
    assert report.included == 3
    assert store.pending(50) == []


def test_used_since_counts_calls_from_that_moment_on(store):
    at = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
    store.add_usage("classify", "claude-opus-5-5", Usage(), 0.0, at)
    assert store.used_since("classify", at)
    assert store.used_since("classify", at - timedelta(minutes=50))
    assert not store.used_since("classify", at + timedelta(seconds=1))
    assert not store.used_since("review", at - timedelta(minutes=50))


def test_a_record_that_cannot_be_read_counts_as_recent(source):
    class Broken:
        def add_usage(self, *args, **kwargs):
            pass

        def used_since(self, task, since):
            raise OSError("disk")

    assert Meter(Broken()).used_since("classify", NOW)
    client = FakeBatchClient()
    c = Classifier(client, batch=True, warm=True, meter=Meter(Broken()))
    c.sleep = lambda _: None
    assert len(c.classify_batch([(a, source) for a in _articles(source)])) == 3
    assert client.requests == []
