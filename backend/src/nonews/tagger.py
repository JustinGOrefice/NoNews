"""Hidden balance tags (Philosophy 2.1 and 2.3, roadmap item 9).

A separate call after the editorial classifier tags each article it judged:
- topics, for every judged article, included or rejected, so the silent-gap check compares
  topics from one judge on both sides;
- who decided and whose cause the outcome advances, for published Decisions and Good News;
- the kind of body that decided, for published Decisions.

The tags are counted by `nonews balance` and never shown to readers.

A second, smaller call judges each published story's format, quick update or long read (roadmap
item 11). The format is public: the app moves a reader's preferred format up within each group
of a section. It has its own call because adding it to the tagging call made the side tags
less steady (eval runs t7 and t8 against t4 and t9, 2026-12-05). They live in their own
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
from anthropic.types import TextBlockParam
from pydantic import BaseModel, ConfigDict, ValidationError

from .classify import CACHE, Effort
from .costs import ACCOUNT_ERRORS, Meter, account_problem, claude_call, server_down
from .fetch import RawArticle
from .interests import Topic
from .sources import Source
from .who_governs import GOVERNMENTS, prompt_lines

log = logging.getLogger(__name__)

Side = Literal["left", "right", "both", "none"]
CauseSide = Literal["left", "right", "neither"]
Body = Literal[
    "government", "legislature", "court", "independent", "international", "voters", "other"
]
# An election result is the voters' decision, not a side's or NoNews's: it has no side and
# advances no cause, so a wave election can't trigger the 60/40 review (issue #219).
ELECTORATE: Body = "voters"
Format = Literal["quick", "long"]
# Where the classifier put the article: its section if published, otherwise "rejected".
Section = Literal["decisions", "good_news", "deep_dives", "sports", "rejected"]
SIDED_SECTIONS = ("decisions", "good_news")
MAX_TOPICS = 3

# Haiku for both (owner decision, 2026-12-05: the cheap model, refined until it is accurate).
# Separate settings so sides can move to a larger model if the eval (evals/tagger) calls for it.
SIDE_MODEL = os.environ.get("NONEWS_TAG_SIDE_MODEL", "claude-haiku-5-5")
TOPIC_MODEL = os.environ.get("NONEWS_TAG_TOPIC_MODEL", "claude-haiku-5-5")
FORMAT_MODEL = os.environ.get("NONEWS_FORMAT_MODEL", "claude-haiku-5-5")
EFFORT: Effort = "low"
TAG_WORKERS = 4


def _prompt(name: str) -> str:
    text = (Path(__file__).parent / name).read_text()
    return re.sub(r"<!--.*?-->\s*", "", text, flags=re.DOTALL)


# The policy, then the owner's table of who governs each country NoNews carries (who_governs.md),
# so a government's side doesn't rest on what the model remembers.
TAG_PROMPT = f"{_prompt('tagging_policy.md').rstrip()}\n\n{prompt_lines(GOVERNMENTS)}\n"
FORMAT_PROMPT = _prompt("format_policy.md")
# The tagging policy (about 1,800 tokens with the table) goes with every judged article, so it is
# cached for an hour, as the classifier's policies are (classify.CACHE): each run reads what the
# last one left. The format policy is sent plain. At about 390 tokens it is under Haiku 5.5's
# minimum for caching (512), and a marker on it would be ignored without an error.
TAG_SYSTEM: list[TextBlockParam] = [{"type": "text", "text": TAG_PROMPT, "cache_control": CACHE}]


class Tags(BaseModel):
    model_config = ConfigDict(extra="forbid")

    topics: list[Topic]
    decided_by: Side
    advances: CauseSide
    body: Body


def tag_schema() -> dict[str, Any]:
    return Tags.model_json_schema()


class FormatAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    format: Format


def format_schema() -> dict[str, Any]:
    return FormatAnswer.model_json_schema()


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
    """Keep each tag only where it is counted. A story the voters decided (an election result)
    has no side whatever the side tags say: the policy asks for that too, and this holds it
    when the model names the voters but slips on a side tag."""
    sided = section in SIDED_SECTIONS and tags.body != ELECTORATE
    return Tags(
        topics=list(dict.fromkeys(tags.topics))[:MAX_TOPICS],
        decided_by=tags.decided_by if sided else "none",
        advances=tags.advances if sided else "neither",
        body=tags.body if section == "decisions" else "other",
    )


class TaggerUnavailable(Exception):  # noqa: N818 - reads naturally at raise sites
    """The API is rate limiting us, refusing the account or down; stop and tag the rest next
    run."""


class Tagger:
    workers = TAG_WORKERS

    def __init__(  # noqa: PLR0913 - optional settings are keyword-only
        self,
        client: anthropic.Anthropic | None = None,
        meter: Meter | None = None,
        *,
        side_model: str = SIDE_MODEL,
        topic_model: str = TOPIC_MODEL,
        format_model: str = FORMAT_MODEL,
        effort: Effort = EFFORT,
    ) -> None:
        self.client = client or anthropic.Anthropic()
        self.meter = meter
        self.side_model = side_model
        self.topic_model = topic_model
        self.format_model = format_model
        self.effort = effort

    def model_for(self, section: Section) -> str:
        return self.side_model if section in SIDED_SECTIONS else self.topic_model

    def tag(self, article: RawArticle, source: Source, section: Section) -> tuple[Tags, str] | None:
        """The article's tags and the model that gave them, or None if the call failed."""
        answer = self._ask("tag", Tags, (article, source, section))
        if answer is None:
            return None
        tags, model = answer
        return normalize(tags, section), model

    def format(self, article: RawArticle, source: Source, section: Section) -> Format | None:
        """A published story's format, or None if the call failed."""
        answer = self._ask("format", FormatAnswer, (article, source, section))
        return answer[0].format if answer is not None else None

    def _ask[M: BaseModel](
        self,
        task: Literal["tag", "format"],
        answer: type[M],
        item: tuple[RawArticle, Source, Section],
    ) -> tuple[M, str] | None:
        """One structured call: the parsed answer and the model that gave it."""
        article, source, section = item
        model: str
        system: str | list[TextBlockParam]
        if task == "tag":
            model, system = self.model_for(section), TAG_SYSTEM
        else:
            model, system = self.format_model, FORMAT_PROMPT
        try:
            with claude_call():
                message = self.client.messages.create(
                    model=model,
                    max_tokens=400,
                    system=system,
                    output_config={
                        "effort": self.effort,
                        "format": {"type": "json_schema", "schema": answer.model_json_schema()},
                    },
                    messages=[
                        {"role": "user", "content": build_tag_message(article, source, section)}
                    ],
                )
        except anthropic.RateLimitError as e:
            raise TaggerUnavailable(str(e)) from e
        except ACCOUNT_ERRORS as e:
            raise TaggerUnavailable(account_problem(e)) from None
        except anthropic.APIError as e:
            if server_down(e):  # not the article's fault: stop, and count nothing against it
                raise TaggerUnavailable(f"Claude unavailable: {e}") from e
            log.warning("%s failed for %s: %s", task, article.id, e)
            return None
        if self.meter is not None:
            self.meter.record(task, model, message)
        text = next((b.text for b in message.content if b.type == "text"), None)
        if message.stop_reason != "end_turn" or text is None:
            log.warning("%s for %s stopped with %s", task, article.id, message.stop_reason)
            return None
        try:
            parsed = answer.model_validate_json(text)
        except ValidationError as e:
            log.warning("invalid %s answer for %s: %s", task, article.id, e)
            return None
        served = getattr(message, "model", None)
        return parsed, served if isinstance(served, str) and served else model


def section_of(status: str, category: str | None) -> Section:
    """Where the classifier put an article, from its stored status and category."""
    if status == "included" and category in get_args(Section):
        return cast("Section", category)
    return "rejected"
