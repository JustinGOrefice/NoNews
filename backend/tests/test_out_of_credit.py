"""No credit left, or a spend limit reached (#510). The API answers with an ordinary-looking 400,
and only its message says that the account is refused, not the request. Every step that calls
Claude has to stop and wait then: nothing given up on, and nothing published without its review."""

from datetime import UTC, datetime
from types import SimpleNamespace

import anthropic
import httpx
import pytest

from nonews import pipeline
from nonews.classify import Classifier, ClassifierUnavailable
from nonews.costs import ACCOUNT_ERRORS, OutOfCreditError, account_problem, claude_call
from nonews.documents import DocumentFinder, link_documents
from nonews.local_screen import HaikuScreen
from nonews.merge import ClaudeMatcher, group_stories
from nonews.store import MAX_ATTEMPTS
from nonews.tagger import Tagger
from tests import test_documents, test_merge, test_states
from tests.conftest import NOW
from tests.fakes import FakeBatchClient, FakeClient, published_at, review_json, verdict_json

NO_CREDIT = (
    "Your credit balance is too low to access the Anthropic API. Please go to Plans & Billing to "
    "upgrade or purchase credits."
)
LIMIT = "You have reached your specified API usage limits. You will regain access on 2027-01-01."
WORKSPACE_LIMIT = (
    "You have reached your specified workspace API usage limits. You will regain access on "
    "2027-01-01 at 00:00 UTC."
)
REFUSED = "Claude API refused the account (400 OutOfCreditError)"
RUNS = MAX_ATTEMPTS + 1  # more runs than an article's attempts
REVIEWED = "Water rates rise 4%."


def bad_request(message, cls=anthropic.BadRequestError):
    """A 400 as the SDK raises it: the API's own message is in the body."""
    request = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
    body = {"type": "error", "error": {"type": "invalid_request_error", "message": message}}
    response = httpx.Response(400, request=request)
    return cls(f"Error code: 400 - {body}", response=response, body=body)


def refuse(*args, **kwargs):
    raise bad_request(NO_CREDIT)


class Refusing:
    """A client whose every message call is refused for lack of credit."""

    def __init__(self, message=NO_CREDIT):
        self.message, self.calls = message, 0
        self.messages = SimpleNamespace(create=self._create)
        self.beta = SimpleNamespace(messages=self.messages)

    def _create(self, **kwargs):
        self.calls += 1
        raise bad_request(self.message)


def classifier(client, **kwargs):
    c = Classifier(client, **{"batch": True, "review": True, **kwargs})
    c.sleep = lambda _: None
    return c


def classify(store, client, **kwargs):
    report = pipeline.IngestReport()
    pipeline.classify_pending(store, classifier(client, **kwargs), 50, report)
    return report


def column(store, name, aid):
    with store._conn() as conn:
        return conn.execute(f"SELECT {name} FROM articles WHERE id = ?", (aid,)).fetchone()[0]  # noqa: S608


@pytest.fixture
def waiting(store, raw_articles):
    """The one article of the sample feed that isn't rejected on its title, still pending."""
    store.add_raw(raw_articles, NOW)
    pipeline._screen(store, store.pending(50), pipeline.IngestReport(), None)
    [article] = store.pending(50)
    return article.id


# --- telling it from any other 400 ----------------------------------------------------------


@pytest.mark.parametrize("message", [NO_CREDIT, LIMIT, WORKSPACE_LIMIT])
def test_a_refusal_for_lack_of_credit_is_an_account_error(message):
    with pytest.raises(ACCOUNT_ERRORS) as raised, claude_call():
        raise bad_request(message)
    assert isinstance(raised.value, OutOfCreditError)
    assert raised.value.api_message == message
    assert account_problem(raised.value) == REFUSED


@pytest.mark.parametrize(
    "error",
    [
        bad_request("prompt is too long: 1200000 tokens > 1000000 maximum"),
        bad_request("messages: the article says 'Your credit balance is too low'"),
        bad_request(None),
        anthropic.BadRequestError("bad", response=bad_request("").response, body=None),
        bad_request("This organization is on hold.", anthropic.OrganizationOnHoldError),
    ],
)
def test_any_other_error_passes_as_it_is(error):
    with pytest.raises(anthropic.BadRequestError) as raised, claude_call():
        raise error
    assert raised.value is error


def test_an_ordinary_400_still_counts_against_the_article(store, waiting):
    """Or one article that is always refused would stop every run (#163)."""
    for _ in range(MAX_ATTEMPTS):
        report = classify(store, Refusing("prompt is too long"), batch=False)
        assert (report.failed, report.classifier_error) == (1, None)
    assert column(store, "status", waiting) == "failed"


# --- classifying and reviewing --------------------------------------------------------------


@pytest.mark.parametrize("message", [NO_CREDIT, LIMIT, WORKSPACE_LIMIT])
def test_single_calls_leave_the_article_pending(store, waiting, message):
    for _ in range(RUNS):
        report = classify(store, Refusing(message), batch=False)
        assert (report.failed, report.classifier_error) == (0, REFUSED)
    assert classify(store, FakeClient(), batch=False, review=False).included == 1
    assert column(store, "attempts", waiting) == 1


def test_a_story_whose_review_is_refused_isnt_published(store, waiting):
    class ReviewRefused(FakeClient):
        def _create(self, **kwargs):
            return refuse() if self.requests else super()._create(**kwargs)

    for _ in range(RUNS):
        report = classify(store, ReviewRefused(), batch=False)
        assert (report.included, report.classifier_error) == (0, REFUSED)
    assert column(store, "status", waiting) == "pending"


@pytest.mark.parametrize("step", ["create", "retrieve", "results"])
def test_a_refused_batch_stops_the_run(store, waiting, step):
    client = FakeBatchClient()
    works = getattr(client.messages.batches, step)
    setattr(client.messages.batches, step, refuse)
    for _ in range(RUNS):
        report = classify(store, client)
        assert (report.included, report.failed, report.classifier_error) == (0, 0, REFUSED)
    setattr(client.messages.batches, step, works)
    assert classify(store, client).included == 1
    # One classify batch and one review batch in all: a batch already sent is read, not sent
    # and paid for again.
    assert len(client.batches) == 2


def test_a_refused_warm_up_stops_the_run(source, raw_articles):
    client = FakeBatchClient()
    client.beta = Refusing().beta
    c = classifier(client, warm=True, meter=SimpleNamespace(used_since=lambda *_: False))
    with pytest.raises(ClassifierUnavailable, match="OutOfCredit"):
        c.classify_batch([(a, source) for a in raw_articles])
    assert client.batches == []


def test_credit_that_ends_before_the_review_batch_holds_the_story_back(store, waiting):
    """It used to be published as classified, and nothing marked it as unreviewed."""
    fixed = ("succeeded", "end_turn", review_json([1], why_it_matters=REVIEWED))
    client = FakeBatchClient(answers=[{}, {waiting: fixed}])
    create = client.messages.batches.create
    client.messages.batches.create = lambda requests: (
        refuse() if client.batches else create(requests)
    )
    for _ in range(RUNS):
        report = classify(store, client)
        assert (report.included, report.classifier_error) == (0, REFUSED)
    assert column(store, "status", waiting) == "pending"

    client.messages.batches.create = create
    assert classify(store, client).included == 1
    assert column(store, "why_it_matters", waiting) == REVIEWED
    assert len(client.batches) == 2  # the classify answer was kept, not paid for twice


UNPAID = [("errored", NO_CREDIT), ("errored", LIMIT), ("errored", "Pay first.", "billing_error")]


@pytest.mark.parametrize("unpaid", UNPAID)
def test_requests_refused_inside_a_batch_leave_the_article_pending(store, waiting, unpaid):
    client = FakeBatchClient(answers=[{waiting: unpaid}] * RUNS)
    for _ in range(RUNS):
        report = classify(store, client)
        assert (report.included, report.failed) == (0, 0)
        assert "out of credit" in report.classifier_error
    assert classify(store, client).included == 1  # sent again, not read from the refused batch
    assert column(store, "attempts", waiting) == 1


@pytest.mark.parametrize("unpaid", UNPAID)
def test_a_review_refused_inside_a_batch_holds_the_story_back(store, waiting, unpaid):
    fixed = ("succeeded", "end_turn", review_json([1], why_it_matters=REVIEWED))
    client = FakeBatchClient(answers=[{}, {waiting: unpaid}, {}, {waiting: fixed}])
    report = classify(store, client)
    assert (report.included, report.failed) == (0, 0)
    assert "out of credit" in report.classifier_error
    assert column(store, "status", waiting) == "pending"

    assert classify(store, client).included == 1
    assert column(store, "why_it_matters", waiting) == REVIEWED


def test_the_answers_paid_for_in_a_partly_refused_batch_are_kept(source, raw_articles):
    """Credit that runs out partway through a batch: the rest of its answers are used."""
    a, b = raw_articles
    stored = {}
    rejected = verdict_json(include=False, category="none", reject_reason="trivial")
    client = FakeBatchClient(
        answers=[{a.id: ("errored", NO_CREDIT), b.id: ("succeeded", "end_turn", rejected)}]
    )
    with pytest.raises(ClassifierUnavailable, match="out of credit"):
        classifier(client).classify_batch([(a, source), (b, source)], on_verdict=stored.__setitem__)
    assert list(stored) == [b.id]


# --- the steps around it --------------------------------------------------------------------


def test_the_screen_leaves_local_laws_waiting(store):
    test_states.law(store, "oh1", "Ohio HB 96: Caps insulin copays")
    test_states.law(store, "oh2", "Ohio HB 97: Funds rural clinics")
    client = Refusing()
    pending = store.pending(50, NOW)
    assert pipeline._screen(store, pending, pipeline.IngestReport(), HaikuScreen(client)) == []
    assert client.calls == 1  # not one refused call per law
    assert len(store.pending(50, NOW)) == 2


def test_the_tagger_counts_nothing_against_an_article(store, raw_articles):
    """It tags only the last 30 days by the real clock, so the sample articles are dated now."""
    now = datetime.now(UTC)
    store.add_raw(published_at(now, raw_articles), now)
    classify(store, FakeClient(), batch=False, review=False)
    for _ in range(RUNS):
        report = pipeline.IngestReport()
        pipeline.tag_pending(store, Tagger(Refusing()), now, report)
        assert (report.tagged, report.tag_failed) == (0, 0)
    waiting = store.untagged(now - pipeline.TAG_WINDOW, 50)
    assert waiting
    assert {column(store, "tag_attempts", a.id) for a, _, _ in waiting} == {0}


def test_the_matcher_leaves_a_story_to_be_matched(store):
    test_merge.add(store, "a1", "example-news", test_merge.HEARING)
    test_merge.add(store, "a2", "example-herald", test_merge.HEARING + ", lawmakers say", 2)
    for _ in range(RUNS):
        assert group_stories(store, ClaudeMatcher(Refusing())) == (0, 0)
    assert column(store, "match_attempts", "a2") == 0
    assert group_stories(store, test_merge.FakeMatcher(answer=0)) == (1, 0)


def test_document_lookups_leave_a_story_to_be_looked_up(store):
    test_merge.add(store, "a1", "example-news", "USDA proposes school lunch rules")
    resolver, _ = test_documents.register()
    for _ in range(RUNS):
        report = link_documents(store, DocumentFinder([resolver], client=Refusing()), NOW)
        assert report.failed == 0
    assert column(store, "doc_attempts", "a1") == 0
    claude = test_documents.FakeClaude()
    assert link_documents(store, DocumentFinder([resolver], client=claude), NOW).linked == 1
