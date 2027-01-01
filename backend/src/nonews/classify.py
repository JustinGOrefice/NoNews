"""Claude-powered editorial filter.

For each article, Claude decides whether it belongs in NoNews, which section it
goes in, and rewrites the headline and summary in neutral, non-partisan language
using only facts present in the source text.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import time
from collections.abc import Callable, Collection
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Literal, Protocol, cast, get_args, runtime_checkable

import anthropic
import httpx
from anthropic.types import CacheControlEphemeralParam
from pydantic import BaseModel, ConfigDict, ValidationError

from .costs import (
    ACCOUNT_ERRORS,
    Meter,
    Task,
    Usage,
    account_problem,
    claude_call,
    out_of_credit,
)
from .env import flag
from .fetch import RawArticle
from .interests import MAX_TAGS, League, Topic, clean_names, clean_regions
from .sources import Source
from .teams import official_teams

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


# The slant reviewer: a second call that checks each included rewrite against fixed balance
# standards and corrects it. Set NONEWS_REVIEW=0 to skip it.
REVIEW = flag("NONEWS_REVIEW", default=True)
# Batches cost half as much; most finish in minutes, a few take up to an hour. Ingest isn't
# time-critical. Set NONEWS_BATCH=0 for one call per article (results right away).
BATCH = flag("NONEWS_BATCH", default=True)
# A rejected article's answer ends once its reject reason is written (REJECT_STOPS below): the
# rewrite, scores and tags that would follow are stored and never shown. Set
# NONEWS_SHORT_REJECTS=0 for whole answers.
SHORT_REJECTS = flag("NONEWS_SHORT_REJECTS", default=True)
BATCH_POLL_S = 30
BATCH_TIMEOUT_S = 3 * 60 * 60  # after this, cancel; what didn't run waits for the next run
# Failed polls in a row (about 5 minutes) before a run stops waiting for a batch. It stays
# saved, and the next run collects it (#162). One failed poll is just tried again.
POLL_FAILURES = 10
# Polls to wait for a canceled batch to end (about 10 minutes), so its finished requests,
# already paid for, are still read. A cancellation that hangs past this can't block ingest.
CANCEL_POLLS = 20
# The policies are cached for an hour, not the default 5 minutes. Ingest runs every 30 minutes,
# so each run reads the cache the last one left instead of starting cold. That matters most in
# batches: their requests run at once, so with a cold cache most of them pay to write the policy
# (1.25x the input price, against 0.05x to read it) and none read it. The hour costs 2x on the
# rare write.
CACHE: CacheControlEphemeralParam = {"type": "ephemeral", "ttl": "1h"}
# Warm the cache before a batch (#114): when no call of the task was recorded in the last
# WARM_AFTER, the policy has likely left the cache, so one of the batch's requests is sent
# alone first and the batch goes out once it has answered. The rest then read the policy
# instead of each paying to write it. Off by default: it has only run against stand-ins for
# the API, never the API itself. Set NONEWS_WARM_CACHE=1 to turn it on.
WARM = flag("NONEWS_WARM_CACHE", default=False)
# The cache keeps the policy an hour from its last use; ten minutes are left for the batch
# to start running.
WARM_AFTER = timedelta(minutes=50)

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


class Rejection(Verdict):
    """A rejected article's decision alone. Its answer was stopped once the reject reason was
    written, so it has no rewrite, scores or tags: those fields are empty, and the scores 0."""


# The answer's fields come in the Verdict's order, so the decision (include, category, reject
# reason) is written first. Each of these ends the answer right after a reject reason. The model
# isn't told about stop sequences, so everything up to there is what it would have written
# anyway: the decision is the same, only the unread rest is never written. "none" isn't one of
# them, so an included story's answer runs to its end.
_REASON_OF_STOP: dict[str, RejectReason] = {
    f'"{reason}"': reason for reason in get_args(RejectReason) if reason != "none"
}
REJECT_STOPS = list(_REASON_OF_STOP)
# Batch answers that settle nothing and are asked again as a single call, with the `short` to
# ask with: a refusal as before (single calls have fallbacks, batches don't), and an answer
# stopped outside its decision without the stop sequences.
_SINGLE_CALL: dict[str, bool | None] = {"refusal": None, "stop_sequence": False}
# An answer stopped where the decision ends: nothing but the three fields, up to the reason.
_DECISION = re.compile(
    r'\s*\{\s*"include"\s*:\s*(?:true|false)\s*,\s*"category"\s*:\s*"[a-z_]*"\s*,'
    r'\s*"reject_reason"\s*:\s*'
)


def _rejection_from(message: Any) -> Rejection | None:
    """The decision of an answer that a stop sequence ended, or None if it ended anywhere but
    right after the reject reason (a reason's word, quoted, in the thinking or the rewrite)."""
    stop = getattr(message, "stop_sequence", None)
    text = next((b.text for b in message.content if b.type == "text"), None)
    if stop not in _REASON_OF_STOP or text is None:
        return None
    # The text ends before the stop sequence; allow for it being returned as well.
    if not _DECISION.fullmatch(text.rstrip().removesuffix(stop)):
        return None
    # A reason always means rejected, whatever "include" says (as _normalize has it).
    return Rejection(
        include=False,
        category="none",
        reject_reason=_REASON_OF_STOP[stop],
        neutral_headline="",
        summary="",
        why_it_matters="",
        substance=0,
        sensationalism=0,
        topics=[],
        leagues=[],
        teams=[],
        regions=[],
    )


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


class BatchUnreadable(Exception):  # noqa: N818 - reads naturally at raise sites
    """A batch couldn't be polled or its results read this run, for a passing reason (a
    network error, a 5xx). It stays saved, so the next run collects it without paying again."""


@dataclass(frozen=True)
class Refused:
    """In a batch's answers: a request refused for the account's sake, not its own (#510). Its
    article waits, as if it hadn't been sent."""

    reason: str


# How long a saved batch's results are counted on. The API keeps them for 29 days after the batch
# was created, then still lists the batch.
# https://platform.claude.com/docs/en/build-with-claude/batch-processing
RESULTS_KEPT = timedelta(days=28)


class VerdictClassifier(Protocol):
    """What the pipeline needs from a classifier backend."""

    model: str
    workers: int

    def classify(self, article: RawArticle, source: Source) -> Verdict | None:
        """Return a Verdict, or None if the output was unusable."""


@dataclass(frozen=True)
class SavedBatch:
    """A submitted batch, as saved so a restarted ingest can collect it."""

    id: str
    task: Task
    custom_ids: list[str]
    submitted_at: datetime
    collected: bool = False  # its results were read once and their cost recorded
    # What each request asked, by article id (sent_digest). A later run uses an answer only
    # for the same question: the source may have revised the article since. Empty for a batch
    # saved before this was recorded; its answers are used as they are.
    sent: dict[str, str] = field(default_factory=dict)

    def answers(self, article_id: str, params: dict[str, Any]) -> bool:
        """Whether this batch holds the answer to this request."""
        if article_id not in self.custom_ids:
            return False
        digest = self.sent.get(article_id)
        return digest is None or digest == sent_digest(params)


def sent_digest(params: dict[str, Any]) -> str:
    """A fingerprint of what a request asks about: its messages (the article's text and, for
    a review, the rewrite). The policy and settings aren't part of it."""
    text = json.dumps(params["messages"], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode()).hexdigest()[:16]


# Called with each article id and its verdict (None: unusable) as soon as the verdict is final.
OnVerdict = Callable[[str, Verdict | None], None]


class BatchLedger(Protocol):
    """Where submitted batches are saved until their results are stored (the Store)."""

    def save_batch(self, batch: SavedBatch) -> None:
        """Save a batch as it is submitted."""

    def saved_batches(self, task: Task) -> list[SavedBatch]:
        """The task's saved batches, oldest first."""

    def mark_batch_collected(self, batch_id: str) -> None:
        """Note that a batch's results were read and their cost recorded."""

    def forget_answers(self, task: Task, *, keep: Collection[str] = ()) -> None:
        """Forget the task's saved batches, but for what they answer about the articles in
        `keep`."""


@runtime_checkable
class BatchClassifier(VerdictClassifier, Protocol):
    """A backend that can also classify many articles in one cheaper batch."""

    batch: bool

    def classify_batch(
        self,
        items: list[tuple[RawArticle, Source]],
        ledger: BatchLedger | None = None,
        on_verdict: OnVerdict | None = None,
    ) -> dict[str, Verdict | None]:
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
        short_rejects: bool | None = None,
        warm: bool | None = None,
    ) -> None:
        self.client = client or anthropic.Anthropic()
        self.meter = meter  # records each call's cost (costs.py); None in tests and the eval
        # Overridable so the eval can compare models; production uses the env defaults.
        self.model = model or MODEL
        self.effort: Effort = effort or EFFORT
        self.review = REVIEW if review is None else review
        self.batch = BATCH if batch is None else batch
        self.short_rejects = SHORT_REJECTS if short_rejects is None else short_rejects
        self.warm = WARM if warm is None else warm
        self.sleep = time.sleep  # replaced in tests

    # --- requests and answers, shared by single calls and batches ---------------------------

    def _classify_params(
        self, article: RawArticle, source: Source, *, short: bool | None = None
    ) -> dict[str, Any]:
        """The classify request. `short` (default: the classifier's setting) lets a reject
        reason end the answer."""
        params = self._whole_answer_params(article, source)
        if self.short_rejects if short is None else short:
            params["stop_sequences"] = REJECT_STOPS
        return params

    def _whole_answer_params(self, article: RawArticle, source: Source) -> dict[str, Any]:
        return {
            "model": self.model,
            "max_tokens": 4000,
            # The policy is identical for every article, so the cache point goes at its end.
            # (A request-level cache_control would land after the article, which differs
            # every call: every request paid to write the cache, none read it.)
            "system": [{"type": "text", "text": SYSTEM_PROMPT, "cache_control": CACHE}],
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
            "system": [{"type": "text", "text": REVIEW_PROMPT, "cache_control": CACHE}],
            "output_config": {
                "effort": self.effort,
                "format": {"type": "json_schema", "schema": Review.model_json_schema()},
            },
            "messages": [{"role": "user", "content": json.dumps(payload, ensure_ascii=False)}],
        }

    @staticmethod
    def _verdict_from(article: RawArticle, message: Any) -> Verdict | None:
        if message.stop_reason == "stop_sequence":
            rejection = _rejection_from(message)
            if rejection is None:
                log.info("classify for %s was stopped outside its decision", article.id)
            return rejection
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

    def classify(
        self, article: RawArticle, source: Source, *, short: bool | None = None
    ) -> Verdict | None:
        """Return a Verdict, or None if Claude declined or the output was unusable. `short`
        overrides the classifier's setting for this call (see _classify_params)."""
        try:
            with claude_call():
                response = self.client.beta.messages.create(
                    betas=["server-side-fallback-2026-07-01"],
                    # If a safety classifier declines (e.g. an article about a weapons
                    # program), the API retries on a fallback model in the same call.
                    fallbacks="default",
                    **self._classify_params(article, source, short=short),
                )
        except anthropic.RateLimitError:
            raise  # Let the pipeline back off; the SDK has already retried.
        except ACCOUNT_ERRORS as e:
            raise ClassifierUnavailable(account_problem(e)) from None
        except anthropic.APIStatusError as e:
            log.warning("classify failed for %s: %s %s", article.id, e.status_code, e.message)
            return None
        except anthropic.APIConnectionError as e:
            log.warning("classify connection error for %s: %s", article.id, e)
            return None
        self._record("classify", response)
        verdict = self._verdict_from(article, response)
        if verdict is None and response.stop_reason == "stop_sequence":
            # Stopped outside its decision: ask once more, for the whole answer.
            return self.classify(article, source, short=False)
        if verdict is not None and self.review and verdict.include:
            verdict = self._reviewed(article, source, verdict)
        return verdict

    def _reviewed(self, article: RawArticle, source: Source, verdict: Verdict) -> Verdict:
        """Run the slant reviewer on an included rewrite. A failure keeps the rewrite as is,
        except an account error, which leaves the article pending (ClassifierUnavailable)."""
        try:
            with claude_call():
                response = self.client.beta.messages.create(
                    **self._review_params(article, source, verdict)
                )
        except ACCOUNT_ERRORS as e:
            raise ClassifierUnavailable(account_problem(e)) from None
        except anthropic.APIError as e:
            log.warning("review failed for %s: %s", article.id, e)
            return verdict
        self._record("review", response)
        return self._apply_review(article, verdict, response)

    def _record(self, task: Task, message: Any, *, batch: bool = False) -> None:
        if self.meter is not None:
            self.meter.record(task, self.model, message, batch=batch)

    # --- batches: half price, results within minutes to hours --------------------------------

    def classify_batch(
        self,
        items: list[tuple[RawArticle, Source]],
        ledger: BatchLedger | None = None,
        on_verdict: OnVerdict | None = None,
    ) -> dict[str, Verdict | None]:
        """Classify many articles through the Message Batches API.

        Returns a verdict (or None for an unusable answer) per article id. Articles missing
        from the result were not processed (the batch timed out or failed) and stay pending.
        Batches can't use server-side fallbacks, so an article the model refuses is sent
        again as a single call, which has them. So is an answer stopped outside its decision,
        for the whole answer (_SINGLE_CALL).

        Each verdict also goes to on_verdict the moment it is final: a rejection when the
        classify batch is read, a single call's when it returns, an included story's when its
        review is applied. The caller stores it there.

        With a ledger, each batch is saved as it is submitted and cleared only after the last
        verdict was handed over. An ingest stopped on the way (a deploy) finds the saved batches
        on its next run and collects them for the articles still pending, rather than paying
        for the same requests again. So does one that couldn't finish an article, because the
        account was refused.
        """
        try:
            return self._classify_batch(items, ledger, on_verdict)
        except ACCOUNT_ERRORS as e:  # polling or reading a batch
            raise ClassifierUnavailable(account_problem(e)) from None

    def _classify_batch(
        self,
        items: list[tuple[RawArticle, Source]],
        ledger: BatchLedger | None,
        on_verdict: OnVerdict | None,
    ) -> dict[str, Verdict | None]:
        out: dict[str, Verdict | None] = {}

        def final(aid: str, verdict: Verdict | None) -> None:
            out[aid] = verdict
            if on_verdict is not None:
                on_verdict(aid, verdict)

        by_id = {a.id: (a, s) for a, s in items}
        answers = self._run_batch(
            "classify", {a.id: self._classify_params(a, s) for a, s in items}, ledger
        )
        refusals = [m.reason for m in answers.values() if isinstance(m, Refused)]
        to_review: dict[str, Verdict] = {}
        single: dict[str, bool | None] = {}  # sent again as a single call: its `short`
        for aid, message in answers.items():
            if isinstance(message, Refused):
                continue
            verdict = self._verdict_from(by_id[aid][0], message) if message is not None else None
            stop = getattr(message, "stop_reason", None)
            if verdict is None and stop in _SINGLE_CALL:
                single[aid] = _SINGLE_CALL[stop]
            elif self.review and verdict is not None and verdict.include:
                to_review[aid] = verdict
            else:
                final(aid, verdict)
        # Only these answers are still needed. Kept, the others would be read again by a later run
        # if this one is stopped: a refusal as if it were new, a failed request counted twice.
        if ledger is not None:
            ledger.forget_answers("classify", keep={*to_review, *single})
        held = self._ask_again(single, by_id, final)
        held |= self._review_batch(to_review, by_id, ledger, final)
        if ledger is not None:
            ledger.forget_answers("classify", keep=held)
            ledger.forget_answers("review")
        # Raised after the verdicts are stored, so that a refused request doesn't hold back
        # answers already paid for. (A refusal to poll or read a batch ends the run at once.)
        if reason := next(iter([*refusals, *held.values()]), None):
            raise ClassifierUnavailable(reason)
        return out

    def _ask_again(
        self,
        single: dict[str, bool | None],
        by_id: dict[str, tuple[RawArticle, Source]],
        final: OnVerdict,
    ) -> dict[str, str]:
        """Send each article as a single call, review included, with its `short`. Once the account
        is refused, returns them with the reason: a later run sends those that are still pending."""
        try:
            for aid, short in single.items():
                final(aid, self.classify(*by_id[aid], short=short))
        except ClassifierUnavailable as e:
            return dict.fromkeys(single, str(e))
        return {}

    def _review_batch(
        self,
        rewrites: dict[str, Verdict],
        by_id: dict[str, tuple[RawArticle, Source]],
        ledger: BatchLedger | None,
        final: OnVerdict,
    ) -> dict[str, str]:
        """Hand over the included rewrites after the slant reviewer. One whose review failed is
        kept as classified. One whose review was refused for the account's sake is held back, as
        it's never published without it: returned with the reason, to be reviewed by a later
        run."""
        reviews = self._run_batch(
            "review",
            {aid: self._review_params(*by_id[aid], v) for aid, v in rewrites.items()},
            ledger,
        )
        held = {}
        for aid, classified in rewrites.items():
            message = reviews.get(aid)  # none: the review batch failed
            if isinstance(message, Refused):
                held[aid] = message.reason
            elif message is None:
                final(aid, classified)
            else:
                final(aid, self._apply_review(by_id[aid][0], classified, message))
        return held

    def _run_batch(
        self, task: Task, requests: dict[str, dict[str, Any]], ledger: BatchLedger | None
    ) -> dict[str, Any]:
        """Answer one task's requests through batches: first any batch an earlier run saved
        that answers some of them, then a new batch for the rest. A saved answer counts only
        for the request it was given to: an article the source revised since is asked again,
        from its new text. Returns each succeeded request's message, Refused for one the account
        was refused for, or None for one that errored otherwise or expired; ids missing from
        the result weren't run. When the new batch is refused, the saved ones are still read."""
        if not requests:
            return {}
        # Which requests each saved batch answers. A batch that holds only answers to old
        # text is still collected, so its cost is recorded.
        saved: list[tuple[SavedBatch, set[str]]] = []
        oldest = datetime.now(UTC) - RESULTS_KEPT
        for b in ledger.saved_batches(task) if ledger is not None else []:
            if b.submitted_at > oldest and not requests.keys().isdisjoint(b.custom_ids):
                saved.append((b, {i for i, p in requests.items() if b.answers(i, p)}))
        covered = {i for _, ids in saved for i in ids}
        rest = {i: p for i, p in requests.items() if i not in covered}
        stale = sum(len(requests.keys() & set(b.custom_ids)) - len(ids) for b, ids in saved)
        if stale:
            log.info("%d saved %s answer(s) are for text revised since; asking again", stale, task)
        if saved:
            log.info("resuming %d %s batch(es) from an earlier run", len(saved), task)
        out: dict[str, Any] = {}
        try:
            out = self._warm_up(task, rest)
            rest = {i: p for i, p in rest.items() if i not in out}
            new = self._submit(task, rest, ledger) if rest else None
            if new is not None:
                saved.append((new, set(rest)))
        except ACCOUNT_ERRORS as e:
            out.update(dict.fromkeys(rest, Refused(account_problem(e))))
        for batch, ids in saved:
            answers = self._collect(batch, ledger)
            out.update((i, m) for i, m in answers.items() if i in ids)
        return out

    def _warm_up(self, task: Task, requests: dict[str, dict[str, Any]]) -> dict[str, Any]:
        """Before a new batch goes out with a cold cache, send its first request alone (#114).

        Returns that request's message by id, to leave out of the batch, or nothing: warming
        is off, the cache is likely warm, or the call failed and the request stays in the batch.

        A batch's requests run at once, so with a cold cache most of them pay to write the
        policy and none read it. A single call that has answered leaves the policy cached for
        the rest. The call is the batch request as it is, so it writes the entry the batch
        reads: the same model, policy, effort and output format, and no fallbacks, which
        batches can't have. A refusal is handled like a batch's. It is billed at the full price,
        not the batch's half, and recorded as a single call.

        Its answer is kept in memory until the batch is read. An ingest stopped while it waits
        asks that one request again on its next run."""
        if not self.warm or len(requests) <= 1 or not self._cold(task):  # one request: no rest
            return {}
        aid, params = next(iter(requests.items()))
        try:
            with claude_call():
                message = self.client.beta.messages.create(**params)
        except anthropic.RateLimitError:
            raise
        except ACCOUNT_ERRORS:
            raise  # _run_batch marks the requests refused
        except anthropic.APIError as e:
            log.warning("warming the cache for the %s batch failed: %s", task, e)
            return {}
        self._record(task, message)
        usage = Usage.of(message)
        if usage is not None:
            log.info(
                "warmed the cache for the %s batch: %d tokens written, %d read",
                task,
                usage.cache_write,
                usage.cache_read,
            )
        return {aid: message}

    def _cold(self, task: Task) -> bool:
        """Whether the task's policy has likely left the prompt cache: no call of the task was
        recorded in the last WARM_AFTER. Without a meter nothing is recorded, so nothing says
        it is cold. A batch's calls are recorded when its results are read, which can be later
        than they ran, so this can call a cold cache warm; then the batch runs cold, as it
        would without warming."""
        if self.meter is None:
            return False
        return not self.meter.used_since(task, datetime.now(UTC) - WARM_AFTER)

    def _submit(
        self, task: Task, requests: dict[str, dict[str, Any]], ledger: BatchLedger | None
    ) -> SavedBatch | None:
        try:
            with claude_call():
                created = self.client.messages.batches.create(
                    requests=cast(Any, [{"custom_id": i, "params": p} for i, p in requests.items()])
                )
        except anthropic.RateLimitError:
            raise
        except ACCOUNT_ERRORS:
            raise  # _run_batch marks the requests refused
        except anthropic.APIError as e:
            log.warning("batch create failed: %s", e)
            return None
        batch = SavedBatch(
            created.id,
            task,
            list(requests),
            datetime.now(UTC),
            sent={i: sent_digest(p) for i, p in requests.items()},
        )
        if ledger is not None:
            ledger.save_batch(batch)
        log.info("batch %s submitted with %d requests", batch.id, len(requests))
        return batch

    def _wait(self, batch: SavedBatch) -> bool:
        """Wait for a batch to end; False if it can't be read this run.

        A batch still running after BATCH_TIMEOUT_S is canceled, then read once it ends: the
        requests that finished are billed, so their answers are used. The rest come back
        canceled and stay pending."""
        deadline = batch.submitted_at + timedelta(seconds=BATCH_TIMEOUT_S)
        cancel_polls: int | None = None  # polls since canceling
        failures = 0  # failed polls in a row
        while True:
            try:
                status = self._retrieve(batch.id)
            except anthropic.NotFoundError:  # a saved batch from another account, or long gone
                log.warning("batch %s not found; its requests are sent again next run", batch.id)
                return False
            if status is None:
                failures += 1
                if failures >= POLL_FAILURES:
                    raise BatchUnreadable(f"batch {batch.id} failed {failures} polls in a row")
                self.sleep(BATCH_POLL_S)
                continue
            failures = 0
            if status.processing_status == "ended":
                return True
            if cancel_polls is None and datetime.now(UTC) > deadline:
                log.warning(
                    "batch %s not done after %ss; canceling, keeping what finished",
                    batch.id,
                    BATCH_TIMEOUT_S,
                )
                try:
                    self.client.messages.batches.cancel(batch.id)
                except anthropic.APIError as e:  # already ending, or canceled by a run before
                    log.warning("batch %s cancel failed: %s", batch.id, e)
                cancel_polls = 0
            elif cancel_polls is not None:
                if cancel_polls >= CANCEL_POLLS:
                    log.warning(
                        "batch %s still not ended after canceling; its requests are sent "
                        "again next run",
                        batch.id,
                    )
                    return False
                cancel_polls += 1
            self.sleep(BATCH_POLL_S)

    def _retrieve(self, batch_id: str) -> Any:
        """One poll: the batch's status, or None if the poll failed for a passing reason."""
        try:
            with claude_call():
                return self.client.messages.batches.retrieve(batch_id)
        except anthropic.NotFoundError, anthropic.RateLimitError:
            raise
        except ACCOUNT_ERRORS:
            raise  # classify_batch stops the run
        except (anthropic.APIError, httpx.HTTPError) as e:
            log.warning("polling batch %s failed: %s", batch_id, e)
            return None

    def _collect(self, batch: SavedBatch, ledger: BatchLedger | None) -> dict[str, Any]:
        """Wait for one batch and read its results. Its cost is recorded the first time.

        Every result is read before any is used or priced: a stream that breaks partway
        raises BatchUnreadable with nothing recorded, so the next run, reading the whole batch,
        records its cost once."""
        if not self._wait(batch):
            return {}
        try:
            with claude_call():
                results = list(self.client.messages.batches.results(batch.id))
        except anthropic.RateLimitError:
            raise
        except ACCOUNT_ERRORS:
            raise  # classify_batch stops the run
        except (anthropic.APIError, httpx.HTTPError) as e:
            raise BatchUnreadable(f"batch {batch.id}'s results couldn't be read: {e}") from e
        out: dict[str, Any] = {}
        for result in results:
            if result.result.type == "succeeded":
                out[result.custom_id] = result.result.message
                if not batch.collected:
                    self._record(batch.task, result.result.message, batch=True)
            elif result.result.type in ("errored", "expired"):
                out[result.custom_id] = _refusal(result.result)
            # canceled: not run, stays pending
        if ledger is not None and not batch.collected:
            ledger.mark_batch_collected(batch.id)
        return out


def _refusal(result: Any) -> Refused | None:
    """Why a request failed that the API took in a batch and then refused because the account
    can't pay for it. None for one that failed by itself."""
    if result.type != "errored":
        return None
    error = result.error.error
    if error.type != "billing_error" and not out_of_credit(error.message):
        return None
    return Refused(f"Claude API refused a batch's requests: {error.message}")


def _normalize(v: Verdict) -> Verdict:
    """Clamp scores and keep include/category/reason mutually consistent."""
    substance = min(5, max(1, v.substance))
    sensationalism = min(5, max(1, v.sensationalism))
    include = v.include and v.category != "none" and v.reject_reason == "none"
    sports = include and v.category == "sports"
    leagues = list(dict.fromkeys(v.leagues))[:MAX_TAGS] if sports else []
    return v.model_copy(
        update={
            "substance": substance,
            "sensationalism": sensationalism,
            "include": include,
            "category": v.category if include else "none",
            "topics": list(dict.fromkeys(v.topics))[:MAX_TAGS],
            # Leagues and teams only mean something on sports stories.
            "leagues": leagues,
            # As the final scores name them, so following a team adds its scores (#171).
            "teams": official_teams(clean_names(v.teams), leagues) if sports else [],
            "regions": clean_regions(v.regions),
        }
    )
