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
from .documents import RETRY_AFTER, RETRY_FOR, DocJob, DocRef
from .fetch import RawArticle
from .merge import Item
from .sources import SOURCES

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
    attempts        INTEGER NOT NULL DEFAULT 0,
    story_id        TEXT,  -- included articles: id of the story's first version (merge.py)
    doc_ref         TEXT,  -- Decisions: the identified document, JSON (documents.py)
    doc_status      TEXT,  -- NULL to do | skipped | found | not_found
    doc_checked_at  TEXT,
    document        TEXT   -- JSON: kind, title, url, database
);
CREATE INDEX IF NOT EXISTS idx_feed ON articles (status, category, published_at DESC);
CREATE INDEX IF NOT EXISTS idx_title ON articles (original_title);
"""

MAX_ATTEMPTS = 3

PUBLIC_COLUMNS = (
    "id, source_id, url, published_at, category, headline, summary, "
    "why_it_matters, substance, sensationalism, topics, document"
)
# Columns added after the first release, with their types, for databases created before them.
ADDED_COLUMNS = {
    "classified_by": "TEXT",
    "story_id": "TEXT",
    "doc_ref": "TEXT",
    "doc_status": "TEXT",
    "doc_checked_at": "TEXT",
    "document": "TEXT",
}
PRIMARY_SOURCE_IDS = tuple(s.id for s in SOURCES if s.kind == "primary")

# The feed's quality bar. A story's other versions must meet it too.
VISIBLE = "status = 'included' AND substance >= ? AND sensationalism <= ?"
# Each story's lead: a primary source first, then the most substantive version, then the
# earliest. Articles not yet grouped are their own story.
_PRIMARY = ", ".join("?" * len(PRIMARY_SOURCE_IDS))
STORIES = f"""
    SELECT *, coalesce(story_id, id) AS story, row_number() OVER (
        PARTITION BY coalesce(story_id, id)
        ORDER BY source_id IN ({_PRIMARY}) DESC, substance DESC, published_at, id
    ) AS rank
    FROM articles WHERE {VISIBLE}"""  # noqa: S608 - placeholders and constants only


class Store:
    def __init__(self, path: str | Path) -> None:
        self.path = str(path)
        with self._conn() as conn:
            conn.executescript(SCHEMA)
            columns = {r["name"] for r in conn.execute("PRAGMA table_info(articles)")}
            for name, kind in ADDED_COLUMNS.items():
                if name not in columns:
                    conn.execute(f"ALTER TABLE articles ADD COLUMN {name} {kind}")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_story ON articles (story_id)")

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
        """One item per story: its lead version, with the others under "also"."""
        # Only constant SQL is interpolated; all values are bound parameters.
        sql = f"SELECT {PUBLIC_COLUMNS}, story FROM ({STORIES} AND category = ?) WHERE rank = 1"  # noqa: S608
        params: list[Any] = [*PRIMARY_SOURCE_IDS, min_substance, max_sensationalism, category]
        if before:
            sql += " AND published_at < ?"
            params.append(before)
        sql += " ORDER BY published_at DESC LIMIT ?"
        params.append(limit)
        with self._conn() as conn:
            leads = [dict(r) for r in conn.execute(sql, params).fetchall()]
            stories = [a["story"] for a in leads]
            also = self._versions(conn, stories, min_substance, max_sensationalism, min_rank=2)
        by_story: dict[str, list[dict[str, Any]]] = {}
        for o in also:
            by_story.setdefault(o.pop("story"), []).append(o)
        return [_with_versions(_public(a), by_story.get(a["story"], [])) for a in leads]

    def get(
        self, article_id: str, min_substance: int = 3, max_sensationalism: int = 2
    ) -> dict[str, Any] | None:
        """One included version, with the story's other visible versions under "also"."""
        with self._conn() as conn:
            row = conn.execute(
                f"SELECT {PUBLIC_COLUMNS}, coalesce(story_id, id) AS story FROM articles "  # noqa: S608
                "WHERE id = ? AND status = 'included'",
                (article_id,),
            ).fetchone()
            if not row:
                return None
            others = self._versions(conn, [row["story"]], min_substance, max_sensationalism)
        return _with_versions(_public(row), [o for o in others if o["id"] != article_id])

    @staticmethod
    def _versions(
        conn: sqlite3.Connection,
        stories: list[str],
        min_substance: int,
        max_sensationalism: int,
        min_rank: int = 1,
    ) -> list[dict[str, Any]]:
        """The visible versions of the given stories, oldest first; min_rank=2 skips leads."""
        if not stories:
            return []
        marks = ", ".join("?" * len(stories))
        rows = conn.execute(
            f"SELECT id, source_id, url, published_at, headline, document, story FROM ({STORIES}) "  # noqa: S608
            f"WHERE story IN ({marks}) AND rank >= ? ORDER BY published_at",
            [*PRIMARY_SOURCE_IDS, min_substance, max_sensationalism, *stories, min_rank],
        )
        return [dict(r) for r in rows]

    # --- stories (merge.py) ------------------------------------------------------------------

    def ungrouped(self) -> list[Item]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM articles WHERE status = 'included' AND story_id IS NULL "
                "ORDER BY published_at, id"
            ).fetchall()
        return [_item(r) for r in rows]

    def included_between(self, start: datetime, end: datetime) -> list[Item]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM articles WHERE status = 'included' AND published_at BETWEEN ? AND ?",
                (start.isoformat(), end.isoformat()),
            ).fetchall()
        return [_item(r) for r in rows]

    def set_story(self, article_id: str, story_id: str) -> None:
        with self._conn() as conn:
            conn.execute("UPDATE articles SET story_id = ? WHERE id = ?", (story_id, article_id))

    # --- primary documents (documents.py) ----------------------------------------------------

    def needing_documents(self, now: datetime) -> list[DocJob]:
        """Included Decisions stories from non-primary sources not yet looked up, and recent
        ones whose document wasn't found a day or more ago."""
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM articles WHERE status = 'included' AND category = 'decisions' "  # noqa: S608
                f"AND source_id NOT IN ({_PRIMARY}) AND (doc_status IS NULL OR "
                "(doc_status = 'not_found' AND doc_checked_at < ? AND published_at > ?)) "
                "ORDER BY published_at, id",
                (
                    *PRIMARY_SOURCE_IDS,
                    (now - RETRY_AFTER).isoformat(),
                    (now - RETRY_FOR).isoformat(),
                ),
            ).fetchall()
        return [
            DocJob(_item(r), DocRef.model_validate_json(r["doc_ref"]) if r["doc_ref"] else None)
            for r in rows
        ]

    def save_doc_ref(self, article_id: str, ref: DocRef, status: str | None) -> None:
        with self._conn() as conn:
            conn.execute(
                "UPDATE articles SET doc_ref = ?, doc_status = ? WHERE id = ?",
                (ref.model_dump_json(), status, article_id),
            )

    def save_document(
        self, article_id: str, document: dict[str, str] | None, now: datetime
    ) -> None:
        with self._conn() as conn:
            conn.execute(
                "UPDATE articles SET document = ?, doc_status = ?, doc_checked_at = ? WHERE id = ?",
                (
                    json.dumps(document) if document else None,
                    "found" if document else "not_found",
                    now.isoformat(),
                    article_id,
                ),
            )

    def stats(self) -> dict[str, int]:
        with self._conn() as conn:
            rows = conn.execute("SELECT status, count(*) n FROM articles GROUP BY status")
            return {r["status"]: r["n"] for r in rows}


def _public(row: sqlite3.Row | dict[str, Any]) -> dict[str, Any]:
    d = dict(row)
    d.pop("story", None)
    d["topics"] = json.loads(d["topics"] or "[]")
    d["document"] = json.loads(d["document"]) if d.get("document") else None
    return d


def _with_versions(article: dict[str, Any], others: list[dict[str, Any]]) -> dict[str, Any]:
    """Attach a story's other versions. The story's primary document is this version's, or
    else the first one another version found."""
    for o in others:
        o.pop("story", None)
        doc = o.pop("document", None)
        if article["document"] is None and doc:
            article["document"] = json.loads(doc)
    article["also"] = others
    return article


def _item(row: sqlite3.Row) -> Item:
    return Item(
        id=row["id"],
        source_id=row["source_id"],
        category=row["category"],
        published_at=datetime.fromisoformat(row["published_at"]),
        original_title=row["original_title"],
        description=row["description"],
        headline=row["headline"] or "",
        summary=row["summary"] or "",
        story_id=row["story_id"],
    )
