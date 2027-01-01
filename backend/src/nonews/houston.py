"""Decisions by the Houston City Council, from the City Secretary's minutes.

Houston isn't on Legistar, and its agenda system (PrimeGov) says nothing about outcomes. The
City Secretary posts the minutes of each session as a text PDF, two to four weeks later, and
lists them on the archive page. Each item ends with its outcome: "ORDINANCE 2026-0988 ADOPTED".
Ordinances and resolutions count when adopted, or on third and final reading; first and second
readings, tagged (delayed) items and motions don't.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from datetime import UTC, date, datetime
from itertools import pairwise
from urllib.parse import urljoin

import httpx
from pypdf.errors import PdfReadError

from .fetch import RawArticle, article_id, clean_text, http_client, own_link, pdf_pages
from .national_laws import UnexpectedAnswerError
from .sources import CITIES_BY_SLUG, City, Source

log = logging.getLogger(__name__)

SITE = "https://www.houstontx.gov"
# The archive page. Since 2026-12-24 the old address, agendaindex.html, answers a redirect to this
# one over plain HTTP, which NoNews doesn't follow (#425), so it asks for this one directly (#449).
INDEX = f"{SITE}/citysec/agenda/agendaindex"
HTTP_TIMEOUT_S = 60
DESCRIPTION_CHARS = 1200
HEADLINE_CHARS = 200
VOTE_CHARS = 300

# A link on the archive page whose text is "minutes", to a file named for the session's first
# day: .../citysec/2026/20261110.pdf (older files sit under .../migrated/citysec/agenda/2026/).
_LINK = re.compile(r'<a[^>]+href="([^"]*/(\d{8})\.pdf)"[^>]*>\s*minutes\s*</a>', re.IGNORECASE)
_MONTH = r"(January|February|March|April|May|June|July|August|September|October|November|December)"
# The session's dates, at the top of the minutes: "November 10, 2026" or "September 15 - 16,
# 2026". Votes on a two-day session are on its last day.
_HEADING = re.compile(
    rf"{_MONTH}\s+(\d{{1,2}})(?:\s*-\s*(?:{_MONTH}\s+)?(\d{{1,2}}))?,\s*(\d{{4}})"
)
# Each page's footer: "September 15 - 16, 2026, Page 3".
_FOOTER = re.compile(rf"(?m)^\s*{_MONTH}\s+\d{{1,2}}\b[^\n]*?\d{{4}},?\s+Page\s+\d+\s*$")
# An agenda item starts a line with its number: "18. ORDINANCE approving ...". (Public
# speakers are listed as "13 - NAME", which never matches.)
_ITEM = re.compile(r"(?m)^[ \t]*\d{1,3}\.[ \t]+(?=[A-Z])")
# The outcome that ends an item. Numbers sometimes carry a suffix or a stray space
# ("2026-0825-1", "2026- 1016").
_OUTCOME = re.compile(
    r"\b(ORDINANCE|RESOLUTION)\s+(\d{4})\s*-\s*(\d{3,4})(?:-\d+)?\s+"
    r"(ADOPTED(?:\s+AS\s+AMENDED)?|PASSED\s+THIRD\s+AND\s+FINAL\s+READING|"
    r"THIRD\s+AND\s+FINAL\s+READING\s+IN\s+FULL)\b"
)
_PRESENTED = re.compile(r"\s*-\s*was\s+presented,?\s*", re.IGNORECASE)
_READING = re.compile(r"\s*-\s*(FIRST|SECOND|THIRD\s+AND\s+FINAL)\s+READING\b", re.IGNORECASE)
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
    """One adopted item from the minutes."""

    kind: str  # "Ordinance" or "Resolution"
    number: str  # "2026-0988"
    caption: str
    vote: str
    page: int  # 1-based, for the link


class HoustonMinutes:
    def __init__(self, http: httpx.Client | None = None) -> None:
        self.http = http or http_client(HTTP_TIMEOUT_S, follow_redirects=True)

    def passed(self, source: Source, since: date, today: date | None = None) -> list[RawArticle]:
        """Decisions in the minutes of sessions that began between `since` and today. Raises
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
                "Houston City Secretary: the archive page lists no council minutes"
            )
        for url, began in links:
            if not since <= began <= today:
                continue
            try:
                pdf = self._get(url).content
                found = minutes_articles(source, city, url, pdf, began)
            except (httpx.HTTPError, PdfReadError) as e:
                log.warning("%s: minutes %s skipped: %s: %s", city.slug, began, type(e).__name__, e)
                continue
            if not found:
                log.info("%s: no adopted ordinances or resolutions in %s", city.slug, url)
            articles += found
        return articles

    def _get(self, url: str) -> httpx.Response:
        try:
            resp = self.http.get(url)
        except httpx.HTTPError as e:
            # The error's own text says what failed, such as the address a redirect was refused for.
            raise httpx.TransportError(f"Houston City Secretary: {type(e).__name__}: {e}") from None
        if resp.is_error:
            raise httpx.HTTPStatusError(
                f"Houston City Secretary answered {resp.status_code}",
                request=resp.request,
                response=resp,
            )
        return resp


def minutes_links(index: str) -> list[tuple[str, date]]:
    """The minutes files on the archive page, newest first, each with its session's first day."""
    found: dict[str, date] = {}
    for href, stamp in _LINK.findall(index):
        try:
            began = date(int(stamp[:4]), int(stamp[4:6]), int(stamp[6:]))
        except ValueError:
            continue
        try:
            link = own_link(urljoin(INDEX, href), SITE)
        except ValueError:  # an address urljoin can't read, like "//[x/20261108.pdf"
            continue
        if link:
            found[link] = began
    return sorted(found.items(), key=lambda item: item[1], reverse=True)


def minutes_articles(
    source: Source, city: City, url: str, pdf: bytes, began: date
) -> list[RawArticle]:
    pages = pdf_pages(pdf, url)
    voted = session_end(pages[0] if pages else "") or began
    articles = []
    for d in decisions(pages):
        if d.kind not in city.types:
            continue
        caption = clean_text(d.caption, DESCRIPTION_CHARS)
        headline = clean_text(caption[:1].upper() + caption[1:], HEADLINE_CHARS)
        vote = f"; {d.vote}" if d.vote else ""
        articles.append(
            RawArticle(
                # The number identifies the decision, even if the minutes are posted again.
                id=article_id(f"{city.homepage}/{d.kind.lower()}/{d.number}"),
                source_id=source.id,
                url=f"{url}#page={d.page}",
                title=clean_text(f"{city.name} {d.kind} {d.number}: {headline}")[:300],
                description=f"{caption} Adopted {voted.isoformat()} ({d.kind} {d.number}{vote}).",
                published_at=datetime(voted.year, voted.month, voted.day, tzinfo=UTC),
            )
        )
    return articles


def session_end(first_page: str) -> date | None:
    """The last day of the session, from the heading of the minutes."""
    m = _HEADING.search(first_page)
    if not m:
        return None
    month, day, end_month, end_day, year = m.groups()
    try:
        return date(int(year), _MONTHS[end_month or month], int(end_day or day))
    except ValueError:
        return None


def decisions(pages: list[str]) -> list[Decision]:
    """The adopted ordinances and resolutions in the minutes' pages, in order."""
    starts, text = [], ""
    for page in pages:
        starts.append(len(text))
        text += _FOOTER.sub("", page) + "\n"
    items = [m.start() for m in _ITEM.finditer(text)] + [len(text)]
    found: dict[str, Decision] = {}
    for start, end in pairwise(items):
        chunk = text[start:end]
        outcome = _OUTCOME.search(chunk)
        if not outcome:
            continue
        kind, year, serial = outcome.group(1).title(), outcome.group(2), outcome.group(3)
        body = _ITEM.sub("", chunk[: outcome.start()], count=1)
        body = re.sub(rf"^\s*{kind.upper()}\s+", "", body)
        caption, *rest = _PRESENTED.split(body, maxsplit=1)
        vote = rest[0] if rest else ""
        number = f"{year}-{serial.zfill(4)}"
        found.setdefault(
            number,
            Decision(
                kind=kind,
                number=number,
                caption=_READING.sub("", caption).strip(),
                vote=clean_text(vote, VOTE_CHARS).rstrip("."),
                page=sum(1 for s in starts if s <= start),
            ),
        )
    return list(found.values())
