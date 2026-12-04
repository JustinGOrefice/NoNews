"""Claude-powered editorial filter.

For each article, Claude decides whether it belongs in NoNews, which section it
goes in, and rewrites the headline and summary in neutral, non-partisan language
using only facts present in the source text.
"""

from __future__ import annotations

import json
import logging
import os
import re
import time
from pathlib import Path
from typing import Any, Literal, Protocol, cast, get_args, runtime_checkable

import anthropic
from pydantic import BaseModel, ConfigDict, ValidationError

from .costs import Meter, Task
from .fetch import RawArticle
from .interests import MAX_TAGS, League, Topic, clean_names, clean_regions
from .sources import Source

log = logging.getLogger(__name__)

MODEL = os.environ.get("NONEWS_MODEL", "claude-opus-5-5")
# Classification is a short, well-specified task; low effort keeps cost and latency down.
# Raise to "medium" if you see misclassifications.
Effort = Literal["low", "medium", "high", "xhigh", "max"]


def _effort_from_env() -> Effort:
    value = os.environ.get("NONEWS_EFFORT", "low")
    if value not in get_args(Effort):
        raise ValueError(f"NONEWS_EFFORT must be one of {get_args(Effort)}, got {value!r}")
    return cast(Effort, value)


EFFORT = _effort_from_env()


def _flag(name: str, default: bool) -> bool:
    return os.environ.get(name, "1" if default else "0") == "1"


# The slant reviewer: a second call that checks each included rewrite against fixed balance
# standards and corrects it. Set NONEWS_REVIEW=0 to skip it.
REVIEW = _flag("NONEWS_REVIEW", default=True)
# Batches cost half as much; most finish in minutes, a few take up to an hour. Ingest isn't
# time-critical. Set NONEWS_BATCH=0 for one call per article (results right away).
BATCH = _flag("NONEWS_BATCH", default=True)
BATCH_POLL_S = 30
BATCH_TIMEOUT_S = 3 * 60 * 60  # after this, cancel and leave the articles for the next run

Category = Literal["decisions", "good_news", "deep_dives", "sports", "none"]
RejectReason = Literal[
    "none",
    "celebrity",
    "drama_conflict",
    "sensational",
    "opinion",
    "partisan_framing",
    "unverified_claims",
    "trivial",
    "commercial",
    "crime_or_tragedy_spectacle",
    "insufficient_information",
]


class Verdict(BaseModel):
    model_config = ConfigDict(extra="forbid")

    include: bool
    category: Category
    reject_reason: RejectReason
    neutral_headline: str
    summary: str
    why_it_matters: str
    substance: int
    sensationalism: int
    topics: list[Topic]
    leagues: list[League]
    teams: list[str]
    regions: list[str]


# The policy lives in its own file so it can be reviewed and versioned apart from code.
# HTML comments are stripped so reviewer notes never reach the model.
def _prompt(name: str) -> str:
    return re.sub(r"<!--.*?-->\s*", "", (Path(__file__).parent / name).read_text(), flags=re.DOTALL)


SYSTEM_PROMPT = _prompt("editorial_policy.md")
REVIEW_PROMPT = _prompt("review_policy.md")
REWRITE_FIELDS = ("neutral_headline", "summary", "why_it_matters")
HEADLINE_LIMIT = 90  # characters, from the policy


class Problem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    standard: int
    quote: str
    fix: str


class Review(BaseModel):
    """The reviewer's answer: problems found, and corrected fields (empty when unchanged)."""

    model_config = ConfigDict(extra="forbid")

    problems: list[Problem]
    neutral_headline: str
    summary: str
    why_it_matters: str


def _verdict_schema() -> dict[str, Any]:
    return Verdict.model_json_schema()


def build_user_message(article: RawArticle, source: Source) -> str:
    return json.dumps(
        {
            "source": source.name,
            "source_kind": source.kind,
            "headline": article.title,
            "summary": article.description or "(no summary provided)",
            "published": article.published_at.date().isoformat(),
        },
        ensure_ascii=False,
    )


class ClassifierUnavailable(Exception):  # noqa: N818 - reads naturally at raise sites
    """The model backend cannot serve any request right now; stop and retry next run."""


class VerdictClassifier(Protocol):
    """What the pipeline needs from a classifier backend."""

    model: str
    workers: int

    def classify(self, article: RawArticle, source: Source) -> Verdict | None:
        """Return a Verdict, or None if the output was unusable."""


@runtime_checkable
class BatchClassifier(VerdictClassifier, Protocol):
    """A backend that can also classify many articles in one cheaper batch."""

    batch: bool

    def classify_batch(self, items: list[tuple[RawArticle, Source]]) -> dict[str, Verdict | None]:
        """Verdicts by article id; ids left out were not processed."""


class Classifier:
    """Wraps the Anthropic client so the pipeline and tests can swap it out."""

    workers = 4

    def __init__(  # noqa: PLR0913 - optional settings
        self,
        client: anthropic.Anthropic | None = None,
        model: str | None = None,
        effort: Effort | None = None,
        review: bool | None = None,
        batch: bool | None = None,
        *,
        meter: Meter | None = None,
    ) -> None:
        self.client = client or anthropic.Anthropic()
        self.meter = meter  # records each call's cost (costs.py); None in tests and the eval
        # Overridable so the eval can compare models; production uses the env defaults.
        self.model = model or MODEL
        self.effort: Effort = effort or EFFORT
        self.review = REVIEW if review is None else review
        self.batch = BATCH if batch is None else batch
        self.sleep = time.sleep  # replaced in tests

    # --- requests and answers, shared by single calls and batches ---------------------------

    def _classify_params(self, article: RawArticle, source: Source) -> dict[str, Any]:
        return {
            "model": self.model,
            "max_tokens": 4000,
            # The policy is identical for every article, so the cache point goes at its end.
            # (A request-level cache_control would land after the article, which differs
            # every call: every request paid to write the cache, none read it.)
            "system": [
                {"type": "text", "text": SYSTEM_PROMPT, "cache_control": {"type": "ephemeral"}}
            ],
            "output_config": {
                "effort": self.effort,
                "format": {"type": "json_schema", "schema": _verdict_schema()},
            },
            "messages": [{"role": "user", "content": build_user_message(article, source)}],
        }

    def _review_params(self, article: RawArticle, source: Source, v: Verdict) -> dict[str, Any]:
        payload = {
            "source": json.loads(build_user_message(article, source)),
            "rewrite": {f: getattr(v, f) for f in REWRITE_FIELDS},
        }
        return {
            "model": self.model,
            "max_tokens": 4000,
            "system": [
                {"type": "text", "text": REVIEW_PROMPT, "cache_control": {"type": "ephemeral"}}
            ],
            "output_config": {
                "effort": self.effort,
                "format": {"type": "json_schema", "schema": Review.model_json_schema()},
            },
            "messages": [{"role": "user", "content": json.dumps(payload, ensure_ascii=False)}],
        }

    @staticmethod
    def _verdict_from(article: RawArticle, message: Any) -> Verdict | None:
        if message.stop_reason != "end_turn":
            log.info("classify for %s stopped with %s", article.id, message.stop_reason)
            return None
        text = next((b.text for b in message.content if b.type == "text"), None)
        if text is None:
            return None
        try:
            return _normalize(Verdict.model_validate_json(text))
        except ValidationError as e:
            log.warning("invalid verdict for %s: %s", article.id, e)
            return None

    @staticmethod
    def _apply_review(article: RawArticle, verdict: Verdict, message: Any) -> Verdict:
        """Apply the reviewer's corrections. Anything unusable keeps the rewrite as is."""
        text = next((b.text for b in message.content if b.type == "text"), None)
        if message.stop_reason != "end_turn" or text is None:
            log.info("review for %s stopped with %s", article.id, message.stop_reason)
            return verdict
        try:
            review = Review.model_validate_json(text)
        except ValidationError as e:
            log.warning("invalid review for %s: %s", article.id, e)
            return verdict
        if not review.problems:
            return verdict
        fixed = {f: getattr(review, f).strip() for f in REWRITE_FIELDS}
        update = {f: value for f, value in fixed.items() if value}
        if len(update.get("neutral_headline", "")) >= HEADLINE_LIMIT:
            update.pop("neutral_headline")  # the reviewer broke the length rule; keep the original
        return verdict.model_copy(update=update)

    # --- one article at a time ---------------------------------------------------------------

    def classify(self, article: RawArticle, source: Source) -> Verdict | None:
        """Return a Verdict, or None if Claude declined or the output was unusable."""
        try:
            response = self.client.beta.messages.create(
                betas=["server-side-fallback-2026-07-01"],
                # If a safety classifier declines (e.g. an article about a weapons
                # program), the API retries on a fallback model in the same call.
                fallbacks="default",
                **self._classify_params(article, source),
            )
        except anthropic.RateLimitError:
            raise  # Let the pipeline back off; the SDK has already retried.
        except anthropic.APIStatusError as e:
            log.warning("classify failed for %s: %s %s", article.id, e.status_code, e.message)
            return None
        except anthropic.APIConnectionError as e:
            log.warning("classify connection error for %s: %s", article.id, e)
            return None
        self._record("classify", response)
        verdict = self._verdict_from(article, response)
        if verdict is not None and self.review and verdict.include:
            verdict = self._reviewed(article, source, verdict)
        return verdict

    def _reviewed(self, article: RawArticle, source: Source, verdict: Verdict) -> Verdict:
        """Run the slant reviewer on an included rewrite. Any failure keeps the rewrite as is."""
        try:
            response = self.client.beta.messages.create(
                **self._review_params(article, source, verdict)
            )
        except anthropic.APIError as e:
            log.warning("review failed for %s: %s", article.id, e)
            return verdict
        self._record("review", response)
        return self._apply_review(article, verdict, response)

    def _record(self, task: Task, message: Any, *, batch: bool = False) -> None:
        if self.meter is not None:
            self.meter.record(task, self.model, message, batch=batch)

    # --- batches: half price, results within minutes to hours --------------------------------

    def classify_batch(self, items: list[tuple[RawArticle, Source]]) -> dict[str, Verdict | None]:
        """Classify many articles through the Message Batches API.

        Returns a verdict (or None for an unusable answer) per article id. Articles missing
        from the result were not processed (the batch timed out or failed) and stay pending.
        Batches can't use server-side fallbacks, so an article the model refuses is sent
        again as a single call, which has them.
        """
        by_id = {a.id: (a, s) for a, s in items}
        answers = self._run_batch("classify", {a.id: self._classify_params(a, s) for a, s in items})
        out: dict[str, Verdict | None] = {}
        for aid, message in answers.items():
            article, source = by_id[aid]
            if message is not None and message.stop_reason == "refusal":
                out[aid] = self.classify(article, source)  # includes the review
                continue
            out[aid] = self._verdict_from(article, message) if message is not None else None
        if self.review:
            to_review = {
                aid: v
                for aid, v in out.items()
                if v is not None and v.include and answers[aid].stop_reason != "refusal"
            }
            reviews = self._run_batch(
                "review", {aid: self._review_params(*by_id[aid], v) for aid, v in to_review.items()}
            )
            for aid, v in to_review.items():
                message = reviews.get(aid)
                if message is not None:
                    out[aid] = self._apply_review(by_id[aid][0], v, message)
        return out

    def _run_batch(self, task: Task, requests: dict[str, dict[str, Any]]) -> dict[str, Any]:
        """Submit one batch and wait for it. Returns each succeeded request's message, or
        None for a request that errored or expired; ids missing from the result weren't run."""
        if not requests:
            return {}
        try:
            batch = self.client.messages.batches.create(
                requests=cast(Any, [{"custom_id": i, "params": p} for i, p in requests.items()])
            )
        except anthropic.RateLimitError:
            raise
        except anthropic.APIError as e:
            log.warning("batch create failed: %s", e)
            return {}
        log.info(
            "batch %s submitted with %d requests; waiting for results", batch.id, len(requests)
        )
        deadline = time.monotonic() + BATCH_TIMEOUT_S
        while batch.processing_status != "ended":
            if time.monotonic() > deadline:
                log.warning("batch %s not done after %ss; canceling", batch.id, BATCH_TIMEOUT_S)
                self.client.messages.batches.cancel(batch.id)
                return {}
            self.sleep(BATCH_POLL_S)
            batch = self.client.messages.batches.retrieve(batch.id)
        out: dict[str, Any] = {}
        for result in self.client.messages.batches.results(batch.id):
            if result.result.type == "succeeded":
                out[result.custom_id] = result.result.message
                self._record(task, result.result.message, batch=True)
            elif result.result.type in ("errored", "expired"):
                out[result.custom_id] = None
            # canceled: not run, stays pending
        return out


def _normalize(v: Verdict) -> Verdict:
    """Clamp scores and keep include/category/reason mutually consistent."""
    substance = min(5, max(1, v.substance))
    sensationalism = min(5, max(1, v.sensationalism))
    include = v.include and v.category != "none" and v.reject_reason == "none"
    sports = include and v.category == "sports"
    return v.model_copy(
        update={
            "substance": substance,
            "sensationalism": sensationalism,
            "include": include,
            "category": v.category if include else "none",
            "topics": list(dict.fromkeys(v.topics))[:MAX_TAGS],
            # Leagues and teams only mean something on sports stories.
            "leagues": list(dict.fromkeys(v.leagues))[:MAX_TAGS] if sports else [],
            "teams": clean_names(v.teams) if sports else [],
            "regions": clean_regions(v.regions),
        }
    )
