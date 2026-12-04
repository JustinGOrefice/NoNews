"""A cheap screen for local laws before the editorial classifier.

State legislatures enact tens of thousands of laws a year, and most are routine: naming a
road, a commemoration, a technical fix. Free title rules drop the obvious ones; a Haiku check
passes only laws that may change things for many people in the state to the Opus classifier.
The screen errs toward passing: the classifier makes the real decision.
"""

from __future__ import annotations

import json
import re
from typing import Protocol

import anthropic
from pydantic import BaseModel, ConfigDict, ValidationError

from .costs import Meter
from .fetch import RawArticle

SCREEN_MODEL = "claude-haiku-5-5"

# Titles of laws that never change things for many people. Conservative: a law that only
# might be routine goes to the Haiku check instead.
_ROUTINE = re.compile(
    "|".join(
        (
            r"\b(nam(e|es|ing)|renam(e|es|ing)|designat(e|es|ing))\b.{0,80}\b(highway|road|"
            r"bridge|interchange|route|street|post office|building|hall|memorial|trail)\b",
            r"\bdesignat(e|es|ing)\b.{0,80}\bas\b.{0,60}\b(day|week|month)\b",
            r"\bdesignat(e|es|ing)\b.{0,80}\b(day|week|month)\s*$",  # "Designate Roy Rogers Day"
            r"\bofficial state (song|flower|bird|fish|reptile|tree|dog|cat|insect|fossil|gem|"
            r"mineral|rock|beverage|food|fruit|vegetable|tartan|dance|sport)\b",
            r"\bstate (song|flower|bird|fish|reptile|tree|insect|fossil|gem|mineral)\b",
            r"\b(commemorat|congratulat|honoring|in memory of)",
            r"\btechnical (correction|amendment|change)s?\b",
            r"\brevisor'?s bill\b",
            r"\bfor the relief of\b",  # private bills for one person or business
            r"\b(ceremonial|recognition) resolution\b",  # D.C. Council honors
            r"\bcontract no\.",  # approval of one government contract
        )
    ),
    re.IGNORECASE,
)

SCREEN_PROMPT = """\
You screen laws newly enacted by a U.S. state legislature for NoNews, a calm news app. Pass a
law when it could change, for many people in that state, what they pay, what they may or must
do, their rights, safety, health, schools, work, or public services. Fail routine laws: naming
or designating things, commemorations, technical or clerical fixes, an agency's internal
housekeeping, relief for one person or business, and changes that touch only a few officials
or one small district. When unsure, pass it: a full editorial review follows.
Answer only with JSON: {"significant": true} or {"significant": false}."""


def routine_title(title: str) -> bool:
    return _ROUTINE.search(title) is not None


class Screened(BaseModel):
    model_config = ConfigDict(extra="forbid")

    significant: bool


class LocalScreen(Protocol):
    def significant(self, article: RawArticle) -> bool:
        """Whether the law may matter to many people. Raises ValueError on an unusable answer."""


class HaikuScreen:
    def __init__(
        self,
        client: anthropic.Anthropic | None = None,
        model: str | None = None,
        meter: Meter | None = None,
    ):
        self.client = client or anthropic.Anthropic()
        self.model = model or SCREEN_MODEL
        self.meter = meter

    def significant(self, article: RawArticle) -> bool:
        payload = {"title": article.title, "summary": article.description}
        message = self.client.messages.create(
            model=self.model,
            max_tokens=200,
            system=SCREEN_PROMPT,
            output_config={
                "effort": "low",
                "format": {"type": "json_schema", "schema": Screened.model_json_schema()},
            },
            messages=[{"role": "user", "content": json.dumps(payload, ensure_ascii=False)}],
        )
        if self.meter is not None:
            self.meter.record("screen", self.model, message)
        text = next((b.text for b in message.content if b.type == "text"), None)
        if message.stop_reason != "end_turn" or text is None:
            raise ValueError(f"screen stopped with {message.stop_reason}")
        try:
            return Screened.model_validate_json(text).significant
        except ValidationError as e:
            raise ValueError(f"invalid screen answer: {e}") from e
