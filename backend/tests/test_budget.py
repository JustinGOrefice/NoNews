"""The daily Claude budget (#119), and account errors that stop a run without using up attempts."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import anthropic
import httpx
import pytest

from nonews import pipeline
from nonews.classify import Classifier
from nonews.costs import CACHE_WRITE_1H, CEILING, PRICES, Meter, Usage, cost, daily_budget
from nonews.sources import SOURCES_BY_ID
from nonews.tagger import Tagger, TaggerUnavailable
from tests.conftest import NOW
from tests.fakes import FakeBatchClient, FakeClient, published_at, verdict_json
from tests.test_tagger import ARTICLE, NEWS, ErrorClient, FakeTagger

NEWS_ONLY = (SOURCES_BY_ID["example-news"],)
ONE_CALL = Usage(input=100, cache_read=3800, output=200)
MILLION = 1_000_000


def _error(cls, status, path="/v1/messages"):
    request = httpx.Request("POST", f"https://api.anthropic.com{path}")
    return cls("refused", response=httpx.Response(status, request=request), body=None)


ACCOUNT_ERRORS = [
    (anthropic.AuthenticationError, 401),
    (anthropic.PaymentRequiredError, 402),
    (anthropic.PermissionDeniedError, 403),
    (anthropic.OrganizationOnHoldError, 400),
]


def _spend(store, dollars, when=None):
    store.add_usage("classify", "claude-opus-5-5", ONE_CALL, dollars, when or datetime.now(UTC))


@pytest.mark.parametrize(
    ("value", "budget"), [(None, None), ("", None), (" ", None), ("5", 5.0), ("0.25", 0.25)]
)
def test_the_budget_setting(monkeypatch, value, budget):
    if value is None:
        monkeypatch.delenv("NONEWS_DAILY_BUDGET", raising=False)
    else:
        monkeypatch.setenv("NONEWS_DAILY_BUDGET", value)
    assert daily_budget() == budget


@pytest.mark.parametrize("value", ["five", "-1", "nan"])
def test_a_bad_budget_setting_stops_the_ingest(monkeypatch, value):
    monkeypatch.setenv("NONEWS_DAILY_BUDGET", value)
    with pytest.raises(ValueError, match="NONEWS_DAILY_BUDGET"):
        daily_budget()


def test_spend_counts_only_the_day_asked_for(store):
    midnight = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    _spend(store, 2.0, midnight - timedelta(seconds=1))  # yesterday
    _spend(store, 0.5, midnight)
    _spend(store, None, midnight)  # an unpriced model, counted at the ceiling (#178)
    assert store.spent_since(midnight) == pytest.approx(0.5 + cost("claude-opus-5-5", ONE_CALL))
    assert store.spent_since(midnight + timedelta(days=1)) == 0


def test_an_unpriced_call_counts_at_the_highest_listed_rates(store):
    """#178: a model missing from PRICES used to count as $0, so the budget never stopped it."""
    usage = Usage(input=MILLION, cache_write_1h=MILLION, cache_read=MILLION, output=MILLION)
    store.add_usage("classify", "claude-opus-9", usage, None, NOW)
    store.add_usage("classify", "claude-opus-9", usage, None, NOW, batch=True)
    one = CEILING.input + CEILING.input * CACHE_WRITE_1H + CEILING.cache_read + CEILING.output
    assert store.spent_since(NOW - timedelta(seconds=1)) == pytest.approx(one * 1.5)
    assert CEILING.output == max(p.output for p in PRICES.values())


def test_an_unpriced_model_still_trips_the_budget(store, raw_articles, monkeypatch):
    _fetches(raw_articles, monkeypatch)
    message = SimpleNamespace(model="claude-opus-9", usage=SimpleNamespace(output_tokens=MILLION))
    Meter(store).record("classify", "claude-opus-9", message)  # $20 at the ceiling
    client = FakeClient()
    report = pipeline.run_ingest(store, Classifier(client), sources=NEWS_ONLY, budget=5.0)
    assert report.over_budget
    assert client.requests == []


def _fetches(raw_articles, monkeypatch):
    monkeypatch.setattr(
        pipeline, "fetch_source", lambda source, now: published_at(now, raw_articles)
    )


def test_over_budget_the_run_fetches_but_calls_no_one(store, raw_articles, monkeypatch):
    _fetches(raw_articles, monkeypatch)
    _spend(store, 3.0)
    client, tagger = FakeClient(), FakeTagger()
    report = pipeline.run_ingest(
        store, Classifier(client), sources=NEWS_ONLY, tagger=tagger, budget=3.0
    )
    assert report.new == len(raw_articles)  # fetching carries on
    assert report.over_budget
    assert client.requests == []
    assert tagger.seen == []
    assert len(store.pending(50)) == len(raw_articles)  # waiting, not failed
    assert report.spent_today == 3.0


def test_a_run_that_reaches_the_budget_skips_the_steps_after(store, raw_articles, monkeypatch):
    _fetches(raw_articles, monkeypatch)
    tagger = FakeTagger()
    classifier = Classifier(FakeClient(), review=False, meter=Meter(store))
    report = pipeline.run_ingest(
        store, classifier, sources=NEWS_ONLY, tagger=tagger, budget=0.000001
    )
    assert report.included == 1  # the classifier ran: nothing was spent before it
    assert report.over_budget
    assert tagger.seen == []  # its call went over the budget, so tagging waits
    assert report.spent_today > 0


def test_under_budget_or_without_one_every_step_runs(store, raw_articles, monkeypatch):
    _fetches(raw_articles, monkeypatch)
    tagger = FakeTagger()
    report = pipeline.run_ingest(
        store, Classifier(FakeClient()), sources=NEWS_ONLY, tagger=tagger, budget=100.0
    )
    assert not report.over_budget
    assert report.included == 1
    assert tagger.seen
    assert report.spent_today == 0  # no meter in this test
    assert pipeline.run_ingest(store, None, sources=NEWS_ONLY).spent_today is None


class RefusingClient(FakeClient):
    """Answers the first `ok` calls, then raises `error` for every call."""

    def __init__(self, error, ok=0):
        super().__init__(text=verdict_json())
        self.error, self.ok = error, ok

    def _create(self, **kwargs):
        if len(self.requests) >= self.ok:
            self.requests.append(kwargs)
            raise self.error
        return super()._create(**kwargs)


@pytest.mark.parametrize(("cls", "status"), ACCOUNT_ERRORS)
def test_account_errors_stop_the_run_without_using_attempts(store, raw_articles, cls, status):
    store.add_raw(raw_articles, NOW)
    for _ in range(4):  # more runs than an article's attempts
        report = pipeline.IngestReport()
        classifier = Classifier(RefusingClient(_error(cls, status)), batch=False)
        pipeline.classify_pending(store, classifier, 50, report)
        assert (
            report.classifier_error == f"Claude API refused the account ({status} {cls.__name__})"
        )
        assert report.failed == 0
    assert len(store.pending(50)) == 1  # the classifiable article, still pending


def test_a_review_refused_for_the_account_leaves_the_story_unpublished(store, raw_articles):
    store.add_raw(raw_articles, NOW)
    client = RefusingClient(_error(anthropic.PaymentRequiredError, 402), ok=1)
    report = pipeline.IngestReport()
    pipeline.classify_pending(store, Classifier(client, review=True, batch=False), 50, report)
    assert report.classifier_error
    assert report.included == 0
    assert [a.id for a in store.pending(50)]  # not published without its review


def test_a_spend_cap_answered_with_429_leaves_articles_pending(store, raw_articles):
    store.add_raw(raw_articles, NOW)
    cap = _error(anthropic.EnforcedSpendLimitReachedError, 429)
    report = pipeline.IngestReport()
    pipeline.classify_pending(store, Classifier(RefusingClient(cap), batch=False), 50, report)
    assert report.failed == 0
    assert store.pending(50)


@pytest.mark.parametrize("step", ["create", "retrieve"])
def test_batches_refused_for_the_account_stop_the_run(store, raw_articles, step):
    store.add_raw(raw_articles, NOW)
    client = FakeBatchClient()

    def refuse(*args, **kwargs):
        raise _error(anthropic.AuthenticationError, 401, "/v1/messages/batches")

    setattr(client.messages.batches, step, refuse)
    classifier = Classifier(client, batch=True)
    classifier.sleep = lambda _: None
    report = pipeline.IngestReport()
    pipeline.classify_pending(store, classifier, 50, report)
    assert report.classifier_error == "Claude API refused the account (401 AuthenticationError)"
    assert report.failed == 0
    assert store.pending(50)


@pytest.mark.parametrize(("cls", "status"), ACCOUNT_ERRORS)
def test_account_errors_stop_the_tagger(cls, status):
    with pytest.raises(TaggerUnavailable, match=f"{status} {cls.__name__}"):
        Tagger(ErrorClient(_error(cls, status))).tag(ARTICLE, NEWS, "decisions")
