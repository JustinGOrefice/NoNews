"""Other countries' new regulations as a source (#289): Canada's, published in Canada Gazette
Part II, and Australia's legislative instruments, from the Federal Register of Legislation.

Each country's regulations are a scoped source (sources.REGULATION_SOURCES), shown only to
readers in that country, like its Acts (national_laws.py). Nothing is sent to the classifier
until a reader there asks for the country's stories (Store.pending): until then the cost is the
requests below, every NATIONAL_LAWS_EVERY (pipeline.py).

- Reading: the readers written for `nonews regulation-titles` (canada_gazette.read and
  regulation_titles.read), over the last LOOKBACK days. About one regulation a day for Canada,
  six for Australia.
- Routine titles: the owner's rules for each country (canada_gazette.ROUTINE and
  regulation_titles.ROUTINE, chosen on 21 December 2026) reject a regulation without a
  classifier call (pipeline._screen), and its text isn't asked for. They leave about 0.8 a day
  for Canada and 2.7 for Australia (the 90 days to 21 December).
- What it does: the classifier sees a regulation once, from its title and description, so the
  description starts with the regulation's own explanation of itself, up to MAX_SUMMARY
  characters, then gives Canada's number for it and the day (_dated):
  - Canada: the regulation's page in the Gazette. A regulation comes with a Regulatory Impact
    Analysis Statement and an order often with an explanatory note: their Issues, Proposal,
    Objective and Description sections are taken, or a note's own paragraphs when it has no
    sections. Never the Contact section. A page with neither (an order assigning a minister)
    gives the title alone. Read from pages saved on 20 and 21 December 2026.
  - Australia: the instrument's explanatory statement, from the register's API as an EPUB,
    the format act_texts.py reads Acts in. Statements have no common layout: it starts at the
    statement's Purpose when there is one, otherwise at its first full paragraph, and stops at
    its consultation, its details of each section or its human rights statement. Read from five
    statements of instruments registered on 21 December 2026.
"""

from __future__ import annotations

import logging
import re
import time
from collections.abc import Callable
from datetime import UTC, date, datetime
from html.parser import HTMLParser

import httpx

from . import canada_gazette, regulation_titles
from .act_texts import NotPublishedError, UnreadableTextError, _epub_paragraphs
from .fetch import RawArticle, article_id, http_client
from .national_laws import HTTP_TIMEOUT_S, LOOKBACK
from .regulation_titles import Instrument, Sample, rules_matching
from .sources import Source

log = logging.getLogger(__name__)

GAP_S = 1.0  # between requests for regulations' texts
MAX_SUMMARY = 3_500
CUT_NOTE = "(The explanation goes on.)"

AUSTRALIA_STATEMENT = (
    "https://api.prod.legislation.gov.au/v1/documents(titleid='{id}',start={day},"
    "retrospectivestart={day},rectificationversionnumber=0,type='ES',uniqueTypeNumber=0,"
    "volumeNumber=0,format='Epub')"
)
_AUSTRALIA_PAGE = re.compile(r"legislation\.gov\.au/([A-Z0-9]+)/asmade$")

# Each source's rules for routine titles: a match is rejected without a classifier call.
ROUTINE_BY_SOURCE = {
    "ca-gazette": canada_gazette.ROUTINE,
    "au-instruments": regulation_titles.ROUTINE,
}

# Canada: the part of a regulation's page that explains it, and the sections of it taken.
_NOTE = re.compile(r"^(?:regulatory impact analysis statement|explanatory note)$", re.IGNORECASE)
_TAKEN = re.compile(r"^(?:issues?|proposal|objectives?|description)$", re.IGNORECASE)
_NOT_PART = re.compile(r"^\(\s*this (?:note|statement) is not part of", re.IGNORECASE)

# Australia: where an explanatory statement's account of the instrument starts and stops.
_PURPOSE = re.compile(r"^purpose(?: and operation| of the (?:amending )?instrument)?\W*$", re.I)
_STOP = re.compile(
    r"^(?:consultation|(?:a )?statement of compatibility|details of|attachment"
    r"|explanation of (?:provisions|schedule)|notes? on (?:sections|clauses))\b",
    re.IGNORECASE,
)


def routine_regulation(source_id: str, title: str) -> bool:
    """Whether the source's rules mark the regulation routine by its title alone."""
    rules = ROUTINE_BY_SOURCE.get(source_id)
    return rules is not None and bool(rules_matching(title, rules))


class Regulations:
    """Reads each country's new regulations, and one regulation's explanation at a time."""

    def __init__(
        self,
        http: httpx.Client | None = None,
        gap_s: float = GAP_S,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        # The Gazette's addresses are built, so a move (to www, a renamed page) is followed.
        self.http = http or http_client(HTTP_TIMEOUT_S, follow_redirects=True)
        self.gap_s, self.sleep = gap_s, sleep

    def enacted(self, source: Source, today: date) -> list[RawArticle]:
        """The source's regulations published from LOOKBACK before `today` to `today`. Raises
        httpx.HTTPError when the service fails, and national_laws.UnexpectedAnswerError for an
        answer it can't read. What the reader knows it missed is logged."""
        readers: dict[str, Callable[[date, date, httpx.Client], Sample]] = {
            "ca-gazette": canada_gazette.read,
            "au-instruments": regulation_titles.read,
        }
        sample = readers[source.id](today - LOOKBACK, today, self.http)
        for gap in sample.gaps:
            log.warning("%s: %s", source.id, gap)
        if not sample.complete and not sample.gaps:
            log.warning("%s: more regulations than one read; the newest kept", source.id)
        return [
            RawArticle(
                id=article_id(i.url),
                source_id=source.id,
                url=i.url,
                title=i.name[:300],
                description=_dated(source, i),
                published_at=datetime(
                    i.registered.year, i.registered.month, i.registered.day, tzinfo=UTC
                ),
            )
            for i in sample.instruments
            # Canberra's day can be tomorrow in UTC: such an instrument waits for a later read,
            # as an Act does (national_laws.py), so that none is dated in the future.
            if i.registered <= today
        ]

    def summary(self, regulation: RawArticle) -> str:
        """What the regulation does, in its own explanation; "" when it has none. Raises
        NotPublishedError, UnreadableTextError, or httpx.HTTPError when the service fails."""
        if regulation.source_id == "ca-gazette":
            resp = self._get(regulation.url)
            if resp.status_code == httpx.codes.NOT_FOUND:
                raise NotPublishedError(regulation.url)
            resp.raise_for_status()
            return canadian_explanation(resp.text)
        if regulation.source_id == "au-instruments":
            found = _AUSTRALIA_PAGE.search(regulation.url)
            if not found:
                raise UnreadableTextError(f"not a page of the register: {regulation.url}")
            # The statement is registered with the instrument, on the article's day.
            day = regulation.published_at.date().isoformat()
            resp = self._get(AUSTRALIA_STATEMENT.format(id=found[1], day=day))
            if resp.status_code == httpx.codes.NOT_FOUND:
                raise NotPublishedError(found[1])
            resp.raise_for_status()
            return australian_explanation(resp.content)
        return ""

    def _get(self, url: str) -> httpx.Response:
        self.sleep(self.gap_s)
        return self.http.get(url)


def _dated(source: Source, i: Instrument) -> str:
    """A regulation's description before its explanation is added, as an Act's says when it
    was assented to: Canada's number (the register's means nothing to a reader) and day."""
    if source.id == "ca-gazette":
        return f"{i.id}, published in the Canada Gazette, Part II, on {i.registered.isoformat()}."
    return f"Registered on {i.registered.isoformat()}."


def canadian_explanation(page: str) -> str:
    """The explanation on a regulation's page in the Gazette: its impact statement's or
    explanatory note's paragraphs before any section, and its Issues, Proposal, Objective and
    Description sections, each named. "" when the page has neither."""
    blocks = _Blocks()
    blocks.feed(page)
    blocks.close()
    start = next(
        (i for i, (tag, text) in enumerate(blocks.all) if tag == "h2" and _NOTE.match(text)),
        None,
    )
    if start is None:
        return ""
    parts: list[str] = []
    taken, named = True, ""  # before its first section, the note's own words are taken
    for tag, text in blocks.all[start + 1 :]:
        if tag in {"h1", "h2"}:
            break
        if tag == "h3":
            taken, named = bool(_TAKEN.match(text)), text
            continue
        if tag.startswith("h") or not taken or _NOT_PART.match(text):
            continue
        parts.append(f"{named}: {text}" if named else text)
        named = ""
    return _bounded(parts)


def australian_explanation(epub: bytes) -> str:
    """What an instrument's explanatory statement says it does: from its Purpose, or its
    first full paragraph, to its consultation, details or human rights statement."""
    paragraphs = [" ".join(text.split()) for _, text in _epub_paragraphs(epub)]
    paragraphs = [p for p in paragraphs if p]
    start = None
    for at, text in enumerate(paragraphs):
        if _PURPOSE.match(text):
            start = at + 1
            break
        if text.lower().startswith("the purpose of"):
            start = at
            break
    if start is None:
        start = next((at for at, text in enumerate(paragraphs) if len(text) >= 100), None)  # noqa: PLR2004
    if start is None:
        return ""
    parts = []
    for text in paragraphs[start:]:
        if _STOP.match(text):
            break
        if len(text) < 30 and not text.endswith((".", ":", ";")):  # noqa: PLR2004 - a heading
            continue
        parts.append(text)
    return _bounded(parts)


def _bounded(parts: list[str]) -> str:
    """The parts, as many whole ones as fit in MAX_SUMMARY, and CUT_NOTE when some are left."""
    out: list[str] = []
    size = 0
    for part in parts:
        if size + len(part) > MAX_SUMMARY:
            if not out:  # one long paragraph: cut it after its last whole word that fits
                out.append(part[: MAX_SUMMARY + 1].rsplit(" ", 1)[0])
            out.append(CUT_NOTE)
            break
        out.append(part)
        size += len(part) + 1
    return " ".join(out)


_HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6"}
_BLOCK_TAGS = _HEADINGS | {"p", "li"}


class _Blocks(HTMLParser):
    """A page's headings and paragraphs, in order: (tag, words). A list item is a paragraph."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.all: list[tuple[str, str]] = []
        self._tag: str | None = None
        self._text: list[str] = []

    def _end(self) -> None:
        if self._tag is not None:
            words = " ".join("".join(self._text).split())
            if words:
                self.all.append(("p" if self._tag == "li" else self._tag, words))
        self._tag, self._text = None, []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _BLOCK_TAGS:
            self._end()
            self._tag = tag
        elif tag == "br":
            self._text.append(" ")

    def handle_endtag(self, tag: str) -> None:
        if tag == self._tag:
            self._end()

    def handle_data(self, data: str) -> None:
        if self._tag is not None:
            self._text.append(data)

    def close(self) -> None:
        super().close()
        self._end()
