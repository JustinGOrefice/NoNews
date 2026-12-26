"""HTTP API consumed by the mobile app: read-only, except readers' reports and feedback."""

from __future__ import annotations

import ipaddress
import logging
import os
import sqlite3
import threading
import time
from collections import deque
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Annotated, Any, Literal

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field, model_validator

from . import balance
from .env import flag, hours
from .ops import backup_folder, newest_backup
from .sources import (
    ALL_SOURCES_BY_ID,
    HELD_SOURCE_IDS,
    PAUSED_SOURCES,
    RESULTS_LEAGUES,
    SOURCES_BY_ID,
    Source,
)
from .store import CURSOR_SEP, Store, cursor_after, local_scopes, results_cursor
from .story_day import story_day

log = logging.getLogger(__name__)

FeedCategory = Literal["decisions", "good_news", "deep_dives", "sports"]
ReportReason = Literal["factual_error", "slanted", "does_not_belong", "broken_link", "other"]
REPORTS_PER_HOUR = 10  # per client address, held in memory only
# From every address together. The editor reads each report, so a flood from many addresses
# must not fill the queue: past this, reports are refused until the hour has moved on.
REPORTS_PER_HOUR_IN_ALL = 200
NotForMe = Literal["see_less", "too_minor", "not_interesting"]
SectionAmount = Literal["too_few", "about_right", "too_many"]
FEEDBACK_PER_HOUR = 60
CHECKINS_PER_HOUR = 30  # one per device a week; leaves room for shared networks
# From every address together (#424). Feedback and check-ins are the editor's counts, and each
# one is a row on the server's disk, so many addresses (an IPv6 /48 holds 65,536 /64s) must not
# be able to inflate them or fill the disk. Sized well above real traffic: past them, the rest
# are refused until the hour has moved on.
FEEDBACK_PER_HOUR_IN_ALL = 2000
CHECKINS_PER_HOUR_IN_ALL = 2000
# How long a reader's device or browser may reuse a story or feed answer. Feeds change at most
# once per ingest, but a correction or retraction should reach readers within a minute or two.
FRESH_FOR_S = 60
SOURCES_FRESH_FOR_S = 24 * 3600  # the source list only changes with a release
BALANCE_FRESH_FOR_S = 3600  # 30-day totals: an hour old is as good as new
# /health answers 503 when ingest looks stalled, so the uptime monitor emails (#256). Ingest runs
# every 30 minutes: 3 hours without any source answering is several runs in a row. Quiet days
# happen, and a day whose spend reaches NONEWS_DAILY_BUDGET early publishes nothing more until
# the next UTC day. With the BBC and NPR paused (#389), a normal weekend went 47 hours without a
# story, so they get four days: a holiday weekend. A day and a half was enough with both.
FETCH_LIMIT_HOURS = 3.0
PUBLISH_LIMIT_HOURS = 96.0
# The worker backs up once a day and tries again after each ingest when that fails (#386). Two
# days is one missed night and a day of failed tries.
BACKUP_LIMIT_HOURS = 48.0


class ProblemReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: ReportReason
    note: str = Field(default="", max_length=1000)


class StoryFeedback(BaseModel):
    """ "This was useful", or "not for me" and why. `tag` is the interest to see less of."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["useful", "not_for_me"]
    reason: NotForMe | None = None
    tag: str | None = Field(default=None, max_length=200)

    @model_validator(mode="after")
    def _fits_kind(self) -> StoryFeedback:
        if self.kind == "useful" and (self.reason or self.tag):
            raise ValueError("useful feedback takes no reason or tag")
        if self.kind == "not_for_me" and not self.reason:
            raise ValueError("say why the story is not for you")
        if (self.reason == "see_less") != bool(self.tag):
            raise ValueError("a tag goes with see_less, and only with it")
        return self


class Checkin(BaseModel):
    """The app's weekly check-in: only whether it also checked in the week before."""

    model_config = ConfigDict(extra="forbid")

    returning: bool


class SectionFeedback(BaseModel):
    model_config = ConfigDict(extra="forbid")

    amount: SectionAmount


def story_interests(article: dict[str, Any]) -> set[str]:
    """A story's followable interests, spelled as the app spells them ("topic:health")."""
    return {
        f"{kind}:{value}"
        for kind, column in (("topic", "topics"), ("league", "leagues"), ("team", "teams"))
        for value in article.get(column) or []
    }


class RateLimit:
    """At most `limit` calls per key per hour and, with `total`, that many from every key
    together. Keys stay in memory for about an hour after their last call, and are never
    stored."""

    # Past this the least recently used key is forgotten, so a flood can't use up memory.
    MAX_KEYS = 20_000
    SWEEP_EVERY_S = 300

    def __init__(self, limit: int, *, total: int | None = None) -> None:
        self.limit, self.total = limit, total
        self.calls: dict[str, deque[float]] = {}
        self.all_calls: deque[float] = deque()  # counted against `total`
        self.sweep_at = 0.0
        self.lock = threading.Lock()

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        hour_ago = now - 3600
        with self.lock:
            if now >= self.sweep_at:  # forget the keys that made no call in the last hour
                self.sweep_at = now + self.SWEEP_EVERY_S
                for idle in [k for k, c in self.calls.items() if not c or c[-1] < hour_ago]:
                    del self.calls[idle]
            # Taken out and put back last, so the keys run from least to most recently used.
            calls = self.calls.pop(key, None) or deque()
            for recent in (calls, self.all_calls):
                while recent and recent[0] < hour_ago:
                    recent.popleft()
            full = self.total is not None and len(self.all_calls) >= self.total
            if len(calls) >= self.limit or full:
                if calls:
                    self.calls[key] = calls
                return False
            if len(self.calls) >= self.MAX_KEYS:
                del self.calls[next(iter(self.calls))]
            self.calls[key] = calls
            calls.append(now)
            if self.total is not None:
                self.all_calls.append(now)
            return True


class WantedScopes:
    """Notes, once a day per scope, that a reader asked for a local scope's stories, so the
    worker classifies them (#116). Only the scope and the day reach the store: nothing about
    the reader. Remembers in memory which scopes it noted today, so a feed request rarely
    writes."""

    def __init__(self, store: Store) -> None:
        self.store = store
        self.day: str | None = None
        self.noted: set[str] = set()  # scopes noted today; at most every local scope
        self.lock = threading.Lock()

    def note(self, region: str | None, now: datetime) -> None:
        scopes = local_scopes(region)
        if not scopes:
            return
        day = now.astimezone(UTC).date().isoformat()
        with self.lock:
            if day != self.day:
                self.day, self.noted = day, set()
            new = scopes - self.noted
            self.noted |= new
        if not new:
            return
        # Written outside the lock: while ingest holds the database, this write may wait, and
        # other feed requests must not wait with it.
        try:
            self.store.want(new, now)
        except sqlite3.Error as e:  # the reader gets their feed anyway; tried again next time
            log.warning("couldn't note wanted scopes %s: %s", sorted(new), e)
            with self.lock:
                if self.day == day:
                    self.noted -= new


def source_details(s: Source) -> dict[str, Any]:
    return {
        "id": s.id,
        "name": s.name,
        "kind": s.kind,
        "homepage": s.homepage,
        "scope": s.scope,
        "league": s.league,
        "postseason": s.postseason,  # playoff scores, shown to everyone (#404)
        "outlet": s.outlet or s.name,  # the app counts outlets, not sources (#382)
        "licence": {"name": s.licence.name, "url": s.licence.url} if s.licence else None,
    }


def credit(s: Source, fetched_at: str, author: str | None) -> str | None:
    """The credit the source's licence asks for, with the day NoNews got the text (UTC) or the
    writer's name where it asks for them."""
    if s.licence is None:
        return None
    day = datetime.fromisoformat(fetched_at).astimezone(UTC)
    return s.licence.credit.format(
        date=f"{day.day} {day:%B %Y}", by=f" by {author}" if author else ""
    )


def with_source(article: dict[str, Any]) -> dict[str, Any]:
    """The article with its source's details and, for a story, the day to show it on: `day` is
    null when its published_at is a real time, to show in the reader's zone (story_day.py).
    `credit` is what the source's licence asks to show with the text, or null (#404)."""
    s = ALL_SOURCES_BY_ID.get(article["source_id"])  # a retired source keeps its name
    article["source"] = (
        source_details(s)
        if s
        else {"id": article["source_id"], "name": article["source_id"], "kind": "unknown"}
    )
    author = article.pop("author", None)
    if fetched_at := article.pop("fetched_at", None):  # not in a correction or another version
        article["credit"] = credit(s, fetched_at, author) if s else None
    if "published_at" in article:  # a correction has none
        article["day"] = shown_day(article["source_id"], article["published_at"])
    for other in article.get("also", []):
        with_source(other)
    return article


def shown_day(source_id: str, published_at: str) -> str | None:
    day = story_day(source_id, datetime.fromisoformat(published_at))
    return day.isoformat() if day else None


def newest_story(store: Store, now: datetime) -> dict[str, str | None]:
    """When the newest story in any section was listed, and the day to call it: null with no
    story, and the day also when that's a real time, as for a local decision listed late."""
    newest = store.newest_story(now)
    if newest is None:
        return {"newest_story_at": None, "newest_story_day": None}
    listed, published = newest["listed_at"], newest["published_at"]
    return {
        "newest_story_at": listed,
        "newest_story_day": shown_day(newest["source_id"], published)
        if listed == published
        else None,
    }


def client_key(request: Request) -> str:
    """The rate limits' key, held in memory only: the client's address or, for IPv6, its /64
    network. One home or phone connection gets a whole /64, so its addresses share a limit."""
    host = request.client.host if request.client else "unknown"
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return host
    if isinstance(address, ipaddress.IPv4Address):
        return str(address)
    if address.ipv4_mapped:  # ::ffff:203.0.113.7 is the IPv4 client 203.0.113.7
        return str(address.ipv4_mapped)
    return f"{ipaddress.IPv6Address(int(address) >> 64 << 64)}/64"


def cache_for(seconds: int) -> Any:
    """A route dependency: successful answers may be reused for `seconds` by anyone. They're
    the same for every reader (the region is in the URL). Errors carry no such header."""

    def allow_reuse(response: Response) -> None:
        response.headers["Cache-Control"] = f"public, max-age={seconds}"

    return Depends(allow_reuse)


MAX_RESULTS = 200
RESULTS_LOOKBACK_DAYS = 3  # when the app gives no `since`


def add_results_routes(app: FastAPI, store: Store) -> None:
    @app.get("/v1/feed/sports/results", dependencies=[cache_for(FRESH_FOR_S)])
    def results(
        leagues: Annotated[
            list[str],
            Query(
                max_length=len(RESULTS_LEAGUES) * 3,
                description="Leagues, e.g. leagues=nba&leagues=mlb. Unknown ones are skipped.",
            ),
        ],
        since: Annotated[
            datetime | None, Query(description="ISO timestamp: only games from then on")
        ] = None,
        before: str | None = Query(
            None,
            max_length=100,
            description="For the next page: the next_cursor of the page before. An ISO "
            "timestamp also works, in any zone (none means UTC): the games before it.",
        ),
        limit: int = Query(100, ge=1, le=MAX_RESULTS),
    ) -> dict[str, Any]:
        """Regular-season final scores, for readers who follow one of the teams, newest first.
        The app asks for whole leagues and keeps its own teams' games, so the server never
        learns which teams a reader follows. A full page has a `next_cursor` for the games
        after it, so a busy few days' games can all be read; otherwise it's null."""
        start = since or datetime.now(UTC) - timedelta(days=RESULTS_LOOKBACK_DAYS)
        until = stored_cursor(before) if before else None
        found = store.results(leagues, since=stored_time(start), before=until, limit=limit)
        items = [with_source(a) for a in found]
        next_cursor = results_cursor(items[-1]) if len(items) == limit else None
        return {"items": items, "next_cursor": next_cursor}


def add_feedback_routes(app: FastAPI, store: Store) -> None:
    """Readers' feedback and weekly check-ins, counted for the editor (`nonews feedback`,
    `nonews metrics`). None of it ranks stories."""
    feedback_limit = RateLimit(FEEDBACK_PER_HOUR, total=FEEDBACK_PER_HOUR_IN_ALL)
    checkin_limit = RateLimit(CHECKINS_PER_HOUR, total=CHECKINS_PER_HOUR_IN_ALL)

    @app.post("/v1/checkins", status_code=201)
    def checkin(body: Checkin, request: Request) -> dict[str, bool]:
        """Counts weekly returning readers. Only the week and the flag are kept."""
        if not checkin_limit.allow(client_key(request)):
            raise HTTPException(429, "too many check-ins; try again later")
        store.add_checkin(body.returning, datetime.now(UTC))
        return {"ok": True}

    @app.post("/v1/articles/{article_id}/feedback", status_code=201)
    def story_feedback(article_id: str, body: StoryFeedback, request: Request) -> dict[str, bool]:
        """A reader found a story useful, or not for them. Only counted: it never ranks."""
        found = store.get(article_id)
        if found is None:
            raise HTTPException(404, "article not found")
        if body.tag and body.tag not in story_interests(found):
            raise HTTPException(422, "tag is not one of this story's topics, sports or teams")
        if not feedback_limit.allow(client_key(request)):
            raise HTTPException(429, "too much feedback; try again later")
        store.add_feedback(
            body.kind,
            found["category"],
            datetime.now(UTC),
            article_id=article_id,
            reason=body.reason or "",
            tag=body.tag or "",
        )
        return {"ok": True}

    @app.post("/v1/feed/{category}/feedback", status_code=201)
    def section_feedback(
        category: FeedCategory, body: SectionFeedback, request: Request
    ) -> dict[str, bool]:
        """At the end of a section: too few stories, about right, or too many."""
        if not feedback_limit.allow(client_key(request)):
            raise HTTPException(429, "too much feedback; try again later")
        store.add_feedback("section", category, datetime.now(UTC), reason=body.amount)
        return {"ok": True}


def add_balance_route(app: FastAPI, store: Store, *, published: bool | None) -> None:
    if published is None:
        published = flag("NONEWS_PUBLISH_BALANCE", default=False)

    @app.get("/v1/balance", dependencies=[cache_for(BALANCE_FRESH_FOR_S)])
    def balance_counts() -> dict[str, Any]:
        """The 30-day balance counts and each topic's reject rate (Philosophy 2.1 and 2.3).
        Not found until the editor has checked a month of live counts and turned them on
        (NONEWS_PUBLISH_BALANCE=1): the app shows no link to them until then."""
        if not published:
            raise HTTPException(404, "balance counts are not published yet")
        return balance.public(balance.report(store, datetime.now(UTC)))


def stored_time(when: datetime) -> str:
    """A time as the database stores it, a UTC isoformat string, since times are compared as
    text there. A time with no zone is taken as UTC. 422 for one that has no UTC time (the
    first or last hours of the calendar, in another zone)."""
    if when.tzinfo is None:
        when = when.replace(tzinfo=UTC)
    try:
        return when.astimezone(UTC).isoformat()
    except OverflowError:
        raise HTTPException(422, "a time out of range") from None


def stored_cursor(before: str) -> str:
    """A feed `before` (a cursor, "time|id", or a bare time) with its time as stored, so a time
    written in another zone or format still means that time (#175). 422 if it isn't one."""
    raw, sep, last_id = before.partition(CURSOR_SEP)
    try:
        when = datetime.fromisoformat(raw)
    except ValueError:
        raise HTTPException(422, "before: not a feed cursor or an ISO time") from None
    return f"{stored_time(when)}{sep}{last_id}"


@dataclass(frozen=True)
class HealthLimits:
    """How old the newest fetch, story and backup may be before /health answers 503."""

    fetch: timedelta
    publish: timedelta
    backup: timedelta

    @classmethod
    def from_env(cls) -> HealthLimits:
        return cls(
            timedelta(hours=hours("NONEWS_HEALTH_FETCH_HOURS", default=FETCH_LIMIT_HOURS)),
            timedelta(hours=hours("NONEWS_HEALTH_PUBLISH_HOURS", default=PUBLISH_LIMIT_HOURS)),
            timedelta(hours=hours("NONEWS_HEALTH_BACKUP_HOURS", default=BACKUP_LIMIT_HOURS)),
        )


def ingest_health(
    store: Store, now: datetime, started: datetime, limits: HealthLimits
) -> dict[str, Any]:
    """Whether the worker still does its work: when a source last answered a poll, when the
    newest story in the feed was listed and when the newest backup was started, how long ago,
    and whether that's within its limit. /health is public, so a backup gives its time only,
    never its name or folder.

    With none yet (a new database), the age counts from the API's start instead: a new server
    is healthy for a limit's length, which gives the worker time for its first ingest, and a
    worker that never runs is noticed too. Then "at" and "age_minutes" are null."""
    checks = {
        "last_fetch": (store.last_fetch(), limits.fetch),
        "last_story": (store.newest_listed(now), limits.publish),
        "last_backup": (newest_backup(backup_folder(store.path), now), limits.backup),
    }
    report: dict[str, Any] = {}
    for name, (at, limit) in checks.items():
        age = now - (at or started)
        report[name] = {
            "at": at.isoformat() if at else None,
            "age_minutes": max(0, int(age.total_seconds() // 60)) if at else None,
            "limit_minutes": int(limit.total_seconds() // 60),
            "ok": age <= limit,
        }
    return report


def add_health_routes(app: FastAPI, store: Store, limits: HealthLimits) -> None:
    started = datetime.now(UTC)

    @app.get("/health")
    def health(response: Response) -> dict[str, Any]:
        """For the uptime monitor: 503 when no source has answered, no story has been listed or
        no backup has been written for longer than the limits (HealthLimits), so a stalled
        worker and failing backups are noticed. The daily budget isn't checked: reaching it is
        intended, and `nonews costs` shows it."""
        ingest = ingest_health(store, datetime.now(UTC), started, limits)
        ok = all(check["ok"] for check in ingest.values())
        if not ok:
            response.status_code = 503
        return {"ok": ok, "articles": store.stats(), **ingest}

    @app.get("/health/live")
    def alive() -> dict[str, bool]:
        """For Docker's healthcheck: the API answers. It never looks at ingest, so a stalled
        worker doesn't make the API unhealthy, which would hold back Caddy and the worker."""
        return {"ok": True}


def create_app(
    store: Store | None = None,
    *,
    publish_balance: bool | None = None,
    health_limits: HealthLimits | None = None,
) -> FastAPI:
    store = store or Store(os.environ.get("NONEWS_DB", "nonews.db"))
    app = FastAPI(title="NoNews API", version="0.1.0")
    # The API is public; allow the Expo web preview to call it.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )
    limit = RateLimit(REPORTS_PER_HOUR, total=REPORTS_PER_HOUR_IN_ALL)
    wanted = WantedScopes(store)
    add_health_routes(app, store, health_limits or HealthLimits.from_env())

    @app.get("/v1/feed/{category}", dependencies=[cache_for(FRESH_FOR_S)])
    def feed(
        category: FeedCategory,
        limit: int = Query(30, ge=1, le=100),
        before: str | None = Query(
            None,
            max_length=100,
            description="For the next page: the next_cursor of the page before. An ISO "
            "timestamp also works, in any zone (none means UTC): the stories listed before it.",
        ),
        since: Annotated[
            datetime | None,
            Query(
                description="ISO timestamp: only stories listed from then on. A story is listed "
                "at its publication time, or a local decision NoNews got more than a day late "
                "at when NoNews got it (listed_at)"
            ),
        ] = None,
        region: Annotated[
            str | None,
            Query(
                pattern=r"^[a-z]{2}(-[a-z]{2}(-[a-z]{2,20})?)?$",
                description='The reader\'s region ("us-oh", or a city: "us-wa-seattle"): adds '
                "local stories from there",
            ),
        ] = None,
    ) -> dict[str, Any]:
        """A page of a section's stories, newest first. `newest_story_at` is the listed time of
        the newest story in any section (as /health's last_story), or null with none: the app
        says "No new stories since …" when it's days old, which a quiet section alone can't
        tell (#270). It's the same for every reader, so the answer stays cacheable.
        `newest_story_day` is the day to call it, like a story's `day`."""
        now = datetime.now(UTC)
        start = stored_time(since) if since else None
        until = stored_cursor(before) if before else None
        wanted.note(region, now)
        items = [
            with_source(a)
            for a in store.feed(category, limit=limit, before=until, since=start, region=region)
        ]
        next_cursor = cursor_after(items[-1]) if len(items) == limit else None
        return {"items": items, "next_cursor": next_cursor, **newest_story(store, now)}

    @app.get("/v1/articles/{article_id}", dependencies=[cache_for(FRESH_FOR_S)])
    def article(article_id: str) -> dict[str, Any]:
        """One story. A paused source's story answers with state "paused", its source, link and
        date, and nothing NoNews wrote, so its page says why it's hidden (#422)."""
        found = store.get(article_id) or store.paused(article_id)
        if not found:
            raise HTTPException(404, "article not found")
        return with_source(found)

    @app.post("/v1/articles/{article_id}/reports", status_code=201)
    def report(article_id: str, body: ProblemReport, request: Request) -> dict[str, bool]:
        """A reader reports a problem with a story. The NoNews editor reviews every report."""
        if store.get(article_id) is None:
            raise HTTPException(404, "article not found")
        if not limit.allow(client_key(request)):
            raise HTTPException(429, "too many reports; try again later")
        store.add_report(article_id, body.reason, body.note.strip(), datetime.now(UTC))
        return {"ok": True}

    add_feedback_routes(app, store)
    add_results_routes(app, store)
    add_balance_route(app, store, published=publish_balance)

    @app.get("/v1/corrections", dependencies=[cache_for(FRESH_FOR_S)])
    def corrections(limit: int = Query(50, ge=1, le=200)) -> list[dict[str, Any]]:
        """Every public correction and retraction, newest first."""
        return [with_source(c) for c in store.corrections(limit)]

    @app.get("/v1/sources", dependencies=[cache_for(SOURCES_FRESH_FOR_S)])
    def sources() -> list[dict[str, Any]]:
        """Every source NoNews reads, local ones and scores included (#381). The app's About tab
        groups them by `scope` and `league`, which say whose readers get each one. `offered` is
        false for a city council that gets no decisions for now (sources.HELD_SOURCE_IDS): it
        stays listed, since its stories still reach readers who picked it, but the app's city
        picker doesn't offer it."""
        return [
            {**source_details(s), "offered": s.id not in HELD_SOURCE_IDS}
            for s in SOURCES_BY_ID.values()
        ]

    @app.get("/v1/sources/paused", dependencies=[cache_for(SOURCES_FRESH_FOR_S)])
    def paused_sources() -> list[str]:
        """The ids of the sources paused for now (sources.PAUSED_SOURCES). The app shows only the
        headline and link of a story a reader saved from one (#422). Not in /v1/sources, which
        apps list in About as sources NoNews reads."""
        return [s.id for s in PAUSED_SOURCES]

    return app
