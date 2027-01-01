"""No credit left, or a spend limit reached (#510). The API answers with an ordinary-looking 400,
and only its message says that the account is refused, not the request. Every step that calls
Claude has to stop and wait then: nothing given up on, and nothing published without its review."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import Mock

import anthropic
import httpx
import pytest

from nonews import pipeline
from nonews.classify import REVIEW_PROMPT, Classifier, ClassifierUnavailable
from nonews.costs import ACCOUNT_ERRORS, OutOfCreditError, account_problem, claude_call
from nonews.documents import DocumentFinder, link_documents
from nonews.fetch import RawArticle
from nonews.local_screen import HaikuScreen
from nonews.merge import ClaudeMatcher, group_stories
from nonews.store import MAX_ATTEMPTS
from nonews.tagger import Tagger
from tests import test_documents, test_merge, test_states
from tests.conftest import NOW
from tests.fakes import FakeBatchClient, FakeClient, review_json, verdict_json
from tests.test_batch import RestartedError

NO_CREDIT = (
    "Your credit balance is too low to access the Anthropic API. Please go to Plans & Billing to "
    "upgrade or purchase credits."
)
LIMIT = "You have reached your specified API usage limits. You will regain access on 2027-01-01."
WORKSPACE_LIMIT = (
    "You have reached your specified workspace API usage limits. You will regain access on "
    "2027-01-01 at 00:00 UTC."
)
REFUSED = "Claude API refused the account (400 OutOfCreditError): "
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


def broken(*args, **kwargs):
    raise anthropic.AnthropicError("No batch `results_url`; Has it finished processing?")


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


def classify(store, client, screen=None, **kwargs):
    report = pipeline.IngestReport()
    pipeline.classify_pending(store, classifier(client, **kwargs), 50, report, screen)
    return report


def stop_in_review(store, client):
    """A run stopped while it waits for the review batch, as by a deploy."""
    stopped = classifier(client)

    def stop(_):
        if sum(is_review(batch) for batch in client.batches):
            raise RestartedError

    stopped.sleep = stop
    with pytest.raises(RestartedError):
        pipeline.classify_pending(store, stopped, 50, pipeline.IngestReport())


def is_review(batch):
    return batch[0]["params"]["system"][0]["text"] == REVIEW_PROMPT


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
        Mock(side_effect=bad_request(message))()
    assert isinstance(raised.value, OutOfCreditError)
    assert raised.value.api_message == message
    assert account_problem(raised.value) == REFUSED + message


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
        Mock(side_effect=error)()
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
        assert (report.failed, report.classifier_error) == (0, REFUSED + message)
    assert classify(store, FakeClient(), batch=False, review=False).included == 1
    assert column(store, "attempts", waiting) == 1


def test_a_story_whose_review_is_refused_isnt_published(store, waiting):
    class ReviewRefused(FakeClient):
        def _create(self, **kwargs):
            return refuse() if self.requests else super()._create(**kwargs)

    for _ in range(RUNS):
        report = classify(store, ReviewRefused(), batch=False)
        assert (report.included, report.classifier_error) == (0, REFUSED + NO_CREDIT)
    assert column(store, "status", waiting) == "pending"


@pytest.mark.parametrize("step", ["create", "retrieve", "results"])
def test_a_refused_batch_stops_the_run(store, waiting, step):
    client = FakeBatchClient()
    works = getattr(client.messages.batches, step)
    setattr(client.messages.batches, step, refuse)
    for _ in range(RUNS):
        report = classify(store, client)
        assert (report.included, report.failed, report.classifier_error) == (
            0,
            0,
            REFUSED + NO_CREDIT,
        )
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
        assert (report.included, report.classifier_error) == (0, REFUSED + NO_CREDIT)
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
        assert report.classifier_error == f"Claude API refused a batch's requests: {unpaid[1]}"
    assert classify(store, client).included == 1  # sent again, not read from the refused batch
    assert column(store, "attempts", waiting) == 1


@pytest.mark.parametrize("unpaid", UNPAID)
def test_a_review_refused_inside_a_batch_holds_the_story_back(store, waiting, unpaid):
    fixed = ("succeeded", "end_turn", review_json([1], why_it_matters=REVIEWED))
    client = FakeBatchClient(answers=[{}, {waiting: unpaid}, {waiting: fixed}])
    report = classify(store, client)
    assert (report.included, report.failed) == (0, 0)
    assert report.classifier_error == f"Claude API refused a batch's requests: {unpaid[1]}"
    assert column(store, "status", waiting) == "pending"

    assert classify(store, client).included == 1
    assert column(store, "why_it_matters", waiting) == REVIEWED
    assert len(client.batches) == 3  # only the review was asked again


def test_the_answers_paid_for_in_a_partly_refused_batch_are_kept(source, raw_articles):
    """Credit that runs out partway through a batch: the rest of its answers are used."""
    a, b = raw_articles
    stored = {}
    rejected = verdict_json(include=False, category="none", reject_reason="trivial")
    client = FakeBatchClient(
        answers=[{a.id: ("errored", NO_CREDIT), b.id: ("succeeded", "end_turn", rejected)}]
    )
    with pytest.raises(ClassifierUnavailable, match="credit balance"):
        classifier(client).classify_batch([(a, source), (b, source)], on_verdict=stored.__setitem__)
    assert list(stored) == [b.id]


# --- what a run without credit leaves for the next ones --------------------------------------


def add_newer(store):
    """A second article, newer than the waiting one."""
    [older] = store.pending(50)
    title = "State adopts new rules for school buses"
    store.add_raw([replace(older, id="newer", url="https://example.org/newer", title=title)], NOW)
    return "newer"


def end_credit(client, after=0, how=refuse):
    """No batch is taken any more, once `after` more are in. Returns the way back."""
    batches, create = client.messages.batches, client.messages.batches.create
    most = len(client.batches) + after
    batches.create = lambda requests: create(requests) if len(client.batches) < most else how()
    return lambda: setattr(batches, "create", create)


def sent(client):
    """The articles in each batch."""
    return [{r["custom_id"] for r in batch} for batch in client.batches]


def test_the_first_run_with_credit_sends_what_was_refused(store, waiting):
    """Credit ended partway through the classify batch, and then its review was refused. The old
    refusals aren't read again as if they were new."""
    newer = add_newer(store)
    client = FakeBatchClient(answers=[{newer: ("errored", NO_CREDIT)}])
    credit_back = end_credit(client, after=1)
    for _ in range(RUNS):
        report = classify(store, client)
        assert (report.included, report.failed) == (0, 0)
        assert report.classifier_error
        assert [b.custom_ids for b in store.saved_batches("classify")] == [[waiting]]

    credit_back()
    report = classify(store, client)
    assert (report.included, report.classifier_error) == (2, None)
    assert sent(client) == [{waiting, newer}, {newer}, {waiting, newer}]
    assert store.saved_batches("classify") == []


def rate_limited(**kwargs):
    response = httpx.Response(429, request=bad_request("").request)
    raise anthropic.RateLimitError("slow down", response=response, body=None)


@pytest.mark.parametrize("ends", [refuse, rate_limited, "stopped"])
def test_a_request_that_failed_by_itself_counts_once(store, waiting, ends):
    """However the run ends at the review: its batch is kept for the other story's sake, and read
    again on every run."""
    newer = add_newer(store)
    client = FakeBatchClient(answers=[{newer: ("errored",)}], polls=2)
    if ends == "stopped":
        stop_in_review(store, client)
        assert [b.custom_ids for b in store.saved_batches("classify")] == [[waiting]]
    else:
        end_credit(client, after=1, how=ends)
        for _ in range(RUNS):
            classify(store, client)
        assert {a.id for a in store.pending(50)} == {waiting, newer}
    assert column(store, "attempts", newer) == 1


def test_a_run_stopped_in_its_review_doesnt_report_old_refusals(store, waiting):
    newer = add_newer(store)
    client = FakeBatchClient(answers=[{newer: ("errored", NO_CREDIT)}], polls=2)
    stop_in_review(store, client)
    report = classify(store, client)  # credit is back
    assert (report.included, report.classifier_error) == (2, None)


def test_a_local_law_in_a_saved_batch_isnt_screened_again(store, waiting):
    """Refused, the screen would leave the law out of the run, and its paid answer would go."""
    now = datetime.now(UTC)  # by the real clock, as classify_pending reads it
    title, url = "Ohio HB 96: Caps insulin copays", "https://legislature.ohio.gov/oh1"
    store.add_raw([RawArticle("oh1", "oh-legislature", url, title, "", now)], now)
    store.want({"us-oh"}, now)
    client = FakeBatchClient()
    credit_back = end_credit(client, after=1)
    classify(store, client, test_states.FakeScreen(True))
    refused = Refusing()
    for _ in range(RUNS):
        report = classify(store, client, HaikuScreen(refused))
        assert (report.included, report.classifier_error) == (0, REFUSED + NO_CREDIT)
    credit_back()
    assert classify(store, client, HaikuScreen(refused)).included == 2
    assert sent(client) == [{waiting, "oh1"}] * 2  # classified once, reviewed once
    assert refused.calls == 0


@pytest.mark.parametrize("step", ["batch", "single call"])
def test_a_refusal_doesnt_hold_back_what_is_paid_for(store, waiting, step):
    """An earlier run was stopped while it waited for a review. Credit then ends at a newer
    article's batch, or at the single call after the model declined it."""
    client = FakeBatchClient(answers=[{}, {}, {"newer": ("succeeded", "refusal", "")}], polls=2)
    stop_in_review(store, client)

    newer = add_newer(store)
    single, client.beta = client.beta, Refusing().beta
    if step == "batch":
        end_credit(client)
    report = classify(store, client)
    assert (report.included, report.failed, report.classifier_error) == (1, 0, REFUSED + NO_CREDIT)
    assert column(store, "status", waiting) == "included"
    assert [a.id for a in store.pending(50)] == [newer]

    if step == "single call":  # the model's answer to the batch is kept: it isn't asked again
        client.beta = single
        assert classify(store, client).included == 1
        assert sent(client) == [{waiting}, {waiting}, {newer}]


def test_a_batch_whose_results_are_no_longer_kept_is_asked_again(store, waiting):
    """Without credit for a month: the API no longer gives the saved batch's results, and trying
    to read them would end every run."""
    client = FakeBatchClient()
    credit_back = end_credit(client, after=1)
    classify(store, client)
    [saved] = store.saved_batches("classify")
    with store._conn() as conn:
        created = (datetime.now(UTC) - timedelta(days=29)).isoformat()
        conn.execute("UPDATE batches SET submitted_at = ?", (created,))
    read = client.messages.batches.results
    client.messages.batches.results = lambda i: broken() if i == saved.id else read(i)

    credit_back()
    report = classify(store, client)
    assert (report.included, report.classifier_error) == (1, None)
    assert sent(client) == [{waiting}] * 3  # classified, classified again, reviewed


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
    store.add_raw(raw_articles, NOW)
    classify(store, FakeClient(), batch=False, review=False)
    for _ in range(RUNS):
        report = pipeline.IngestReport()
        pipeline.tag_pending(store, Tagger(Refusing()), NOW, report)
        assert (report.tagged, report.tag_failed) == (0, 0)
    waiting = store.untagged(NOW - pipeline.TAG_WINDOW, 50)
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
