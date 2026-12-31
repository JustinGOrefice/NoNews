"""Stand-in news outlets, for a test that only needs "a national outlet" or two. Real ones come
and go from the source list, and pausing one mustn't break tests that aren't about it (#389).
conftest.py lists them for every test. The recorded ingest's outlet is one of them too
(example-news, with a made-up feed, #440); the app's tests use real ones."""

from dataclasses import replace

import pytest

from nonews import store
from nonews.sources import ALL_SOURCES_BY_ID, SOURCES_BY_ID, Source


def _outlet(name: str, host: str, outlet: str | None = None) -> Source:
    return Source(
        id=name.lower().replace(" ", "-"),
        name=name,
        feed_url=f"https://{host}.example.org/rss.xml",
        homepage=f"https://{host}.example.org",
        kind="public_broadcaster",
        leaning_category="decisions",
        outlet=outlet,
    )


STAND_INS = (
    _outlet("Example News", "news", "Example"),
    _outlet("Example Health", "health", "Example"),  # a second feed of the same outlet
    _outlet("Example Herald", "herald"),  # another outlet
    _outlet("Example Journal", "journal"),  # and a third
)

# Another country's news feeds, shown only to its readers (#218). None is on the list while every
# country's public broadcaster is paused (#404), so tests of how they're treated use these.
COUNTRY_FEEDS = (
    replace(_outlet("Example Canada", "canada"), scope="ca"),
    replace(_outlet("Example Australia", "australia"), scope="au"),
)


def register() -> None:
    for source in STAND_INS:
        SOURCES_BY_ID[source.id] = ALL_SOURCES_BY_ID[source.id] = source


def list_country_feeds(monkeypatch: pytest.MonkeyPatch) -> None:
    """List COUNTRY_FEEDS for one test, as if they had been on the list when store.py was
    imported: it works out then which sources are local, and which are another country's feeds."""
    for source in COUNTRY_FEEDS:
        monkeypatch.setitem(SOURCES_BY_ID, source.id, source)
        monkeypatch.setitem(ALL_SOURCES_BY_ID, source.id, source)
    added = tuple(s.id for s in COUNTRY_FEEDS)
    abroad = (*store.ABROAD_SOURCE_IDS, *added)
    not_abroad = f"source_id NOT IN ({', '.join(repr(i) for i in abroad)})"
    for query in ("DUPLICATE", "DUPLICATE_ANY_AGE"):
        monkeypatch.setattr(
            store, query, getattr(store, query).replace(store._NOT_ABROAD, not_abroad)
        )
    monkeypatch.setattr(store, "_NOT_ABROAD", not_abroad)
    monkeypatch.setattr(store, "ABROAD_SOURCE_IDS", abroad)
    monkeypatch.setattr(
        store,
        "DUPLICATE_ABROAD",
        {i: store._duplicate_abroad(SOURCES_BY_ID[i].scope) for i in abroad},
    )
    monkeypatch.setattr(store, "LOCAL_SOURCE_IDS", (*store.LOCAL_SOURCE_IDS, *added))
