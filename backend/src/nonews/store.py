"""SQLite storage. One file, no server: easy to run locally and to back up."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any

from .classify import Verdict
from .fetch import RawArticle

SCHEMA = """
CREATE TABLE IF NOT EXISTS articles (
    id              TEXT PRIMARY KEY,
    source_id       TEXT NOT NULL,
    url             TEXT NOT NULL,
    original_title  TEXT NOT NULL,
    description     TEXT NOT NULL,
    published_at    TEXT NOT NULL,
    fetched_at      TEXT NOT NULL,
    status          TEXT NOT NULL DEFAULT 'pending',  -- pending | included | rejected | failed
    category        TEXT,
    reject_reason   TEXT,
    headline        TEXT,
    summary         TEXT,
    why_it_matters  TEXT,
    substance       INTEGER,
    sensationalism  INTEGER,
    topics          TEXT,
    policy_version  TEXT,
    classified_by   TEXT,  -- model that wrote the verdict, e.g. claude-opus-5-5, gpt-oss:20b
    attempts        INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_feed ON articles (status, category, published_at DESC);
CREATE INDEX IF NOT EXISTS idx_title ON articles (original_title);
"""

MAX_ATTEMPTS = 3

PUBLIC_COLUMNS = (
    "id, source_id, url, published_at, category, headline, summary, "
    "why_it_matters, substance, sensationalism, topics"
)


class Store:
    def __init__(self, path: str | Path) -> None:
        self.path = str(path)
        with self._conn() as conn:
            conn.executescript(SCHEMA)
            columns = {r["name"] for r in conn.execute("PRAGMA table_info(articles)")}
            if "classified_by" not in columns:  # databases created before this column
                conn.execute("ALTER TABLE articles ADD COLUMN classified_by TEXT")

    @contextmanager
    def _conn(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def add_raw(self, articles: list[RawArticle], fetched_at: datetime) -> int:
        """Insert new articles; skip URLs we have and headlines already seen (syndication)."""
        added = 0
        with self._conn() as conn:
            for a in articles:
                dup = conn.execute(
                    "SELECT 1 FROM articles WHERE id = ? OR lower(original_title) = lower(?)",
                    (a.id, a.title),
                ).fetchone()
                if dup:
                    continue
                conn.execute(
                    "INSERT INTO articles (id, source_id, url, original_title, description, "
                    "published_at, fetched_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (
                        a.id,
                        a.source_id,
                        a.url,
                        a.title,
                        a.description,
                        a.published_at.isoformat(),
                        fetched_at.isoformat(),
                    ),
                )
                added += 1
        return added

    def pending(self, limit: int) -> list[RawArticle]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM articles WHERE status = 'pending' AND attempts < ? "
                "ORDER BY published_at DESC LIMIT ?",
                (MAX_ATTEMPTS, limit),
            ).fetchall()
        return [
            RawArticle(
                id=r["id"],
                source_id=r["source_id"],
                url=r["url"],
                title=r["original_title"],
                description=r["description"],
                published_at=datetime.fromisoformat(r["published_at"]),
            )
            for r in rows
        ]

    def save_verdict(
        self, article_id: str, verdict: Verdict, policy_version: str, classified_by: str
    ) -> None:
        with self._conn() as conn:
            conn.execute(
                "UPDATE articles SET status = ?, category = ?, reject_reason = ?, headline = ?, "
                "summary = ?, why_it_matters = ?, substance = ?, sensationalism = ?, topics = ?, "
                "policy_version = ?, classified_by = ?, attempts = attempts + 1 WHERE id = ?",
                (
                    "included" if verdict.include else "rejected",
                    verdict.category,
                    verdict.reject_reason,
                    verdict.neutral_headline,
                    verdict.summary,
                    verdict.why_it_matters,
                    verdict.substance,
                    verdict.sensationalism,
                    json.dumps(verdict.topics),
                    policy_version,
                    classified_by,
                    article_id,
                ),
            )

    def reject_without_llm(self, article_id: str, reason: str) -> None:
        with self._conn() as conn:
            conn.execute(
                "UPDATE articles SET status = 'rejected', category = 'none', reject_reason = ?, "
                "policy_version = 'prefilter' WHERE id = ?",
                (reason, article_id),
            )

    def mark_attempt_failed(self, article_id: str) -> None:
        with self._conn() as conn:
            conn.execute(
                "UPDATE articles SET attempts = attempts + 1, "
                "status = CASE WHEN attempts + 1 >= ? THEN 'failed' ELSE status END WHERE id = ?",
                (MAX_ATTEMPTS, article_id),
            )

    def feed(
        self,
        category: str,
        limit: int = 30,
        before: str | None = None,
        min_substance: int = 3,
        max_sensationalism: int = 2,
    ) -> list[dict[str, Any]]:
        sql = (
            # Only a constant column list is interpolated; all values are bound parameters.
            f"SELECT {PUBLIC_COLUMNS} FROM articles WHERE status = 'included' AND category = ? "  # noqa: S608
            "AND substance >= ? AND sensationalism <= ?"
        )
        params: list[Any] = [category, min_substance, max_sensationalism]
        if before:
            sql += " AND published_at < ?"
            params.append(before)
        sql += " ORDER BY published_at DESC LIMIT ?"
        params.append(limit)
        with self._conn() as conn:
            return [_public(r) for r in conn.execute(sql, params).fetchall()]

    def get(self, article_id: str) -> dict[str, Any] | None:
        with self._conn() as conn:
            row = conn.execute(
                f"SELECT {PUBLIC_COLUMNS} FROM articles WHERE id = ? AND status = 'included'",  # noqa: S608
                (article_id,),
            ).fetchone()
        return _public(row) if row else None

    def stats(self) -> dict[str, int]:
        with self._conn() as conn:
            rows = conn.execute("SELECT status, count(*) n FROM articles GROUP BY status")
            return {r["status"]: r["n"] for r in rows}


def _public(row: sqlite3.Row) -> dict[str, Any]:
    d = dict(row)
    d["topics"] = json.loads(d["topics"] or "[]")
    return d
