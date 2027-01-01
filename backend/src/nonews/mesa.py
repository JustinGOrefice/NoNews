"""Decisions by the Mesa City Council, from the City Clerk's minutes.

Mesa keeps its agendas on Legistar but records no outcomes there. The City Clerk posts the
minutes of each meeting as a text PDF, usually within three weeks, and lists them on the meeting
archive page. Outcomes aren't written per item:

- Items marked "*" are on the consent agenda, approved together by one motion ("that the
  consent agenda items be approved ... declared the motion carried").
- Other items, and items removed from the consent agenda, each have their own motion, which
  names what it adopts ("that Resolution No. 12564 be adopted").
- What an item does comes from its section heading: "Take action on the following resolution"
  adopts; "Introduction of the following ordinances and setting <date> as the date of the public
  hearing" only introduces, and the ordinance is adopted at a later meeting.

So an item counts when it carries a resolution or ordinance number, its heading isn't an
introduction, and either it's on the consent agenda and the consent motion carried, or a motion
that carried adopted its number. Contracts, liquor licenses and other approvals carry no number
and don't count, as other cities leave out motions.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from datetime import UTC, date, datetime
from itertools import pairwise
from urllib.parse import unquote

import httpx
from pypdf.errors import PdfReadError

from .fetch import RawArticle, article_id, clean_text, http_client, own_link, pdf_pages
from .national_laws import UnexpectedAnswerError
from .sources import CITIES_BY_SLUG, City, Source

log = logging.getLogger(__name__)

SITE = "https://apps.mesaaz.gov/meetingarchive"
# The newest 100 minutes files of the council and its committees, over a year's worth.
INDEX = f"{SITE}/CCMinutes.aspx"
HTTP_TIMEOUT_S = 60
DESCRIPTION_CHARS = 1200
HEADLINE_CHARS = 200
CAPTION_CHARS = 2000  # an item's number ends its caption, well within this
HEADING_CHARS = 600  # the longest real heading is about 400

_MONTH = r"(January|February|March|April|May|June|July|August|September|October|November|December)"
_MONTHS = {
    m: i + 1
    for i, m in enumerate(
        (
            "January", "February", "March", "April", "May", "June", "July", "August",
            "September", "October", "November", "December",
        )
    )
}  # fmt: skip
# Council minutes on the archive page, named for the meeting: ".../ClerkDetailedMinutes/
# August%2031,%202026%20RGL.pdf". RGL is a regular meeting and SPL a special one; study
# sessions (STY), committees and boards have other codes and take no binding votes.
_LINK = re.compile(r'href="([^"]*/ClerkDetailedMinutes/([^"/]+?)(?:%20|\s)(?:RGL|SPL)\.pdf)"')
_NAME = re.compile(rf"^{_MONTH}\s+(\d{{1,2}}),\s*(\d{{4}})$")
# Each page after the first starts with "Regular Council Meeting / August 31, 2026 / Page 2".
_HEADER = re.compile(
    rf"(?m)^[ \t]*(?:Regular|Special)[ \t]+Council[ \t]+Meeting[ \t]*\n"
    rf"[ \t]*{_MONTH}[ \t]+\d{{1,2}},[ \t]*\d{{4}}[ \t]*\n[ \t]*Page[ \t]*\d+[ \t]*$"
)
# The clerk's certificate ends the minutes; slides and other attachments may follow.
_END = re.compile(r"I\s+hereby\s+certify\s+that\s+the\s+foregoing\s+minutes")
# A section ("5. Take action on the following resolution:") and an item in it ("*5-a. ...").
_SECTION = re.compile(r"(?m)^[ \t]*\*?[ \t]*(\d{1,2})\.(?=\s)")
_ITEM = re.compile(r"(?m)^[ \t]*(\*?)[ \t]*(\d{1,2})-([a-z])\.(?=\s)")
# The number that ends an item's caption, after a dash (often an en dash): "(District 4) -
# Resolution No. 12569". Numbers cited inside a caption ("conditions of Ordinance No. 4646") have
# no dash before them. An item taken off the agenda keeps its number with a mark: "Ordinance
# No. 6027 - RESCINDED", "Resolution No. 12582 - DELETED".
_NUMBER = re.compile(
    r"[\u2013\u2014-]\s*(Resolution|Ordinance)\s+No\.?\s*(\d{3,6})"
    r"(\s*[\u2013\u2014-]\s*(?:RESCINDED|DELETED|WITHDRAWN|REMOVED|CONTINUED|TABLED|POSTPONED)\b)?",
    re.IGNORECASE,
)
_MOVED = re.compile(r"It\s+was\s+moved\b", re.IGNORECASE)
_TALLY = re.compile(r"Upon\s+tabulation", re.IGNORECASE)
# How the mayor declares the result: "declared the motion carried unanimously by those
# present", "... carried by majority vote"; special meetings sometimes say "Carried
# unanimously."
_OUTCOME = re.compile(
    r"declared\s+the\s+motion\s+(carried|failed|died)[^.]*"
    r"|\b(carried|failed)\s+(?:unanimously|by)[^.]*",
    re.IGNORECASE,
)
# Numbers a motion names: "Resolution No. 12564", "Ordinance Nos. 6029, 6030, and 6031".
_NAMED = re.compile(
    r"(Resolution|Ordinance)s?\s+Nos?\.?\s*"
    r"(\d{3,6}(?:\s*,\s*(?:and\s+)?\d{3,6}|\s+and\s+\d{3,6})*)",
    re.IGNORECASE,
)
_VERB = re.compile(r"\bbe\s+(\w+)", re.IGNORECASE)


@dataclass(frozen=True)
class Decision:
    """One adopted item from the minutes."""

    kind: str  # "Resolution" or "Ordinance"
    number: str  # "12569"
    caption: str
    vote: str  # "consent agenda, carried unanimously by those present"
    page: int  # 1-based, for the link


@dataclass(frozen=True)
class Item:
    """A numbered resolution or ordinance on the agenda, and what its section does."""

    kind: str
    number: str
    caption: str
    consent: bool  # marked "*": decided by the consent motion
    heading: str
    dropped: bool  # rescinded, deleted or withdrawn before the vote
    page: int

    @property
    def introduced(self) -> bool:
        """Under an introduction heading: an ordinance isn't adopted until a later meeting. A
        heading can mix the two ("Take action on the following resolution and introduction of
        the following ordinance"): the resolution is adopted."""
        heading = self.heading.lower()
        if self.kind == "Ordinance":
            return "introduc" in heading
        return heading.startswith("introduc")


@dataclass(frozen=True)
class Motion:
    consent: bool  # "that the consent agenda items be approved"
    carried: bool
    outcome: str  # "carried by majority vote"
    adopted: frozenset[tuple[str, str]]  # (kind, number) the motion adopts


class MesaMinutes:
    def __init__(self, http: httpx.Client | None = None) -> None:
        self.http = http or http_client(HTTP_TIMEOUT_S, follow_redirects=True)

    def passed(self, source: Source, since: date, today: date | None = None) -> list[RawArticle]:
        """Decisions in the minutes of meetings held between `since` and today. Raises
        httpx.HTTPError when the archive page fails, and UnexpectedAnswerError when it lists no
        minutes at all; a minutes file that fails is skipped."""
        today = today or datetime.now(UTC).date()
        city = CITIES_BY_SLUG[source.id.removesuffix("-council")]
        articles: list[RawArticle] = []
        links = minutes_links(self._get(INDEX).text)
        if not links:
            # The page always lists past meetings, over a year of them. Without any it has changed,
            # and the council would look like one with nothing new (#490).
            raise UnexpectedAnswerError(
                "Mesa City Clerk: the archive page lists no council minutes"
            )
        for url, held in links:
            if not since <= held <= today:
                continue
            try:
                pdf = self._get(url).content
                found = minutes_articles(source, city, url, pdf, held)
            except (httpx.HTTPError, PdfReadError) as e:
                log.warning("%s: minutes %s skipped: %s", city.slug, held, type(e).__name__)
                continue
            if not found:
                log.info("%s: no adopted ordinances or resolutions in %s", city.slug, url)
            articles += found
        return articles

    def _get(self, url: str) -> httpx.Response:
        try:
            resp = self.http.get(url)
        except httpx.HTTPError as e:
            raise httpx.TransportError(f"Mesa City Clerk: {type(e).__name__}") from None
        if resp.is_error:
            raise httpx.HTTPStatusError(
                f"Mesa City Clerk answered {resp.status_code}", request=resp.request, response=resp
            )
        return resp


def minutes_links(index: str) -> list[tuple[str, date]]:
    """The council's minutes files on the archive page, newest first, each with its meeting's
    date."""
    found: dict[str, date] = {}
    for href, name in _LINK.findall(index):
        m = _NAME.match(unquote(name).strip())
        if not m:
            continue
        month, day, year = m.groups()
        try:
            held = date(int(year), _MONTHS[month], int(day))
        except ValueError:
            continue
        link = own_link(href, SITE) if href.startswith("http") else f"{SITE}/{href.lstrip('/')}"
        if link:
            found[link] = held
    return sorted(found.items(), key=lambda item: item[1], reverse=True)


def minutes_articles(
    source: Source, city: City, url: str, pdf: bytes, held: date
) -> list[RawArticle]:
    pages = pdf_pages(pdf, url)
    articles = []
    for d in decisions(pages):
        if d.kind not in city.types:
            continue
        caption = clean_text(d.caption, DESCRIPTION_CHARS)
        headline = clean_text(caption[:1].upper() + caption[1:], HEADLINE_CHARS)
        articles.append(
            RawArticle(
                # The number identifies the decision, even if the minutes are posted again.
                id=article_id(f"{city.homepage}/{d.kind.lower()}/{d.number}"),
                source_id=source.id,
                url=f"{url}#page={d.page}",
                title=clean_text(f"{city.name} {d.kind} {d.number}: {headline}")[:300],
                description=f"{caption} Adopted {held.isoformat()} "
                f"({d.kind} No. {d.number}; {d.vote}).",
                published_at=datetime(held.year, held.month, held.day, tzinfo=UTC),
            )
        )
    return articles


def decisions(pages: list[str]) -> list[Decision]:
    """The adopted resolutions and ordinances in the minutes' pages, in order."""
    text, starts = _text(pages)
    motions = minutes_motions(text)
    consent = next((m for m in motions if m.consent), None)
    adopted: dict[tuple[str, str], Motion] = {}
    for motion in motions:
        if motion.carried:
            for key in motion.adopted:
                adopted.setdefault(key, motion)
    found: dict[tuple[str, str], Decision] = {}
    for item in agenda_items(text, starts):
        key = (item.kind, item.number)
        if item.introduced or item.dropped or key in found:
            continue
        if item.consent and consent and consent.carried:
            vote = f"consent agenda, {consent.outcome}"
        elif key in adopted:
            vote = adopted[key].outcome
        else:
            continue  # failed, continued, or only one of several options was adopted
        found[key] = Decision(item.kind, item.number, item.caption, vote, item.page)
    return list(found.values())


def _text(pages: list[str]) -> tuple[str, list[int]]:
    """The minutes as one text without page headers or attachments, and where each page
    starts."""
    starts, text = [], ""
    for page in pages:
        starts.append(len(text))
        text += _HEADER.sub("", page) + "\n"
    end = _END.search(text)
    return (text[: end.start()] if end else text), starts


def agenda_items(text: str, starts: list[int]) -> list[Item]:
    """Every item with a resolution or ordinance number, with its section's heading. Items
    removed from the consent agenda appear twice: first as "*4-e. See: Items not on the Consent
    Agenda", with no number, then without the "*" under "Items not on the Consent Agenda"."""
    sections = list(_SECTION.finditer(text))
    items = list(_ITEM.finditer(text))
    bounds = sorted([m.start() for m in sections + items] + [len(text)])
    headings: dict[str, str] = {}
    for m in sections:
        # The heading runs to the section's first item. Colons don't end it: one can wrap
        # inside a title ("declaring “Chapter 74: Historic Preservation Procedures” ...").
        heading = text[m.end() : min(b for b in bounds if b > m.start())][:HEADING_CHARS]
        if heading.strip():
            headings.setdefault(m.group(1), " ".join(heading.split()))
    found = []
    for m in items:
        end = min(b for b in bounds if b > m.start())
        block = text[m.end() : end][:CAPTION_CHARS]
        numbers = list(_NUMBER.finditer(block))
        if not numbers:
            continue
        caption = " ".join(block[: numbers[0].start()].split()).rstrip(" .")
        for n in numbers:
            found.append(
                Item(
                    kind=n.group(1).title(),
                    number=n.group(2),
                    caption=caption,
                    consent=bool(m.group(1)),
                    heading=headings.get(m.group(2), ""),
                    dropped=bool(n.group(3)),
                    page=sum(1 for s in starts if s <= m.start()),
                )
            )
    return found


def minutes_motions(text: str) -> list[Motion]:
    """Every motion in the minutes, with whether it carried and what it adopted."""
    moved = [m.start() for m in _MOVED.finditer(text)] + [len(text)]
    motions = []
    for start, end in pairwise(moved):
        span = text[start:end]
        outcome = _OUTCOME.search(span)
        tally = _TALLY.search(span)
        # The motion's wording ends where the votes are counted or the result declared.
        cut = min([x.start() for x in (outcome, tally) if x] or [len(span)])
        clause = " ".join(span[:cut].split())
        said, carried = "", False
        if outcome:
            carried = (outcome.group(1) or outcome.group(2)).lower() == "carried"
            said = re.sub(
                r"^declared the motion ", "", " ".join(outcome.group(0).split()), flags=re.I
            )
            said = re.split(r"\s+and\s+", said, maxsplit=1)[0]  # "... and Resolution No. 1 adopted"
        motions.append(
            Motion(
                consent=bool(re.search(r"consent\s+agenda", clause, re.IGNORECASE)),
                carried=carried,
                outcome=said.lower(),
                adopted=_adopted(clause),
            )
        )
    return motions


def _adopted(clause: str) -> frozenset[tuple[str, str]]:
    """The numbers a motion adopts. Each takes the verb that follows it ("Resolution No. 12519
    be adopted and Ordinance Nos. 6015 and 6018 be introduced"), unless the motion introduces
    it by name first ("Resolution No. 12586 be adopted, and introducing Ordinance No. 6036")."""
    adopted = set()
    for m in _NAMED.finditer(clause):
        if re.search(r"introduc\w*\s+$", clause[: m.start()], re.IGNORECASE):
            continue
        verb = _VERB.search(clause, m.end())
        if not verb or not verb.group(1).lower().startswith("adopt"):
            continue
        for number in re.findall(r"\d{3,6}", m.group(2)):
            adopted.add((m.group(1).title(), number))
    return frozenset(adopted)
