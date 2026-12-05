"""Decisions by U.S. city councils, from the Legistar Web API (Granicus).

Each city council is its own local source ("Seattle City Council"), scoped to that city's
readers (sources.CITY_SOURCES). An item becomes an article when the council passed it: it has a
passed date, its type is one of the city's decision types, and its status isn't a failure or a
filing. Docs: https://webapi.legistar.com/Help
"""

from __future__ import annotations

import logging
import re
from collections import Counter
from collections.abc import Mapping
from datetime import UTC, date, datetime
from typing import Any

import httpx

from .fetch import RawArticle, article_id, clean_text
from .sources import CITIES_BY_SLUG, City, Source

log = logging.getLogger(__name__)

API = "https://webapi.legistar.com/v1"
HTTP_TIMEOUT_S = 30
TOP = 1000  # Legistar's largest page; a city passes a few hundred items a month at most
# Statuses that mean the item didn't pass, or was only received: a passed date alone isn't
# enough (Boston files committee reports with one; Baltimore records failed bills with one).
NOT_PASSED = re.compile(
    r"fail|did not pass|withdrawn|denied|dead|expired|filed|file$|vetoed|agenda ready|"
    r"committee|referred|introduced|returned|settled|historical|presentation|minutes|vacancy",
    re.IGNORECASE,
)
# A Legistar item title can run to pages; the description keeps the start.
DESCRIPTION_CHARS = 1200
HEADLINE_CHARS = 200
MIN_NAME_CHARS = 15  # shorter names are codes ("CB 121276"), not descriptions


class LegistarError(httpx.HTTPStatusError):
    """A failed request, with a message that never includes the URL: some cities' URLs carry
    an API token."""


class Legistar:
    def __init__(
        self, tokens: Mapping[str, str] | None = None, http: httpx.Client | None = None
    ) -> None:
        self.http = http or httpx.Client(timeout=HTTP_TIMEOUT_S)
        # Token per city slug. Legistar takes a token only in the URL, so the URL must never be
        # logged or kept: errors carry no URL, and the CLI quiets httpx's request log.
        self.tokens = dict(tokens or {})

    def ready(self, source: Source) -> bool:
        """Whether the source's city can be asked: it needs no token, or its token is set."""
        city = _city(source)
        return city.key_env is None or bool(self.tokens.get(city.slug))

    def passed(self, source: Source, since: date, today: date | None = None) -> list[RawArticle]:
        """Decisions the source's council passed between `since` and today. Raises
        httpx.HTTPError when the service fails."""
        today = today or datetime.now(UTC).date()
        city = _city(source)
        params: dict[str, str | int] = {
            "$filter": f"MatterPassedDate ge datetime'{since.isoformat()}'"
            f" and MatterPassedDate le datetime'{today.isoformat()}'",
            "$orderby": "MatterPassedDate desc",
            "$top": TOP,
        }
        if city.key_env:
            params["token"] = self.tokens[city.slug]
        try:
            resp = self.http.get(f"{API}/{city.client}/matters", params=params)
        except httpx.HTTPError as e:
            # Transport errors name no URL, but say so plainly rather than trust that.
            raise httpx.TransportError(f"Legistar {city.client}: {type(e).__name__}") from None
        if resp.is_error:
            raise LegistarError(
                f"Legistar {city.client} answered {resp.status_code}",
                request=resp.request,
                response=resp,
            )
        matters = resp.json()
        articles = [a for m in matters if (a := _article(source, city, m, since, today))]
        if matters and not articles:
            # Usually routine; if it persists, the city may have renamed its types.
            seen = Counter(
                f"{m.get('MatterTypeName')}/{m.get('MatterStatusName')}" for m in matters
            )
            log.info("%s: none of %d passed items count: %s", city.slug, len(matters), seen)
        return articles


def _city(source: Source) -> City:
    return CITIES_BY_SLUG[source.id.removesuffix("-council")]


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
    if kind not in city.types or NOT_PASSED.search(status) or not when:
        return None
    if not since <= when <= today or not matter.get("MatterId") or not matter.get("MatterGuid"):
        return None
    page = (
        f"{city.homepage}/gateway.aspx?M=L&ID={matter['MatterId']}"
        if city.gateway
        else f"{city.homepage}/LegislationDetail.aspx"
        f"?ID={matter['MatterId']}&GUID={matter['MatterGuid']}"
    )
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
    )
