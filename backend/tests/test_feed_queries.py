"""The feed and story queries rank only the stories a request needs (#107) and page on time and
id (#113). Here they are checked against the plain way of doing it, a ranking of every story,
on made-up archives full of the awkward cases: shared timestamps, stories whose versions
straddle a window, retracted and weak versions, local sources."""

import random
import re
import sqlite3
from contextlib import closing
from datetime import timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from nonews import store as store_module
from nonews.api import create_app
from nonews.sources import SOURCES_BY_ID
from nonews.store import (
    BAR,
    DUPLICATE,
    DUPLICATE_ANY_AGE,
    PRIMARY_SOURCE_IDS,
    STORIES,
    Store,
    _page,
    _scope_filter,
    _their,
    cursor_after,
)
from tests.conftest import NOW
from tests.test_merge import add

EVERYTHING = 10**6


def _source(**want):
    return next(
        s.id for s in SOURCES_BY_ID.values() if all(getattr(s, k) == v for k, v in want.items())
    )


SOURCE_IDS = [
    PRIMARY_SOURCE_IDS[0],
    "npr-politics",
    "pbs-newshour-politics",
    _source(scope="us-oh"),  # Ohio's laws: for readers in Ohio and its cities
    _source(scope="us-oh-columbus"),
    _source(scope="us-wa"),
    next(s.id for s in SOURCES_BY_ID.values() if s.league),  # final scores: never in the feed
]
REGIONS = [None, "us-oh", "us-oh-columbus"]
CATEGORIES = ["decisions", "good_news"]
# Few distinct times, most of them midnights, so many articles share one.
TIMES = sorted(
    {(NOW + timedelta(days=d)).isoformat() for d in range(-7, 1)}
    | {(NOW + timedelta(days=-3, hours=h)).isoformat() for h in (5, 9)}
)


def make_archive(store, seed, size=150):
    """An archive of `size` articles, grouped into stories at random."""
    rng = random.Random(seed)  # noqa: S311 - test data
    stories: list[tuple[str, str]] = []  # (story id, category)
    rows = []
    for n in range(size):
        aid = f"{rng.randrange(16**8):08x}{n:04x}"  # ids in no order of time
        category = rng.choice(CATEGORIES)
        story = None
        kind = rng.random()
        if kind < 0.35 and stories:  # another version of a story, usually in its section
            story, its_category = rng.choice(stories)
            category = its_category if rng.random() < 0.9 else category
        elif kind < 0.7:  # the first version of a new story
            story = aid
            stories.append((aid, category))
        at = rng.choice(TIMES)
        # Some are listed later than their date: local decisions NoNews got late (#168).
        listed = rng.choice([t for t in TIMES if t >= at]) if rng.random() < 0.2 else at
        rows.append(
            (
                aid,
                rng.choice(SOURCE_IDS),
                f"https://example.org/{aid}",
                f"Title {aid}",
                at,
                rng.choices(["included", "rejected", "pending"], [8, 1, 1])[0],
                category,
                f"Headline {aid}",
                rng.choice([2, 3, 3, 4, 5]),
                rng.choice([1, 1, 2, 3]),
                story,
                at if rng.random() < 0.08 else None,
                listed,
            )
        )
    with store._conn() as conn:
        conn.executemany(
            "INSERT INTO articles (id, source_id, url, original_title, description, "
            "published_at, fetched_at, status, category, headline, summary, why_it_matters, "
            "substance, sensationalism, topics, story_id, retracted_at, listed_at) "
            "VALUES (?1, ?2, ?3, ?4, '', ?5, ?5, ?6, ?7, ?8, 's', 'w', ?9, ?10, '[]', ?11, ?12, "
            "?13)",
            rows,
        )


def full_ranking(store, category, *, limit, since=None, before=None, region=None):  # noqa: PLR0913
    """The feed's lead ids the plain way: rank every visible story of the section, then cut."""
    scope, scope_params = _scope_filter(region)
    sql = f"SELECT id FROM ({STORIES} AND category = ?) WHERE rank = 1 AND {scope}"  # noqa: S608
    params = [*PRIMARY_SOURCE_IDS, category, *scope_params]
    if since:
        sql += " AND listed_at >= ?"
        params.append(since)
    when, _, last_id = (before or "").partition("|")
    if last_id:
        sql += " AND (listed_at < ? OR (listed_at = ? AND id < ?))"
        params += [when, when, last_id]
    elif when:
        sql += " AND listed_at < ?"
        params.append(when)
    with store._conn() as conn:
        rows = conn.execute(sql + " ORDER BY listed_at DESC, id DESC LIMIT ?", [*params, limit])
        return [r[0] for r in rows]


def versions(store, article_id, min_rank=1):
    """The ids of the visible versions of an article's story, oldest first, the plain way:
    every story ranked. min_rank=2 leaves out the story's lead, as the feed's "also" does."""
    with store._conn() as conn:
        rows = conn.execute(
            f"SELECT id FROM ({STORIES}) WHERE story = "  # noqa: S608
            "(SELECT coalesce(story_id, id) FROM articles WHERE id = ?) AND rank >= ? "
            "ORDER BY published_at, id",
            [*PRIMARY_SOURCE_IDS, article_id, min_rank],
        )
        return [r[0] for r in rows]


def windows(store, rng, category, region):
    """`since` and `before` values worth asking with: none, bare times, and real cursors."""
    leads = store.feed(category, limit=EVERYTHING, region=region)
    cursors = [cursor_after(rng.choice(leads)) for _ in range(2)] if leads else []
    for since in (None, TIMES[2], TIMES[6]):
        for before in (None, TIMES[5], *cursors):
            yield since, before


@pytest.mark.parametrize("seed", range(4))
def test_the_feed_is_what_a_full_ranking_gives(store, seed):
    make_archive(store, seed)
    rng = random.Random(seed)  # noqa: S311 - test data
    for category in CATEGORIES:
        for region in REGIONS:
            for since, before in windows(store, rng, category, region):
                for limit in (1, 3, 30):
                    asked = {"limit": limit, "since": since, "before": before, "region": region}
                    got = store.feed(category, **asked)
                    assert [a["id"] for a in got] == full_ranking(store, category, **asked), asked
                    for lead in got:
                        assert [o["id"] for o in lead["also"]] == versions(store, lead["id"], 2)


def test_reaching_too_far_falls_back_to_the_full_ranking(store, monkeypatch):
    make_archive(store, seed=11)
    monkeypatch.setattr(store_module, "MAX_REACH", 3)  # a page of two already reaches 4
    for category in CATEGORIES:
        for limit in (2, 30):
            got = store.feed(category, limit=limit, region="us-oh")
            assert [a["id"] for a in got] == full_ranking(
                store, category, limit=limit, region="us-oh"
            )


@pytest.mark.parametrize("seed", range(4))
def test_pages_show_every_story_once_in_order(store, seed):
    make_archive(store, seed, size=400)
    for category in CATEGORIES:
        for region in REGIONS:
            everything = full_ranking(store, category, limit=EVERYTHING, region=region)
            assert len(everything) > 10
            for limit in (1, 4, 7):
                seen, before = [], None
                while True:
                    page = store.feed(category, limit=limit, before=before, region=region)
                    seen += [a["id"] for a in page]
                    if len(page) < limit:
                        break
                    before = cursor_after(page[-1])
                assert seen == everything


def test_a_story_page_lists_its_story_and_no_other(store):
    make_archive(store, seed=5)
    with store._conn() as conn:
        ids = [r[0] for r in conn.execute("SELECT id FROM articles WHERE status = 'included'")]
    for article_id in ids:
        page = store.get(article_id)
        others = [v for v in versions(store, article_id) if v != article_id]
        assert [o["id"] for o in page["also"]] == others


# --- paging on time and id (#113) -----------------------------------------------------------


def test_stories_sharing_a_time_are_not_skipped_between_pages(store):
    for n in range(5):  # a day's laws: all stamped the same midnight
        add(store, f"law{n}", "npr-politics", f"Law {n} takes effect")
    api = TestClient(create_app(store))
    seen, cursor = [], None
    for _ in range(3):
        params = {"limit": 2} | ({"before": cursor} if cursor else {})
        page = api.get("/v1/feed/decisions", params=params).json()
        seen += [i["id"] for i in page["items"]]
        cursor = page["next_cursor"]
    assert seen == ["law4", "law3", "law2", "law1", "law0"]
    assert cursor is None  # the last page wasn't full


def test_a_bare_time_still_means_before_it(store):
    add(store, "old", "npr-politics", "Senate passes farm bill", hours=-2)
    add(store, "new", "npr-politics", "Court upholds water rule")
    api = TestClient(create_app(store))
    page = api.get("/v1/feed/decisions", params={"before": NOW.isoformat()}).json()
    assert [i["id"] for i in page["items"]] == ["old"]


# --- the indexes these queries, and the duplicate check, rely on (#106, #107) ----------------


def plan(store, sql, params):
    with store._conn() as conn:
        return [row[3] for row in conn.execute("EXPLAIN QUERY PLAN " + sql, params)]


def test_the_duplicate_check_never_scans_the_table(store, raw_articles):
    for sql, params in [
        (DUPLICATE, ("x", "y", "2026-01-01", "2026-01-15")),
        (DUPLICATE_ANY_AGE, ("x", "y")),
    ]:
        steps = plan(store, sql, params)
        assert steps, steps
        assert not any(step.startswith("SCAN") for step in steps), steps
        assert any("idx_title_lower" in step for step in steps), steps
    # And it still matches a headline whatever its case.
    assert store.add_raw(raw_articles, NOW) == 2
    again = [type(a)(f"x{n}", a.source_id, a.url + "?x", a.title.upper(), "", NOW)
             for n, a in enumerate(raw_articles)]  # fmt: skip
    assert store.add_raw(again, NOW) == 0


def test_an_older_database_swaps_its_title_index(tmp_path):
    path = tmp_path / "old.db"
    Store(path)
    with (
        closing(sqlite3.connect(path)) as conn,
        conn,
    ):  # as created before the duplicate check had its index
        conn.execute("DROP INDEX idx_title_lower")
        conn.execute("CREATE INDEX idx_title ON articles (original_title)")
    Store(path)
    with closing(sqlite3.connect(path)) as conn, conn:
        names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'index'")}
    assert "idx_title_lower" in names
    assert "idx_title" not in names


def test_feed_queries_look_stories_up_and_never_scan_the_table(store):
    page = _page("decisions", "us-oh", None, None)
    newest = plan(
        store,
        f"SELECT listed_at FROM articles WHERE {page.near} ORDER BY listed_at DESC LIMIT ?",  # noqa: S608
        [*page.near_params, 10],
    )
    assert any("idx_listed" in step for step in newest), newest
    assert not any("TEMP B-TREE" in step for step in newest), newest  # read in index order
    their, params = _their(["a", "b"])
    lookups = plan(store, their + "SELECT count(*) FROM their", params)  # noqa: S608
    assert any("idx_story" in step for step in lookups), lookups
    assert any("sqlite_autoindex_articles_1" in step for step in lookups), lookups
    assert not any(step.startswith("SCAN articles") for step in lookups), lookups


def test_the_app_explains_the_same_bar():
    """ "Why is this here?" tells readers each section's bar from the app's own copy of it."""
    app = Path(__file__).parents[2] / "app" / "src" / "lib" / "api.ts"
    found = re.findall(r"(\w+): \{ minSubstance: (\d), maxSensationalism: (\d) \}", app.read_text())
    assert {section: (int(low), int(high)) for section, low, high in found} == BAR
