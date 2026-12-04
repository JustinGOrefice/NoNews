"""Laws enacted by U.S. state legislatures, from the Open States API (Plural Policy).

Each state is its own local source ("Ohio Legislature"), scoped to that state's readers
(sources.STATE_SOURCES). A bill becomes an article when one of its actions since the last run
says it became law: signed by the governor, or law without a signature or over a veto.
Docs: https://docs.openstates.org/api-v3/
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from datetime import UTC, date, datetime
from typing import Any

import httpx

from .fetch import RawArticle, article_id, clean_text
from .sources import US_STATES, Source

log = logging.getLogger(__name__)

API = "https://v3.openstates.org"
HTTP_TIMEOUT_S = 30
PER_PAGE = 20
MAX_PAGES = 5  # per state per run; a busy signing week rarely needs more
# The free tier allows only a few requests a minute (six in 30 seconds hit a 429), so requests
# are spaced out: a run over every state takes about 11 minutes. A 429 waits once, then fails.
REQUEST_GAP_S = 12.0
RATE_LIMIT_WAIT_S = 60.0
# Open States action classifications that mean the bill is now law.
ENACTED = {"became-law", "executive-signature"}


def jurisdiction(code: str) -> str:
    kind = "district" if code == "dc" else "state"
    return f"ocd-jurisdiction/country:us/{kind}:{code}/government"


class OpenStates:
    def __init__(
        self,
        api_key: str,
        http: httpx.Client | None = None,
        gap_s: float = REQUEST_GAP_S,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.http = http or httpx.Client(timeout=HTTP_TIMEOUT_S)
        self.headers = {"X-API-KEY": api_key}  # a header, so the key never lands in a URL
        self.gap_s, self.sleep = gap_s, sleep
        self.last: float | None = None  # monotonic time of the last request

    def _get(self, params: httpx.QueryParams) -> httpx.Response:
        for attempt in range(2):
            if self.last is not None:
                self.sleep(max(0.0, self.last + self.gap_s - time.monotonic()))
            self.last = time.monotonic()
            resp = self.http.get(f"{API}/bills", headers=self.headers, params=params)
            if resp.status_code != httpx.codes.TOO_MANY_REQUESTS or attempt:
                break
            log.info("Open States rate limit; waiting %ss", RATE_LIMIT_WAIT_S)
            self.sleep(RATE_LIMIT_WAIT_S)
        resp.raise_for_status()
        return resp

    def enacted(self, source: Source, since: date) -> list[RawArticle]:
        """Bills in the source's state that became law on or after `since`. Raises
        httpx.HTTPError when the service fails (a 429 included: retried next run)."""
        code = source.id.removesuffix("-legislature")
        articles: list[RawArticle] = []
        for page in range(1, MAX_PAGES + 1):
            body = self._get(
                httpx.QueryParams(
                    [
                        ("jurisdiction", jurisdiction(code)),
                        ("action_since", since.isoformat()),
                        ("sort", "latest_action_desc"),
                        ("include", "actions"),
                        ("include", "abstracts"),
                        ("include", "sources"),
                        ("per_page", PER_PAGE),
                        ("page", page),
                    ]
                )
            ).json()
            for bill in body.get("results", []):
                article = _article(source, code, bill, since)
                if article:
                    articles.append(article)
            if page >= body.get("pagination", {}).get("max_page", 1):
                break
        return articles


def _enacted_on(bill: dict[str, Any], since: date) -> tuple[date, str] | None:
    for action in bill.get("actions", []):
        if ENACTED & set(action.get("classification") or []):
            when = date.fromisoformat(str(action.get("date", ""))[:10])
            if when >= since:
                return when, clean_text(action.get("description"), 200)
    return None


def _article(source: Source, code: str, bill: dict[str, Any], since: date) -> RawArticle | None:
    enacted = _enacted_on(bill, since)
    page = bill.get("openstates_url")
    if not enacted or not page:
        return None
    when, action = enacted
    abstracts = [clean_text(a.get("abstract")) for a in bill.get("abstracts", [])]
    official = [s.get("url") for s in bill.get("sources", []) if s.get("url")]
    # The state and bill number make the title unique: many bills share a generic title.
    title = clean_text(f"{US_STATES[code]} {bill.get('identifier', '')}: {bill.get('title', '')}")
    description = " ".join(
        part
        for part in (
            abstracts[0] if abstracts else "",
            f"Became law {when.isoformat()} ({action}).",
        )
        if part
    )
    return RawArticle(
        id=article_id(page),
        source_id=source.id,
        url=official[0] if official else page,
        title=title[:300],
        description=description,
        published_at=datetime(when.year, when.month, when.day, tzinfo=UTC),
    )
