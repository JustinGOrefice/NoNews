"""Decisions by the Sacramento City Council, from its minutes, which Legistar carries as a PDF.

Sacramento's Legistar records no outcomes: no passed dates, statuses or votes. The City Clerk's
draft minutes are the "STAFF REPORT" attachment of a consent item titled "Approval of City
Council Meeting Minutes", one bundle for several meetings (September 1 to November 10, 2026 in
one file of 137 pages). The file grows as meetings are added and lags them by three to eleven
weeks. Each item states its outcome: "Action: Adopted Resolution No. 2026-0234 confirming ...",
or in a hearing "... and 2) adopted Ordinance No. 2026-0020 amending ...". Resolutions and
ordinances of the City Council count when adopted; motions, first readings ("passed for
publication") and the resolutions of the other bodies that meet with the council (the Housing
Authority, the Financing Authority) don't.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from itertools import pairwise
from typing import Any
from urllib.parse import urlsplit

import httpx
from pypdf.errors import PdfReadError

from .fetch import (
    LEGISTAR_USER_AGENT,
    RawArticle,
    article_id,
    clean_text,
    http_client,
    own_link,
    pdf_pages,
)
from .national_laws import UnexpectedAnswerError
from .sources import CITIES_BY_SLUG, City, Source

log = logging.getLogger(__name__)

API = "https://webapi.legistar.com/v1"
# Where Legistar keeps the city's files (seen 2026-12-06, #122). Minutes are read from nowhere
# else (#495).
FILE_SITE = "https://sacramento.legistar1.com"
HTTP_TIMEOUT_S = 60
DESCRIPTION_CHARS = 1200
HEADLINE_CHARS = 200
# A bundle's consent item is filed before its last meetings: November 10's minutes were in an
# item filed October 23. Look this much further back for items than for decisions.
FILED_BEFORE = timedelta(days=60)
# Exactly the title the council's minutes go under, checked after the API's substring match,
# which also finds committees' and authorities' minutes.
MINUTES_TITLE = "City Council Meeting Minutes"
_COUNCIL_MINUTES = re.compile(
    rf"\s*(?:approv\w*\s+(?:of\s+)?)?(?:the\s+)?{MINUTES_TITLE}\s*", re.IGNORECASE
)

_MONTH = r"(January|February|March|April|May|June|July|August|September|October|November|December)"
_DATE = rf"{_MONTH}\s+(\d{{1,2}}),\s*(\d{{4}})"
# Each meeting's minutes start on a cover page with its date on a line: "Tuesday, September 15,
# 2026". (The call to order repeats it mid-sentence, which never fills a line.)
_SECTION = re.compile(
    rf"(?m)^[ \t]*(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),\s+{_DATE}[ \t]*$"
)
# The header at the top of every other page, in any order and over one to four lines:
# "City Council - 2PM", "Regular Meeting", "DRAFT Minutes September 15, 2026", "City of
# Sacramento Page 3".
_HEADER_LINE = re.compile(
    rf"(?:City\s+Council\s*-\s*[\d:]+\s*[AP]M|(?:Regular|Special)\s+Meeting|Draft\s+Minutes|"
    rf"City\s+of\s+Sacramento|Page\s+\d+|{_DATE}|\s)*",
    re.IGNORECASE,
)
_HEADER_DATE = re.compile(_DATE)
HEADER_LINES = 8  # at most, with blank ones
# An item: its number and title, then its file number on a line of its own.
_ITEM = re.compile(r"(?m)^[ \t]*\d{1,3}\.[ \t]+(?=\S)")
_FILE_ID = re.compile(r"(?m)^[ \t]*File\s+ID:\s*\d{4}-\d+")
# A numbered ordinance, resolution or motion, or several: "Ordinances No. 2026-0014 and No.
# 2026-0015".
_NUMBER = r"\d{4}\s*-\s*\d{3,4}\b"
_NUMBERED = re.compile(
    rf"\b(?:City\s+Council\s+)?(Ordinance|Resolution|Motion)s?\s+Nos?\.?\s*({_NUMBER}"
    rf"(?:\s*(?:,|and|&)\s*(?:No\.?\s*)?{_NUMBER})*)"
)
# What leads a numbered item that is an outcome: "adopted" or "passed" ("Adopted Resolution No.",
# "and 2) adopted Ordinance No.", "Passed Motion No."), or a place in a list ("adopted: 1)
# Resolution No. ...; 2) Resolution No."), perhaps with capitalized words between ("Urgency
# Ordinance"). A number without a lead names an earlier decision ("rescinding ... in Resolution
# No. 2022-0352").
_LEAD = re.compile(
    r"(?:\d{1,2}\)\s*)?(?:\b(?i:(adopted|passed))\s*:?\s*(?:\d{1,2}\)\s*)?|(?<=[\s:;,])\d{1,2}\)\s*)"
    r"(?:(?i:a|an|the)\s+)?((?:[A-Z][\w.,&'-]*\s+){0,4})$"
)
# The other bodies that meet with the council number their resolutions on their own: "adopted
# Housing Authority Resolution No. 2026-0005", "2) a Canopy Housing, Inc. Resolution No.".
_OTHER_BODY = re.compile(r"\b(?:Authority|Agency|Inc\b|Corporation|Board|Commission|District)")
_LIST_VERB = re.compile(r"\b(adopted|passed|reviewed)\b", re.IGNORECASE)
# Where an item's action ends: its contact, or the next vote.
_ACTION_END = re.compile(r"(?m)^[ \t]*(?:Contact|Yes|No|Absent|Abstain\w*|Recused):")
_TAGS = re.compile(r"\[[^\]]*\]?")  # "[Contract]", "[Published for 10-Day Review 08/21/2026]"
_MONTHS = {
    m: i + 1
    for i, m in enumerate(
        (
            "January", "February", "March", "April", "May", "June", "July", "August",
            "September", "October", "November", "December",
        )
    )
}  # fmt: skip


@dataclass(frozen=True)
class Decision:
    """One adopted ordinance or resolution from the minutes."""

    kind: str  # "Ordinance" or "Resolution"
    number: str  # "2026-0234"
    item: str  # the agenda item's title
    action: str  # what the decision does, from the minutes
    voted: date  # the meeting's date
    page: int  # 1-based, where the item starts, for the link
    shared: bool  # whether the item holds other decisions too


class SacramentoMinutes:
    def __init__(self, http: httpx.Client | None = None) -> None:
        self.http = http or http_client(
            HTTP_TIMEOUT_S, follow_redirects=True, user_agent=LEGISTAR_USER_AGENT
        )

    def passed(self, source: Source, since: date, today: date | None = None) -> list[RawArticle]:
        """Decisions from meetings between `since` and today. Raises httpx.HTTPError when
        Legistar fails, and UnexpectedAnswerError when it lists no minutes at all or some on
        another site than FILE_SITE; a minutes file that fails is skipped."""
        today = today or datetime.now(UTC).date()
        city = CITIES_BY_SLUG[source.id.removesuffix("-council")]
        articles: dict[str, RawArticle] = {}
        for url in self.minutes_files(city, since):
            try:
                found = minutes_articles(source, city, url, self._get(url).content)
            except (httpx.HTTPError, PdfReadError) as e:
                log.warning("%s: a minutes file was skipped: %s", city.slug, type(e).__name__)
                continue
            for a in found:
                if since <= a.published_at.date() <= today:
                    articles.setdefault(a.id, a)  # the newest file first
        return list(articles.values())

    def minutes_files(self, city: City, since: date) -> list[str]:
        """The council's minutes files that may hold meetings since `since`, newest first. None
        in any item filed since FILED_BEFORE that day raises UnexpectedAnswerError: that is five
        months on a normal run, and minutes lag their meetings by eleven weeks at most, so the
        items or the files have another name now, and the council would look quiet (#490)."""
        params = {
            "$filter": f"substringof('{MINUTES_TITLE}',MatterTitle) and MatterIntroDate ge "
            f"datetime'{(since - FILED_BEFORE).isoformat()}'",
            "$orderby": "MatterIntroDate desc",
        }
        urls = []
        listed = False
        for matter in self._json(f"{API}/{city.client}/matters", params):
            title = str(matter.get("MatterTitle") or "")
            if not is_council_minutes(title) or not matter.get("MatterId"):
                continue
            attachments = self._json(
                f"{API}/{city.client}/matters/{matter['MatterId']}/attachments"
            )
            listed = listed or any(is_minutes_file(a) for a in attachments)
            urls += minutes_pdfs(attachments, since)
        if not listed:
            raise UnexpectedAnswerError("Sacramento minutes: Legistar lists no council minutes")
        return urls

    def _json(self, url: str, params: dict[str, str] | None = None) -> list[dict[str, Any]]:
        resp = self._get(url, params)
        try:
            body = resp.json()
        except ValueError:
            raise httpx.DecodingError("Sacramento minutes: Legistar answered no JSON") from None
        return body if isinstance(body, list) else []

    def _get(self, url: str, params: dict[str, str] | None = None) -> httpx.Response:
        try:
            resp = self.http.get(url, params=params)
        except httpx.HTTPError as e:
            raise httpx.TransportError(f"Sacramento minutes: {type(e).__name__}") from None
        if resp.is_error:
            raise httpx.HTTPStatusError(
                f"Sacramento minutes: Legistar answered {resp.status_code}",
                request=resp.request,
                response=resp,
            )
        return resp


def is_council_minutes(title: str) -> bool:
    """Whether a consent item approves the council's own minutes, not a committee's."""
    return _COUNCIL_MINUTES.fullmatch(title) is not None


def is_minutes_file(attachment: dict[str, Any]) -> bool:
    """Whether a minutes item's attachment is the minutes: its staff report PDF."""
    name = str(attachment.get("MatterAttachmentName") or "")
    url = str(attachment.get("MatterAttachmentHyperlink") or "")
    return "STAFF REPORT" in name.upper() and url.lower().endswith(".pdf")


def minutes_pdfs(attachments: list[dict[str, Any]], since: date) -> list[str]:
    """The item's minutes: its staff report PDF, unless it last changed before `since` (then
    every meeting in it is older). One on another site raises UnexpectedAnswerError: skipped,
    it would look like a council with nothing new if Legistar moved its files (#495)."""
    urls = []
    for a in attachments:
        if not is_minutes_file(a):
            continue
        url = str(a["MatterAttachmentHyperlink"])
        changed = str(a.get("MatterAttachmentLastModifiedUtc") or "")[:10]
        if changed and changed < since.isoformat():
            continue
        link = own_link(url, FILE_SITE)
        if link is None:
            at = urlsplit(url)
            raise UnexpectedAnswerError(
                f"Sacramento minutes: a file is at {at.scheme}://{at.hostname}, not {FILE_SITE}"
            )
        urls.append(link)
    return urls


def minutes_articles(source: Source, city: City, url: str, pdf: bytes) -> list[RawArticle]:
    pages = pdf_pages(pdf, url)
    articles = []
    for d in decisions(pages):
        if d.kind not in city.types:
            continue
        action = clean_text(d.action, DESCRIPTION_CHARS)
        # An item with several decisions ("adopted: 1) Resolution No. ... 2) Resolution No.")
        # names each one's own words too.
        own = re.sub(r"^[a-z0-9]{1,2}\)\s*", "", action)
        about = f"{d.item}: {own}" if d.shared and own and d.item else d.item or own
        headline = clean_text(about[:1].upper() + about[1:], HEADLINE_CHARS)
        summary = " ".join(
            f"{part[:1].upper()}{part[1:]}{'' if part.endswith('.') else '.'}"
            for part in (d.item, action)
            if part
        )
        articles.append(
            RawArticle(
                # The number and the meeting identify the decision as the file grows. (Not the
                # number alone: the draft minutes of September 29, 2026 give a resolution the
                # number of one adopted on October 13.)
                id=article_id(f"{city.homepage}/{d.kind.lower()}/{d.number}/{d.voted}"),
                source_id=source.id,
                url=f"{url}#page={d.page}",
                title=clean_text(f"{city.name} {d.kind} {d.number}: {headline}")[:300],
                description=f"{clean_text(summary, DESCRIPTION_CHARS)} Adopted "
                f"{d.voted.isoformat()} ({d.kind} {d.number}).",
                published_at=datetime(d.voted.year, d.voted.month, d.voted.day, tzinfo=UTC),
            )
        )
    return articles


def _date(m: re.Match[str] | None) -> date | None:
    if not m:
        return None
    month, day, year = m.groups()
    try:
        return date(int(year), _MONTHS[month.title()], int(day))
    except ValueError:
        return None


def strip_header(page: str) -> tuple[str, date | None]:
    """The page without its header, and the meeting date the header names."""
    lines = page.split("\n")
    n = 0
    while n < min(len(lines), HEADER_LINES) and _HEADER_LINE.fullmatch(lines[n]):
        n += 1
    header = "\n".join(lines[:n])
    return "\n".join(lines[n:]), _date(_HEADER_DATE.search(header))


def decisions(pages: list[str]) -> list[Decision]:
    """The council's adopted ordinances and resolutions in the minutes' pages, in order."""
    starts: list[int] = []
    dates: list[date | None] = []
    text = ""
    voted: date | None = None
    for page in pages:
        body, header_date = strip_header(page)
        voted = _date(_SECTION.search(body)) or header_date or voted
        starts.append(len(text))
        dates.append(voted)
        text += body + "\n"
    # Items are where a numbered title is followed by its file number.
    items: list[tuple[int, int, int]] = []  # where the title, file number and the rest start
    for file_id in _FILE_ID.finditer(text):
        titles = [m.start() for m in _ITEM.finditer(text, 0, file_id.start())]
        if titles and titles[-1] > (items[-1][2] if items else -1):
            items.append((titles[-1], file_id.start(), file_id.end()))
    found: dict[str, Decision] = {}
    bounds = [*items, (len(text), len(text), len(text))]
    for (start, file_at, body_at), (end, _, _) in pairwise(bounds):
        page_no = sum(1 for s in starts if s <= start)
        when = dates[page_no - 1]
        if when is None:
            continue
        title = _ITEM.sub("", text[start:file_at], count=1)
        title = clean_text(_TAGS.sub(" ", title)).strip(" .:;")
        body = text[body_at:end]
        adopted = _adopted(body)
        for kind, number, action in adopted:
            if int(number[:4]) < when.year - 1:
                continue  # an earlier decision, named in this one
            found.setdefault(
                f"{kind}/{number}/{when}",
                Decision(
                    kind=kind,
                    number=number,
                    item=title,
                    action=action,
                    voted=when,
                    page=page_no,
                    shared=len(adopted) > 1,
                ),
            )
    return list(found.values())


def _adopted(body: str) -> list[tuple[str, str, str]]:
    """The council's adopted ordinances and resolutions in an item: the kind, the number
    ("2026-0234") and the decision's own words."""
    outcomes: list[tuple[int, re.Match[str], bool]] = []  # where its lead starts, the number,
    # and whether it's the council's adopted decision
    for m in _NUMBERED.finditer(body):
        before = body[max(0, m.start() - 200) : m.start()]
        lead = _LEAD.search(before)
        if not lead:
            continue
        verb = (lead.group(1) or "").lower()
        if not verb:  # a place in a list: what leads the list?
            verbs = _LIST_VERB.findall(body[: m.start()])
            verb = verbs[-1].lower() if verbs else ""
        body_name = _OTHER_BODY.search(lead.group(2))
        council = verb == "adopted" and m.group(1) != "Motion" and not body_name
        outcomes.append((m.start() - len(before) + lead.start(), m, council))
    out = []
    cuts = [lead_at for lead_at, _, _ in outcomes[1:]] + [len(body)]
    for (_, m, council), cut in zip(outcomes, cuts, strict=False):  # none: one cut, no outcome
        if not council:
            continue
        stop = _ACTION_END.search(body, m.end(), cut)
        words = re.sub(
            r"^\s*(?:as\s+amended\b)?\s*:?", "", body[m.end() : stop.start() if stop else cut]
        )
        words = clean_text(re.sub(r"[\s;,]*(?:\band\b)?[\s;,]*$", "", words))
        for year, serial in re.findall(r"(\d{4})\s*-\s*(\d{3,4})", m.group(2)):
            out.append((m.group(1).title(), f"{year}-{serial.zfill(4)}", words))
    return out
