"""Read-only HTTP API consumed by the mobile app."""

from __future__ import annotations

import os
from typing import Any, Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from .sources import SOURCES, SOURCES_BY_ID
from .store import Store

FeedCategory = Literal["decisions", "good_news", "deep_dives", "sports"]


def create_app(store: Store | None = None) -> FastAPI:
    store = store or Store(os.environ.get("NONEWS_DB", "nonews.db"))
    app = FastAPI(title="NoNews API", version="0.1.0")
    # The API is public and read-only; allow the Expo web preview to call it.
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET"])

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

    @app.get("/health")
    def health() -> dict[str, Any]:
        return {"ok": True, "articles": store.stats()}

    @app.get("/v1/feed/{category}")
    def feed(
        category: FeedCategory,
        limit: int = Query(30, ge=1, le=100),
        before: str | None = Query(None, description="ISO timestamp cursor for pagination"),
    ) -> dict[str, Any]:
        items = [with_source(a) for a in store.feed(category, limit=limit, before=before)]
        next_cursor = items[-1]["published_at"] if len(items) == limit else None
        return {"items": items, "next_cursor": next_cursor}

    @app.get("/v1/articles/{article_id}")
    def article(article_id: str) -> dict[str, Any]:
        found = store.get(article_id)
        if not found:
            raise HTTPException(404, "article not found")
        return with_source(found)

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
