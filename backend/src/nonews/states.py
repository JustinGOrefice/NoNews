"""Laws enacted by U.S. state legislatures, from the Open States API (Plural Policy).

Each state is its own local source ("Ohio Legislature"), scoped to that state's readers
(sources.STATE_SOURCES). A bill becomes an article when one of its actions says it became law
in the last SIGNED_WITHIN days: signed by the governor, or law without a signature or over a
veto. Bills are read in the order Open States last updated them, from where the state's last
poll stopped: an action added to a bill, even one dated days back, updates it (#165, #183).
Docs: https://docs.openstates.org/api-v3/
"""

from __future__ import annotations

import logging
import re
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Any

import httpx

from .fetch import RawArticle, article_id, clean_text, http_client, https_link
from .sources import US_STATES, Source

log = logging.getLogger(__name__)

API = "https://v3.openstates.org"
HTTP_TIMEOUT_S = 30
PER_PAGE = 20
MAX_PAGES = 5  # per state per run; a state with more updated bills continues next run (#165)
# A signing can reach Open States days after its date, and a state can go unpolled for a while
# (the worker down, the daily limit reached). Accept one this old; add_raw skips laws already
# stored (#183).
SIGNED_WITHIN = timedelta(days=30)
# More bills updated since a state's last poll than this (20 pages), most of them with no action
# since then, means Open States is re-importing the state: read by latest action for that poll
# instead (see enacted). A backlog (a state unpolled for days) or a real signing day updates
# bills because they had actions, and is read by update time however long it takes.
BULK_UPDATES = 400
# The share of the first page's bills with no action since the poll's start that marks a
# re-import. Measured 2026-12-08: New York's re-import 19 of 20, Ohio's 20 of 20; ordinary
# updates in Massachusetts 1 of 20, and 13 of 20 at most on a later page.
STALE_SHARE = 0.75
# After a re-import, the next poll starts this long before the re-import's poll began, so an
# update made while it ran isn't skipped.
BULK_MARGIN = timedelta(hours=1)
# The free tier allows only a few requests a minute (six in 30 seconds hit a 429) and 250 a
# day. Requests are spaced out, so a run over every state takes about 11 minutes. A 429 for the
# minute's limit waits once, then fails; one for the day's limit fails at once.
REQUEST_GAP_S = 12.0
RATE_LIMIT_WAIT_S = 60.0
TOO_MANY = httpx.codes.TOO_MANY_REQUESTS
# Open States action classifications that mean the bill is now law.
ENACTED = {"became-law", "executive-signature"}
_API_URL = re.compile(r"/api/", re.IGNORECASE)


def daily_limit(resp: httpx.Response) -> bool:
    """Whether a 429 is for the day's limit ("exceeded limit of 250/day"), not the minute's."""
    return resp.status_code == TOO_MANY and "/day" in resp.text


def jurisdiction(code: str) -> str:
    kind = "district" if code == "dc" else "state"
    return f"ocd-jurisdiction/country:us/{kind}:{code}/government"


@dataclass(frozen=True)
class Updates:
    """One poll of a state: the laws among the bills read, and where the next poll starts."""

    laws: list[RawArticle]
    cursor: datetime | None  # the last bill's update time; None when no bill was read
    done: bool  # every bill updated since the poll's start was read


class OpenStates:
    def __init__(
        self,
        api_key: str,
        http: httpx.Client | None = None,
        gap_s: float = REQUEST_GAP_S,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.http = http or http_client(HTTP_TIMEOUT_S)
        self.headers = {"X-API-KEY": api_key}  # a header, so the key never lands in a URL
        self.gap_s, self.sleep = gap_s, sleep
        self.last: float | None = None  # monotonic time of the last request

    def _get(self, params: httpx.QueryParams) -> httpx.Response:
        for attempt in range(2):
            if self.last is not None:
                self.sleep(max(0.0, self.last + self.gap_s - time.monotonic()))
            self.last = time.monotonic()
            resp = self.http.get(f"{API}/bills", headers=self.headers, params=params)
            if resp.status_code != TOO_MANY or attempt or daily_limit(resp):
                break
            log.info("Open States rate limit; waiting %ss", RATE_LIMIT_WAIT_S)
            self.sleep(RATE_LIMIT_WAIT_S)
        resp.raise_for_status()
        return resp

    def enacted(self, source: Source, since: datetime, today: date | None = None) -> Updates:
        """Laws among the source's bills that Open States updated since `since`, oldest update
        first, up to MAX_PAGES pages. Raises httpx.HTTPError when the service fails (a 429
        included: retried next run).

        Not by latest action: a signing recorded late keeps its own date, so a bill whose
        latest action is older than the poll would never be returned (#183). And reading the
        oldest updates first, a busy state that fills every page continues from the last one
        next run, where newest-first skipped everything past the last page (#165).

        Open States sometimes re-imports a whole state: New York updated 10,265 bills in a
        week (2026-11-25 to 12-03). Reading those would take about 500 requests, two days of
        the daily limit. So when more than BULK_UPDATES bills changed since `since` and most of
        the first page had no action since then (STALE_SHARE), this poll reads by latest action
        instead, and the next starts from now. A backlog or a signing day, whose bills did have
        actions, is read by update time over as many runs as it takes."""
        started = datetime.now(UTC)
        today = today or started.date()
        code = source.id.removesuffix("-legislature")
        signed_since = today - SIGNED_WITHIN
        laws: dict[str, RawArticle] = {}
        cursor: datetime | None = None
        start, page = since, 1
        for request in range(MAX_PAGES):
            # Each request starts at the last bill read, not at the next page number: a bill
            # updated again while the poll runs moves to the end of the list, and offset pages
            # would then skip the bill that took its place. updated_since is inclusive (checked
            # 2026-12-08), so the last bill read comes back once more; add_raw skips it. Open
            # States keeps times in UTC, without an offset.
            updated = start.astimezone(UTC).replace(tzinfo=None)
            params = [("updated_since", updated.isoformat()), ("sort", "updated_asc")]
            body = self._bills(code, params, page)
            total = body.get("pagination", {}).get("total_items")
            first = body.get("results", [])
            bulk = isinstance(total, int) and total > BULK_UPDATES
            if request == 0 and bulk and _re_import(first, since.date()):
                log.warning(
                    "Open States updated %s bills in %s since %s: a re-import; reading by "
                    "latest action",
                    total,
                    source.id,
                    updated.isoformat(),
                )
                found = self._by_action(source, code, since.date(), signed_since, today)
                return Updates(found, started - BULK_MARGIN, done=True)
            for bill in body.get("results", []):
                article = _article(source, code, bill, signed_since, today)
                if article:
                    laws[article.id] = article
                cursor = _updated(bill) or cursor
            if page >= body.get("pagination", {}).get("max_page", 1):
                return Updates(list(laws.values()), cursor, done=True)
            if cursor is not None and cursor > start:
                start, page = cursor, 1
            else:  # a whole page updated at one instant: only then, the next page by number
                page += 1
        return Updates(list(laws.values()), cursor, done=False)

    def _by_action(
        self, source: Source, code: str, since: date, signed_since: date, today: date
    ) -> list[RawArticle]:
        """Laws among the bills with an action since `since`, newest action first, up to
        MAX_PAGES pages: the read before #165, for a state in the middle of a re-import."""
        laws: list[RawArticle] = []
        for page in range(1, MAX_PAGES + 1):
            params = [("action_since", since.isoformat()), ("sort", "latest_action_desc")]
            body = self._bills(code, params, page)
            for bill in body.get("results", []):
                article = _article(source, code, bill, signed_since, today)
                if article:
                    laws.append(article)
            if page >= body.get("pagination", {}).get("max_page", 1):
                return laws
        log.warning("Open States: %s has more bills with recent actions than one read", source.id)
        return laws

    def _bills(self, code: str, params: list[tuple[str, str]], page: int) -> dict[str, Any]:
        """One page of the state's bills, with their actions, abstracts and sources."""
        body: dict[str, Any] = self._get(
            httpx.QueryParams(
                [
                    ("jurisdiction", jurisdiction(code)),
                    *params,
                    ("include", "actions"),
                    ("include", "abstracts"),
                    ("include", "sources"),
                    ("per_page", PER_PAGE),
                    ("page", page),
                ]
            )
        ).json()
        return body


def _re_import(bills: list[dict[str, Any]], since: date) -> bool:
    """Whether most of these bills were updated with no action since `since`: Open States
    re-importing them, not a legislature acting on them (#165 review)."""
    if not bills:
        return False
    stale = sum(1 for bill in bills if (_latest_action(bill) or date.min) < since)
    return stale >= STALE_SHARE * len(bills)


def _latest_action(bill: dict[str, Any]) -> date | None:
    """The date of the bill's latest action, from the field or from its actions."""
    days = [bill.get("latest_action_date")] + [a.get("date") for a in bill.get("actions", [])]
    parsed = []
    for day in days:
        try:
            parsed.append(date.fromisoformat(str(day or "")[:10]))
        except ValueError:
            continue
    return max(parsed, default=None)


def _updated(bill: dict[str, Any]) -> datetime | None:
    """When Open States last updated the bill, in UTC."""
    try:
        when = datetime.fromisoformat(str(bill.get("updated_at", "")).replace("Z", "+00:00"))
    except ValueError:
        return None
    return when if when.tzinfo else when.replace(tzinfo=UTC)


def _enacted(
    bill: dict[str, Any], since: date, today: date
) -> tuple[date, str, date | None] | None:
    """When the bill became law, what the record says, and a later effective date if any.

    Some states also mark the effective date as "became law", and dates can be wrong (a 2024
    signature recorded as 2028), so the earliest such action counts, and only if it falls
    between `since` and today.
    """
    dated = []
    for action in bill.get("actions", []):
        if ENACTED & set(action.get("classification") or []):
            try:
                when = date.fromisoformat(str(action.get("date", ""))[:10])
            except ValueError:
                continue
            dated.append((when, clean_text(action.get("description"), 200)))
    if not dated:
        return None
    dated.sort()
    when, note = dated[0]
    if not since <= when <= today:
        return None
    later = [d for d, _ in dated if d > when]
    return when, note, later[-1] if later else None


def _article(
    source: Source, code: str, bill: dict[str, Any], since: date, today: date
) -> RawArticle | None:
    # Laws only: resolutions (ceremonial ones, contract approvals) are not laws.
    if "bill" not in (bill.get("classification") or []):
        return None
    enacted = _enacted(bill, since, today)
    page = bill.get("openstates_url")
    if not enacted or not page:
        return None
    when, note, effective = enacted
    abstracts = [clean_text(a.get("abstract")) for a in bill.get("abstracts", [])]
    # The legislature's own page for readers: not one of its API addresses, which some states
    # list first ("legislation.nysenate.gov/api/3/bills/...", "search-prod.lis.state.oh.us/api/").
    # Open States lists some as plain HTTP; readers get only HTTPS (#495).
    official = [
        https_link(url)
        for s in bill.get("sources", [])
        if (url := s.get("url")) and not _API_URL.search(url)
    ]
    link = next(filter(None, official), None) or https_link(page)
    if link is None:
        return None
    # The state and bill number make the title unique: many bills share a generic title.
    title = clean_text(f"{US_STATES[code]} {bill.get('identifier', '')}: {bill.get('title', '')}")
    description = " ".join(
        part
        for part in (
            abstracts[0] if abstracts else "",
            f"Became law {when.isoformat()} ({note}).",
            f"Takes effect {effective.isoformat()}." if effective else "",
        )
        if part
    )
    return RawArticle(
        id=article_id(page),
        source_id=source.id,
        url=link,
        title=title[:300],
        description=description,
        published_at=datetime(when.year, when.month, when.day, tzinfo=UTC),
    )
