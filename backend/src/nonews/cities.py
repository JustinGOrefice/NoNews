"""Decisions by U.S. city councils, from the Legistar Web API (Granicus), for Chicago from
the City Clerk's eLMS, for Houston from the City Secretary's minutes (houston.py), for Mesa
from the City Clerk's minutes (mesa.py), for Sacramento from the council's minutes in Legistar
(sacramento.py), and for San José from the minutes attached in its Legistar (sanjose.py).

Each city council is its own local source ("Seattle City Council"), scoped to that city's
readers (sources.CITY_SOURCES). An item becomes an article when the council passed it: it has a
passed date, its type is one of the city's decision types, and its status isn't a failure or a
filing. Docs: https://webapi.legistar.com/Help and https://api.chicityclerkelms.chicago.gov

A mayor's veto often comes days or weeks after the vote that stored the item, so `vetoed` reads
the items a council passed in the last VETO_LOOKBACK and names those vetoed since (#278). Until
the mayor's time to veto has passed, the story says it's waiting for the mayor (#273). A
council can override a veto, so `overridden` asks about the items NoNews took out for one (#285).
"""

from __future__ import annotations

import logging
import re
from collections import Counter
from collections.abc import Callable, Mapping
from datetime import UTC, date, datetime, timedelta
from typing import Any, Protocol
from urllib.parse import parse_qs, urlsplit

import httpx

from .fetch import LEGISTAR_USER_AGENT, RawArticle, article_id, clean_text, http_client
from .houston import HoustonMinutes
from .mesa import MesaMinutes
from .sacramento import SacramentoMinutes
from .sanjose import SanJoseMinutes
from .sources import CITIES_BY_SLUG, City, Source

log = logging.getLogger(__name__)

API = "https://webapi.legistar.com/v1"
HTTP_TIMEOUT_S = 30
TOP = 1000  # Legistar's largest page; a city passes a few hundred items a month at most
# One page is enough on a normal day. The first read after a long outage goes back up to 100
# days (pipeline.CITY_GAP_MAX), which can take a busy city a second page. Past this many, the
# oldest items aren't read.
MAX_PAGES = 5
# Statuses that mean the item didn't pass, or was only received: a passed date alone isn't
# enough (Boston files committee reports with one; Baltimore records failed bills with one).
NOT_PASSED = re.compile(
    r"fail|did not pass|withdrawn|denied|dead|expired|filed|file$|agenda ready|"
    r"committee|referred|introduced|returned|settled|historical|presentation|minutes|vacancy",
    re.IGNORECASE,
)
# A mayor's veto, by status: "Vetoed" (New York, Madison), "Mayoral Veto" (Denver), "Veto
# Sustained". From the #273 research, and not checked against the API yet (#283).
# A veto the council overrode ("Veto Overridden") means the item passed after all.
VETO = re.compile(r"veto", re.IGNORECASE)
OVERRIDDEN = re.compile(r"overrid", re.IGNORECASE)
# Statuses that say the mayor has already acted, or no longer can: "Enacted" (New York,
# Baltimore, Philadelphia; New York's "Enacted (Mayor's Desk for Signature)" is still waiting),
# "Signed" (Chicago) and "Veto Overridden". Legistar's are from the #273 research, like VETO's.
MAYOR_DONE = re.compile(r"^enacted$|\bsigned\b|overrid", re.IGNORECASE)
# A council takes a few days to send the mayor what it passed, and the mayor's days run from
# then (Seattle: within 5 days; Denver: 48 hours). The note stays this much longer.
PRESENTED_WITHIN_DAYS = 5
# How far back a poll looks for vetoes. A mayor has 5 to 30 days, and a veto can be recorded at
# the council's next meeting or later (Baltimore: within three meetings). Chicago's eLMS records
# one 2 to 4 weeks after the vote.
VETO_LOOKBACK_DAYS = 60
# An override (#285). A row of an item's history, or its status, that says the council overrode
# the veto: "Veto Overridden" (Seattle), "COMMON COUNCIL VETO OVERRIDDEN" (Milwaukee),
# "Overridden by Council" (New York). Madison's "Override Mayoral Veto" names the motion, which
# can fail, so it counts only when its row says it passed. The names are from the research on
# #273 and #285, and not checked against Legistar yet (#283).
OVERRIDE_DONE = re.compile(r"overridden", re.IGNORECASE)
OVERRIDE_FAILED = re.compile(r"fail|sustain|not overrid", re.IGNORECASE)
# How long after a veto took a story out NoNews keeps asking whether the council overrode it.
# Councils have from a week (Philadelphia) to their next few meetings (Baltimore: 5 to 20 days;
# Fresno: 30 days).
OVERRIDE_LOOKBACK_DAYS = 90
# Answers that mean the one item asked about is gone (a clerk deleted or renumbered it), not
# that the service is failing: that item is passed over, and the city's others are still asked.
GONE = frozenset({404, 410})
# A Legistar item title can run to pages; the description keeps the start.
DESCRIPTION_CHARS = 1200
HEADLINE_CHARS = 200
MIN_NAME_CHARS = 15  # shorter names are codes ("CB 121276"), not descriptions


def _body[T: (list[Any], dict[str, Any])](resp: httpx.Response, shape: type[T], name: str) -> T:
    """The response's JSON, if it has the expected shape. Raises httpx.DecodingError (an
    httpx.HTTPError, so the pipeline logs the city and goes on) for anything else, such as a
    maintenance page answered with 200."""
    try:
        body = resp.json()
    except ValueError:
        raise httpx.DecodingError(f"{name} answered no JSON") from None
    if not isinstance(body, shape):
        raise httpx.DecodingError(f"{name} answered JSON of the wrong shape")
    return body


class LegistarError(httpx.HTTPStatusError):
    """A failed request, with a message that never includes the URL: some cities' URLs carry
    an API token."""


class Legistar:
    def __init__(
        self, tokens: Mapping[str, str] | None = None, http: httpx.Client | None = None
    ) -> None:
        self.http = http or http_client(HTTP_TIMEOUT_S, user_agent=LEGISTAR_USER_AGENT)
        # Token per city slug. Legistar takes a token only in the URL, so the URL must never be
        # logged or kept: errors carry no URL, and the CLI quiets httpx's request log.
        self.tokens = dict(tokens or {})

    def ready(self, source: Source) -> bool:
        """Whether the source's city can be asked: it needs no token, or its token is set."""
        city = city_of(source)
        return city.key_env is None or bool(self.tokens.get(city.slug))

    def passed(self, source: Source, since: date, today: date | None = None) -> list[RawArticle]:
        """Decisions the source's council passed between `since` and today. Raises
        httpx.HTTPError when the service fails."""
        today = today or datetime.now(UTC).date()
        city = city_of(source)
        matters = self._matters(city, since, today)
        articles = [a for m in matters if (a := _article(source, city, m, since, today))]
        if matters and not articles:
            # Usually routine; if it persists, the city may have renamed its types.
            seen = Counter(
                f"{m.get('MatterTypeName')}/{m.get('MatterStatusName')}" for m in matters
            )
            log.info("%s: none of %d passed items count: %s", city.slug, len(matters), seen)
        return articles

    def vetoed(self, source: Source, since: date, today: date | None = None) -> list[str]:
        """Article ids of the source's decisions passed between `since` and today that the
        mayor has vetoed since. Assumes a vetoed item keeps its passed date, as Chicago's do.
        Raises httpx.HTTPError when the service fails."""
        today = today or datetime.now(UTC).date()
        city = city_of(source)
        return [
            article_id(_page(city, m))
            for m in self._matters(city, since, today)
            if str(m.get("MatterTypeName") or "").strip() in city.types
            and is_veto(str(m.get("MatterStatusName") or ""))
            and m.get("MatterId")
            and m.get("MatterGuid")
        ]

    def overridden(self, source: Source, stories: Mapping[str, str]) -> list[str]:
        """Of the source's decisions NoNews took out for a veto (`stories`: article id to the
        item's page), the ids of those whose veto the council has overridden since (#285). Two
        requests an item at most: its history, then the item itself for its status. Vetoes
        are a few a year. Built from Legistar's documentation while it refused every request
        (#283), and still unchecked against the service. An item the service no longer has is
        passed over. Raises httpx.HTTPError when the service fails."""
        city = city_of(source)
        found = []
        for story, page in stories.items():
            matter_id = _query(page, "ID")
            if not matter_id.isdigit():
                continue
            try:
                if self._overridden(city, matter_id):
                    found.append(story)
            except httpx.HTTPStatusError as e:
                if e.response.status_code not in GONE:
                    raise
                log.info("%s: item %s is gone; its override can't be checked", city.slug, matter_id)
        return found

    def _overridden(self, city: City, matter_id: str) -> bool:
        name = f"Legistar {city.client}"
        history = _body(self._get(city, f"matters/{matter_id}/histories", {}), list, name)
        if any(
            is_override(
                str(row.get("MatterHistoryActionName") or ""),
                row.get("MatterHistoryPassedFlag"),
                str(row.get("MatterHistoryPassedFlagName") or ""),
            )
            for row in history
            if isinstance(row, dict)
        ):
            return True
        matter = _body(self._get(city, f"matters/{matter_id}", {}), dict, name)
        return is_override(str(matter.get("MatterStatusName") or ""))

    def _matters(self, city: City, since: date, today: date) -> list[Any]:
        """The items with a passed date between `since` and today, newest first. A full page is
        followed by one up to its oldest day, not by a page number: items of one day come in no
        set order, so numbered pages could skip some."""
        found: list[Any] = []
        seen: set[Any] = set()
        until = today
        for _ in range(MAX_PAGES):
            params: dict[str, str | int] = {
                "$filter": f"MatterPassedDate ge datetime'{since.isoformat()}'"
                f" and MatterPassedDate le datetime'{until.isoformat()}'",
                "$orderby": "MatterPassedDate desc",
                "$top": TOP,
            }
            page = _body(self._get(city, "matters", params), list, f"Legistar {city.client}")
            found += [m for m in page if m.get("MatterId") not in seen]
            seen |= {m.get("MatterId") for m in page}
            oldest = min((d for m in page if (d := _passed_on(m))), default=until)
            if len(page) < TOP:
                return found
            if oldest >= until:
                break  # a full page of one day: the same request would answer the same
            until = oldest
        log.warning("%s: items passed before %s weren't all read", city.slug, until)
        return found

    def _get(self, city: City, path: str, params: dict[str, str | int]) -> httpx.Response:
        if city.key_env:
            params = {**params, "token": self.tokens[city.slug]}
        try:
            resp = self.http.get(f"{API}/{city.client}/{path}", params=params)
        except httpx.HTTPError as e:
            # Transport errors name no URL, but say so plainly rather than trust that.
            raise httpx.TransportError(f"Legistar {city.client}: {type(e).__name__}") from None
        if resp.is_error:
            raise LegistarError(
                f"Legistar {city.client} answered {resp.status_code}",
                request=resp.request,
                response=resp,
            )
        return resp


def city_of(source: Source) -> City:
    """The city behind a city council source."""
    return CITIES_BY_SLUG[source.id.removesuffix("-council")]


def is_veto(status: str) -> bool:
    """Whether a Legistar status says the mayor vetoed the item, and the veto stands."""
    return bool(VETO.search(status)) and not OVERRIDDEN.search(status)


def is_override(action: str, passed: object = None, result: str = "") -> bool:
    """Whether a row of an item's history says the council overrode the mayor's veto. `passed`
    and `result` are the row's own verdict on a motion (Legistar's MatterHistoryPassedFlag, 1
    or 0, and its name, "Pass" or "Fail"), where it gives one. Also reads a status."""
    if not OVERRIDDEN.search(action) or OVERRIDE_FAILED.search(f"{action} {result}"):
        return False
    if passed is not None and passed == 0:
        return False
    return bool(OVERRIDE_DONE.search(action)) or passed == 1


def _query(page: str, name: str) -> str:
    """One value from an item page's query string, or "" when it has none."""
    return (parse_qs(urlsplit(page).query).get(name) or [""])[0]


def mayor_until(city: City, kind: str, status: str, title: str, passed: date) -> date | None:
    """The last day a decision the council passed on `passed` says it's waiting for the mayor
    (#273): the mayor's days to sign or veto it, plus the days it takes to reach the mayor.
    None when the mayor can't veto it (the city has no veto, or not for this type of item),
    or the status says the mayor has acted."""
    if city.veto_days is None or MAYOR_DONE.search(status):
        return None
    if city.veto_types is not None and kind not in city.veto_types:
        return None
    if city.veto_title and city.veto_title not in title.lower():
        return None
    return passed + timedelta(days=city.veto_days + PRESENTED_WITHIN_DAYS)


def _page(city: City, matter: dict[str, Any]) -> str:
    """The item's public page, which is also its article's id."""
    if city.gateway:
        return f"{city.homepage}/gateway.aspx?M=L&ID={matter['MatterId']}"
    return (
        f"{city.homepage}/LegislationDetail.aspx"
        f"?ID={matter['MatterId']}&GUID={matter['MatterGuid']}"
    )


def _passed_on(matter: dict[str, Any]) -> date | None:
    try:
        return date.fromisoformat(str(matter.get("MatterPassedDate") or "")[:10])
    except ValueError:
        return None


def _article(
    source: Source, city: City, matter: dict[str, Any], since: date, today: date
) -> RawArticle | None:
    kind = str(matter.get("MatterTypeName") or "").strip()
    status = str(matter.get("MatterStatusName") or "").strip()
    when = _passed_on(matter)
    # Test records carry future dates (Denver's 2030 "Historical" votes): only up to today.
    if kind not in city.types or NOT_PASSED.search(status) or is_veto(status) or not when:
        return None
    if not since <= when <= today or not matter.get("MatterId") or not matter.get("MatterGuid"):
        return None
    page = _page(city, matter)
    file = clean_text(matter.get("MatterFile"), 40)
    full = clean_text(matter.get("MatterTitle"), DESCRIPTION_CHARS)
    name = clean_text(matter.get("MatterName"), HEADLINE_CHARS)
    # Some cities give a short name ("Zoning - Conditional Use - Crematorium"); others leave it
    # empty or repeat the file number, so the headline falls back to the start of the title.
    short = (
        name if len(name) >= MIN_NAME_CHARS and name != file else clean_text(full, HEADLINE_CHARS)
    )
    # The city and file number make the title unique: many items share a generic title.
    title = clean_text(f"{city.name} {file}: {short}")
    summary = (
        clean_text(matter.get(city.summary_field), DESCRIPTION_CHARS) if city.summary_field else ""
    )
    description = " ".join(
        part for part in (full, summary, f"Passed {when.isoformat()} ({kind}, {status}).") if part
    )
    return RawArticle(
        id=article_id(page),
        source_id=source.id,
        url=page,
        title=title[:300],
        description=description,
        published_at=datetime(when.year, when.month, when.day, tzinfo=UTC),
        mayor_until=mayor_until(city, kind, status, full, when),
    )


ELMS_API = "https://api.chicityclerkelms.chicago.gov"
ELMS_TOP = 500  # eLMS's largest page
ELMS_ID = re.compile(r"[0-9A-Za-z-]+")  # an item's id, as it appears in its page's address
# A regular Chicago council meeting finalizes 600 to 1,300 items, about one a month. A look-back
# can span two meetings, or four after a long outage (pipeline.CITY_GAP_MAX). Past this many
# pages, the oldest items aren't read.
ELMS_MAX_PAGES = 12
# Sub-statuses of a final item that mean the council passed it. Anything else (Failed to Pass,
# Placed on File, Vetoed, Tabled, Void, Withdrawn) didn't.
ELMS_PASSED = frozenset(
    {
        "Passed",
        "Passed as Substitute",
        "Adopted",
        "Adopted as Substitute",
        "Signed",
        "Published in Special Pamphlet",
    }
)


class Elms:
    """Chicago's Electronic Legislative Management System, which replaced Legistar in 2023. Its
    public API needs no key. Each item's controlling body names the committee it was referred
    to, not who passed it; the final action date and sub-status are the council's."""

    def __init__(self, http: httpx.Client | None = None) -> None:
        self.http = http or http_client(HTTP_TIMEOUT_S)

    def passed(self, source: Source, since: date, today: date | None = None) -> list[RawArticle]:
        """Decisions the source's council passed between `since` and today. Raises
        httpx.HTTPError when the service fails."""
        today = today or datetime.now(UTC).date()
        city = city_of(source)
        matters: list[dict[str, Any]] = []
        for page in range(ELMS_MAX_PAGES):
            params: dict[str, str | int] = {
                "filter": f"finalActionDate ge {since.isoformat()}T00:00:00Z"
                f" and finalActionDate le {today.isoformat()}T23:59:59Z",
                "sort": "finalActionDate desc",
                "top": ELMS_TOP,
                "skip": page * ELMS_TOP,
            }
            body = _body(self._get(city, params), dict, f"eLMS {city.slug}")
            matters += body.get("data") or []
            if len(matters) >= int((body.get("meta") or {}).get("count") or 0):
                break
        else:
            log.warning("%s: over %d final items; the oldest aren't read", city.slug, len(matters))
        articles = [a for m in matters if (a := _elms_article(source, city, m, since, today))]
        if matters and not articles:
            seen = Counter(f"{m.get('type')}/{m.get('subStatus')}" for m in matters)
            log.info("%s: none of %d final items count: %s", city.slug, len(matters), seen)
        return articles

    def vetoed(self, source: Source, since: date, today: date | None = None) -> list[str]:
        """Article ids of the source's decisions passed between `since` and today that the
        mayor has vetoed since. A vetoed item keeps its vote as its final action date, and
        its sub-status becomes "Vetoed" (checked 2026-12-10). One request: a few a year."""
        today = today or datetime.now(UTC).date()
        city = city_of(source)
        params: dict[str, str | int] = {
            "filter": f"subStatus eq 'Vetoed' and finalActionDate ge {since.isoformat()}T00:00:00Z"
            f" and finalActionDate le {today.isoformat()}T23:59:59Z",
            "top": ELMS_TOP,
        }
        resp = self._get(city, params)
        matters = _body(resp, dict, f"eLMS {city.slug}").get("data") or []
        return [
            article_id(f"{city.homepage}/Matter/?matterId={m['matterId']}")
            for m in matters
            if str(m.get("type") or "").strip() in city.types and m.get("matterId")
        ]

    def overridden(self, source: Source, stories: Mapping[str, str]) -> list[str]:
        """Of the source's decisions NoNews took out for a veto (`stories`: article id to the
        item's page), the ids of those whose veto the council has overridden since (#285). One
        request an item. No Chicago override had been recorded when #273 was researched, so
        what one looks like is a guess: a sub-status or an action that says "overridden". An
        item the service no longer has is passed over."""
        city = city_of(source)
        found = []
        for story, page in stories.items():
            matter_id = _query(page, "matterId")
            if not ELMS_ID.fullmatch(matter_id):
                continue
            try:
                resp = self._get(city, {}, f"matter/{matter_id}")
            except httpx.HTTPStatusError as e:
                if e.response.status_code not in GONE:
                    raise
                log.info("%s: item %s is gone; its override can't be checked", city.slug, matter_id)
                continue
            matter = _body(resp, dict, f"eLMS {city.slug}")
            actions = [a for a in matter.get("actions") or [] if isinstance(a, dict)]
            if is_override(str(matter.get("subStatus") or "")) or any(
                is_override(str(a.get("actionName") or "")) for a in actions
            ):
                found.append(story)
        return found

    def _get(
        self, city: City, params: dict[str, str | int], path: str = "matter"
    ) -> httpx.Response:
        try:
            resp = self.http.get(f"{ELMS_API}/{path}", params=params)
        except httpx.HTTPError as e:
            raise httpx.TransportError(f"eLMS {city.slug}: {type(e).__name__}") from None
        if resp.is_error:
            raise httpx.HTTPStatusError(
                f"eLMS {city.slug} answered {resp.status_code}",
                request=resp.request,
                response=resp,
            )
        return resp


def _elms_article(
    source: Source, city: City, matter: dict[str, Any], since: date, today: date
) -> RawArticle | None:
    kind = str(matter.get("type") or "").strip()
    status = str(matter.get("subStatus") or "").strip()
    category = clean_text(matter.get("matterCategory"), 120)
    try:
        when = date.fromisoformat(str(matter.get("finalActionDate") or "")[:10])
    except ValueError:
        return None
    if kind not in city.types or status not in ELMS_PASSED or not matter.get("matterId"):
        return None
    if category.startswith(city.skip_categories) or not since <= when <= today:
        return None
    page = f"{city.homepage}/Matter/?matterId={matter['matterId']}"
    record = clean_text(matter.get("recordNumber"), 40)
    full = clean_text(matter.get("title"), DESCRIPTION_CHARS)
    title = clean_text(f"{city.name} {record}: {clean_text(full, HEADLINE_CHARS)}")
    filed = f"; {category}" if category else ""
    return RawArticle(
        id=article_id(page),
        source_id=source.id,
        url=page,
        title=title[:300],
        description=f"{full} Passed {when.isoformat()} ({kind}, {status}{filed}).",
        published_at=datetime(when.year, when.month, when.day, tzinfo=UTC),
        mayor_until=mayor_until(city, kind, status, full, when),
    )


class CityFetcher(Protocol):
    def passed(self, source: Source, since: date, today: date | None = None) -> list[RawArticle]:
        """Decisions the source's council passed between `since` and today."""


# The cities read from their minutes, by City.system, with the client that reads each.
MINUTES: dict[str, Callable[[], CityFetcher]] = {
    "houston": HoustonMinutes,
    "mesa": MesaMinutes,
    "sacramento": SacramentoMinutes,
    "sanjose": SanJoseMinutes,
}


class Councils:
    """Every covered city council, each asked through its own system."""

    def __init__(
        self,
        legistar: Legistar,
        elms: Elms | None = None,
        minutes: Mapping[str, CityFetcher] | None = None,
    ) -> None:
        self.legistar = legistar
        self.elms = elms or Elms()
        # A live client for each minutes city not given (tests pass offline ones).
        given = minutes or {}
        self.minutes = {system: given.get(system) or make() for system, make in MINUTES.items()}

    @property
    def tokens(self) -> dict[str, str]:
        return self.legistar.tokens

    def ready(self, source: Source) -> bool:
        """Whether the source's city can be asked: eLMS and minutes always; Legistar when it
        needs no token or its token is set."""
        return city_of(source).system != "legistar" or self.legistar.ready(source)

    def vetoed(self, source: Source, since: date, today: date | None = None) -> list[str]:
        """Article ids of the source's decisions passed since `since` that the mayor has
        vetoed since. The minutes cities (Houston, Mesa, Sacramento, San José) have no mayoral
        veto (#273), so they're never asked."""
        system = city_of(source).system
        if system == "elms":
            return self.elms.vetoed(source, since, today)
        if system == "legistar":
            return self.legistar.vetoed(source, since, today)
        return []

    def overridden(self, source: Source, stories: Mapping[str, str]) -> list[str]:
        """Of the source's decisions NoNews took out for a veto (article id to the item's
        page), the ids of those whose veto the council has overridden since (#285)."""
        system = city_of(source).system
        if system == "elms":
            return self.elms.overridden(source, stories)
        if system == "legistar":
            return self.legistar.overridden(source, stories)
        return []

    def passed(self, source: Source, since: date, today: date | None = None) -> list[RawArticle]:
        system = city_of(source).system
        if system == "elms":
            return self.elms.passed(source, since, today)
        if system in self.minutes:
            return self.minutes[system].passed(source, since, today)
        return self.legistar.passed(source, since, today)
