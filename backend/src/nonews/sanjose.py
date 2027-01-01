"""Decisions by the San José City Council, from its minutes, which are attached in Legistar.

San José keeps its agendas in Legistar but records no outcomes there: no passed dates, no
statuses, no votes. The City Clerk's minutes of each meeting say what passed. They are text
PDFs, attached one to three weeks later to the item that approves them ("Approval of City
Council Minutes."), and named for the meeting: "(a) 11/10/2026 CC Minutes - rev. 11/30/26".
Each item's outcome is a line of its own:

    Action: Resolution No. RES2026-55 was adopted, revising City Council Policy 1-18 ... (11-0-0)

Resolutions and ordinances count when adopted. An ordinance is first "passed for publication"
(California's first reading), which doesn't count; it is adopted at a later meeting, under
"Final Adoption of Ordinances". Approvals, acceptances, appointments, motions, and resolutions of
the bodies the council also sits as (the Successor Agency, the Financing Authority) don't count.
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

API = "https://webapi.legistar.com/v1/sanjose"
# Where Legistar keeps the city's files (seen 2026-12-06, #104). Minutes are read from nowhere
# else (#495).
FILE_SITE = "https://legistar.granicus.com"
HTTP_TIMEOUT_S = 60
# Minutes are attached to the approval item of a later meeting, which is created up to about a
# week before the meetings whose minutes it collects: look for items this much further back.
ITEM_MARGIN = timedelta(days=31)
DESCRIPTION_CHARS = 1200
HEADLINE_CHARS = 200
VOTE_CHARS = 300

# An attachment of the minutes of one meeting, with its date: "(b) 11/03/2026 CC Minutes",
# "(e) 10/2/2026 CC SS Minutes". Letters from the public are attached there too.
_ATTACHMENT = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b.*\bMinutes\b", re.IGNORECASE)
_REVISED = re.compile(r"\brev(ised|\.)", re.IGNORECASE)
_MONTH = (
    r"(?:January|February|March|April|May|June|July|August|September|October|November|December)"
)
_DATE = rf"{_MONTH}\s+\d{{1,2}},\s*\d{{4}}"
# Each page's heading, on lines of their own: "San José City Council   October 20, 2026",
# "September 15, 2026 San José City Council", "[Page 3]", "Page 2 City of San José June 8, 2026".
_HEADING = re.compile(
    rf"(?m)^[ \t]*(?:(?:San Jos\S*[ \t]+City[ \t]+Council|City[ \t]+of[ \t]+San[ \t]+Jos\S*|"
    rf"City[ \t]+Council)[ \t]+{_DATE}|{_DATE}[ \t]+San[ \t]+Jos\S*[ \t]+City[ \t]+Council|"
    rf"\[?Page[ \t]+\d+\]?(?:[ \t]+City[ \t]+of[ \t]+San[ \t]+Jos\S*[ \t]+{_DATE})?)[ \t]*$"
)
# An agenda item starts a line with its number: "2.7 Retroactive Approval of Free Use ...",
# "3.3 2025-2026 City Manager's Annual Report.", or under a heading item "10.1(a)   C26-005 -
# Rezoning ..." (but not a note: "3.3(d) WAS DROPPED PER ADMINISTRATION"). Section headings
# ("2.  CONSENT CALENDAR") end the item before them.
_ITEM = re.compile(
    r"(?m)^[ \t]*(?:\d{1,2}\.\d{1,2}|\d{1,2}\.|\d{1,2}\.\d{1,2}\([a-z]\)(?=[^\n]*[a-z]))"
    r"[ \t]+(?=[A-Z\"“]|\d{4}\b)"
)
# Where an item's title ends, if not at a full stop: its first lettered part, or what follows.
_TITLE_END = re.compile(
    r"\.[ \t]*\n|\.[ \t]+(?=(?:Adopt|Approve|Accept|Conduct|As recommended)\b)|"
    r"\n[ \t]*(?:\([a-z0-9]\)|CEQA:|(?:Action|Public Comment|Adopt|Approve|Accept|Conduct)\b)"
)
# A file number before the title ("C26-005 - "), and a note after it ("- TO BE HEARD LAST").
_TITLE_TRIM = re.compile(
    r"^[A-Z]{1,3}\d{2}-\d{3}\s+[-\u2013]\s+|\s+[-\u2013]\s+(?:TO BE )?HEARD\b.*$"
)
# A resolution or ordinance number: "RES2026-55" (sometimes "RES2026- 55" across a line),
# "31354", or once "ORD31353".
_NUMBER = r"(?:RES\s*\d{4}\s*-\s*\d{1,4}|(?:ORD\s*)?\d{5})"
_REF = rf"(?:Ordinance|Resolution)\s+No\.\s*{_NUMBER}"
_REF_PARTS = re.compile(rf"(Ordinance|Resolution)\s+No\.\s*({_NUMBER})")
# What was adopted: one or more numbers, each perhaps with a note ("(Maintenance District 1)"),
# joined by commas, semicolons, "and" and list letters; then perhaps a description between
# commas ("Resolution No. RES2026-126, a resolution of intention to levy ..., was adopted").
_ADOPTED = re.compile(
    rf"{_REF}(?:\s*\([^()]{{0,80}}\))?"
    rf"(?:\s*[,;]?\s*(?:and\s+)?(?:\([a-z0-9]{{1,3}}\)\d{{0,2}}\s*)?"
    rf"(?:(?:\d{{4}}-\d{{4}}|[A-Z][a-z]+)\s+){{0,3}}{_REF}(?:\s*\([^()]{{0,80}}\))?)*"
    r"(?:\s*,\s*(?P<aside>an?\s+(?:resolution|ordinance)\b[^;]{0,400}?)\s*,)?"
    r"\s*,?\s*(?:was|were)\s+adopted\b"
)
# The vote that closes an action: "(11-0-0)", "(9-0-2; Absent: Campos, Ortiz)", or with
# recusals "(8-0-2-1; Recused: Mahan, Mulcahy; Absent: Ortiz)".
_VOTE = re.compile(r"\((\d{1,2}(?:\s*-\s*\d{1,2}){2,3}(?:\s*[;,][^()]*)?)\)")
# Two adoptions in one breath: "Resolution No. RES2026-134 was adopted, and Ordinance No.
# 31325 was adopted, regarding ...". They are one decision.
_JOINED = re.compile(r"\s*,?\s*(?:and\s+)?")
# Where an adopted item's description ends, short of its vote: the next lettered action
# ("; and (b) the request ... was approved"), or the next action.
_DETAIL_END = re.compile(r";\s*(?:and\s+)?\([a-z0-9]{1,3}\)|\.\s+\([a-z0-9]{1,3}\)|\bAction:")
# The ordinances listed for final adoption, each with its title:
# "(a) Ordinance No. 31354 - An Ordinance of the City of San José Adding a New Chapter ...
# [Passed for Publication on 10/6/2026 - Item 5.1(a) (26-1033)]".
_LISTED = re.compile(
    rf"Ordinance\s+No\.\s*({_NUMBER})\s+[-\u2013]\s+(An\s+Ordinance\b.*?)"
    rf"(?=\[|\bAction:|\(\w\)\s+Ordinance\s+No\.|$)",
    re.DOTALL,
)
_OF_THE_CITY = re.compile(r"^An\s+Ordinance\s+of\s+the\s+City\s+of\s+San\s+Jos\S*\s+", re.I)


@dataclass(frozen=True)
class Decision:
    """One adoption in the minutes: one or more resolutions and ordinances adopted together."""

    numbers: tuple[tuple[str, str], ...]  # ("Resolution", "RES2026-55"), ("Ordinance", "31354")
    headline: str
    detail: str
    vote: str
    page: int  # 1-based, for the link

    @property
    def label(self) -> str:
        """ "Resolution RES2026-55", "Ordinance 31356 and Resolution RES2026-321", or
        "Resolution RES2026-144 and 12 more"."""
        first, *others = [f"{kind} {number}" for kind, number in self.numbers]
        if len(others) <= 1:
            return " and ".join([first, *others])
        return f"{first} and {len(others)} more"


class SanJoseMinutes:
    def __init__(self, http: httpx.Client | None = None) -> None:
        self.http = http or http_client(
            HTTP_TIMEOUT_S, follow_redirects=True, user_agent=LEGISTAR_USER_AGENT
        )

    def passed(self, source: Source, since: date, today: date | None = None) -> list[RawArticle]:
        """Decisions in the minutes of meetings held between `since` and today. Raises
        httpx.HTTPError when Legistar fails, and UnexpectedAnswerError when it lists no minutes
        at all or some on another site than FILE_SITE; a minutes file that fails is skipped."""
        today = today or datetime.now(UTC).date()
        city = CITIES_BY_SLUG[source.id.removesuffix("-council")]
        items = self._list(
            f"{API}/matters",
            {
                "$filter": "substringof('City Council Minutes',MatterTitle) and "
                f"MatterIntroDate ge datetime'{(since - ITEM_MARGIN).isoformat()}'",
                "$orderby": "MatterIntroDate desc",
            },
        )
        found: dict[str, tuple[date, bool]] = {}
        listed = False
        for item in items:
            if not item.get("MatterId"):
                continue
            attached = self._list(f"{API}/matters/{int(item['MatterId'])}/attachments")
            for url, held, revised in minutes_attachments(attached):
                listed = True
                if since <= held <= today:
                    found[minutes_file(url)] = (held, revised)
        if not listed:
            # Not even minutes too old to read, in the items of the last eleven weeks or more, which
            # is longer than the council's July recess. So the items or the files have another name
            # now, and the council would look quiet (#490).
            raise UnexpectedAnswerError("San José Legistar lists no council minutes")
        articles: dict[str, RawArticle] = {}
        # Revised minutes first, so that their wording wins over the first version's.
        for url, (held, _) in sorted(found.items(), key=lambda f: (f[1][1], f[1][0]), reverse=True):
            try:
                pdf = self._get(url).content
                adopted = minutes_articles(source, city, url, pdf, held)
            except (httpx.HTTPError, PdfReadError) as e:
                log.warning("%s: minutes %s skipped: %s", city.slug, held, type(e).__name__)
                continue
            if not adopted:
                log.info(
                    "%s: no adopted ordinances or resolutions in the %s minutes", city.slug, held
                )
            for article in adopted:
                articles.setdefault(article.id, article)
        return list(articles.values())

    def _list(self, url: str, params: dict[str, str] | None = None) -> list[dict[str, Any]]:
        try:
            body = self._get(url, params).json()
        except ValueError:
            body = None
        if not isinstance(body, list):
            raise httpx.DecodingError("San José Legistar answered with no list")
        return body

    def _get(self, url: str, params: dict[str, str] | None = None) -> httpx.Response:
        try:
            resp = self.http.get(url, params=params)
        except httpx.HTTPError as e:
            raise httpx.TransportError(f"San José Legistar: {type(e).__name__}") from None
        if resp.is_error:
            raise httpx.HTTPStatusError(
                f"San José Legistar answered {resp.status_code}",
                request=resp.request,
                response=resp,
            )
        return resp


def minutes_attachments(attachments: list[dict[str, Any]]) -> list[tuple[str, date, bool]]:
    """The minutes among an item's attachments: each file's link, the meeting's date, and
    whether it is a revision. Committees' minutes and letters from the public are left out."""
    found = []
    for a in attachments:
        name = str(a.get("MatterAttachmentName") or "")
        url = str(a.get("MatterAttachmentHyperlink") or "")
        m = _ATTACHMENT.search(name)
        if not m or not url or re.search(r"\bCommittee\b", name, re.I):
            continue
        month, day, year = (int(g) for g in m.groups())
        try:
            held = date(year, month, day)
        except ValueError:
            continue
        found.append((url, held, bool(_REVISED.search(name[m.end() :]))))
    return found


def minutes_file(url: str) -> str:
    """The link of a minutes file, over HTTPS. One on another site raises UnexpectedAnswerError:
    skipped, it would look like a council with nothing new if Legistar moved its files (#495)."""
    link = own_link(url, FILE_SITE)
    if link is None:
        at = urlsplit(url)
        raise UnexpectedAnswerError(
            f"San José minutes: a file is at {at.scheme}://{at.hostname}, not {FILE_SITE}"
        )
    return link


def minutes_articles(
    source: Source, city: City, url: str, pdf: bytes, held: date
) -> list[RawArticle]:
    pages = pdf_pages(pdf, url)
    articles = []
    for d in decisions(pages):
        if any(kind not in city.types for kind, _ in d.numbers):
            continue
        headline = clean_text(d.headline, HEADLINE_CHARS).rstrip(".")
        detail = clean_text(d.detail, DESCRIPTION_CHARS).rstrip(".")
        caption = clean_text(d.headline, DESCRIPTION_CHARS).rstrip(".")
        if detail and detail.lower() not in caption.lower():
            caption += f": {detail}"
        vote = f"; {d.vote}" if d.vote else ""
        kind, number = d.numbers[0]
        articles.append(
            RawArticle(
                # The first number identifies the decision, even in revised minutes.
                id=article_id(f"{city.homepage}/{kind.lower()}/{number}"),
                source_id=source.id,
                url=f"{url}#page={d.page}",
                title=clean_text(f"{city.name} {d.label}: {headline}")[:300],
                description=f"{caption}. Adopted {held.isoformat()} "
                f"({', '.join(f'{k} {n}' for k, n in d.numbers)}{vote}).",
                published_at=datetime(held.year, held.month, held.day, tzinfo=UTC),
            )
        )
    return articles


def decisions(pages: list[str]) -> list[Decision]:
    """The resolutions and ordinances adopted in the minutes' pages, in order, each number once."""
    starts, text = [], ""
    for page in pages:
        starts.append(len(text))
        text += _HEADING.sub("", page) + "\n"
    items = [0] + [m.start() for m in _ITEM.finditer(text)] + [len(text)]
    found: list[Decision] = []
    seen: set[str] = set()
    for start, end in pairwise(items):
        chunk = text[start:end]
        listed = {_number(n): clean_text(t) for n, t in _LISTED.findall(chunk)}
        for group, rest, aside in _adoptions(chunk):
            numbers = tuple(
                (kind, n)
                for m in group
                for kind, raw in _REF_PARTS.findall(m.group(0))
                if (n := _number(raw)) not in seen
            )
            if not numbers:
                continue
            seen.update(n for _, n in numbers)
            vote = _VOTE.search(rest)
            detail = rest[: vote.start()] if vote else rest
            if cut := _DETAIL_END.search(detail):
                detail = detail[: cut.start()]
            detail = _OF_THE_CITY.sub("", clean_text(aside + " " + detail.lstrip(" \t\n,;:.")))
            # Final adoption gives only the number: the ordinance's title is listed above.
            titles = [_OF_THE_CITY.sub("", listed[n]) for _, n in numbers if n in listed]
            if titles and not detail:
                detail = " ".join(titles[1:])
            found.append(
                Decision(
                    numbers=numbers,
                    headline=titles[0] if titles else _item_title(chunk),
                    detail=detail[:1].upper() + detail[1:],
                    vote=clean_text(vote.group(1), VOTE_CHARS) if vote else "",
                    page=sum(1 for s in starts if s <= start + group[0].start()),
                )
            )
    return found


def _adoptions(chunk: str) -> list[tuple[list[re.Match[str]], str, str]]:
    """Each adoption in an item: its matches (two when adopted "..., and ... was adopted"), the
    text after it up to the next adoption, and its description between commas, if any."""
    groups: list[list[re.Match[str]]] = []
    for m in _ADOPTED.finditer(chunk):
        if groups and _JOINED.fullmatch(chunk, groups[-1][-1].end(), m.start()):
            groups[-1].append(m)
        else:
            groups.append([m])
    ends = [g[0].start() for g in groups[1:]] + [len(chunk)] * bool(groups)
    return [
        (g, chunk[g[-1].end() : end], " ".join(m.group("aside") or "" for m in g))
        for g, end in zip(groups, ends, strict=True)
    ]


def _number(raw: str) -> str:
    """ "RES2026-55" or "31354", whatever the spacing, without "ORD"."""
    return re.sub(r"\s+", "", raw).removeprefix("ORD")


def _item_title(chunk: str) -> str:
    """An item's title, which may wrap: "2.7 Retroactive Approval of Free Use of ..."."""
    body = _ITEM.sub("", chunk, count=1)
    m = _TITLE_END.search(body, 0, 400)
    title = clean_text(body[: m.start() + 1] if m else body[:300])
    return _TITLE_TRIM.sub("", title)
