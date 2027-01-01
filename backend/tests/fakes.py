"""A stand-in for anthropic.Anthropic that returns canned JSON, recording requests."""

import json
from dataclasses import replace
from datetime import datetime
from types import SimpleNamespace

import anthropic
import httpx
from anthropic.types import CacheCreation, Usage

from nonews.classify import SYSTEM_PROMPT
from nonews.fetch import RawArticle


def published_at(when: datetime, articles: list[RawArticle]) -> list[RawArticle]:
    """The articles as a feed would list them at `when`. A whole run reads the real clock and
    tags only the last 30 days (pipeline.TAG_WINDOW), so a sample article with a fixed date
    would stop being tagged a month after it."""
    return [replace(a, published_at=when) for a in articles]


def verdict_json(**overrides):
    v = {
        "include": True,
        "category": "decisions",
        "reject_reason": "none",
        "neutral_headline": "City council adopts 2027 water budget",
        "summary": "The council voted 7-2 to adopt the budget.",
        "why_it_matters": "Residents' water rates are set by the budget.",
        "substance": 4,
        "sensationalism": 1,
        "topics": ["government", "environment", "government"],
        "leagues": ["nba"],
        "teams": ["Boston Celtics"],
        "regions": ["US-OH", "Ohio", "us-oh", "us"],
    }
    v.update(overrides)
    return json.dumps(v)


def review_json(problems=(), **fields):
    return json.dumps(
        {
            "problems": [{"standard": n, "quote": "q", "fix": "f"} for n in problems],
            "neutral_headline": fields.get("neutral_headline", ""),
            "summary": fields.get("summary", ""),
            "why_it_matters": fields.get("why_it_matters", ""),
        }
    )


def stopped_json(reason="trivial", include=False, category="none"):
    """A classify answer cut off by the stop sequence for `reason`: the text the API returns
    (it ends before the stop sequence) and the stop sequence."""
    text = json.dumps({"include": include, "category": category}, separators=(",", ":"))
    return text[:-1] + ',"reject_reason":', f'"{reason}"'


class FakeClient:
    """Answers each call with the next of `texts` (the last one repeats). With `stop_sequence`,
    a call that asked for that stop sequence is stopped by it; one that didn't ends its turn."""

    def __init__(self, text=None, stop_reason="end_turn", texts=None, stop_sequence=None):
        self.texts = list(texts) if texts else [text if text is not None else verdict_json()]
        self.stop_reason = stop_reason
        self.stop_sequence = stop_sequence
        self.requests = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.requests.append(kwargs)
        text = self.texts[min(len(self.requests), len(self.texts)) - 1]
        stopped = self.stop_sequence in kwargs.get("stop_sequences", ())
        return SimpleNamespace(
            stop_reason="stop_sequence" if stopped else self.stop_reason,
            stop_sequence=self.stop_sequence if stopped else None,
            content=[
                SimpleNamespace(type="thinking", thinking=""),
                SimpleNamespace(type="text", text=text),
            ],
            model=kwargs.get("model"),
            usage=fake_usage(),
        )


def fake_usage(input_tokens=100, cache_write=0, cache_read=3800, output=200):
    """A response's usage block, as the SDK returns it: a classify call reading the policy
    from the prompt cache."""
    return Usage(
        input_tokens=input_tokens,
        cache_creation_input_tokens=cache_write,
        cache_read_input_tokens=cache_read,
        output_tokens=output,
        cache_creation=CacheCreation(
            ephemeral_5m_input_tokens=cache_write, ephemeral_1h_input_tokens=0
        ),
    )


def _message(text, stop_reason="end_turn", stop_sequence=None):
    return SimpleNamespace(
        stop_reason=stop_reason,
        stop_sequence=stop_sequence,
        content=[SimpleNamespace(type="text", text=text)],
        model="claude-opus-5-5",
        usage=fake_usage(),
    )


class FakeBatchClient(FakeClient):
    """Also serves client.messages.batches. Each batch answers every request with a
    verdict (a clean review, for a review request), unless `answers`
    gives that batch an entry for the id: ("succeeded", stop_reason, text), the same with the
    stop sequence that ended it, ("errored",), ("errored", message) with the message and
    optionally the type of the API's error, or ("canceled",). The batch reports
    "in_progress" for `polls` retrieves, then "ended";
    with polls=None it never ends, unless `cancel_ends`: then it ends on the retrieve after a
    cancel. Batch ids in `gone` are not found, as with another account's batch."""

    def __init__(self, answers=(), polls=1, gone=(), cancel_ends=False, **kwargs):
        super().__init__(**kwargs)
        self.answers = list(answers)
        self.polls = polls
        self.gone = set(gone)
        self.batches = []  # the request lists submitted, in order
        self.retrieves = 0
        self.canceled = []
        self.cancel_ends = cancel_ends
        self.messages = SimpleNamespace(
            batches=SimpleNamespace(
                create=self._create_batch,
                retrieve=self._retrieve,
                results=self._results,
                cancel=self._cancel,
            )
        )

    def _status(self, n):
        ended = self.polls is not None and self.retrieves >= self.polls
        return SimpleNamespace(id=f"b{n}", processing_status="ended" if ended else "in_progress")

    def _cancel(self, batch_id):
        self.canceled.append(batch_id)
        if self.cancel_ends:
            self.polls = self.retrieves + 1

    def _create_batch(self, requests):
        self.batches.append(list(requests))
        self.retrieves = 0
        return self._status(len(self.batches) - 1)

    def _retrieve(self, batch_id):
        if batch_id in self.gone:
            request = httpx.Request(
                "GET", f"https://api.anthropic.com/v1/messages/batches/{batch_id}"
            )
            raise anthropic.NotFoundError(
                "not found", response=httpx.Response(404, request=request), body=None
            )
        self.retrieves += 1
        return self._status(int(batch_id[1:]))

    def _results(self, batch_id):
        n = int(batch_id[1:])
        given = self.answers[n] if n < len(self.answers) else {}
        for req in self.batches[n]:
            classifying = req["params"]["system"][0]["text"] == SYSTEM_PROMPT
            default = verdict_json() if classifying else review_json()
            kind, *rest = given.get(req["custom_id"], ("succeeded", "end_turn", default))
            result = SimpleNamespace(type=kind)
            if kind == "succeeded":
                result.message = _message(rest[1], rest[0], *rest[2:])
            elif kind == "errored":
                message, type_ = (*rest, *("bad request", "invalid_request_error")[len(rest) :])
                error = SimpleNamespace(type=type_, message=message)
                result.error = SimpleNamespace(type="error", error=error)
            yield SimpleNamespace(custom_id=req["custom_id"], result=result)
