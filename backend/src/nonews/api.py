"""HTTP API consumed by the mobile app: read-only, except readers' problem reports."""

from __future__ import annotations

import os
import threading
import time
from collections import defaultdict, deque
from datetime import UTC, datetime
from typing import Annotated, Any, Literal

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field

from .sources import SOURCES, SOURCES_BY_ID
from .store import Store

FeedCategory = Literal["decisions", "good_news", "deep_dives", "sports"]
ReportReason = Literal["factual_error", "slanted", "does_not_belong", "broken_link", "other"]
REPORTS_PER_HOUR = 10  # per client address, held in memory only


class ProblemReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: ReportReason
    note: str = Field(default="", max_length=1000)


class RateLimit:
    """At most `limit` calls per key per hour. Keys stay in memory and are never stored."""

    def __init__(self, limit: int) -> None:
        self.limit, self.calls = limit, defaultdict[str, deque[float]](deque)
        self.lock = threading.Lock()

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        with self.lock:
            calls = self.calls[key]
            while calls and calls[0] < now - 3600:
                calls.popleft()
            if len(calls) >= self.limit:
                return False
            calls.append(now)
            return True


def with_source(article: dict[str, Any]) -> dict[str, Any]:
    s = SOURCES_BY_ID.get(article["source_id"])
    article["source"] = (
        {"id": s.id, "name": s.name, "kind": s.kind, "homepage": s.homepage}
        if s
        else {"id": article["source_id"], "name": article["source_id"], "kind": "unknown"}
    )
    for other in article.get("also", []):
        with_source(other)
    return article


def create_app(store: Store | None = None) -> FastAPI:
    store = store or Store(os.environ.get("NONEWS_DB", "nonews.db"))
    app = FastAPI(title="NoNews API", version="0.1.0")
    # The API is public; allow the Expo web preview to call it.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )
    limit = RateLimit(REPORTS_PER_HOUR)

    @app.get("/health")
    def health() -> dict[str, Any]:
        return {"ok": True, "articles": store.stats()}

    @app.get("/v1/feed/{category}")
    def feed(
        category: FeedCategory,
        limit: int = Query(30, ge=1, le=100),
        before: str | None = Query(None, description="ISO timestamp cursor for pagination"),
        since: Annotated[
            datetime | None, Query(description="ISO timestamp: only stories from then on")
        ] = None,
    ) -> dict[str, Any]:
        # Stored times are UTC isoformat strings, compared as text: match that format.
        start = since.astimezone(UTC).isoformat() if since else None
        items = [
            with_source(a) for a in store.feed(category, limit=limit, before=before, since=start)
        ]
        next_cursor = items[-1]["published_at"] if len(items) == limit else None
        return {"items": items, "next_cursor": next_cursor}

    @app.get("/v1/articles/{article_id}")
    def article(article_id: str) -> dict[str, Any]:
        found = store.get(article_id)
        if not found:
            raise HTTPException(404, "article not found")
        return with_source(found)

    @app.post("/v1/articles/{article_id}/reports", status_code=201)
    def report(article_id: str, body: ProblemReport, request: Request) -> dict[str, bool]:
        """A reader reports a problem with a story. The NoNews editor reviews every report."""
        if store.get(article_id) is None:
            raise HTTPException(404, "article not found")
        if not limit.allow(request.client.host if request.client else "unknown"):
            raise HTTPException(429, "too many reports; try again later")
        store.add_report(article_id, body.reason, body.note.strip(), datetime.now(UTC))
        return {"ok": True}

    @app.get("/v1/corrections")
    def corrections(limit: int = Query(50, ge=1, le=200)) -> list[dict[str, Any]]:
        """Every public correction and retraction, newest first."""
        return [with_source(c) for c in store.corrections(limit)]

    @app.get("/v1/sources")
    def sources() -> list[dict[str, Any]]:
        return [
            {"id": s.id, "name": s.name, "kind": s.kind, "homepage": s.homepage} for s in SOURCES
        ]

    return app
