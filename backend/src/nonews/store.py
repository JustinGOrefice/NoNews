"""SQLite storage. One file, no server: easy to run locally and to back up."""

from __future__ import annotations

import json
import re
import shutil
import sqlite3
import time
from collections.abc import Collection, Iterator, Mapping
from contextlib import closing, contextmanager
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any, get_args

from .classify import Rejection, SavedBatch, Verdict
from .costs import BATCH_DISCOUNT, CACHE_WRITE_1H, CEILING, Usage
from .documents import RETRY_AFTER, RETRY_FOR, DocJob, DocRef, StoredLaw
from .fetch import RawArticle
from .fetch import article_id as feed_article_id
from .interests import MAX_TAGS, REGION, Topic
from .merge import Item
from .sources import PAUSED_SOURCES, SOURCES_BY_ID, us_local
from .tagger import Tags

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
    topics          TEXT,  -- JSON lists from here to regions; vocabulary in interests.py
    leagues         TEXT,
    teams           TEXT,
    regions         TEXT,
    policy_version  TEXT,
    classified_by   TEXT,  -- model that wrote the verdict, e.g. claude-opus-5-5, gpt-oss:20b
    attempts        INTEGER NOT NULL DEFAULT 0,
    story_id        TEXT,  -- included articles: id of the story's first version (merge.py)
    doc_ref         TEXT,  -- Decisions: the identified document, JSON (documents.py)
    doc_status      TEXT,  -- NULL to do | skipped | found | not_found | failed
    doc_checked_at  TEXT,
    document        TEXT,  -- JSON: kind, title, url, database
    retracted_at    TEXT   -- set by the editor, or by a mayor's veto (withdraw_vetoed); the
                           -- story leaves the feed, its page stays. Cleared when the council
                           -- overrides the veto (restore_overridden)
);
CREATE INDEX IF NOT EXISTS idx_feed ON articles (status, category, published_at DESC);
-- For the duplicate check (DUPLICATE), which compares titles in lower case.
CREATE INDEX IF NOT EXISTS idx_title_lower ON articles (lower(original_title));

-- Every change to a story NoNews published, so none is silent. "before" keeps the wording
-- readers saw and the section it was in. Kinds: source_correction, editor_correction,
-- retraction and restoration are shown to readers; source_update (the source revised its text
-- without noting a correction) and editor_retag (the editor fixed its topics or regions) are
-- kept for the record.
CREATE TABLE IF NOT EXISTS corrections (
    id          INTEGER PRIMARY KEY,
    article_id  TEXT NOT NULL,
    at          TEXT NOT NULL,
    kind        TEXT NOT NULL,
    note        TEXT NOT NULL,
    before      TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_corrections ON corrections (article_id);

-- Readers' "report a problem". No reader data is kept: only the story, reason and note.
CREATE TABLE IF NOT EXISTS reports (
    id           INTEGER PRIMARY KEY,
    article_id   TEXT NOT NULL,
    at           TEXT NOT NULL,
    reason       TEXT NOT NULL,
    note         TEXT NOT NULL,
    resolved_at  TEXT,
    resolution   TEXT
);

-- Readers' feedback: "this was useful", "not for me", and whether a section had the right amount.
-- Counted for the editor and never used to rank stories. No reader data is kept.
CREATE TABLE IF NOT EXISTS feedback (
    id          INTEGER PRIMARY KEY,
    at          TEXT NOT NULL,
    kind        TEXT NOT NULL,             -- useful, not_for_me or section
    category    TEXT NOT NULL,             -- the story's section, or the section asked about
    article_id  TEXT,                      -- story feedback only
    reason      TEXT NOT NULL DEFAULT '',  -- why not for me, or the section's amount
    tag         TEXT NOT NULL DEFAULT ''   -- the interest seen less of ("topic:health")
);
CREATE INDEX IF NOT EXISTS idx_feedback ON feedback (at);

-- Weekly returning readers. Once a week the app says whether it also checked in the week before.
-- Only the week is kept: no reader id, device or time of day.
CREATE TABLE IF NOT EXISTS checkins (
    id         INTEGER PRIMARY KEY,
    week       TEXT NOT NULL,     -- the Monday (UTC) that starts the week
    came_back  INTEGER NOT NULL   -- 1 if the app also checked in the week before
);
CREATE INDEX IF NOT EXISTS idx_checkins ON checkins (week);

-- What's left of feedback, problem reports and check-ins once their rows are deleted, a year on
-- (#421, ANSWERS_KEPT): one count per week and per story, section, answer and reason, so the
-- editor can still compare this year with last. A week can have both rows and totals while its
-- rows are going, one night at a time; the editor's counts add the two. Report notes and
-- resolutions aren't kept. `what` is feedback, report or checkin; for a check-in, `kind` is
-- returning or new.
CREATE TABLE IF NOT EXISTS weekly_totals (
    week        TEXT NOT NULL,             -- the Monday (UTC) that starts the week
    what        TEXT NOT NULL,
    kind        TEXT NOT NULL DEFAULT '',  -- feedback: useful, not_for_me or section
    category    TEXT NOT NULL DEFAULT '',  -- the section ('' if the story is gone)
    article_id  TEXT NOT NULL DEFAULT '',
    reason      TEXT NOT NULL DEFAULT '',
    tag         TEXT NOT NULL DEFAULT '',
    n           INTEGER NOT NULL,
    PRIMARY KEY (week, what, kind, category, article_id, reason, tag)
);

-- Local scopes readers asked for, by UTC day (#116, #227): a state's laws, a city's decisions or
-- a country's own sources are classified only while someone reads them. Only the scope and the
-- day are kept: no count, reader id, device, address or time of day. Kept for WANTED_FOR.
CREATE TABLE IF NOT EXISTS wanted_scopes (
    scope  TEXT NOT NULL,  -- a local source's scope: "us-oh", "us-wa-seattle", "gb"
    day    TEXT NOT NULL,  -- UTC date
    PRIMARY KEY (scope, day)
);

-- What each Claude call cost (costs.py), for the editor only: `nonews costs`. Never published.
CREATE TABLE IF NOT EXISTS api_usage (
    id                  INTEGER PRIMARY KEY,
    at                  TEXT NOT NULL,
    task                TEXT NOT NULL,     -- classify, review, match, document or screen
    model               TEXT NOT NULL,     -- the model that answered
    batch               INTEGER NOT NULL,  -- 1 if billed at the Batch API's half price
    input_tokens        INTEGER NOT NULL,  -- uncached input
    cache_write_tokens  INTEGER NOT NULL,
    cache_read_tokens   INTEGER NOT NULL,
    output_tokens       INTEGER NOT NULL,
    cost_usd            REAL               -- at list price when recorded; NULL if unpriced
);
CREATE INDEX IF NOT EXISTS idx_api_usage ON api_usage (at);

-- When each polled service was last asked, so a frequent ingest polls slow ones less often.
CREATE TABLE IF NOT EXISTS polls (
    key  TEXT PRIMARY KEY,  -- e.g. openstates:oh-legislature
    at   TEXT NOT NULL
);

-- How each source's last fetch went, so a broken one shows in `nonews sources`: the source
-- criteria drop a feed broken for two weeks (wiki: Editorial Policy Review). Only the
-- latest error is kept. A city's veto or override check that fails has its own row, by its key
-- in polls (veto:denver-council), and only while it fails: Store.check_ok.
CREATE TABLE IF NOT EXISTS source_health (
    source_id      TEXT PRIMARY KEY,
    last_ok        TEXT,  -- when it last answered, with or without anything new
    failing_since  TEXT,  -- the first failure after last_ok; NULL while it works
    last_failed    TEXT,  -- the latest failure; NULL while it works
    last_error     TEXT   -- that failure's error; NULL while it works
);

-- Message batches submitted and not yet stored, so an ingest restarted while it waits (a
-- deploy) collects their results instead of paying for the same requests twice.
CREATE TABLE IF NOT EXISTS batches (
    id            TEXT PRIMARY KEY,  -- the Message Batches API's id
    task          TEXT NOT NULL,     -- classify or review
    custom_ids    TEXT NOT NULL,     -- JSON list of the article ids in it
    submitted_at  TEXT NOT NULL,
    collected     INTEGER NOT NULL DEFAULT 0,  -- 1 once its results were read and costed
    sent          TEXT  -- JSON: article id -> fingerprint of the request (classify.sent_digest)
);

-- The editor's email about new problem reports (alerts.py, #427): the newest report it has
-- told the editor about, and when that email went. One row, written once a mail is sent.
CREATE TABLE IF NOT EXISTS report_alerts (
    id              INTEGER PRIMARY KEY CHECK (id = 1),
    last_report_id  INTEGER NOT NULL,
    sent_at         TEXT NOT NULL
);

-- The editor's email about sources that keep failing (alerts.py, #467): the failure it last named
-- for each source or check, by the day it started (source_health.failing_since), and when that
-- email went.
-- A source that works again and then fails has a new start, so it is named again.
CREATE TABLE IF NOT EXISTS source_alerts (
    source_id      TEXT PRIMARY KEY,
    failing_since  TEXT NOT NULL,
    sent_at        TEXT NOT NULL
);
"""

MAX_ATTEMPTS = 3
# A local scope stays wanted this long after a reader last asked for it (#116).
WANTED_FOR = timedelta(days=30)
# Feedback, problem reports and check-ins are kept this long, then folded into weekly_totals
# (#421). The worker does it each night, so a row goes within a day after its year. A check-in
# keeps only its week, so it goes once its whole week is a year old: up to a week later.
ANSWERS_KEPT = timedelta(days=365)
# When a scope becomes wanted, its local items listed within this long are classified; older
# ones stay pending, unclassified.
BACKLOG = timedelta(days=30)
# An article in a batch an earlier ingest submitted: its answer is already paid for.
IN_BATCH = "id IN (SELECT j.value FROM batches, json_each(batches.custom_ids) j)"
# A paused source's stories: kept, but not shown to readers or sent to Claude.
NOT_PAUSED = f"source_id NOT IN ({', '.join(repr(s.id) for s in PAUSED_SOURCES)})"
# An article we have: the same URL, or the same headline on a story published within
# TITLE_WINDOW of it (syndication). Only a recent copy counts: an older story with the same
# title is a different one, such as a state's "HB 1: General Appropriations" in a later
# session (#161). Both halves must be served by an index (the primary key, idx_title_lower),
# or every fetched article scans the whole table. A paused source's headline doesn't count:
# readers don't get that copy, so they'd get neither.
# Another country's news feeds (none while every country's broadcaster is paused, #404): their
# copies never make a national feed's copy of the same story a duplicate, or readers elsewhere
# would lose it (#218).
ABROAD_SOURCE_IDS = tuple(
    s.id for s in SOURCES_BY_ID.values() if s.scope and s.feed_url and not us_local(s.scope)
)
_NOT_ABROAD = f"source_id NOT IN ({', '.join(repr(i) for i in ABROAD_SOURCE_IDS)})"
DUPLICATE = (
    "SELECT 1 FROM articles WHERE id = ? OR "  # noqa: S608 - source ids from the allowlist
    f"(lower(original_title) = lower(?) AND published_at BETWEEN ? AND ? AND {_NOT_ABROAD} "
    f"AND {NOT_PAUSED})"
)
DUPLICATE_ID = "SELECT 1 FROM articles WHERE id = ?"
# A feed entry with no date: its stand-in date is the fetch time, so a window would let a copy
# still in its feed a week on through. The headline matches at any age, as before #161.
DUPLICATE_ANY_AGE = (
    "SELECT 1 FROM articles WHERE id = ? OR "  # noqa: S608 - source ids from the allowlist
    f"(lower(original_title) = lower(?) AND {_NOT_ABROAD} AND {NOT_PAUSED})"
)


def _duplicate_abroad(scope: str | None) -> str:
    """For an article in another country's feed: the national copy is enough, for its readers
    too. A headline counts only from a source those readers also get (a national one, or their
    country's own), never from another country's or a U.S. state's or city's."""
    elsewhere = [s.id for s in SOURCES_BY_ID.values() if s.scope and s.scope != scope]
    return (
        "SELECT 1 FROM articles WHERE id IN (?, ?, ?) OR "  # noqa: S608 - ids from the allowlist
        "(lower(original_title) = lower(?) AND published_at BETWEEN ? AND ? "
        f"AND source_id NOT IN ({', '.join(repr(i) for i in elsewhere)}) AND {NOT_PAUSED})"
    )


DUPLICATE_ABROAD = {i: _duplicate_abroad(SOURCES_BY_ID[i].scope) for i in ABROAD_SOURCE_IDS}
TITLE_WINDOW = timedelta(days=7)
# A local decision dated more than this before NoNews got it (minutes posted weeks after the
# meeting, a signing recorded late) may be listed in the feed when NoNews got it (#168).
LATE = timedelta(days=1)
BUSY_TIMEOUT_S = 30
TRIAL_SUFFIX = ".compact-trial"  # the copy `compact_trial` times, beside the database
ERROR_CHARS = 500  # of a source's latest fetch error, kept in source_health

# What the API answers with, except fetched_at and author: api.with_source writes the licence
# credit from them.
PUBLIC_COLUMNS = (
    "id, source_id, url, published_at, listed_at, fetched_at, author, category, headline, summary, "
    "why_it_matters, substance, sensationalism, topics, leagues, teams, regions, document, "
    "format, policy_version, classified_by, mayor_until"
)
# Columns added after the first release, with their types, for databases created before them.
ADDED_COLUMNS = {
    "classified_by": "TEXT",
    "story_id": "TEXT",
    "doc_ref": "TEXT",
    "doc_status": "TEXT",
    "doc_checked_at": "TEXT",
    "document": "TEXT",
    "retracted_at": "TEXT",
    "leagues": "TEXT",
    "teams": "TEXT",
    "regions": "TEXT",
    # Hidden balance tags from the tagger (tagger.py): counted by `nonews balance`, never public.
    "decided_by": "TEXT",
    "advances": "TEXT",
    "body": "TEXT",
    "tag_topics": "TEXT",  # topics for the silent-gap check, on included and rejected alike
    "tagged_by": "TEXT",  # the tagger's model; NULL until tagged, reset when reclassified
    "format": "TEXT",  # public, from the tagger: "quick" or "long"; NULL until tagged
    "doc_attempts": "INTEGER NOT NULL DEFAULT 0",  # failed document lookups (#180)
    # Failed tagger and matcher calls: after MAX_ATTEMPTS the article is left alone (#163).
    "tag_attempts": "INTEGER NOT NULL DEFAULT 0",
    "match_attempts": "INTEGER NOT NULL DEFAULT 0",
    # Where the story sits in the feed (#168): its publication time, or for a local decision
    # NoNews learned of late, when NoNews got it. See listed_at().
    "listed_at": "TEXT",
    # City decisions the mayor can still veto (#273): the last day (a date) the story says it's
    # waiting for the mayor. Public: the app shows the note until then. NULL for the rest.
    "mayor_until": "TEXT",
    # A mayor's veto and its override (#278, #285). `vetoed_at` is when NoNews took the story
    # out for a veto (withdraw_vetoed): the stories the override check asks about. Cleared,
    # and `overridden_at` set, when the council overrode the veto and the story came back
    # (restore_overridden); a veto is never applied to that story again. `overridden_at` is also
    # set on a decision whose veto was already overridden when NoNews first saw it.
    "vetoed_at": "TEXT",
    "overridden_at": "TEXT",
    # The writer, for a source whose licence asks to name them (#404). NULL for the rest.
    "author": "TEXT",
}
TAG_COLUMNS = ("topics", "leagues", "teams", "regions")
# The reject reason of a city decision vetoed before it was judged (withdraw_vetoed).
VETOED = "vetoed"
# "restoration": a retracted story back in the feed (restore_overridden).
PUBLIC_KINDS = ("source_correction", "editor_correction", "retraction", "restoration")
REWRITE_COLUMNS = ("headline", "summary", "why_it_matters")
# The tags the editor can fix without a public correction (retag): they only order the feed.
RETAG_COLUMNS = ("topics", "regions")
# What a correction record keeps of the story as readers saw it. A revised story that is then
# rejected has the rejecting verdict's fields on its row, so keep the published verdict too.
BEFORE_COLUMNS = (
    *REWRITE_COLUMNS,
    "category",
    "substance",
    "sensationalism",
    *TAG_COLUMNS,
    "document",
    "format",
    "policy_version",
    "classified_by",
)
# Words a source adds when it corrects a story. Their arrival in a revised feed item is what
# makes a revision a public correction.
CORRECTION_MARK = re.compile(
    r"\b(correction|corrected|clarification|retracted|retraction|editor'?s note)\b", re.I
)
_WS = re.compile(r"\s+")
_NUMBER = re.compile(r"\d+")
PRIMARY_SOURCE_IDS = tuple(s.id for s in SOURCES_BY_ID.values() if s.kind == "primary")
LOCAL_SOURCE_IDS = tuple(s.id for s in SOURCES_BY_ID.values() if s.scope)
SCOPES = frozenset(s.scope for s in SOURCES_BY_ID.values() if s.scope)
# Final scores (results.py): written up from the game data, never classified, and never part
# of another story. Regular-season ones (RESULTS_SOURCE_IDS) are only for followers of the teams,
# never in the main feed or the counts of stories published. Playoff ones (POSTSEASON_SOURCES)
# are for everyone, in the main feed like any sports story (#404).
SCORE_SOURCE_IDS = tuple(s.id for s in SOURCES_BY_ID.values() if s.league)
RESULTS_SOURCE_IDS = tuple(s.id for s in SOURCES_BY_ID.values() if s.league and not s.postseason)
RESULTS_BY_LEAGUE = {
    s.league: s.id for s in SOURCES_BY_ID.values() if s.league and not s.postseason
}
NOT_SCORES = f"source_id NOT IN ({', '.join(repr(i) for i in SCORE_SOURCE_IDS)})"
NOT_RESULTS = f"source_id NOT IN ({', '.join(repr(i) for i in RESULTS_SOURCE_IDS)})"
# Articles the editorial classifier judged: not those the free rules or the local screen
# rejected first ("prefilter"), and not final scores ("results").
_JUDGED = (
    "status IN ('included', 'rejected') AND policy_version NOT IN ('prefilter', 'results') "
    f"AND {NOT_RESULTS}"
)


def _within(region: str | None) -> set[str]:
    """The reader's region and the larger ones it lies in: "us-wa-seattle" is also "us-wa"."""
    parts = region.split("-") if region else []
    return {"-".join(parts[:n]) for n in range(1, len(parts) + 1)}


def local_scopes(region: str | None) -> set[str]:
    """The local scopes a reader in `region` reads: "us-wa-seattle" reads Seattle's decisions
    and Washington's laws. Empty for a region no local source covers."""
    return _within(region) & SCOPES


def _scope_of(source_id: str) -> str | None:
    """A local source's region ("us-oh", or a city: "us-wa-seattle"); None for a national one."""
    source = SOURCES_BY_ID.get(source_id)
    return source.scope if source else None


def _scope_filter(region: str | None) -> tuple[str, list[str]]:
    """SQL limiting the feed to national stories, plus local ones for the reader's region: a
    city reader also gets their state's laws. Results are never part of it."""
    hidden = [*LOCAL_SOURCE_IDS, *RESULTS_SOURCE_IDS]
    places = _within(region)
    here = [s.id for s in SOURCES_BY_ID.values() if s.scope in places]
    sql = f"(source_id NOT IN ({', '.join('?' * len(hidden))})"
    if here:
        sql += f" OR source_id IN ({', '.join('?' * len(here))})"
    return sql + ")", [*hidden, *here]


# The feed's quality bar, by section: the least substance and the most sensationalism shown. A
# story's other versions must meet it too. The app shows readers the same numbers (FEED_BAR).
# - Decisions have no limit on sensationalism, which scores the source's framing, not NoNews's
#   rewrite: it hid a bill becoming law behind its headline (#337). Not a limit of 3 instead: it
#   would show one side of a mirrored pair and hide the other in some runs, where 2 and 5 don't.
# - Sports need less substance ("lasting real-world significance"), which most sports news the
#   policy includes doesn't have (#336).
BAR = {
    "decisions": (3, 5),
    "good_news": (3, 2),
    "deep_dives": (3, 2),
    "sports": (2, 2),
}
FEED_CATEGORIES = tuple(BAR)


def _bar(limit: int) -> str:
    """SQL for a section's least substance (0) or most sensationalism (1)."""
    whens = " ".join(f"WHEN '{section}' THEN {bar[limit]}" for section, bar in BAR.items())
    return f"CASE category {whens} END"


VISIBLE = (
    f"status = 'included' AND retracted_at IS NULL AND substance >= {_bar(0)} "
    f"AND sensationalism <= {_bar(1)} AND {NOT_PAUSED}"
)
# Stories published, as the feed shows them: one per story, not one per outlet that carried it,
# and none below the bar (#166). A story counts in each window that has one of its versions.
SHOWN = (
    f"count(DISTINCT coalesce(story_id, id)) AS n FROM articles WHERE {VISIBLE} AND {NOT_RESULTS}"
)
# Each story's lead: a primary source first, then the most substantive version, then the
# earliest. Articles not yet grouped are their own story.
_PRIMARY = ", ".join("?" * len(PRIMARY_SOURCE_IDS))
# A story's hidden balance tags (tagger.py): never in PUBLIC_COLUMNS.
_TAG_COLUMNS = "source_id, category, decided_by, advances, body, tagged_by"


def _ranked(source: str) -> str:
    """SQL for the visible articles of `source` (the table, or a CTE of some of its rows), each
    with its story and its rank among the story's versions there."""
    return f"""
    SELECT *, coalesce(story_id, id) AS story, row_number() OVER (
        PARTITION BY coalesce(story_id, id)
        ORDER BY source_id IN ({_PRIMARY}) DESC, substance DESC, published_at, id
    ) AS rank
    FROM {source} WHERE {VISIBLE}"""  # noqa: S608 - placeholders and constants only


STORIES = _ranked("articles")
# Ranking is the costly part, so a request ranks only the stories it needs (_their) unless it
# would take more than this many candidate versions to fill a page.
MAX_REACH = 8000
CURSOR_SEP = "|"


def _their(stories: list[str]) -> tuple[str, list[str]]:
    """A CTE, `their`, of every article of the given stories, and its values. Spelled so the
    story index and the primary key do the looking up: coalesce(story_id, id) IN (...) reads
    the whole table, and so does anything the planner may serve from the status index, which
    is why the CTE is materialized as written (and why the + keeps the story index off the
    NULL test: most articles have no story)."""
    marks = ", ".join("?" * len(stories))
    sql = (
        f"WITH their AS MATERIALIZED (SELECT * FROM articles WHERE story_id IN ({marks}) "  # noqa: S608
        f"UNION ALL SELECT * FROM articles WHERE id IN ({marks}) AND +story_id IS NULL) "
    )
    return sql, [*stories, *stories]


@dataclass(frozen=True)
class _Page:
    """One feed request as SQL conditions and their values: `near` picks the versions that
    could be a lead on the page (visible, in the section, for this reader, in the time
    window), `lead` the ranked articles that are one."""

    category: str
    near: str
    near_params: list[Any]
    lead: str
    lead_params: list[Any]


def listed_at(article: RawArticle, fetched_at: datetime, last_poll: datetime | None) -> datetime:
    """Where an article sits in the feed: its publication time, or when NoNews got it for a
    local decision the source posted late, so it shows as new instead of already older than a
    section's last three days (#168). Its date stays.

    Late means dated more than LATE ago and before the source last answered a poll
    (`last_poll`): it was there to be had then, and the source hadn't posted it. A first
    poll's backlog (even after failed polls), and decisions dated while the worker was down or
    the source failing, keep their own times."""
    source = SOURCES_BY_ID.get(article.source_id)
    # Records from an API (laws, council items), not feeds: a feed's late entry is news.
    local = source is not None and source.scope is not None and not source.feed_url
    when = article.published_at
    if local and last_poll is not None and when < last_poll and fetched_at - when > LATE:
        return fetched_at
    return when


def _page(category: str, region: str | None, since: str | None, before: str | None) -> _Page:
    scope, scope_params = _scope_filter(region)
    near, near_params = f"{VISIBLE} AND category = ? AND {scope}", [category, *scope_params]
    lead, lead_params = f"rank = 1 AND {scope}", [*scope_params]
    if since:
        near, lead = f"{near} AND listed_at >= ?", f"{lead} AND listed_at >= ?"
        near_params.append(since)
        lead_params.append(since)
    when, _, last_id = (before or "").partition(CURSOR_SEP)
    if when:
        near += " AND listed_at <= ?"
        near_params.append(when)
    if last_id:  # a cursor: the stories after that one
        lead += " AND (listed_at < ? OR (listed_at = ? AND id < ?))"
        lead_params += [when, when, last_id]
    elif when:  # a bare time: the stories listed before it
        lead += " AND listed_at < ?"
        lead_params.append(when)
    return _Page(category, near, near_params, lead, lead_params)


def cursor_after(item: dict[str, Any]) -> str:
    """The feed cursor for the stories after `item`: its listed time and its id. Stories often
    share a time (a day's laws are all stamped midnight), so the time alone would skip the rest
    of them."""
    return f"{item['listed_at']}{CURSOR_SEP}{item['id']}"


def results_cursor(item: dict[str, Any]) -> str:
    """The cursor for the final scores after `item` (Store.results): its time and its id.
    Games often start at the same time, so the time alone would skip the rest of them."""
    return f"{item['published_at']}{CURSOR_SEP}{item['id']}"


class Store:
    def __init__(self, path: str | Path) -> None:
        self.path = str(path)
        with self._conn() as conn:
            # Write-ahead logging lets readers (the API) carry on while ingest writes.
            # The setting is stored in the database file.
            conn.execute("PRAGMA journal_mode=WAL")
            conn.executescript(SCHEMA)
            columns = {r["name"] for r in conn.execute("PRAGMA table_info(articles)")}
            for name, kind in ADDED_COLUMNS.items():
                if name not in columns:
                    conn.execute(f"ALTER TABLE articles ADD COLUMN {name} {kind}")
            if "listed_at" not in columns:  # before #168, everything sat at its own time
                conn.execute("UPDATE articles SET listed_at = published_at")
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_listed "
                "ON articles (status, category, listed_at DESC)"
            )
            if "sent" not in {r["name"] for r in conn.execute("PRAGMA table_info(batches)")}:
                conn.execute("ALTER TABLE batches ADD COLUMN sent TEXT")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_story ON articles (story_id)")
            # Replaced by idx_title_lower: it indexed titles as written, which no query uses.
            conn.execute("DROP INDEX IF EXISTS idx_title")

    @contextmanager
    def _conn(self) -> Iterator[sqlite3.Connection]:
        # The API reads while ingest writes: wait for a lock rather than fail at once.
        conn = sqlite3.connect(self.path, timeout=BUSY_TIMEOUT_S)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def apply_source_updates(self, articles: list[RawArticle], now: datetime) -> int:
        """Take in revisions of articles we already have. A revised story NoNews published is
        reclassified from the new text, and its old wording is kept as a correction record;
        a public one when the revision notes a correction. Returns how many were revised."""
        revised = 0
        with self._conn() as conn:
            for a in articles:
                row = conn.execute("SELECT * FROM articles WHERE id = ?", (a.id,)).fetchone()
                if row is not None and row["author"] != a.author:
                    # Only the credit changes, as when a writer asks for their name to come off.
                    conn.execute("UPDATE articles SET author = ? WHERE id = ?", (a.author, a.id))
                if row is None or (_norm(row["original_title"]), _norm(row["description"])) == (
                    _norm(a.title),
                    _norm(a.description),
                ):
                    continue
                revised += 1
                conn.execute(
                    "UPDATE articles SET original_title = ?, description = ? WHERE id = ?",
                    (a.title, a.description, a.id),
                )
                if row["status"] != "included" or row["retracted_at"]:
                    continue  # never published, or already retracted: nothing to reclassify
                noted = CORRECTION_MARK.search(f"{a.title} {a.description}") and not (
                    CORRECTION_MARK.search(f"{row['original_title']} {row['description']}")
                )
                source = SOURCES_BY_ID.get(a.source_id)
                name = source.name if source else a.source_id
                if noted:
                    kind = "source_correction"
                    note = (
                        f"{name} corrected its story. NoNews rewrote this summary from the "
                        "corrected text."
                    )
                else:
                    kind = "source_update"
                    note = f"{name} revised its story; NoNews reclassified it from the new text."
                self._record(conn, row, now, kind, note)
                if row["story_id"] == a.id:
                    self._pass_on_story(conn, a.id)
                # Back through the classifier; merging and the document lookup follow. The
                # document was found for the old text, so it's looked up afresh (#177). The link
                # stays until a new lookup replaces it: a story revised late in the lookup
                # window (RETRY_FOR) may be reclassified only after it closes, and keeps it.
                conn.execute(
                    "UPDATE articles SET status = 'pending', attempts = 0, story_id = NULL, "
                    "match_attempts = 0, doc_ref = NULL, doc_status = NULL, "
                    "doc_checked_at = NULL, doc_attempts = 0 WHERE id = ?",
                    (a.id,),
                )
        return revised

    @staticmethod
    def _pass_on_story(conn: sqlite3.Connection, story_id: str) -> None:
        """The story's first version is going back to be reclassified: its other versions
        become a story of their own, under the oldest of them. The revised article is then
        matched afresh, and rejoins them only if the matcher says it's still the same event."""
        heir = conn.execute(
            "SELECT id FROM articles WHERE story_id = ? AND id != ? ORDER BY published_at, id "
            "LIMIT 1",
            (story_id, story_id),
        ).fetchone()
        if heir is not None:
            conn.execute(
                "UPDATE articles SET story_id = ? WHERE story_id = ? AND id != ?",
                (heir["id"], story_id, story_id),
            )

    def add_raw(
        self, articles: list[RawArticle], fetched_at: datetime, last_poll: datetime | None = None
    ) -> int:
        """Insert new articles; skip URLs we have and, from feeds, a headline seen within
        TITLE_WINDOW (syndication). State laws and council decisions are matched on their id
        only: it comes from the government's own record, and their titles repeat. `last_poll`
        is when their source last answered a poll, if ever: see listed_at."""
        added = 0
        with self._conn() as conn:
            for a in articles:
                source = SOURCES_BY_ID.get(a.source_id)
                when = a.published_at.astimezone(UTC)
                window = ((when - TITLE_WINDOW).isoformat(), (when + TITLE_WINDOW).isoformat())
                if source is not None and source.id in ABROAD_SOURCE_IDS:
                    # The same link in a national feed. Its id is from the link as that feed
                    # wrote it, which may be http:// where url is now https:// (#425).
                    national = feed_article_id(a.url)
                    plain = feed_article_id(a.url.replace("https://", "http://", 1))
                    dup = conn.execute(
                        DUPLICATE_ABROAD[source.id], (a.id, national, plain, a.title, *window)
                    ).fetchone()
                elif source is not None and source.scope is not None:
                    dup = conn.execute(DUPLICATE_ID, (a.id,)).fetchone()
                elif not a.dated:
                    dup = conn.execute(DUPLICATE_ANY_AGE, (a.id, a.title)).fetchone()
                else:
                    dup = conn.execute(DUPLICATE, (a.id, a.title, *window)).fetchone()
                if dup:
                    continue
                conn.execute(
                    "INSERT INTO articles (id, source_id, url, original_title, description, "
                    "published_at, fetched_at, listed_at, mayor_until, overridden_at, author) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        a.id,
                        a.source_id,
                        a.url,
                        a.title,
                        a.description,
                        a.published_at.isoformat(),
                        fetched_at.isoformat(),
                        listed_at(a, fetched_at, last_poll).isoformat(),
                        a.mayor_until.isoformat() if a.mayor_until else None,
                        fetched_at.isoformat() if a.overridden else None,
                        a.author,
                    ),
                )
                added += 1
        return added

    def add_results(
        self, games: list[tuple[RawArticle, Verdict]], fetched_at: datetime, classified_by: str
    ) -> int:
        """Insert final scores already written up, with no classifier: each is published at
        once as its own story. A game we have is updated when its score has changed since, as
        a public source correction. Returns how many games were new."""
        added = 0
        with self._conn() as conn:
            for a, v in games:
                if self._correct_score(conn, a, v, fetched_at):
                    continue
                cur = conn.execute(
                    "INSERT OR IGNORE INTO articles (id, source_id, url, original_title, "
                    "description, published_at, fetched_at, status, category, reject_reason, "
                    "headline, summary, why_it_matters, substance, sensationalism, topics, "
                    "leagues, teams, regions, policy_version, classified_by, attempts, story_id, "
                    "listed_at) VALUES (?, ?, ?, ?, ?, ?, ?, 'included', ?, ?, ?, ?, ?, ?, ?, ?, "
                    "?, ?, ?, 'results', ?, 1, ?, ?)",
                    (
                        a.id,
                        a.source_id,
                        a.url,
                        a.title,
                        a.description,
                        a.published_at.isoformat(),
                        fetched_at.isoformat(),
                        v.category,
                        v.reject_reason,
                        v.neutral_headline,
                        v.summary,
                        v.why_it_matters,
                        v.substance,
                        v.sensationalism,
                        json.dumps(v.topics),
                        json.dumps(v.leagues),
                        json.dumps(v.teams),
                        json.dumps(v.regions),
                        classified_by,
                        a.id,
                        a.published_at.isoformat(),  # the game's time, even when read late (#487)
                    ),
                )
                added += cur.rowcount
        return added

    def _correct_score(
        self, conn: sqlite3.Connection, a: RawArticle, v: Verdict, now: datetime
    ) -> bool:
        """Whether this game is stored already. If its score changed since (a stat correction,
        or a game reported final before its last score), the published write-up is replaced
        and the old one kept as a public correction. The numbers in the title (the date, the
        scores and so on) are compared, so new wording in results.py alone corrects nothing."""
        row = conn.execute("SELECT * FROM articles WHERE id = ?", (a.id,)).fetchone()
        if row is None:
            return False
        if row["status"] != "included" or row["retracted_at"]:
            return True  # retracted by the editor: leave it
        if _NUMBER.findall(row["original_title"]) == _NUMBER.findall(a.title):
            return True
        self._record(
            conn,
            row,
            now,
            "source_correction",
            # A second leg's aggregate changes when its first leg's score does (football_data.py).
            "The score service corrected a score in this story. NoNews updated it.",
        )
        conn.execute(
            "UPDATE articles SET original_title = ?, description = ?, headline = ?, "
            "summary = ?, teams = ? WHERE id = ?",
            (a.title, a.description, v.neutral_headline, v.summary, json.dumps(v.teams), a.id),
        )
        return True

    def results(
        self,
        leagues: list[str],
        *,
        since: str | None = None,
        before: str | None = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        """Final scores in these leagues, newest first. The reader's device keeps only its
        teams' games, so the server never learns which teams anyone follows. `before` is a
        cursor from results_cursor, for the games after that one, or a bare time."""
        ids = [RESULTS_BY_LEAGUE[lg] for lg in leagues if lg in RESULTS_BY_LEAGUE]
        if not ids:
            return []
        sql = (
            f"SELECT {PUBLIC_COLUMNS} FROM articles WHERE status = 'included' "  # noqa: S608
            f"AND retracted_at IS NULL AND source_id IN ({', '.join('?' * len(ids))})"
        )
        params: list[Any] = list(ids)
        if since:
            sql += " AND published_at >= ?"
            params.append(since)
        when, _, last_id = (before or "").partition(CURSOR_SEP)
        if last_id:  # a cursor: the games after that one, in this order
            sql += " AND (published_at < ? OR (published_at = ? AND id > ?))"
            params += [when, when, last_id]
        elif when:  # a bare time: the games before it
            sql += " AND published_at < ?"
            params.append(when)
        sql += " ORDER BY published_at DESC, id LIMIT ?"
        params.append(limit)
        with self._conn() as conn:
            rows = conn.execute(sql, params).fetchall()
            corrected = self._corrected(conn, [r["id"] for r in rows])
        return [{**_public(r), "corrected": r["id"] in corrected, "also": []} for r in rows]

    def unseen(self, ids: list[str]) -> set[str]:
        """The ids among these that no stored article has."""
        with self._conn() as conn:
            return {i for i in ids if conn.execute(DUPLICATE_ID, (i,)).fetchone() is None}

    def want(self, scopes: set[str], now: datetime) -> None:
        """Note that readers asked for these local scopes today (see `local_scopes`)."""
        day = now.astimezone(UTC).date()
        with self._conn() as conn:
            conn.executemany(
                "INSERT OR IGNORE INTO wanted_scopes (scope, day) VALUES (?, ?)",
                [(scope, day.isoformat()) for scope in sorted(scopes & SCOPES)],
            )
        self.forget_wanted(now)

    def forget_wanted(self, now: datetime) -> int:
        """Delete the notes of local scopes asked for more than WANTED_FOR ago. Run when a
        reader asks for one and by the worker each night, so they go even on a day no reader
        asks. Returns how many were deleted."""
        since = (now.astimezone(UTC).date() - WANTED_FOR).isoformat()
        with self._conn() as conn:
            return conn.execute("DELETE FROM wanted_scopes WHERE day < ?", (since,)).rowcount

    def wanted_scopes(self, now: datetime) -> set[str]:
        """The local scopes a reader asked for within WANTED_FOR."""
        since = (now.astimezone(UTC).date() - WANTED_FOR).isoformat()
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT DISTINCT scope FROM wanted_scopes WHERE day >= ?", (since,)
            ).fetchall()
        return {r["scope"] for r in rows}

    def pending(
        self, limit: int, now: datetime | None = None, *, local: bool = True
    ) -> list[RawArticle]:
        """Articles to classify (_to_classify), up to `limit`. With `local` false, a wanted
        local scope's new items are left out: they wait while local work is over its share of
        the daily budget (#424)."""
        to_classify, params = self._to_classify(now or datetime.now(UTC), local=local)
        places = ", ".join("?" * len(LOCAL_SOURCE_IDS))
        with self._conn() as conn:
            rows = conn.execute(
                f"SELECT * FROM articles WHERE {to_classify} "  # noqa: S608
                # Articles in a batch an earlier run submitted come first, so all the
                # answers already paid for have their article when that batch is collected.
                # Then national ones, so readers' requests for local scopes never take the
                # places of national stories in a run (#424).
                f"ORDER BY {IN_BATCH} DESC, source_id IN ({places}), published_at DESC LIMIT ?",
                (*params, *LOCAL_SOURCE_IDS, limit),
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

    def _to_classify(self, now: datetime, *, local: bool = True) -> tuple[str, list[Any]]:
        """The SQL condition for an article that waits for a verdict, and its parameters. A
        local item is one only while its scope is wanted and it was listed within BACKLOG
        (#116), unless it's in a saved batch or a published story the source revised: the
        others stay pending without an attempt and take none of the places. With `local`
        false, no scope counts as wanted, so only those two kinds of local item are left."""
        wanted = self.wanted_scopes(now) if local else set()
        ids = [s.id for s in SOURCES_BY_ID.values() if s.scope and s.scope in wanted]
        places = ", ".join("?" * len(LOCAL_SOURCE_IDS))
        here = ", ".join("?" * len(ids))
        condition = (
            "(status = 'pending' AND attempts < ? "  # noqa: S608
            # A published story the source revised (it has a correction) is always
            # reclassified: until then it's out of the feed and its page says "updating".
            f"AND (source_id NOT IN ({places}) OR {IN_BATCH} "
            "OR id IN (SELECT article_id FROM corrections) "
            f"OR (source_id IN ({here}) AND listed_at >= ?)))"
        )
        return condition, [MAX_ATTEMPTS, *LOCAL_SOURCE_IDS, *ids, (now - BACKLOG).isoformat()]

    def save_verdict(
        self,
        article_id: str,
        verdict: Verdict,
        policy_version: str,
        classified_by: str,
        *,
        judged: RawArticle | None = None,
    ) -> bool:
        """Store a verdict. With `judged`, the article as it was sent to the classifier, the
        verdict is stored only if the source text is still that one: a fetch can take in a
        revision while a batch is awaited. Never over a mayor's veto that came in meanwhile
        (withdraw_vetoed). Returns whether it was stored."""
        if isinstance(verdict, Rejection):
            return self._save_rejection(
                article_id, verdict, policy_version, classified_by, judged=judged
            )
        any_text = judged is None
        text = (None, None) if judged is None else (judged.title, judged.description)
        with self._conn() as conn:
            cur = conn.execute(
                "UPDATE articles SET status = ?, category = ?, reject_reason = ?, headline = ?, "
                "summary = ?, why_it_matters = ?, substance = ?, sensationalism = ?, topics = ?, "
                "leagues = ?, teams = ?, regions = ?, policy_version = ?, classified_by = ?, "
                # A new verdict needs new tags.
                "decided_by = NULL, advances = NULL, body = NULL, tag_topics = NULL, "
                "format = NULL, tagged_by = NULL, tag_attempts = 0, attempts = attempts + 1 "
                "WHERE id = ? AND reject_reason IS NOT 'vetoed' "
                "AND (? OR (original_title IS ? AND description IS ?))",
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
                    json.dumps(verdict.leagues),
                    json.dumps(verdict.teams),
                    json.dumps(verdict.regions),
                    policy_version,
                    classified_by,
                    article_id,
                    any_text,
                    *text,
                ),
            )
            return cur.rowcount > 0

    def _save_rejection(
        self,
        article_id: str,
        rejection: Rejection,
        policy_version: str,
        classified_by: str,
        *,
        judged: RawArticle | None,
    ) -> bool:
        """A rejection has only its decision (classify.Rejection). The rewrite, scores and tags
        stay as they are: empty for a new article, and for a story rejected after a revision,
        the ones readers last saw. `judged` and the return value are as for save_verdict."""
        any_text = judged is None
        text = (None, None) if judged is None else (judged.title, judged.description)
        with self._conn() as conn:
            cur = conn.execute(
                "UPDATE articles SET status = 'rejected', category = 'none', reject_reason = ?, "
                "policy_version = ?, classified_by = ?, "
                # A new verdict needs new tags.
                "decided_by = NULL, advances = NULL, body = NULL, tag_topics = NULL, "
                "format = NULL, tagged_by = NULL, tag_attempts = 0, attempts = attempts + 1 "
                "WHERE id = ? AND reject_reason IS NOT 'vetoed' "
                "AND (? OR (original_title IS ? AND description IS ?))",
                (
                    rejection.reject_reason,
                    policy_version,
                    classified_by,
                    article_id,
                    any_text,
                    *text,
                ),
            )
            return cur.rowcount > 0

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
        *,
        limit: int = 30,
        before: str | None = None,
        since: str | None = None,
        region: str | None = None,
    ) -> list[dict[str, Any]]:
        """One item per story: its lead version, with the others under "also", newest first.
        `since` (inclusive) and `before` bound the lead's listed time (listed_at). `before` is a
        cursor from cursor_after: the stories after that one. A bare time also works: the
        stories listed before it. Local stories appear only for readers in their `region`."""
        page = _page(category, region, since, before)
        with self._conn() as conn:
            leads = self._leads(conn, page, limit)
            stories = [a["story"] for a in leads]
            also = self._versions(conn, stories, min_rank=2)
            corrected = self._corrected(conn, [a["id"] for a in leads])
        by_story: dict[str, list[dict[str, Any]]] = {}
        for o in also:
            by_story.setdefault(o.pop("story"), []).append(o)
        return [
            _with_versions(
                {**_public(a), "corrected": a["id"] in corrected}, by_story.get(a["story"], [])
            )
            for a in leads
        ]

    def get(self, article_id: str) -> dict[str, Any] | None:
        """One version, with the story's other visible versions under "also". A story NoNews
        once published stays readable after a retraction or revision, with its state shown, but
        not while its source is paused."""
        with self._conn() as conn:
            row = conn.execute(
                f"SELECT {PUBLIC_COLUMNS}, status, retracted_at, "  # noqa: S608
                f"coalesce(story_id, id) AS story FROM articles WHERE id = ? AND {NOT_PAUSED}",
                (article_id,),
            ).fetchone()
            if not row:
                return None
            history = self._history(conn, [article_id])
            if row["status"] != "included" and not history:
                return None
            others = self._versions(conn, [row["story"]])
        found = _public(row)
        status, retracted_at = found.pop("status"), found.pop("retracted_at")
        if retracted_at:
            found["state"] = "retracted"
        elif status == "included":
            found["state"] = "published"
        else:
            # Waiting to be reclassified, or no longer meets the policy after a revision:
            # show the wording readers last saw, in the section they saw it in.
            found["state"] = "updating" if status == "pending" else "removed"
            found.update(history[-1]["before"])
        if found["state"] != "published":
            found["mayor_until"] = None  # only a story in the feed is waiting for the mayor
        found["corrections"] = [h for h in history if h["kind"] in PUBLIC_KINDS]
        return _with_versions(found, [o for o in others if o["id"] != article_id])

    def paused(self, article_id: str) -> dict[str, Any] | None:
        """A story get() would show but for its paused source (#422): where it was published,
        when, and in which section, with state "paused" and none of NoNews's rewrite, so its page
        can say why it's hidden. `retracted` says whether the editor had retracted it, so the page
        never says a retracted story isn't. None for any other story."""
        with self._conn() as conn:
            row = conn.execute(
                "SELECT id, source_id, url, published_at, category, status, retracted_at "  # noqa: S608
                "FROM articles "
                f"WHERE id = ? AND NOT ({NOT_PAUSED})",
                (article_id,),
            ).fetchone()
            if not row or (row["status"] != "included" and not self._history(conn, [article_id])):
                return None
        found = dict(row)
        del found["status"]
        retracted_at = found.pop("retracted_at")
        return {**found, "state": "paused", "retracted": retracted_at is not None}

    def corrections(self, limit: int = 50) -> list[dict[str, Any]]:
        """Every public correction, newest first, with the story it belongs to. Not a paused
        source's: each one repeats the story."""
        marks = ", ".join("?" * len(PUBLIC_KINDS))
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT c.article_id, c.at, c.kind, c.note, c.before, a.source_id, "  # noqa: S608
                "coalesce(a.headline, '') AS headline FROM corrections c "
                f"JOIN articles a ON a.id = c.article_id WHERE c.kind IN ({marks}) "
                f"AND a.{NOT_PAUSED} "
                "ORDER BY c.at DESC, c.id DESC LIMIT ?",
                (*PUBLIC_KINDS, limit),
            ).fetchall()
        result = []
        for row in rows:
            item = dict(row)
            before = json.loads(item["before"])
            item["headline"] = before.get("headline") or item["headline"]
            item["before"] = before
            result.append(item)
        return result

    def correct(self, article_id: str, note: str, fields: dict[str, str], now: datetime) -> None:
        """The editor's correction of NoNews's own rewrite. The old wording stays public."""
        fields = {k: v for k, v in fields.items() if v}
        if not fields or set(fields) - set(REWRITE_COLUMNS):
            raise ValueError(f"give at least one of {', '.join(REWRITE_COLUMNS)}")
        with self._conn() as conn:
            row = self._published(conn, article_id)
            self._record(conn, row, now, "editor_correction", note)
            sets = ", ".join(f"{k} = ?" for k in fields)
            conn.execute(
                f"UPDATE articles SET {sets} WHERE id = ?",  # noqa: S608 - names checked above
                (*fields.values(), article_id),
            )

    def retag(
        self, article_id: str, note: str, tags: dict[str, list[str] | None], now: datetime
    ) -> list[dict[str, Any]]:
        """The editor's fix of a published story's topics or regions (#350), such as a sport's
        own finances tagged "economy". An empty list clears them. Not a public correction: the
        tags order the feed and aren't NoNews's reporting. The record keeps the old tags and
        the note, privately. A source revision reclassifies the story, and its tags then come
        from the new verdict.

        Only this version changes. Returns the story's other published versions, with their
        tags, so the editor can fix those too."""
        given = {k: v for k, v in tags.items() if v is not None}
        if not given or set(given) - set(RETAG_COLUMNS):
            raise ValueError(f"give at least one of {', '.join(RETAG_COLUMNS)}")
        checked = {column: _checked_tags(column, values) for column, values in given.items()}
        with self._conn() as conn:
            row = self._published(conn, article_id)
            self._record(conn, row, now, "editor_retag", note)
            sets = ", ".join(f"{k} = ?" for k in checked)
            conn.execute(
                f"UPDATE articles SET {sets} WHERE id = ?",  # noqa: S608 - names checked above
                (*(json.dumps(v) for v in checked.values()), article_id),
            )
            story = row["story_id"] or row["id"]
            others = conn.execute(
                "SELECT id, topics, regions FROM articles WHERE (story_id = ? OR id = ?) "
                "AND id != ? AND status = 'included' AND retracted_at IS NULL ORDER BY id",
                (story, story, article_id),
            ).fetchall()
        return [
            {"id": o["id"], **{c: json.loads(o[c] or "[]") for c in RETAG_COLUMNS}} for o in others
        ]

    def retract(self, article_id: str, note: str, now: datetime) -> None:
        """Take a story out of the feed. Its page stays, marked retracted, with the note."""
        with self._conn() as conn:
            row = self._published(conn, article_id)
            self._record(conn, row, now, "retraction", note)
            conn.execute(
                "UPDATE articles SET retracted_at = ? WHERE id = ?", (now.isoformat(), article_id)
            )

    def withdraw_vetoed(self, article_ids: list[str], note: str, now: datetime) -> int:
        """City decisions a mayor vetoed after the council's vote (#278). A published one is
        retracted with the public note; one not yet judged is rejected without the classifier,
        so it's never published. Not one whose veto the council has overridden: some records
        keep saying "vetoed" after that (#285). Returns how many changed."""
        changed = 0
        with self._conn() as conn:
            for article_id in article_ids:
                row = conn.execute("SELECT * FROM articles WHERE id = ?", (article_id,)).fetchone()
                if row is None or row["retracted_at"] or row["overridden_at"]:
                    continue  # never stored, already out of the feed, or the veto was overridden
                if row["status"] == "included":
                    self._record(conn, row, now, "retraction", note)
                    conn.execute(
                        "UPDATE articles SET retracted_at = ?, vetoed_at = ? WHERE id = ?",
                        (now.isoformat(), now.isoformat(), article_id),
                    )
                elif row["status"] in ("pending", "failed"):
                    conn.execute(
                        "UPDATE articles SET status = 'rejected', category = 'none', "
                        "reject_reason = ?, policy_version = 'prefilter', vetoed_at = ? "
                        "WHERE id = ?",
                        (VETOED, now.isoformat(), article_id),
                    )
                else:
                    continue  # rejected already
                changed += 1
        return changed

    def withdrawable(self, article_ids: list[str]) -> dict[str, str]:
        """Those `withdraw_vetoed` would take out: article id to the item's page."""
        found = {}
        with self._conn() as conn:
            for article_id in article_ids:
                row = conn.execute(
                    "SELECT url FROM articles WHERE id = ? AND retracted_at IS NULL "
                    "AND overridden_at IS NULL AND status IN ('included', 'pending', 'failed')",
                    (article_id,),
                ).fetchone()
                if row:
                    found[article_id] = row["url"]
        return found

    def mark_overridden(self, article_ids: list[str], now: datetime) -> None:
        """City decisions whose veto the council had overridden before NoNews took the story
        out (#285): it stays, no veto is applied to it, and nothing is left to wait for."""
        with self._conn() as conn:
            conn.executemany(
                "UPDATE articles SET overridden_at = ?, mayor_until = NULL "
                "WHERE id = ? AND vetoed_at IS NULL",
                [(now.isoformat(), article_id) for article_id in article_ids],
            )

    def vetoable_stories(self, source_id: str, since: datetime) -> dict[str, str]:
        """The source's published decisions the council passed since `since` and the mayor could
        veto: article id to the item's page, newest first. Not one whose veto was overridden.
        Where a veto shows only in an item's history, the veto check asks about these (#285)."""
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT id, url FROM articles WHERE source_id = ? AND published_at >= ? "
                "AND status = 'included' AND retracted_at IS NULL AND overridden_at IS NULL "
                "AND mayor_until IS NOT NULL ORDER BY published_at DESC, id",
                (source_id, since.isoformat()),
            ).fetchall()
        return {r["id"]: r["url"] for r in rows}

    def vetoed_stories(self, source_id: str, since: datetime) -> dict[str, str]:
        """The source's decisions NoNews took out for a mayor's veto since `since`, and that
        are still out: article id to the item's page. The override check asks about these."""
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT id, url FROM articles WHERE source_id = ? AND vetoed_at >= ? "
                "ORDER BY vetoed_at, id",
                (source_id, since.isoformat()),
            ).fetchall()
        return {r["id"]: r["url"] for r in rows}

    def restore_overridden(self, article_ids: list[str], note: str, now: datetime) -> int:
        """City decisions whose veto the council overrode after NoNews took the story out
        (#285). A retracted story comes back as it was, with the public note, at the top of
        the feed (listed now), or readers would never see it: its date is still the vote's.
        One the veto stopped before it was judged goes back to wait for the classifier. Only
        stories taken out for a veto: the editor's own retractions stay. Returns how many
        changed."""
        changed = 0
        with self._conn() as conn:
            for article_id in article_ids:
                row = conn.execute("SELECT * FROM articles WHERE id = ?", (article_id,)).fetchone()
                if row is None or not row["vetoed_at"]:
                    continue
                if row["status"] == "included" and row["retracted_at"]:
                    self._record(conn, row, now, "restoration", note)
                    conn.execute(
                        "UPDATE articles SET retracted_at = NULL WHERE id = ?", (article_id,)
                    )
                elif row["status"] == "rejected" and row["reject_reason"] == VETOED:
                    conn.execute(
                        "UPDATE articles SET status = 'pending', category = NULL, "
                        "reject_reason = NULL, policy_version = NULL, attempts = 0 WHERE id = ?",
                        (article_id,),
                    )
                else:
                    continue
                # The override is final: no veto left to wait for, and none applied again.
                conn.execute(
                    "UPDATE articles SET vetoed_at = NULL, overridden_at = ?, listed_at = ?, "
                    "mayor_until = NULL WHERE id = ?",
                    (now.isoformat(), now.isoformat(), article_id),
                )
                changed += 1
        return changed

    # --- readers' reports ----------------------------------------------------------------------

    def add_report(self, article_id: str, reason: str, note: str, now: datetime) -> int:
        with self._conn() as conn:
            # Never an id the editor's email already covered: SQLite would reuse a deleted
            # newest row's id, and the email sends only reports above the last one it named.
            cur = conn.execute(
                "INSERT INTO reports (id, article_id, at, reason, note) VALUES ("
                "max(coalesce((SELECT max(id) FROM reports), 0), "
                "coalesce((SELECT last_report_id FROM report_alerts WHERE id = 1), 0)) + 1, "
                "?, ?, ?, ?)",
                (article_id, now.isoformat(), reason, note),
            )
            return int(cur.lastrowid or 0)

    def reports(
        self,
        include_resolved: bool = False,
        since: datetime | None = None,
        story: str | None = None,
        note: str | None = None,
    ) -> list[dict[str, Any]]:
        """Reports, oldest first, with the story's current headline. `story` matches the article
        reported or any version of its story; `note` is a case-insensitive part of the note."""
        where, params = ["1"], []
        if not include_resolved:
            where.append("r.resolved_at IS NULL")
        if since:
            where.append("r.at >= ?")
            params.append(since.isoformat())
        if story:
            where.append(
                "(r.article_id = ? OR coalesce(a.story_id, a.id) = "
                "(SELECT coalesce(story_id, id) FROM articles WHERE id = ?))"
            )
            params += [story, story]
        if note:
            where.append("instr(lower(r.note), lower(?)) > 0")
            params.append(note)
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT r.*, a.headline, a.source_id, a.url FROM reports r "  # noqa: S608
                "LEFT JOIN articles a ON a.id = r.article_id "
                f"WHERE {' AND '.join(where)} ORDER BY r.at, r.id",
                params,
            ).fetchall()
        return [dict(r) for r in rows]

    def report(self, report_id: int) -> dict[str, Any] | None:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT r.*, a.headline, a.source_id, a.url FROM reports r "
                "LEFT JOIN articles a ON a.id = r.article_id WHERE r.id = ?",
                (report_id,),
            ).fetchone()
        return dict(row) if row else None

    def delete_report(self, report_id: int) -> None:
        """Delete a report's whole row, at a reader's request (wiki: Privacy). Nothing else holds
        it: metrics and the report rate count the table when asked. secure_delete zeroes the
        row where it was stored; `compact` then removes older copies the file may still hold."""
        with self._conn() as conn:
            conn.execute("PRAGMA secure_delete = ON")  # this connection only
            if conn.execute("DELETE FROM reports WHERE id = ?", (report_id,)).rowcount == 0:
                raise LookupError(f"no report {report_id}")

    def compact_room(self) -> tuple[int, int]:
        """(free bytes, bytes `compact` may need) on the database's disk. VACUUM writes a copy of
        the database to a temporary file and then the rewritten pages to the log, so it can need
        about twice the database's size free (#277). On the server, the temporary file and the
        `data` volume are on the same disk."""
        size = sum(
            Path(self.path + suffix).stat().st_size
            for suffix in ("", "-wal")
            if Path(self.path + suffix).exists()
        )
        return shutil.disk_usage(Path(self.path).resolve().parent).free, 2 * size

    def compact(self) -> bool:
        """Rewrite the database so deleted data leaves no copy in it: VACUUM drops free pages and
        the free space in pages (where an earlier version of a row can survive), then a
        checkpoint copies the write-ahead log into the file and empties it. False if a reader
        kept the log from being emptied; running it again finishes the job."""
        with self._conn() as conn:
            conn.execute("VACUUM")
            busy, _, _ = conn.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
        return not busy

    def compact_trial(self) -> tuple[float, int]:
        """(seconds, bytes afterwards) for `compact` run on a copy of the database, to learn how
        long the real one would hold off ingest's writes without holding them off (#277). The
        copy is made beside the database, so on the same disk, with SQLite's backup API, which
        copies free pages too: it is as uncompacted as the database. It is deleted afterwards.
        Needs room for the copy and for compacting it: about three times the database's size."""
        copy = Path(self.path + TRIAL_SUFFIX)
        files = [copy.with_name(copy.name + suffix) for suffix in ("", "-wal", "-shm")]
        for file in files:  # left behind if an earlier trial was killed
            file.unlink(missing_ok=True)
        try:
            with self._conn() as conn, closing(sqlite3.connect(copy)) as target:
                conn.backup(target)
                # As on the server, where VACUUM writes the rebuilt pages through the log.
                target.execute("PRAGMA journal_mode=WAL")
            with closing(sqlite3.connect(copy)) as conn:
                start = time.perf_counter()
                conn.execute("VACUUM")
                conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
                seconds = time.perf_counter() - start
            return seconds, copy.stat().st_size
        finally:
            for file in files:
                file.unlink(missing_ok=True)

    def resolve_report(self, report_id: int, resolution: str, now: datetime) -> None:
        with self._conn() as conn:
            cur = conn.execute(
                "UPDATE reports SET resolved_at = ?, resolution = ? "
                "WHERE id = ? AND resolved_at IS NULL",
                (now.isoformat(), resolution, report_id),
            )
            if cur.rowcount == 0:
                raise LookupError(f"no open report {report_id}")

    def reports_to_alert(self) -> tuple[list[dict[str, Any]], datetime | None]:
        """Open reports the editor hasn't been emailed about, oldest first, and when the last
        such email went (None before the first). A report resolved or deleted before the email
        goes isn't in it."""
        with self._conn() as conn:
            row = conn.execute(
                "SELECT last_report_id, sent_at FROM report_alerts WHERE id = 1"
            ).fetchone()
            after = int(row["last_report_id"]) if row else 0
            rows = conn.execute(
                "SELECT r.id, r.article_id, r.at, r.reason, r.note != '' AS has_note, "
                "a.headline, a.source_id FROM reports r "
                "LEFT JOIN articles a ON a.id = r.article_id "
                "WHERE r.id > ? AND r.resolved_at IS NULL ORDER BY r.id",
                (after,),
            ).fetchall()
        sent = datetime.fromisoformat(row["sent_at"]) if row else None
        return [dict(r) for r in rows], sent

    def mark_reports_alerted(self, last_report_id: int, now: datetime) -> None:
        """Record that the editor was emailed about every report up to `last_report_id`."""
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO report_alerts (id, last_report_id, sent_at) VALUES (1, ?, ?) "
                "ON CONFLICT (id) DO UPDATE SET last_report_id = excluded.last_report_id, "
                "sent_at = excluded.sent_at",
                (last_report_id, now.isoformat()),
            )

    def report_rate(self, since: datetime) -> tuple[int, int]:
        """(reports, stories published) since a date: the report-a-problem rate."""
        with self._conn() as conn:
            reports = (
                conn.execute(
                    "SELECT count(*) FROM reports WHERE at >= ?", (since.isoformat(),)
                ).fetchone()[0]
                + conn.execute(  # and deleted ones' weekly totals (#421)
                    "SELECT coalesce(sum(n), 0) FROM weekly_totals "
                    "WHERE what = 'report' AND week >= ?",
                    (week_start(since).isoformat(),),
                ).fetchone()[0]
            )
            stories = conn.execute(
                f"SELECT {SHOWN} AND published_at >= ?",
                (since.isoformat(),),
            ).fetchone()[0]
        return int(reports), int(stories)

    # --- readers' feedback ---------------------------------------------------------------------

    def add_feedback(  # noqa: PLR0913
        self,
        kind: str,
        category: str,
        now: datetime,
        *,
        article_id: str | None = None,
        reason: str = "",
        tag: str = "",
    ) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO feedback (at, kind, category, article_id, reason, tag) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (now.isoformat(), kind, category, article_id, reason, tag),
            )

    def feedback_summary(self, since: datetime, top: int = 5) -> dict[str, Any]:
        """Feedback since a date, counted for the editor: by section, reason and story."""
        start = since.isoformat()
        # Rows still kept, and the weekly totals of deleted ones (#421) from the week `since`
        # falls in on: older weeks are counted whole.
        answers = (
            "WITH fb AS (SELECT kind, category, article_id, reason, tag, 1 AS n FROM feedback "
            "WHERE at >= ? UNION ALL SELECT kind, category, nullif(article_id, ''), reason, tag, n "
            "FROM weekly_totals WHERE what = 'feedback' AND week >= ?) "
        )
        params = (start, week_start(since).isoformat())
        with self._conn() as conn:
            counts = conn.execute(
                answers + "SELECT kind, category, reason, tag, sum(n) AS n FROM fb "  # noqa: S608
                "GROUP BY kind, category, reason, tag",
                params,
            ).fetchall()
            stories = conn.execute(
                answers + "SELECT f.kind, f.article_id, a.headline, a.source_id, sum(f.n) AS n "
                "FROM fb f JOIN articles a ON a.id = f.article_id "
                "GROUP BY f.kind, f.article_id ORDER BY n DESC, f.article_id",
                params,
            ).fetchall()
            published = conn.execute(
                f"SELECT category, {SHOWN} AND published_at >= ? GROUP BY category",
                (start,),
            ).fetchall()
        summary: dict[str, Any] = {
            "published": {r["category"]: r["n"] for r in published},
            "useful": {},
            "not_for_me": {},
            "see_less": {},
            "sections": {},
            "top": {"useful": [], "not_for_me": []},
        }
        for r in counts:
            n = r["n"]
            if r["kind"] == "useful":
                summary["useful"][r["category"]] = summary["useful"].get(r["category"], 0) + n
            elif r["kind"] == "not_for_me":
                nfm = summary["not_for_me"]
                nfm[r["reason"]] = nfm.get(r["reason"], 0) + n
                if r["tag"]:
                    summary["see_less"][r["tag"]] = summary["see_less"].get(r["tag"], 0) + n
            else:
                amounts = summary["sections"].setdefault(r["category"], {})
                amounts[r["reason"]] = amounts.get(r["reason"], 0) + n
        for r in stories:
            listed = summary["top"][r["kind"]]
            if len(listed) < top:
                listed.append({k: r[k] for k in ("article_id", "headline", "source_id", "n")})
        return summary

    # --- weekly metrics (roadmap item 10) -------------------------------------------------------

    def add_checkin(self, returning: bool, now: datetime) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO checkins (week, came_back) VALUES (?, ?)",
                (week_start(now).isoformat(), int(returning)),
            )

    def forget_old_answers(self, now: datetime) -> dict[str, int]:
        """Delete feedback, problem reports and check-ins older than ANSWERS_KEPT, keeping only
        their counts in weekly_totals (#421). Run by the worker each night, before the backup. A
        report's note and resolution go with it. Returns how many rows of each were deleted."""
        cutoff = (now.astimezone(UTC) - ANSWERS_KEPT).isoformat()
        # A check-in's week goes once all of it is older than ANSWERS_KEPT.
        last_week = (week_start(now - ANSWERS_KEPT) - timedelta(weeks=1)).isoformat()
        totals: dict[tuple[str, ...], int] = {}

        def count(when: str, *key: str) -> None:
            k = (week_start(datetime.fromisoformat(when)).isoformat(), *key)
            totals[k] = totals.get(k, 0) + 1

        with self._conn() as conn:
            conn.execute("PRAGMA secure_delete = ON")  # this connection only
            conn.execute("BEGIN IMMEDIATE")  # count and delete the same rows
            feedback = conn.execute(
                "SELECT at, kind, category, coalesce(article_id, '') AS article_id, reason, tag "
                "FROM feedback WHERE at < ?",
                (cutoff,),
            ).fetchall()
            for r in feedback:
                count(r["at"], "feedback", r["kind"], r["category"], r["article_id"], r["reason"],
                      r["tag"])  # fmt: skip
            reports = conn.execute(
                "SELECT r.at, coalesce(a.category, '') AS category, r.article_id, r.reason "
                "FROM reports r LEFT JOIN articles a ON a.id = r.article_id WHERE r.at < ?",
                (cutoff,),
            ).fetchall()
            for r in reports:
                count(r["at"], "report", "", r["category"], r["article_id"], r["reason"], "")
            checkins = conn.execute(
                "SELECT week, came_back, count(*) AS n FROM checkins WHERE week <= ? "
                "GROUP BY week, came_back",
                (last_week,),
            ).fetchall()
            for r in checkins:
                k = (r["week"], "checkin", "returning" if r["came_back"] else "new", "", "", "", "")
                totals[k] = totals.get(k, 0) + int(r["n"])
            conn.executemany(
                "INSERT INTO weekly_totals "
                "(week, what, kind, category, article_id, reason, tag, n) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?) "
                "ON CONFLICT (week, what, kind, category, article_id, reason, tag) "
                "DO UPDATE SET n = n + excluded.n",
                [(*k, n) for k, n in sorted(totals.items())],
            )
            return {
                "feedback": conn.execute("DELETE FROM feedback WHERE at < ?", (cutoff,)).rowcount,
                "reports": conn.execute("DELETE FROM reports WHERE at < ?", (cutoff,)).rowcount,
                "checkins": conn.execute(
                    "DELETE FROM checkins WHERE week <= ?", (last_week,)
                ).rowcount,
            }

    def weekly_metrics(self, now: datetime, weeks: int = 8) -> list[dict[str, Any]]:
        """Each week's readers, returning readers, feedback, reports and stories, oldest first.
        None of it measures time spent in the app."""
        this_week = week_start(now)
        rows = []
        with self._conn() as conn:
            for back in range(weeks - 1, -1, -1):
                start = this_week - timedelta(weeks=back)
                lo, hi = start.isoformat(), (start + timedelta(weeks=1)).isoformat()
                readers, returning = conn.execute(
                    "SELECT count(*), coalesce(sum(came_back), 0) FROM checkins WHERE week = ?",
                    (lo,),
                ).fetchone()
                kinds = dict(
                    conn.execute(
                        "SELECT kind, count(*) FROM feedback WHERE at >= ? AND at < ? "
                        "GROUP BY kind",
                        (lo, hi),
                    ).fetchall()
                )
                reports = conn.execute(
                    "SELECT count(*) FROM reports WHERE at >= ? AND at < ?", (lo, hi)
                ).fetchone()[0]
                # A week over a year old has only its totals left (#421).
                for what, kind, n in conn.execute(
                    "SELECT what, kind, sum(n) FROM weekly_totals WHERE week = ? "
                    "GROUP BY what, kind",
                    (lo,),
                ):
                    if what == "checkin":
                        readers += n
                        returning += n if kind == "returning" else 0
                    elif what == "feedback":
                        kinds[kind] = kinds.get(kind, 0) + n
                    else:
                        reports += n
                published = conn.execute(
                    f"SELECT {SHOWN} AND published_at >= ? AND published_at < ?",
                    (lo, hi),
                ).fetchone()[0]
                rows.append(
                    {
                        "week": lo,
                        "readers": int(readers),
                        "returning": int(returning),
                        "useful": int(kinds.get("useful", 0)),
                        "not_for_me": int(kinds.get("not_for_me", 0)),
                        "reports": int(reports),
                        "published": int(published),
                    }
                )
        return rows

    # --- backups ---------------------------------------------------------------------------------

    def backup(self, dest: str | Path) -> None:
        """A consistent copy of the database, taken while it's in use (SQLite's backup API)."""
        with self._conn() as conn, closing(sqlite3.connect(dest)) as target:
            conn.backup(target)
            # One self-contained file, with no -wal or -shm beside it, to copy off the server.
            target.execute("PRAGMA journal_mode=DELETE")

    # --- polling slow services ---------------------------------------------------------------

    def last_polled(self, key: str) -> datetime | None:
        with self._conn() as conn:
            row = conn.execute("SELECT at FROM polls WHERE key = ?", (key,)).fetchone()
        return datetime.fromisoformat(row["at"]) if row else None

    def mark_polled(self, key: str, now: datetime) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO polls (key, at) VALUES (?, ?) "
                "ON CONFLICT (key) DO UPDATE SET at = excluded.at",
                (key, now.isoformat()),
            )

    def fetch_ok(self, source_id: str, now: datetime) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO source_health (source_id, last_ok) VALUES (?, ?) "
                "ON CONFLICT (source_id) DO UPDATE SET last_ok = excluded.last_ok, "
                "failing_since = NULL, last_failed = NULL, last_error = NULL",
                (source_id, now.isoformat()),
            )

    def check_ok(self, key: str) -> None:
        """A city's veto or override check worked, or its city is back after days unread: its
        failure, if any, is over. Nothing is kept while it works, since /health reads the
        newest last_ok as a fetch of a source."""
        with self._conn() as conn:
            conn.execute("DELETE FROM source_health WHERE source_id = ?", (key,))

    def last_ok(self, source_id: str) -> datetime | None:
        """When the source last answered a poll, or None if it never has."""
        with self._conn() as conn:
            row = conn.execute(
                "SELECT last_ok FROM source_health WHERE source_id = ?", (source_id,)
            ).fetchone()
        return datetime.fromisoformat(row["last_ok"]) if row and row["last_ok"] else None

    def failing_since(self, source_id: str) -> datetime | None:
        """When the source's fetches began to fail, or None while it works."""
        with self._conn() as conn:
            row = conn.execute(
                "SELECT failing_since FROM source_health WHERE source_id = ?", (source_id,)
            ).fetchone()
        since = row["failing_since"] if row else None
        return datetime.fromisoformat(since) if since else None

    def fetch_failed(self, source_id: str, error: str, now: datetime) -> None:
        """Keeps the date it started failing; the date and error are the latest ones."""
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO source_health (source_id, failing_since, last_failed, last_error) "
                "VALUES (?, ?, ?, ?) ON CONFLICT (source_id) DO UPDATE SET "
                "failing_since = coalesce(failing_since, excluded.failing_since), "
                "last_failed = excluded.last_failed, last_error = excluded.last_error",
                (source_id, now.isoformat(), now.isoformat(), error[:ERROR_CHARS]),
            )

    def failing_sources(self) -> list[dict[str, Any]]:
        """Sources whose latest fetch failed, and cities' veto and override checks that did
        (source_id is then the check's key), longest failing first."""
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT source_id, last_ok, failing_since, last_failed, last_error "
                "FROM source_health "
                "WHERE failing_since IS NOT NULL ORDER BY failing_since, source_id"
            ).fetchall()
        return [
            {
                "source_id": r["source_id"],
                "last_ok": datetime.fromisoformat(r["last_ok"]) if r["last_ok"] else None,
                "failing_since": datetime.fromisoformat(r["failing_since"]),
                "last_failed": datetime.fromisoformat(r["last_failed"]),
                "last_error": r["last_error"],
            }
            for r in rows
        ]

    def sources_alerted(self) -> tuple[dict[str, datetime], datetime | None]:
        """The failure the editor was last emailed about for each source or check, by when it
        started, and when the last such email went (None before the first)."""
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT source_id, failing_since, sent_at FROM source_alerts"
            ).fetchall()
        told = {r["source_id"]: datetime.fromisoformat(r["failing_since"]) for r in rows}
        return told, max((datetime.fromisoformat(r["sent_at"]) for r in rows), default=None)

    def mark_sources_alerted(self, failing: Mapping[str, datetime], now: datetime) -> None:
        """Record that the editor was emailed about these sources' failures, by when each
        started."""
        with self._conn() as conn:
            conn.executemany(
                "INSERT INTO source_alerts (source_id, failing_since, sent_at) VALUES (?, ?, ?) "
                "ON CONFLICT (source_id) DO UPDATE SET failing_since = excluded.failing_since, "
                "sent_at = excluded.sent_at",
                [(sid, since.isoformat(), now.isoformat()) for sid, since in failing.items()],
            )

    # --- batches waiting for results (classify.py) ---------------------------------------------

    def save_batch(self, batch: SavedBatch) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO batches (id, task, custom_ids, submitted_at, collected, sent) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (
                    batch.id,
                    batch.task,
                    json.dumps(batch.custom_ids),
                    batch.submitted_at.isoformat(),
                    int(batch.collected),
                    json.dumps(batch.sent),
                ),
            )

    def saved_batches(self, task: str) -> list[SavedBatch]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM batches WHERE task = ? ORDER BY submitted_at", (task,)
            ).fetchall()
        return [
            SavedBatch(
                id=r["id"],
                task=r["task"],
                custom_ids=json.loads(r["custom_ids"]),
                submitted_at=datetime.fromisoformat(r["submitted_at"]),
                collected=bool(r["collected"]),
                sent=json.loads(r["sent"] or "{}"),
            )
            for r in rows
        ]

    def mark_batch_collected(self, batch_id: str) -> None:
        with self._conn() as conn:
            conn.execute("UPDATE batches SET collected = 1 WHERE id = ?", (batch_id,))

    def clear_batches(self, keep: Collection[str] = ()) -> None:
        with self._conn() as conn:
            kept = {
                r["id"]: [i for i in json.loads(r["custom_ids"]) if i in keep]
                for r in conn.execute("SELECT id, custom_ids FROM batches WHERE task = 'classify'")
            }
            conn.executemany(
                "UPDATE batches SET custom_ids = ? WHERE id = ?",
                [(json.dumps(ids), batch_id) for batch_id, ids in kept.items()],
            )
            conn.execute("DELETE FROM batches WHERE task != 'classify' OR custom_ids = '[]'")

    # --- private cost tracking (costs.py) ------------------------------------------------------

    def add_usage(  # noqa: PLR0913
        self,
        task: str,
        model: str,
        usage: Usage,
        cost_usd: float | None,
        now: datetime,
        *,
        batch: bool = False,
    ) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO api_usage (at, task, model, batch, input_tokens, cache_write_tokens, "
                "cache_read_tokens, output_tokens, cost_usd) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    now.isoformat(),
                    task,
                    model,
                    int(batch),
                    usage.input,
                    usage.cache_write,
                    usage.cache_read,
                    usage.output,
                    cost_usd,
                ),
            )

    def used_since(self, task: str, since: datetime) -> bool:
        """Whether a Claude call of this task was recorded at or after `since`."""
        with self._conn() as conn:
            row = conn.execute(
                "SELECT 1 FROM api_usage WHERE at >= ? AND task = ? LIMIT 1",
                (since.astimezone(UTC).isoformat(), task),
            ).fetchone()
        return row is not None

    def spent_since(self, since: datetime) -> float:
        """Dollars recorded for Claude calls since `since`, for the daily budget. A call with no
        price counts at costs.CEILING, the highest listed rates, so it can't slip past the
        budget (#178); its stored cost_usd stays NULL, so `nonews costs` still shows it unpriced."""
        with self._conn() as conn:
            row = conn.execute(
                "SELECT coalesce(sum(coalesce(cost_usd, (input_tokens * ? + cache_write_tokens * ? "
                "+ cache_read_tokens * ? + output_tokens * ?) / 1000000.0 "
                "* CASE batch WHEN 1 THEN ? ELSE 1 END)), 0) FROM api_usage WHERE at >= ?",
                (
                    CEILING.input,
                    CEILING.input * CACHE_WRITE_1H,
                    CEILING.cache_read,
                    CEILING.output,
                    BATCH_DISCOUNT,
                    since.astimezone(UTC).isoformat(),
                ),
            ).fetchone()
        return float(row[0])

    def cost_per_call(self, since: datetime) -> dict[str, float | None]:
        """The average dollars of one Claude call since `since`, by task. Calls with no price
        are left out: None for a task none of whose calls had one."""
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT task, avg(cost_usd) AS cost FROM api_usage WHERE at >= ? GROUP BY task",
                (since.astimezone(UTC).isoformat(),),
            ).fetchall()
        return {r["task"]: r["cost"] for r in rows}

    def source_counts(self, since: datetime, now: datetime) -> list[dict[str, Any]]:
        """Articles fetched since `since`, counted by source and status, and for those rejected
        without the classifier ("prefilter"), by the rule that did it (`rule`; None for the
        rest). `waiting` marks the pending ones an ingest at `now` would classify, as pending()
        picks them. Final scores are left out: they're never classified. For `nonews sources`."""
        to_classify, params = self._to_classify(now)
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT source_id, status, CASE WHEN policy_version = 'prefilter' "  # noqa: S608
                f"THEN reject_reason END AS rule, {to_classify} AS waiting, count(*) AS n "
                f"FROM articles WHERE fetched_at >= ? AND {NOT_SCORES} "
                "GROUP BY source_id, status, rule, waiting",
                (*params, since.astimezone(UTC).isoformat()),
            ).fetchall()
        return [dict(r) for r in rows]

    def source_verdicts(self, source_id: str, since: datetime) -> list[dict[str, Any]]:
        """One source's articles fetched since `since`, newest first: what the classifier read
        (the source's own title and description) and what became of each. `unclassified` marks
        one a free rule or the local screen rejected first. For `nonews sources --verdicts`."""
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT id, original_title AS title, description, published_at, status, "
                "category, reject_reason, substance, retracted_at IS NOT NULL AS retracted, "
                "policy_version IS 'prefilter' AS unclassified FROM articles "
                "WHERE source_id = ? AND fetched_at >= ? ORDER BY published_at DESC, id",
                (source_id, since.astimezone(UTC).isoformat()),
            ).fetchall()
        return [dict(r) for r in rows]

    def monthly_costs(self, months: int, now: datetime) -> list[dict[str, Any]]:
        """Per month ("2026-12", newest first), task, model and batch or not: calls, tokens
        (uncached input, cache writes, cache reads, output) and dollars."""
        return self._costs(len("2026-12"), _month_start(now, months - 1))

    def daily_costs(self, days: int, now: datetime) -> list[dict[str, Any]]:
        """The same per UTC day ("2026-12-06"), for the last `days` days including today."""
        first = now.astimezone(UTC).date() - timedelta(days=days - 1)
        return self._costs(len("2026-12-06"), first.isoformat())

    def _costs(self, period_chars: int, first: str) -> list[dict[str, Any]]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT substr(at, 1, ?) AS period, task, model, batch, count(*) AS calls, "
                "sum(input_tokens) AS input, sum(cache_write_tokens) AS cache_write, "
                "sum(cache_read_tokens) AS cache_read, sum(output_tokens) AS output, "
                "sum(cost_usd) AS cost, sum(cost_usd IS NULL) AS unpriced "
                "FROM api_usage WHERE at >= ? GROUP BY period, task, model, batch "
                "ORDER BY period DESC, cost DESC",
                (period_chars, first),
            ).fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def _published(conn: sqlite3.Connection, article_id: str) -> sqlite3.Row:
        row: sqlite3.Row | None = conn.execute(
            "SELECT * FROM articles WHERE id = ? AND status = 'included' AND retracted_at IS NULL",
            (article_id,),
        ).fetchone()
        if row is None:
            raise LookupError(f"{article_id} is not a published story")
        return row

    @staticmethod
    def _record(
        conn: sqlite3.Connection, row: sqlite3.Row, now: datetime, kind: str, note: str
    ) -> None:
        """Keep the wording readers saw (row), and its section, before a change."""
        before = {c: row[c] for c in BEFORE_COLUMNS}
        for column in TAG_COLUMNS:
            before[column] = json.loads(before[column] or "[]")
        before["document"] = json.loads(before["document"]) if before["document"] else None
        conn.execute(
            "INSERT INTO corrections (article_id, at, kind, note, before) VALUES (?, ?, ?, ?, ?)",
            (row["id"], now.isoformat(), kind, note, json.dumps(before)),
        )

    @staticmethod
    def _history(conn: sqlite3.Connection, ids: list[str]) -> list[dict[str, Any]]:
        """All correction records for the given articles, oldest first."""
        marks = ", ".join("?" * len(ids))
        rows = conn.execute(
            "SELECT article_id, at, kind, note, before FROM corrections "  # noqa: S608
            f"WHERE article_id IN ({marks}) ORDER BY at, id",
            ids,
        ).fetchall()
        return [{**dict(r), "before": json.loads(r["before"])} for r in rows]

    def _corrected(self, conn: sqlite3.Connection, ids: list[str]) -> set[str]:
        """Which of these articles have a public correction: their cards say "Corrected"."""
        history = self._history(conn, ids or [""])
        return {h["article_id"] for h in history if h["kind"] in PUBLIC_KINDS}

    @staticmethod
    def _leads(conn: sqlite3.Connection, page: _Page, limit: int) -> list[dict[str, Any]]:
        """A page of story leads, newest first.

        A lead is one of its story's versions, so the newest leads are among the stories of the
        newest versions. Take the `reach` newest versions that could be a lead, rank only their
        stories (all of each story's versions, so the lead is the one a full ranking picks),
        and keep the leads. If the versions were cut off at some time, only the leads newer
        than that are sure to be all there; when they don't fill the page, reach further."""
        order = "ORDER BY listed_at DESC, id DESC LIMIT ?"
        reach = limit * 2
        while reach <= MAX_REACH:
            newest = conn.execute(
                "SELECT listed_at, coalesce(story_id, id) FROM articles "  # noqa: S608
                f"WHERE {page.near} ORDER BY listed_at DESC LIMIT ?",
                [*page.near_params, reach + 1],
            ).fetchall()
            above = newest[-1][0] if len(newest) > reach else None  # cut off at this time
            stories = sorted({story for at, story in newest if above is None or at > above})
            their, their_params = _their(stories)
            complete = " AND listed_at > ?" if above else ""
            leads = conn.execute(
                f"{their}SELECT {PUBLIC_COLUMNS}, story "  # noqa: S608 - constants only
                f"FROM ({_ranked('their')} AND category = ?) WHERE {page.lead}{complete} {order}",
                [
                    *their_params,
                    *PRIMARY_SOURCE_IDS,
                    page.category,
                    *page.lead_params,
                    *([above] if above else []),
                    limit,
                ],
            ).fetchall()
            if above is None or len(leads) == limit:
                return [dict(r) for r in leads]
            reach *= 4
        # Too many versions for too few leads: rank the whole section, as before.
        rows = conn.execute(
            f"SELECT {PUBLIC_COLUMNS}, story FROM ({STORIES} AND category = ?) "  # noqa: S608
            f"WHERE {page.lead} {order}",
            [*PRIMARY_SOURCE_IDS, page.category, *page.lead_params, limit],
        )
        return [dict(r) for r in rows]

    @staticmethod
    def _versions(
        conn: sqlite3.Connection, stories: list[str], min_rank: int = 1
    ) -> list[dict[str, Any]]:
        """The visible versions of the given stories, oldest first; min_rank=2 skips leads."""
        if not stories:
            return []
        their, their_params = _their(stories)
        rows = conn.execute(
            f"{their}SELECT id, source_id, url, published_at, headline, document, story "  # noqa: S608
            f"FROM ({_ranked('their')}) WHERE rank >= ? ORDER BY published_at, id",
            [*their_params, *PRIMARY_SOURCE_IDS, min_rank],
        )
        return [dict(r) for r in rows]

    # --- stories (merge.py) ------------------------------------------------------------------

    def ungrouped(self) -> list[Item]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM articles WHERE status = 'included' AND story_id IS NULL "  # noqa: S608
                f"AND {NOT_PAUSED} ORDER BY published_at, id"
            ).fetchall()
        return [_item(r) for r in rows]

    def included_between(self, start: datetime, end: datetime) -> list[Item]:
        with self._conn() as conn:
            rows = conn.execute(
                f"SELECT * FROM articles WHERE status = 'included' AND {NOT_SCORES} "  # noqa: S608
                f"AND {NOT_PAUSED} AND published_at BETWEEN ? AND ?",
                (start.isoformat(), end.isoformat()),
            ).fetchall()
        return [_item(r) for r in rows]

    def set_story(self, article_id: str, story_id: str) -> None:
        with self._conn() as conn:
            # Only while it is still published: a fetch may have sent it back for reclassifying.
            conn.execute(
                "UPDATE articles SET story_id = ? WHERE id = ? AND status = 'included'",
                (story_id, article_id),
            )

    def match_failed(self, article_id: str) -> bool:
        """Count a failed matcher call. After MAX_ATTEMPTS the article becomes its own story,
        as it already shows in the feed, and isn't matched again (#163). True if it gave up."""
        with self._conn() as conn:
            conn.execute(
                "UPDATE articles SET match_attempts = match_attempts + 1, "
                "story_id = CASE WHEN match_attempts + 1 >= ? THEN id END "
                "WHERE id = ? AND status = 'included' AND story_id IS NULL",
                (MAX_ATTEMPTS, article_id),
            )
            row = conn.execute(
                "SELECT story_id FROM articles WHERE id = ?", (article_id,)
            ).fetchone()
        return row is not None and row["story_id"] is not None

    # --- primary documents (documents.py) ----------------------------------------------------

    def needing_documents(self, now: datetime) -> list[DocJob]:
        """Recent included Decisions stories from non-primary sources not yet looked up, and
        ones whose document wasn't found a day or more ago. Recent: within RETRY_FOR, so a
        story whose lookup keeps failing stops being tried (#180)."""
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM articles WHERE status = 'included' AND category = 'decisions' "  # noqa: S608
                f"AND source_id NOT IN ({_PRIMARY}) AND {NOT_PAUSED} "
                "AND published_at > ? AND (doc_status IS NULL "
                "OR (doc_status = 'not_found' AND doc_checked_at < ?)) "
                "ORDER BY published_at, id",
                (
                    *PRIMARY_SOURCE_IDS,
                    (now - RETRY_FOR).isoformat(),
                    (now - RETRY_AFTER).isoformat(),
                ),
            ).fetchall()
        return [
            DocJob(_item(r), DocRef.model_validate_json(r["doc_ref"]) if r["doc_ref"] else None)
            for r in rows
        ]

    def document_rows(self, since: datetime) -> list[dict[str, Any]]:
        """Every article the document finder covers that was published since a date (included
        Decisions from sources that aren't primary), with when it was published, where its
        lookup stands, the finder's identification (None before it has one) and the
        classifier's regions."""
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT published_at, doc_status, doc_ref, regions FROM articles "  # noqa: S608
                "WHERE status = 'included' AND category = 'decisions' "
                f"AND source_id NOT IN ({_PRIMARY}) AND published_at >= ?",
                (*PRIMARY_SOURCE_IDS, since.isoformat()),
            ).fetchall()
        return [
            {
                "published_at": datetime.fromisoformat(r["published_at"]),
                "status": r["doc_status"],
                "ref": json.loads(r["doc_ref"]) if r["doc_ref"] else None,
                "regions": json.loads(r["regions"] or "[]"),
            }
            for r in rows
        ]

    def state_laws(self, code: str, since: date, until: date) -> list[StoredLaw]:
        """Laws stored from one state's legislature source that became law between two days,
        whatever the classifier made of them: a story about a law can still link to it."""
        return self._stored_laws(f"{code}-legislature", since, until)

    def national_acts(self, source_id: str, since: date, until: date) -> list[StoredLaw]:
        """Acts stored from one national parliament source (sources.NATIONAL_LAW_SOURCES) and
        dated between two days, whatever the classifier made of them, or whether that country
        has readers yet."""
        return self._stored_laws(source_id, since, until)

    def _stored_laws(self, source_id: str, since: date, until: date) -> list[StoredLaw]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT original_title, url, published_at, description FROM articles "
                "WHERE source_id = ? AND published_at >= ? AND published_at < ?",
                (source_id, since.isoformat(), (until + timedelta(days=1)).isoformat()),
            ).fetchall()
        return [
            StoredLaw(
                title=r["original_title"],
                url=r["url"],
                published=r["published_at"][:10],
                description=r["description"] or "",
            )
            for r in rows
        ]

    def save_doc_ref(self, article_id: str, ref: DocRef, status: str | None) -> None:
        with self._conn() as conn:
            # A revised story now about nothing to link drops the link its old text had (#177).
            conn.execute(
                "UPDATE articles SET doc_ref = ?, doc_status = ?, "
                "document = CASE WHEN ? = 'skipped' THEN NULL ELSE document END WHERE id = ?",
                (ref.model_dump_json(), status, status, article_id),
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

    def document_failed(self, article_id: str) -> bool:
        """Count a failed lookup. After MAX_ATTEMPTS the story is left without a link, as
        "failed", and isn't looked up again (#180). True if it gave up."""
        with self._conn() as conn:
            conn.execute(
                "UPDATE articles SET doc_attempts = doc_attempts + 1, "
                "doc_status = CASE WHEN doc_attempts + 1 >= ? THEN 'failed' ELSE doc_status END "
                "WHERE id = ? AND (doc_status IS NULL OR doc_status = 'not_found')",
                (MAX_ATTEMPTS, article_id),
            )
            row = conn.execute(
                "SELECT doc_status FROM articles WHERE id = ?", (article_id,)
            ).fetchone()
        return row is not None and row["doc_status"] == "failed"

    # --- balance tags and counts (tagger.py, balance.py) -------------------------------------

    def untagged(self, since: datetime, limit: int) -> list[tuple[RawArticle, str, str | None]]:
        """Articles the classifier judged since a date that the tagger hasn't tagged yet,
        and hasn't failed MAX_ATTEMPTS times, newest first, with their status and category."""
        with self._conn() as conn:
            rows = conn.execute(
                f"SELECT * FROM articles WHERE {_JUDGED} AND tagged_by IS NULL "  # noqa: S608
                f"AND {NOT_PAUSED} AND tag_attempts < ? AND published_at >= ? "
                "ORDER BY published_at DESC LIMIT ?",
                (MAX_ATTEMPTS, since.isoformat(), limit),
            ).fetchall()
        return [
            (
                RawArticle(
                    id=r["id"],
                    source_id=r["source_id"],
                    url=r["url"],
                    title=r["original_title"],
                    description=r["description"],
                    published_at=datetime.fromisoformat(r["published_at"]),
                ),
                r["status"],
                r["category"],
            )
            for r in rows
        ]

    def tag_failed(self, article_id: str) -> None:
        """Count a failed tagger call; after MAX_ATTEMPTS the article isn't tagged (#163)."""
        with self._conn() as conn:
            conn.execute(
                "UPDATE articles SET tag_attempts = tag_attempts + 1 WHERE id = ?", (article_id,)
            )

    def save_tags(
        self, article_id: str, tags: Tags, tagged_by: str, story_format: str | None = None
    ) -> None:
        """Save the tagger's tags, and a published story's format (public)."""
        with self._conn() as conn:
            conn.execute(
                "UPDATE articles SET decided_by = ?, advances = ?, body = ?, tag_topics = ?, "
                # Only published stories have a format; the app sorts by it.
                "format = CASE WHEN status = 'included' THEN ? END, tagged_by = ? WHERE id = ?",
                (
                    tags.decided_by,
                    tags.advances,
                    tags.body,
                    json.dumps(tags.topics),
                    story_format,
                    tagged_by,
                    article_id,
                ),
            )

    def _leads_since(self, since: datetime, columns: str) -> list[sqlite3.Row]:
        """Columns of the Decisions and Good News stories published since a date, as the feed
        shows them: one per story, its lead version among those since then (#166)."""
        with self._conn() as conn:
            return conn.execute(
                "WITH recent AS (SELECT * FROM articles WHERE "  # noqa: S608
                f"category IN ('decisions', 'good_news') AND {NOT_RESULTS} AND published_at >= ?) "
                f"SELECT {columns} FROM ({_ranked('recent')}) WHERE rank = 1",
                (since.isoformat(), *PRIMARY_SOURCE_IDS),
            ).fetchall()

    def balance_rows(self, since: datetime) -> list[dict[str, Any]]:
        """Decisions and Good News stories published since a date (one per story: its lead
        version), with that version's hidden balance tags (None until tagged) and its source's
        local scope (None if national)."""
        return [
            {
                "category": r["category"],
                "decided_by": r["decided_by"],
                "advances": r["advances"],
                "body": r["body"],
                "regions": json.loads(r["regions"] or "[]"),
                "scope": _scope_of(r["source_id"]),
                "tagged": r["tagged_by"] is not None,
            }
            for r in self._leads_since(since, f"{_TAG_COLUMNS}, regions")
        ]

    def tagged_stories(self, since: datetime) -> list[dict[str, Any]]:
        """The tagged stories `balance_rows` counts, each with what the tagger read (the
        source's own headline and summary) and the tags it gave: for the editor to check a
        sample against the tagging policy (#90). Private, like the tags."""
        return [
            {
                "id": r["id"],
                "source_id": r["source_id"],
                "published_at": r["published_at"],
                "category": r["category"],
                "title": r["original_title"],
                "description": r["description"] or "",
                "decided_by": r["decided_by"],
                "advances": r["advances"],
                "body": r["body"],
            }
            for r in self._leads_since(
                since, f"{_TAG_COLUMNS}, id, published_at, original_title, description"
            )
            if r["tagged_by"] is not None
        ]

    def topic_rows(self, since: datetime) -> list[tuple[bool, list[str]] | None]:
        """(included, tagger topics) for every article the classifier judged since a date, or
        None for one not tagged yet. Articles rejected by the free rules or the local screen
        never reach the classifier and are left out, and so are paused sources' (#389)."""
        with self._conn() as conn:
            rows = conn.execute(
                f"SELECT status, tag_topics, tagged_by FROM articles WHERE {_JUDGED} "  # noqa: S608
                f"AND {NOT_PAUSED} AND published_at >= ?",
                (since.isoformat(),),
            ).fetchall()
        return [
            (r["status"] == "included", json.loads(r["tag_topics"] or "[]"))
            if r["tagged_by"] is not None
            else None
            for r in rows
        ]

    # --- whether ingest is still running (the API's /health) -----------------------------------

    def last_fetch(self) -> datetime | None:
        """When any source last answered a poll, or None if none ever has."""
        with self._conn() as conn:
            row = conn.execute("SELECT max(last_ok) AS at FROM source_health").fetchone()
        return datetime.fromisoformat(row["at"]) if row["at"] else None

    def newest_listed(self, now: datetime) -> datetime | None:
        """The listed time of the newest story (newest_story), or None if there is none."""
        newest = self.newest_story(now)
        return datetime.fromisoformat(newest["listed_at"]) if newest else None

    def newest_story(self, now: datetime) -> dict[str, str] | None:
        """The newest story in any section's feed, final scores aside (playoff ones too: they
        skip the classifier, so they'd hide a stall): its listed_at, source_id and published_at,
        or None if there is none. A story dated after `now` doesn't count: it would hide a stall
        until then. One short index walk per section (idx_listed), so it's cheap to poll."""
        sql = (
            "SELECT listed_at, source_id, published_at "  # noqa: S608
            f"FROM articles WHERE {VISIBLE} AND category = ? "
            f"AND listed_at <= ? AND {NOT_SCORES} ORDER BY listed_at DESC LIMIT 1"
        )
        with self._conn() as conn:
            found = [
                dict(row)
                for category in FEED_CATEGORIES
                if (row := conn.execute(sql, (category, now.isoformat())).fetchone())
            ]
        return max(found, key=lambda story: story["listed_at"], default=None)

    def stats(self) -> dict[str, int]:
        with self._conn() as conn:
            rows = conn.execute("SELECT status, count(*) n FROM articles GROUP BY status")
            return {r["status"]: r["n"] for r in rows}


def _checked_tags(column: str, values: list[str]) -> list[str]:
    """The editor's topics or regions, refused rather than quietly dropped when one isn't in the
    vocabulary (interests.py), and at most as many as the classifier may give."""
    if column == "topics":
        bad = [v for v in values if v not in get_args(Topic)]
    else:
        values = [v.strip().lower() for v in values]
        bad = [v for v in values if not REGION.fullmatch(v)]
    if bad:
        raise ValueError(f"not {'a topic' if column == 'topics' else 'a region'}: {', '.join(bad)}")
    unique = list(dict.fromkeys(values))
    if len(unique) > MAX_TAGS:
        raise ValueError(f"at most {MAX_TAGS} {column}")
    return unique


def _public(row: sqlite3.Row | dict[str, Any]) -> dict[str, Any]:
    d = dict(row)
    d.pop("story", None)
    for column in TAG_COLUMNS:
        d[column] = json.loads(d[column] or "[]")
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


def _norm(text: str | None) -> str:
    return _WS.sub(" ", text or "").strip().lower()


def week_start(when: datetime) -> date:
    """The Monday (UTC) that starts the week `when` falls in."""
    day = when.astimezone(UTC).date() if when.tzinfo else when.date()
    return day - timedelta(days=day.weekday())


def _month_start(now: datetime, back: int) -> str:
    """The first day of the month `back` months before `now`'s, as "2026-10-01"."""
    index = now.year * 12 + now.month - 1 - back
    return f"{index // 12:04d}-{index % 12 + 1:02d}-01"
