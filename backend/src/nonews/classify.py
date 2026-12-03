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
from pathlib import Path
from typing import Any, Literal, Protocol, cast, get_args

import anthropic
from pydantic import BaseModel, ConfigDict, ValidationError

from .fetch import RawArticle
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
# The slant reviewer: a second call that checks each included rewrite against fixed balance
# standards and corrects it. Off until it passes the release rule.
REVIEW = os.environ.get("NONEWS_REVIEW", "0") == "1"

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
    topics: list[str]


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


class Classifier:
    """Wraps the Anthropic client so the pipeline and tests can swap it out."""

    workers = 4

    def __init__(
        self,
        client: anthropic.Anthropic | None = None,
        model: str | None = None,
        effort: Effort | None = None,
        review: bool | None = None,
    ) -> None:
        self.client = client or anthropic.Anthropic()
        # Overridable so the eval can compare models; production uses the env defaults.
        self.model = model or MODEL
        self.effort: Effort = effort or EFFORT
        self.review = REVIEW if review is None else review

    def classify(self, article: RawArticle, source: Source) -> Verdict | None:
        """Return a Verdict, or None if Claude declined or the output was unusable."""
        try:
            response = self.client.beta.messages.create(
                model=self.model,
                max_tokens=4000,
                betas=["server-side-fallback-2026-07-01"],
                # If a safety classifier declines (e.g. an article about a weapons
                # program), the API retries on a fallback model in the same call.
                fallbacks="default",
                # The policy is identical for every article, so the cache point goes at its
                # end. (A request-level cache_control would land after the article, which
                # differs every call: every request paid to write the cache, none read it.)
                system=[
                    {"type": "text", "text": SYSTEM_PROMPT, "cache_control": {"type": "ephemeral"}}
                ],
                output_config={
                    "effort": self.effort,
                    "format": {"type": "json_schema", "schema": _verdict_schema()},
                },
                messages=[{"role": "user", "content": build_user_message(article, source)}],
            )
        except anthropic.RateLimitError:
            raise  # Let the pipeline back off; the SDK has already retried.
        except anthropic.APIStatusError as e:
            log.warning("classify failed for %s: %s %s", article.id, e.status_code, e.message)
            return None
        except anthropic.APIConnectionError as e:
            log.warning("classify connection error for %s: %s", article.id, e)
            return None

        if response.stop_reason != "end_turn":
            log.info("classify for %s stopped with %s", article.id, response.stop_reason)
            return None

        text = next((b.text for b in response.content if b.type == "text"), None)
        if text is None:
            return None
        try:
            verdict = Verdict.model_validate_json(text)
        except ValidationError as e:
            log.warning("invalid verdict for %s: %s", article.id, e)
            return None
        verdict = _normalize(verdict)
        if self.review and verdict.include:
            verdict = self._reviewed(article, source, verdict)
        return verdict

    def _reviewed(self, article: RawArticle, source: Source, verdict: Verdict) -> Verdict:
        """Run the slant reviewer on an included rewrite. Any failure keeps the rewrite as is."""
        payload = {
            "source": json.loads(build_user_message(article, source)),
            "rewrite": {f: getattr(verdict, f) for f in REWRITE_FIELDS},
        }
        try:
            response = self.client.beta.messages.create(
                model=self.model,
                max_tokens=4000,
                system=[
                    {"type": "text", "text": REVIEW_PROMPT, "cache_control": {"type": "ephemeral"}}
                ],
                output_config={
                    "effort": self.effort,
                    "format": {"type": "json_schema", "schema": Review.model_json_schema()},
                },
                messages=[{"role": "user", "content": json.dumps(payload, ensure_ascii=False)}],
            )
        except anthropic.APIError as e:
            log.warning("review failed for %s: %s", article.id, e)
            return verdict
        text = next((b.text for b in response.content if b.type == "text"), None)
        if response.stop_reason != "end_turn" or text is None:
            log.info("review for %s stopped with %s", article.id, response.stop_reason)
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


def _normalize(v: Verdict) -> Verdict:
    """Clamp scores and keep include/category/reason mutually consistent."""
    substance = min(5, max(1, v.substance))
    sensationalism = min(5, max(1, v.sensationalism))
    include = v.include and v.category != "none" and v.reject_reason == "none"
    return v.model_copy(
        update={
            "substance": substance,
            "sensationalism": sensationalism,
            "include": include,
            "category": v.category if include else "none",
            "topics": [t.strip().lower() for t in v.topics if t.strip()][:4],
        }
    )
