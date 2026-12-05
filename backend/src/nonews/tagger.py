"""Hidden balance tags (Philosophy 2.1 and 2.3, roadmap item 9).

A separate call after the editorial classifier tags each article it judged:
- topics, for every judged article, included or rejected, so the silent-gap check compares
  topics from one judge on both sides;
- who decided and whose cause the outcome advances, for published Decisions and Good News;
- the kind of body that decided, for published Decisions.

The tags are counted by `nonews balance` and never shown to readers. They live in their own
call because asking the classifier for them made its rewrites of mirrored stories drift apart
(eval runs v92/v93, 2026-12-05). The tagger reads the source's own headline and summary, never
the rewrite, plus the section the classifier chose.
"""

from __future__ import annotations

import json
import logging
import os
import re
from pathlib import Path
from typing import Any, Literal, cast, get_args

import anthropic
from pydantic import BaseModel, ConfigDict, ValidationError

from .classify import Effort
from .costs import Meter
from .fetch import RawArticle
from .interests import Topic
from .sources import Source

log = logging.getLogger(__name__)

Side = Literal["left", "right", "both", "none"]
CauseSide = Literal["left", "right", "neither"]
Body = Literal["government", "legislature", "court", "independent", "international", "other"]
# Where the classifier put the article: its section if published, otherwise "rejected".
Section = Literal["decisions", "good_news", "deep_dives", "sports", "rejected"]
SIDED_SECTIONS = ("decisions", "good_news")
MAX_TOPICS = 3

# Haiku for both (owner decision, 2026-12-05: the cheap model, refined until it is accurate).
# Separate settings so sides can move to a larger model if the eval (evals/tagger) calls for it.
SIDE_MODEL = os.environ.get("NONEWS_TAG_SIDE_MODEL", "claude-haiku-5-5")
TOPIC_MODEL = os.environ.get("NONEWS_TAG_TOPIC_MODEL", "claude-haiku-5-5")
EFFORT: Effort = "low"
TAG_WORKERS = 4


def _prompt() -> str:
    text = (Path(__file__).parent / "tagging_policy.md").read_text()
    return re.sub(r"<!--.*?-->\s*", "", text, flags=re.DOTALL)


TAG_PROMPT = _prompt()


class Tags(BaseModel):
    model_config = ConfigDict(extra="forbid")

    topics: list[Topic]
    decided_by: Side
    advances: CauseSide
    body: Body


def tag_schema() -> dict[str, Any]:
    return Tags.model_json_schema()


def build_tag_message(article: RawArticle, source: Source, section: Section) -> str:
    return json.dumps(
        {
            "source": source.name,
            "source_kind": source.kind,
            "headline": article.title,
            "summary": article.description or "(no summary provided)",
            "published": article.published_at.date().isoformat(),
            "section": section,
        },
        ensure_ascii=False,
    )


def normalize(tags: Tags, section: Section) -> Tags:
    """Keep each tag only where it is counted."""
    sided = section in SIDED_SECTIONS
    return Tags(
        topics=list(dict.fromkeys(tags.topics))[:MAX_TOPICS],
        decided_by=tags.decided_by if sided else "none",
        advances=tags.advances if sided else "neither",
        body=tags.body if section == "decisions" else "other",
    )


class TaggerUnavailable(Exception):  # noqa: N818 - reads naturally at raise sites
    """The API is rate limiting us; stop and tag the rest next run."""


class Tagger:
    workers = TAG_WORKERS

    def __init__(
        self,
        client: anthropic.Anthropic | None = None,
        meter: Meter | None = None,
        *,
        side_model: str = SIDE_MODEL,
        topic_model: str = TOPIC_MODEL,
        effort: Effort = EFFORT,
    ) -> None:
        self.client = client or anthropic.Anthropic()
        self.meter = meter
        self.side_model = side_model
        self.topic_model = topic_model
        self.effort = effort

    def model_for(self, section: Section) -> str:
        return self.side_model if section in SIDED_SECTIONS else self.topic_model

    def tag(self, article: RawArticle, source: Source, section: Section) -> tuple[Tags, str] | None:
        """The article's tags and the model that gave them, or None if the call failed."""
        model = self.model_for(section)
        try:
            message = self.client.messages.create(
                model=model,
                max_tokens=400,
                system=TAG_PROMPT,
                output_config={
                    "effort": self.effort,
                    "format": {"type": "json_schema", "schema": tag_schema()},
                },
                messages=[{"role": "user", "content": build_tag_message(article, source, section)}],
            )
        except anthropic.RateLimitError as e:
            raise TaggerUnavailable(str(e)) from e
        except anthropic.APIError as e:
            log.warning("tagging failed for %s: %s", article.id, e)
            return None
        if self.meter is not None:
            self.meter.record("tag", model, message)
        text = next((b.text for b in message.content if b.type == "text"), None)
        if message.stop_reason != "end_turn" or text is None:
            log.warning("tagging %s stopped with %s", article.id, message.stop_reason)
            return None
        try:
            tags = Tags.model_validate_json(text)
        except ValidationError as e:
            log.warning("invalid tags for %s: %s", article.id, e)
            return None
        served = getattr(message, "model", None)
        return normalize(tags, section), served if isinstance(served, str) and served else model


def section_of(status: str, category: str | None) -> Section:
    """Where the classifier put an article, from its stored status and category."""
    if status == "included" and category in get_args(Section):
        return cast("Section", category)
    return "rejected"
