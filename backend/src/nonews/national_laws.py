"""Acts newly enacted by national parliaments outside the U.S.: Canada, Australia and Ireland.

Each country's parliament is a scoped source (sources.NATIONAL_LAW_SOURCES), shown only to
readers in that country, like a state legislature to readers in its state. One request per
country per poll reads the Acts enacted in the last LOOKBACK days; add_raw skips those already
stored. Each country passes a few Acts a month (#222, #223, #224).

- Canada: bills that received Royal Assent, from LEGISinfo's JSON list of the current
  session's bills (https://www.parl.ca/legisinfo/en/bills/json). It gives no summary for
  enacted bills, only the long title.
- Australia: Acts from the Federal Register of Legislation's API, by the time they were
  registered (https://api.prod.legislation.gov.au/v1/titles). No summary either. Companion
  Acts that only impose a levy, a charge or a tax, or make consequential amendments, for a main
  Act sent anyway, are left out (COMPANION).
- Ireland: Acts from the Houses of the Oireachtas API (https://api.oireachtas.ie/v1/
  legislation), whose long titles say what each Act does.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from typing import Any

import httpx

from .fetch import RawArticle, article_id, clean_text, http_client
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


class UnexpectedAnswerError(ValueError):
    """The service answered, but not with what its reader expects (a maintenance page, a
    changed format). The pipeline counts it as the source failing and waits its interval."""


Act = tuple[str, str, str, datetime]  # page, title, description, when enacted
Reader = Callable[[date, date], list[Act]]


class NationalLaws:
    """Reads each country's newly enacted Acts: one request per country per call."""

    def __init__(self, http: httpx.Client | None = None) -> None:
        self.http = http or http_client(HTTP_TIMEOUT_S)

    def enacted(self, source: Source, today: date) -> list[RawArticle]:
        """The source's Acts enacted from LOOKBACK before `today` to `today`. Raises
        httpx.HTTPError when the service fails, and UnexpectedAnswerError for an answer it
        can't read."""
        readers: dict[str, Reader] = {
            "ca-parliament": self._canada,
            "au-legislation": self._australia,
            "ie-oireachtas": self._ireland,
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
