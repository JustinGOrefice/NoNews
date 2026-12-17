"""What a newly enacted Act does, in its own official words (#288).

Canada's and Australia's lists of Acts (national_laws.py) give little more than a title, and the
classifier left most of those out, usually as "insufficient information": it included 27 of 75
tries on 25 real Acts (2026-12-17). Both publish the Act's text, which says what it does:

- Canada: every bill opens with a SUMMARY by its drafters. The Royal Assent text goes online
  some time after assent (not yet a day later, on 2026-12-17), so until then the summary comes
  from the text the first chamber passed, unless the other chamber sent a message back
  (amendments): then that summary may be out of date, and the Act waits. On the 34 Acts of
  the session with both texts, the summaries differed for two, and both had such messages.
- Australia: the Act's long title, with the "Simplified outline of this Act" of a new
  principal Act or the headings of an amending Act's schedules and parts. They come from the
  register's EPUB, whose paragraphs are labelled. The explanatory memorandum would say more,
  but Parliament's site refuses automated requests, so it isn't asked.

Ireland's and the UK's lists already give the long title.
"""

from __future__ import annotations

import html
import io
import logging
import re
import time
import zipfile
from collections.abc import Callable, Iterable
from typing import Any

import httpx

from .fetch import RawArticle

log = logging.getLogger(__name__)

GAP_S = 1.0  # between requests: one Act's text can take three
# Summaries run from 70 characters to 25,000 (a budget bill). Only a budget has passed this.
MAX_SUMMARY = 16_000
CUT_NOTE = "(The official summary goes on.)"

CANADA_RECORD = "https://www.parl.ca/legisinfo/en/bill/{session}/{number}/json"
CANADA_TEXT = "https://www.parl.ca/DocumentViewer/en/{session}/bill/{number}/{version}"
_CANADA_PAGE = re.compile(r"/bill/(\d+-\d+)/([a-z]+-\d+)$")
# The summary ends at the cover's last line, "Available on the House of Commons website ...".
# Required, so that a changed page is unreadable rather than read on into the Act itself.
_CANADA_SUMMARY = re.compile(
    r"<h2\b[^>]*>\s*SUMMARY\s*</h2>(.*?)Available on the (?:House|Senate)", re.DOTALL
)

AUSTRALIA_TEXT = (
    "https://api.prod.legislation.gov.au/v1/documents(titleid='{id}',start={day},"
    "retrospectivestart={day},rectificationversionnumber=0,type='Primary',uniqueTypeNumber=0,"
    "volumeNumber=0,format='Epub')"
)
_AUSTRALIA_PAGE = re.compile(r"legislation\.gov\.au/([A-Z0-9]+)/asmade$")
MAX_EPUB = 50_000_000  # bytes unpacked; the largest of 17 Acts was under 2 MB
OUTLINE = "simplified outline of this act"
# The EPUB's paragraph classes: a section's, a schedule's and a schedule part's heading.
SECTION, SCHEDULE, PART = "ActHead5", "ActHead6", "ActHead7"
# Headings that say nothing about the Act: "Main amendments", "Application and transitional
# provisions", "Amendment of the Online Safety Act 2021".
_GENERIC_WORDS = frozenset(
    (
        *("a", "and", "for", "of", "the", "to", "act", "acts", "main", "other", "minor"),
        *("amending", "amendment", "amendments", "application", "arrangements", "commencement"),
        *("consequential", "contingent", "corrections", "general", "miscellaneous"),
        *("preliminary", "provision", "provisions", "related", "relating", "repeal", "repeals"),
        *("saving", "savings", "technical", "transitional", "validation"),
    )
)
_AMENDS_AN_ACT = re.compile(r"^Amendments? of (the )?.*\bAct \d{4}$")
# A long title that only names what it amends: "An Act to amend the National Health Act 1953",
# "An Act to amend the law relating to defence". Alone it adds nothing to the Act's name, but it
# got a story with nothing to say past the classifier.
_BARE_TITLE = re.compile(
    r"^An Act to (?:amend|change) (?:.*\bAct \d{4}(?: and other legislation)?"
    r"|(?:the law|legislation) (?:relating|in relation) to [^,]*)$"
)

_P = re.compile(r"<p\b([^>]*)>(.*?)</p>", re.DOTALL)
_CLASS = re.compile(r'\bclass="([^"]*)"')
_TAG = re.compile(r"<[^>]+>")
_JOINERS = re.compile("[\u200b-\u200d\u2060\ufeff]")  # parl.ca writes "$1.<joiner>25 million"


class NotPublishedError(Exception):
    """The Act's final text isn't online yet, and nothing else is sure to match it."""


class UnreadableTextError(ValueError):
    """The Act's text is there, but not in the shape its reader knows."""


class ActTexts:
    """Reads one Act's official summary from its text."""

    def __init__(
        self, http: httpx.Client, gap_s: float = GAP_S, sleep: Callable[[float], None] = time.sleep
    ) -> None:
        self.http, self.gap_s, self.sleep = http, gap_s, sleep

    def summary(self, act: RawArticle) -> str:
        """What the Act does; "" for a country whose list already says. Raises
        NotPublishedError, UnreadableTextError, or httpx.HTTPError when the service fails."""
        if act.source_id == "ca-parliament":
            return self._canada(act.url)
        if act.source_id == "au-legislation":
            return self._australia(act)
        return ""

    def _get(self, url: str) -> httpx.Response:
        self.sleep(self.gap_s)
        return self.http.get(url)

    def _canada(self, page: str) -> str:
        found = _CANADA_PAGE.search(page)
        if not found:
            raise UnreadableTextError(f"not a LEGISinfo bill page: {page}")
        session, number = found[1], found[2]
        text = self._canadian_text(session, number, "royal-assent")
        if text is None:
            resp = self._get(CANADA_RECORD.format(session=session, number=number))
            resp.raise_for_status()
            if not passed_unchanged(_json(resp)):
                raise NotPublishedError(number)
            text = self._canadian_text(session, number, "third-reading")
        if text is None:
            raise NotPublishedError(number)
        return canadian_summary(text)

    def _canadian_text(self, session: str, number: str, version: str) -> str | None:
        """One version of a bill's text, or None when parl.ca doesn't have it: it answers
        with a redirect to its error page."""
        url = CANADA_TEXT.format(session=session, number=number.upper(), version=version)
        resp = self._get(url)
        if resp.is_redirect or resp.status_code == httpx.codes.NOT_FOUND:
            return None
        resp.raise_for_status()
        return resp.text

    def _australia(self, act: RawArticle) -> str:
        found = _AUSTRALIA_PAGE.search(act.url)
        if not found:
            raise UnreadableTextError(f"not a page of the Federal Register: {act.url}")
        # An Act's text starts on the day of assent, which is the article's date.
        day = act.published_at.date().isoformat()
        resp = self._get(AUSTRALIA_TEXT.format(id=found[1], day=day))
        if resp.status_code == httpx.codes.NOT_FOUND:
            raise NotPublishedError(found[1])
        resp.raise_for_status()
        return australian_summary(resp.content)


def _json(resp: httpx.Response) -> Any:
    try:
        return resp.json()
    except ValueError:
        raise UnreadableTextError(f"{resp.url.host} answered no JSON") from None


def passed_unchanged(record: Any) -> bool:
    """Whether a Canadian bill became law as the first chamber passed it: LEGISinfo's record
    shows no message between the chambers. False when the record doesn't say."""
    bill = record[0] if isinstance(record, list) and record else record
    stages = bill.get("BillStages") if isinstance(bill, dict) else None
    if not isinstance(stages, dict) or "InterChamberMessages" not in stages:
        return False
    return not stages["InterChamberMessages"]


def canadian_summary(text: str) -> str:
    """The SUMMARY a bill opens with, written by its drafters."""
    found = _CANADA_SUMMARY.search(text)
    parts = [_plain(body) for _, body in _P.findall(found[1])] if found else []
    if not any(parts):
        raise UnreadableTextError("the bill's text has no SUMMARY")
    return _bounded(parts)


def australian_summary(epub: bytes) -> str:
    """The Act's long title, then its own simplified outline, or the headings of its amending
    schedules and their parts; "" when that only names the Act it amends."""
    paragraphs = _epub_paragraphs(epub)
    title = next((text for kind, text in paragraphs if kind == "LongT"), "")
    if not title:
        raise UnreadableTextError("the Act's text has no long title")
    title = re.sub(r",? and for (related|other) purposes$", "", title)
    if outline := _outline(paragraphs):
        return _bounded([f"{title}.", "Outline:", *outline])
    if headings := _headings(paragraphs):
        return _bounded([f"{title}.", f"Its schedules: {'; '.join(headings)}."])
    return "" if _BARE_TITLE.search(title) else f"{title}."


def _epub_paragraphs(epub: bytes) -> list[tuple[str, str]]:
    """Each paragraph's class and text, in order."""
    try:
        with zipfile.ZipFile(io.BytesIO(epub)) as z:
            pages = [f for f in z.infolist() if f.filename.lower().endswith((".html", ".xhtml"))]
            if sum(f.file_size for f in pages) > MAX_EPUB:
                raise UnreadableTextError("the Act's text is too large")
            text = "".join(z.read(f).decode("utf-8", "replace") for f in pages)
    except zipfile.BadZipFile:
        raise UnreadableTextError("the Act's text is no EPUB") from None
    return [
        (kind[1] if (kind := _CLASS.search(attributes)) else "", _plain(body))
        for attributes, body in _P.findall(text)
    ]


def _outline(paragraphs: list[tuple[str, str]]) -> list[str]:
    """The simplified outline of the Act itself. One inside an amending schedule is the new
    outline of the older Act it changes, so only one before any schedule counts."""
    out: list[str] = []
    inside = False
    for kind, text in paragraphs:
        if kind == SCHEDULE:
            break
        if kind.startswith("ActHead"):
            if inside:
                break
            inside = kind == SECTION and text.lower().endswith(OUTLINE)
        elif inside and kind.startswith("SO") and text:
            out.append(text)
    return out


def _headings(paragraphs: Iterable[tuple[str, str]]) -> list[str]:
    """What the amending schedules and their parts are about, without the generic ones."""
    found = (
        text.partition("\u2014")[2].strip()  # "Schedule 5—Negative gearing"
        for kind, text in paragraphs
        if kind in (SCHEDULE, PART)
    )
    return list(dict.fromkeys(h for h in found if h and not _generic(h)))


def _generic(heading: str) -> bool:
    words = re.findall(r"[a-z]+", heading.lower())
    return _GENERIC_WORDS.issuperset(words) or _AMENDS_AN_ACT.search(heading) is not None


def _plain(markup: str) -> str:
    """A paragraph's text. Its tags only style words, so they leave no space behind."""
    text = _JOINERS.sub("", html.unescape(_TAG.sub("", markup)))
    return " ".join(text.split())


def _bounded(parts: list[str]) -> str:
    """The parts as one text, cut after a whole part with a note when it's very long."""
    parts = [p for p in parts if p]
    kept: list[str] = []
    size = 0
    for part in parts:
        size += len(part) + 1
        if kept and size > MAX_SUMMARY:
            return " ".join([*kept, CUT_NOTE])
        kept.append(part)
    return " ".join(kept)
