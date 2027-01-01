"""Merge coverage of the same event from several sources into one story.

Runs after classification, on included articles only, so the classifier and its eval are
unaffected. For each newly included article, word overlap finds candidate stories among
recently included ones in the same section; a small Claude call then decides which, if any,
reports the same event. The feed shows each story once, led by its best version, with links
to the other versions (see Store.feed).
"""

from __future__ import annotations

import json
import logging
import math
import os
import re
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Protocol

import anthropic
from pydantic import BaseModel, ConfigDict, ValidationError

from .costs import ACCOUNT_ERRORS, Meter, account_problem, claude_call, server_down
from .sources import SOURCES_BY_ID

log = logging.getLogger(__name__)

MATCH_MODEL = os.environ.get("NONEWS_MATCH_MODEL", "claude-haiku-5-5")
WINDOW = timedelta(days=3)  # versions of one event are published within this of each other
CANDIDATE_MIN = 0.15  # word-overlap score for a story to be shown to the matcher
STRICT_MIN = 0.45  # without a matcher (local backend), merge only near-identical wording
MAX_CANDIDATES = 5

_STOP_WORDS = (
    "the a an of to in and for on with at by from is are was were be been as it its that "
    "this these has have had after over new says said will would his her their they he she "
    "but or not more than into about how why what who which when where can could may also "
    "just one two up out"
)
_STOP = frozenset(_STOP_WORDS.split())
MIN_WORD = 3  # shorter words are mostly noise
_WORD = re.compile(r"[a-z0-9']+")

MATCH_PROMPT = """\
You decide whether news articles report the same event.

An event is one specific happening: a vote, a ruling, a hearing, a game, a study's release, an
announcement, a disaster. Two articles report the same event when they cover that one
happening, even from different angles: a recap, "key takeaways", a video of it, an explainer
published alongside it.

They are different events when one is:
- a later development: a reaction, a new statement, the next step in a process (a bill passing
  the House and later the Senate are two events);
- a different game, case, study or announcement, even on the same subject;
- a broader piece on the subject that isn't about that one happening.

You get one new article and numbered candidates. Answer with the number of the candidate that
reports the same event as the new article, or 0 if none does. When unsure, answer 0: showing a
story twice is better than hiding one inside another."""


@dataclass(frozen=True)
class Item:
    """An included article, as the merge step sees it."""

    id: str
    source_id: str
    category: str
    published_at: datetime
    original_title: str
    description: str
    headline: str
    summary: str
    story_id: str | None

    def text(self) -> str:
        return f"{self.original_title} {self.original_title} {self.headline} {self.summary}"

    @property
    def scope(self) -> str | None:
        """The region of a local source ("us-oh"); None for national sources."""
        source = SOURCES_BY_ID.get(self.source_id)
        return source.scope if source else None

    def brief(self) -> dict[str, str]:
        return {
            "source": self.source_id,
            "published": self.published_at.date().isoformat(),
            "headline": self.original_title,
            "summary": self.description or self.summary,
        }


class Matcher(Protocol):
    def same_event(self, item: Item, candidates: list[Item]) -> int | None:
        """Index into candidates of the same event, or None. Raises on a failed call."""


class Match(BaseModel):
    model_config = ConfigDict(extra="forbid")

    same_as: int


class ClaudeMatcher:
    def __init__(
        self,
        client: anthropic.Anthropic | None = None,
        model: str | None = None,
        meter: Meter | None = None,
    ):
        self.client = client or anthropic.Anthropic()
        self.model = model or MATCH_MODEL
        self.meter = meter

    def same_event(self, item: Item, candidates: list[Item]) -> int | None:
        payload = {
            "new_article": item.brief(),
            "candidates": {str(i + 1): c.brief() for i, c in enumerate(candidates)},
        }
        with claude_call():
            message = self.client.messages.create(
                model=self.model,
                max_tokens=1000,
                system=MATCH_PROMPT,
                output_config={
                    "effort": "low",
                    "format": {"type": "json_schema", "schema": Match.model_json_schema()},
                },
                messages=[{"role": "user", "content": json.dumps(payload, ensure_ascii=False)}],
            )
        if self.meter is not None:
            self.meter.record("match", self.model, message)
        text = next((b.text for b in message.content if b.type == "text"), None)
        if message.stop_reason != "end_turn" or text is None:
            raise ValueError(f"match stopped with {message.stop_reason}")
        try:
            n = Match.model_validate_json(text).same_as
        except ValidationError as e:
            raise ValueError(f"invalid match answer: {e}") from e
        return n - 1 if 1 <= n <= len(candidates) else None


def _vectors(items: list[Item]) -> dict[str, dict[str, float]]:
    """Unit-length TF-IDF vectors over the given items."""
    counts = {
        i.id: Counter(
            w for w in _WORD.findall(i.text().lower()) if w not in _STOP and len(w) >= MIN_WORD
        )
        for i in items
    }
    df = Counter(w for c in counts.values() for w in c)
    out = {}
    for aid, c in counts.items():
        # Smoothed, so words shared by every article still count a little.
        v = {w: n * (math.log((1 + len(items)) / (1 + df[w])) + 1) for w, n in c.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        out[aid] = {w: x / norm for w, x in v.items()}
    return out


def _similarity(a: dict[str, float], b: dict[str, float]) -> float:
    return sum(x * b.get(w, 0.0) for w, x in a.items())


def candidates(item: Item, pool: list[Item]) -> list[tuple[float, Item]]:
    """The best-matching version of each grouped story in item's section, best first.
    pool is every included article near item's date; all of it feeds the word weights."""
    vecs = _vectors([item, *(p for p in pool if p.id != item.id)])
    best: dict[str, tuple[float, Item]] = {}
    for p in pool:
        # Local stories only join stories from the same place, so a state's law never
        # becomes part of a national story that every reader sees (or the reverse).
        if (
            p.story_id is None
            or p.id == item.id
            or p.category != item.category
            or p.scope != item.scope
        ):
            continue
        score = _similarity(vecs[item.id], vecs[p.id])
        if score >= CANDIDATE_MIN and score > best.get(p.story_id, (0.0, p))[0]:
            best[p.story_id] = (score, p)
    return sorted(best.values(), key=lambda sp: -sp[0])[:MAX_CANDIDATES]


def choose_story(item: Item, pool: list[Item], matcher: Matcher | None) -> str:
    """The story id item belongs to: an existing story's, or its own id for a new story."""
    found = candidates(item, pool)
    if not found:
        return item.id
    if matcher is None:
        score, top = found[0]
        return top.story_id if score >= STRICT_MIN and top.story_id else item.id
    index = matcher.same_event(item, [c for _, c in found])
    story = found[index][1].story_id if index is not None else None
    return story or item.id


class StoryStore(Protocol):
    def ungrouped(self) -> list[Item]:
        """Included articles not yet assigned to a story, oldest first."""

    def included_between(self, start: datetime, end: datetime) -> list[Item]:
        """Every included article published in [start, end]."""

    def set_story(self, article_id: str, story_id: str) -> None:
        """Assign an article to a story."""

    def match_failed(self, article_id: str) -> bool:
        """Count a failed match; True if the article gave up and became its own story."""


def group_stories(store: StoryStore, matcher: Matcher | None) -> tuple[int, int]:
    """Assign every newly included article to a story. Returns (merged, failed): articles
    that joined an existing story, and articles whose matcher call failed. Ungrouped articles
    still appear in the feed, as their own story. A failed article is tried again next run, up
    to MAX_ATTEMPTS, then becomes its own story for good (#163). A rate limit, an account
    problem or Claude being down stops grouping for this run without counting against any
    article."""
    merged = failed = 0
    for item in store.ungrouped():  # oldest first, so each joins stories published before it
        pool = store.included_between(item.published_at - WINDOW, item.published_at + WINDOW)
        try:
            story = choose_story(item, pool, matcher)
        except anthropic.RateLimitError as e:
            log.warning("matcher rate limited (%s); grouping the rest next run", e)
            break
        except ACCOUNT_ERRORS as e:
            log.warning("%s; grouping the rest next run", account_problem(e))
            break
        except (anthropic.APIError, ValueError) as e:
            if isinstance(e, anthropic.APIError) and server_down(e):
                log.warning("matcher unavailable (%s); grouping the rest next run", e)
                break
            failed += 1
            gave_up = store.match_failed(item.id)
            then = "left as its own story" if gave_up else "tried again next run"
            log.warning("story match failed for %s (%s): %s", item.id, then, e)
            continue
        store.set_story(item.id, story)
        merged += story != item.id
    return merged, failed
