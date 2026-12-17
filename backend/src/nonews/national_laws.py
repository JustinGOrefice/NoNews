"""Acts newly enacted by national parliaments outside the U.S.: Canada, Australia, Ireland and
the United Kingdom.

Each country's parliament is a scoped source (sources.NATIONAL_LAW_SOURCES), shown only to
readers in that country, like a state legislature to readers in its state. One request per
country per poll reads the Acts enacted in the last LOOKBACK days; add_raw skips those already
stored. Each country passes a few Acts a month (#222, #223, #224, #218).

- Canada: bills that received Royal Assent, from LEGISinfo's JSON list of the current
  session's bills (https://www.parl.ca/legisinfo/en/bills/json). It gives no summary for
  enacted bills, only the long title, so the summary comes from the bill's text (act_texts.py).
- Australia: Acts from the Federal Register of Legislation's API, by the time they were
  registered (https://api.prod.legislation.gov.au/v1/titles). No summary either, so what the
  Act covers comes from its text (act_texts.py). Companion
  Acts that only impose a levy, a charge or a tax, or make consequential amendments, for a main
  Act sent anyway, are left out (COMPANION).
- Ireland: Acts from the Houses of the Oireachtas API (https://api.oireachtas.ie/v1/
  legislation), whose long titles say what each Act does.
- United Kingdom: UK Public General Acts from legislation.gov.uk's Atom feed of them
  (https://www.legislation.gov.uk/ukpga/data.feed), newest first. Acts only (owner decision
  2026-12-10): no statutory instruments, and no Acts of the Scottish Parliament, the Senedd
  or the Northern Ireland Assembly, which apply to one nation. The feed gives when the Act
  was published on the site, not its Royal Assent date. Written where the site couldn't be
  reached, and tested on made-up records. Seen answering on 2026-12-10, from a development
  machine (not the server): an Atom feed of 20 Acts, newest chapter first, each with the id
  (".../id/ukpga/2026/28"), title, summary (the long title), published and updated read here.
  No Act fell in the 30 days then (the newest, the Sovereign Grant Act 2026, was published on
  2026-11-02), so no real Act has reached the classifier yet.
"""

from __future__ import annotations

import io
import logging
import re
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from typing import Any

import feedparser
import httpx

from .act_texts import ActTexts
from .fetch import RawArticle, article_id, clean_text, entry_published, http_client
from .sources import Source

log = logging.getLogger(__name__)

HTTP_TIMEOUT_S = 30
# An Act enacted this long ago is still taken: Australia's register posts an Act a day or more
# after assent, Ireland's API a week after signing, and a country can go unpolled for a while.
LOOKBACK = timedelta(days=30)

CANADA_BILLS = "https://www.parl.ca/legisinfo/en/bills/json"
CANADA_BILL_PAGE = "https://www.parl.ca/legisinfo/en/bill/{parliament}-{session}/{number}"

AUSTRALIA_TITLES = "https://api.prod.legislation.gov.au/v1/titles"
AUSTRALIA_ACT_PAGE = "https://www.legislation.gov.au/{id}/asmade"
AUSTRALIA_TOP = 100  # about 10 Acts a month are registered; 19 in the 30 days to 2026-12-10
# Companion Acts, by name: a levy, charge or tax imposed in its own Act (the Constitution keeps
# taxes apart), or the consequential amendments for a main Act. Each comes with a main Act
# that is sent anyway: on 2026-12-02 the "Domestic Gas Reservation Act 2026" came with its
# "Levy Act" and its "(Consequential Amendments) Act". 14 of the 123 Acts of 2026 to Dec 10.
COMPANION = re.compile(
    r"\bConsequential\b"  # "(Consequential Amendments)", "(Consequential and Transitional ...)"
    r"|\((Charges|[^()]*Levy)\)( Amendment)? Act\b"  # "(Charges) Amendment Act", "(... Levy) Act"
    r"|\b(Levy|Imposition) Act\b",  # "Domestic Gas Reservation Levy Act 2026"
    re.IGNORECASE,
)

IRELAND_LEGISLATION = "https://api.oireachtas.ie/v1/legislation"
IRELAND_BILL_PAGE = "https://www.oireachtas.ie/en/bills/bill/{year}/{number}/"
IRELAND_LIMIT = 100  # about 40 Acts a year

UK_ACTS_FEED = "https://www.legislation.gov.uk/ukpga/data.feed"
UK_ACT_PAGE = "https://www.legislation.gov.uk/ukpga/{year}/{number}"
UK_PAGE = 20  # the feed's first page, newest Acts first; the UK passes about 40 Acts a year
# A UK Public General Act's identifier or page: ".../id/ukpga/2026/52", ".../ukpga/2026/52/
# contents/enacted". Scottish (asp), Welsh (asc, anaw) and Northern Ireland (nia) Acts, local
# Acts (ukla) and statutory instruments (uksi) don't match.
UK_ACT = re.compile(r"legislation\.gov\.uk/(?:id/)?ukpga/(\d{4})/(\d+)(?:/|$)")


class UnexpectedAnswerError(ValueError):
    """The service answered, but not with what its reader expects (a maintenance page, a
    changed format). The pipeline counts it as the source failing and waits its interval."""


Act = tuple[str, str, str, datetime]  # page, title, description, when enacted
Reader = Callable[[date, date], list[Act]]


class NationalLaws:
    """Reads each country's newly enacted Acts: one request per country per call, and the
    official summary of one Act at a time, for the countries whose list gives only a title."""

    def __init__(self, http: httpx.Client | None = None, texts: ActTexts | None = None) -> None:
        self.http = http or http_client(HTTP_TIMEOUT_S)
        self.texts = texts or ActTexts(self.http)

    def summary(self, act: RawArticle) -> str:
        """What the Act does, from its own text (act_texts.py)."""
        return self.texts.summary(act)

    def enacted(self, source: Source, today: date) -> list[RawArticle]:
        """The source's Acts enacted from LOOKBACK before `today` to `today`. Raises
        httpx.HTTPError when the service fails, and UnexpectedAnswerError for an answer it
        can't read."""
        readers: dict[str, Reader] = {
            "ca-parliament": self._canada,
            "au-legislation": self._australia,
            "ie-oireachtas": self._ireland,
            "gb-legislation": self._united_kingdom,
        }
        acts = readers[source.id](today - LOOKBACK, today)
        return [
            RawArticle(
                id=article_id(url),
                source_id=source.id,
                url=url,
                title=title[:300],
                description=description,
                published_at=published,
            )
            for url, title, description, published in acts
        ]

    def _json(self, url: str, params: dict[str, str] | None = None) -> Any:
        return get_json(self.http, url, params)

    def _canada(self, since: date, today: date) -> list[Act]:
        """Bills of the current session that received Royal Assent between since and today.
        LEGISinfo lists every bill of the session in one answer (211 bills, about 1 MB, in
        December 2026). A bill that received assent in a session that ended is not listed: the
        session ends after its last assents, which a poll every few hours has already read."""
        bills = self._json(CANADA_BILLS)
        if not isinstance(bills, list):
            raise UnexpectedAnswerError("LEGISinfo answered JSON of the wrong shape")
        return [act for bill in bills if (act := _canadian_act(bill, since, today))]

    def _australia(self, since: date, today: date) -> list[Act]:
        """Acts registered since `since`, assented to between since and today."""
        # The register keeps Canberra times with no offset, and answers 400 to a time with one.
        start = f"{since.isoformat()}T00:00:00"
        body = self._json(
            AUSTRALIA_TITLES,
            {
                "$filter": f"collection eq 'Act' and asMadeRegisteredAt ge {start}",
                "$select": "id,name,makingDate,asMadeRegisteredAt,collection",
                "$orderby": "asMadeRegisteredAt desc",
                "$top": str(AUSTRALIA_TOP),
            },
        )
        titles = body.get("value") if isinstance(body, dict) else None
        if not isinstance(titles, list):
            raise UnexpectedAnswerError(
                "The Federal Register of Legislation answered the wrong shape"
            )
        if len(titles) >= AUSTRALIA_TOP:
            log.warning("Federal Register of Legislation: more Acts than one read; newest kept")
        return [act for title in titles if (act := _australian_act(title, since, today))]

    def _ireland(self, since: date, today: date) -> list[Act]:
        """Acts signed between since and today. The API's date_start keeps bills with any
        event on or after it, and signing is an Act's last event, so every Act signed since
        is there; its lastUpdated changes for old Acts too, so it isn't used (#224)."""
        body = self._json(
            IRELAND_LEGISLATION,
            {
                "bill_status": "Enacted",
                "date_start": since.isoformat(),
                "limit": str(IRELAND_LIMIT),
            },
        )
        results = body.get("results") if isinstance(body, dict) else None
        if not isinstance(results, list):
            raise UnexpectedAnswerError("The Oireachtas API answered JSON of the wrong shape")
        if len(results) >= IRELAND_LIMIT:
            log.warning("Oireachtas API: more enacted bills than one read")
        return [act for r in results if (act := _irish_act(r.get("bill") or {}, since, today))]

    def _united_kingdom(self, since: date, today: date) -> list[Act]:
        """UK Public General Acts published on legislation.gov.uk between since and today,
        from the first page of its feed of them. Unverified against the real site (see the
        module's note): an answer that isn't a feed of UK Acts raises, so a wrong guess shows
        as a failing source and never as a quiet month."""
        resp = self.http.get(UK_ACTS_FEED)
        resp.raise_for_status()
        # As a stream: feedparser takes a bare string for an address or a file name.
        feed = feedparser.parse(io.BytesIO(resp.content)) if resp.content.strip() else None
        entries = list(feed.entries) if feed is not None and feed.get("version") else []
        found = [(entry, m) for entry in entries if (m := _uk_act_number(entry))]
        if not found:
            raise UnexpectedAnswerError("legislation.gov.uk answered no feed of UK Acts")
        dated = [(entry, m, when) for entry, m in found if (when := entry_published(entry))]
        if not dated:
            raise UnexpectedAnswerError("legislation.gov.uk's feed of UK Acts gave no dates")
        acts = [act for item in dated if (act := _uk_act(*item, since, today))]
        if len(entries) >= UK_PAGE and len(acts) == len(dated):
            log.warning("legislation.gov.uk: more Acts than one read; newest kept")
        return acts


def get_json(http: httpx.Client, url: str, params: dict[str, str] | None = None) -> Any:
    """A service's JSON answer. Raises httpx.HTTPError when the service fails, and
    UnexpectedAnswerError when it answers something else."""
    resp = http.get(url, params=params)
    resp.raise_for_status()
    try:
        return resp.json()
    except ValueError:
        raise UnexpectedAnswerError(f"{httpx.URL(url).host} answered no JSON") from None


def _day(value: object) -> date | None:
    try:
        return date.fromisoformat(str(value or "")[:10])
    except ValueError:
        return None


def _midnight(day: date) -> datetime:
    return datetime(day.year, day.month, day.day, tzinfo=UTC)


def _canadian_act(bill: dict[str, Any], since: date, today: date) -> Act | None:
    if not bill.get("ReceivedRoyalAssent") or not bill.get("NumberCode"):
        return None
    try:
        when = datetime.fromisoformat(str(bill.get("ReceivedRoyalAssentDateTime") or ""))
    except ValueError:
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=UTC)
    # Ottawa's date, which the record shows; a wrong future date is left out.
    if not since <= when.date() <= today:
        return None
    number = str(bill["NumberCode"])
    page = CANADA_BILL_PAGE.format(
        parliament=bill.get("ParliamentNumber"),
        session=bill.get("SessionNumber"),
        number=number.lower(),
    )
    # The bill number makes the title unique, as for state laws: long titles repeat ("An Act
    # to amend the Criminal Code").
    title = clean_text(f"{number}: {bill.get('LongTitleEn') or ''}")
    short = clean_text(bill.get("ShortTitleEn"))
    description = " ".join(
        part
        for part in (
            clean_text(bill.get("ShortLegislativeSummaryEn")),  # empty for enacted bills so far
            f"Short title: {short}." if short else "",
            f"Received Royal Assent on {when.date().isoformat()}.",
        )
        if part
    )
    return page, title, description, when.astimezone(UTC)


def _australian_act(title: dict[str, Any], since: date, today: date) -> Act | None:
    name = clean_text(title.get("name"))
    assented = _day(title.get("makingDate"))
    if title.get("collection") != "Act" or not title.get("id") or not name or not assented:
        return None
    if not since <= assented <= today or COMPANION.search(name):
        return None
    page = AUSTRALIA_ACT_PAGE.format(id=title["id"])
    description = f"Received Royal Assent on {assented.isoformat()}."
    return page, name, description, _midnight(assented)


def _irish_act(bill: dict[str, Any], since: date, today: date) -> Act | None:
    act = bill.get("act") or {}
    signed = _day(act.get("dateSigned"))
    name = clean_text(act.get("shortTitleEn"))
    if not signed or not name or not bill.get("billYear") or not bill.get("billNo"):
        return None
    if not since <= signed <= today:
        return None
    page = IRELAND_BILL_PAGE.format(year=bill["billYear"], number=bill["billNo"])
    # The long title says what the Act does, often in a full paragraph.
    long_title = clean_text(act.get("longTitleEn") or bill.get("longTitleEn"))
    description = " ".join(
        part for part in (long_title, f"Signed into law on {signed.isoformat()}.") if part
    )
    return page, name, description, _midnight(signed)


def _uk_act_number(entry: Any) -> re.Match[str] | None:
    """The year and chapter number of a UK Public General Act, from the entry's identifier or
    its page; None for anything else the feed may list."""
    return UK_ACT.search(str(entry.get("id") or "")) or UK_ACT.search(str(entry.get("link") or ""))


def _uk_act(
    entry: Any, number: re.Match[str], when: datetime, since: date, today: date
) -> Act | None:
    name = clean_text(entry.get("title"))
    year, chapter = int(number[1]), int(number[2])
    # An old Act whose entry changed carries a new date: its year says it isn't new.
    if not name or not since <= when.date() <= today or not since.year <= year <= today.year:
        return None
    page = UK_ACT_PAGE.format(year=year, number=chapter)
    # The summary, when the feed gives one, is the long title: "An Act to ...".
    description = " ".join(
        part
        for part in (
            clean_text(entry.get("summary")),
            f"An Act of the UK Parliament ({year} c. {chapter}),",
            f"published as enacted on legislation.gov.uk on {when.date().isoformat()}.",
        )
        if part
    )
    return page, name, description, when
