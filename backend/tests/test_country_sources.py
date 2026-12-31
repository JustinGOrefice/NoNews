"""Another country's national news (#218, #222-#225): its feeds are shown only to readers in
that country, never go through the U.S. local-law screen, and never cost a national feed its
copy of a story. Every country's public broadcaster is paused (#389, #404), so these tests use
stand-in feeds (tests/outlets.py)."""

from datetime import timedelta

import anthropic
import pytest
from fastapi.testclient import TestClient

from nonews import pipeline
from nonews.api import create_app
from nonews.fetch import RawArticle, article_id
from nonews.sources import NATIONAL_LAW_SOURCES, PAUSED_SOURCES, SOURCES, SOURCES_BY_ID, us_local
from nonews.store import listed_at
from nonews.yields import group
from tests import outlets
from tests.conftest import NOW
from tests.test_merge import add
from tests.test_states import FakeScreen, api_error, law

COUNTRIES = {s.id: s.scope for s in outlets.COUNTRY_FEEDS}
CANADA = "example-canada"
LINK = "https://example.org/news/articles/c1?at_medium=RSS&at_campaign=rss"


@pytest.fixture(autouse=True)
def country_feeds(monkeypatch):
    outlets.list_country_feeds(monkeypatch)


def test_each_country_s_public_broadcaster_feed_is_paused():
    assert not [s.id for s in SOURCES if s.scope]
    paused = {s.id: s for s in PAUSED_SOURCES if s.scope}
    assert {i: s.scope for i, s in paused.items()} == {
        "bbc-news-uk": "gb",
        "rnz-politics": "nz",
        "rte-politics": "ie",
        "cbc-politics": "ca",
        "abc-au-politics": "au",
    }
    for source in (*paused.values(), *outlets.COUNTRY_FEEDS):
        assert source.kind == "public_broadcaster"
        assert source.feed_url.startswith("https://")
        assert not us_local(source.scope)


def test_us_local_tells_states_and_cities_from_countries():
    assert us_local("us-oh")
    assert us_local("us-wa-seattle")
    for scope in ("us", "gb", "ca", None):
        assert not us_local(scope)


def test_a_country_s_stories_reach_only_its_readers(store):
    add(store, "ca1", CANADA, "Parliament passes the renters' rights bill")
    add(store, "n1", "example-news", "Senate passes farm bill", hours=1)
    api = TestClient(create_app(store))

    def ids(**params):
        return [i["id"] for i in api.get("/v1/feed/decisions", params=params).json()["items"]]

    assert ids() == ["n1"]
    assert ids(region="us") == ["n1"]
    assert ids(region="au") == ["n1"]  # another country's readers don't get it
    assert ids(region="ca") == ["n1", "ca1"]
    assert api.get("/v1/articles/ca1").json()["source"]["scope"] == "ca"


def test_country_feeds_skip_the_local_law_screen(store):
    law(store, "oh1", "Ohio HB 96: Caps insulin copays")
    abroad = RawArticle("ca1", CANADA, "https://example.org/ca1", "MPs vote on X", "", NOW)
    store.add_raw([abroad], NOW)
    store.want({"ca"}, NOW)
    screen = FakeScreen(False)
    report = pipeline.IngestReport()
    remaining = pipeline._screen(store, store.pending(50, NOW), report, screen)
    assert [a.id for a in remaining] == ["ca1"]  # straight to the classifier
    assert screen.seen == ["oh1"]
    assert report.screened_out == 1


@pytest.mark.parametrize(
    ("screen", "screened_out"),
    [(FakeScreen(False), 1), (FakeScreen(error=api_error(anthropic.RateLimitError, 429)), 0)],
)
def test_another_country_s_acts_get_the_title_rules_but_not_the_u_s_screen(
    store, screen, screened_out
):
    """The screen's prompt is about a U.S. state's laws, and it failed every UK Act it was
    tried on. A screen that has stopped (no credit) doesn't hold them back either."""
    routine = "An Act to designate May as Heritage Month"
    acts = [
        RawArticle(f"{s.id}-{n}", s.id, f"https://example.org/{s.id}/{n}", title, "", NOW)
        for s in NATIONAL_LAW_SOURCES
        for n, title in enumerate((f"{s.id} Housing Act", routine))
    ]
    store.add_raw(acts, NOW)
    store.want({s.scope for s in NATIONAL_LAW_SOURCES}, NOW)
    law(store, "oh1", "Ohio HB 96: Caps insulin copays")
    report = pipeline.IngestReport()
    remaining = pipeline._screen(store, store.pending(50, NOW), report, screen)
    assert screen.seen == ["oh1"]
    assert sorted(a.id for a in remaining) == sorted(a.id for a in acts if a.title != routine)
    assert (report.prefiltered, report.screened_out) == (len(acts) // 2, screened_out)


def feed_item(source_id, title="Life expectancy at record high", url=LINK, at=NOW):
    scope = SOURCES_BY_ID[source_id].scope
    return RawArticle(article_id(url, scope), source_id, url, title, "", at)


def stored(store):
    with store._conn() as conn:
        return sorted(r[0] for r in conn.execute("SELECT source_id FROM articles"))


def test_the_national_copy_is_kept_whichever_feed_has_it_first(store):
    # The country's feed first: the national feed's copy (same link, same headline) is still
    # stored.
    assert store.add_raw([feed_item(CANADA)], NOW) == 1
    assert store.add_raw([feed_item("example-herald")], NOW) == 1
    assert stored(store) == [CANADA, "example-herald"]


def test_a_country_feed_s_copy_of_a_national_story_is_skipped(store):
    assert store.add_raw([feed_item("example-herald")], NOW) == 1
    assert store.add_raw([feed_item(CANADA)], NOW) == 0  # same link
    other = "https://example.org/news/articles/c2"
    assert store.add_raw([feed_item(CANADA, url=other)], NOW) == 0  # same headline
    assert stored(store) == ["example-herald"]
    # Its own stories go in, and only once.
    mine = feed_item(CANADA, "Councils get new housing powers", other)
    assert store.add_raw([mine, mine], NOW) == 1


def test_an_http_link_in_both_feeds_is_still_one_story(store):
    """#425: feed links move to HTTPS, but ids stay from the link as written (http://), so the
    country feed's copy must still find the national one."""
    from nonews.fetch import parse_feed

    feed = b"""<?xml version="1.0"?><rss version="2.0"><channel><title>t</title>
    <item><title>Life expectancy at record high</title>
      <link>http://example.org/news/articles/c9</link>
      <pubDate>Mon, 30 Nov 2026 10:00:00 GMT</pubDate></item>
    </channel></rss>"""
    [national] = parse_feed(SOURCES_BY_ID["example-herald"], feed, NOW)
    [abroad] = parse_feed(SOURCES_BY_ID[CANADA], feed, NOW)
    assert national.url == abroad.url == "https://example.org/news/articles/c9"
    assert store.add_raw([national], NOW) == 1
    other = RawArticle(abroad.id, CANADA, abroad.url, "Another headline", "", NOW)
    assert store.add_raw([other], NOW) == 0  # the same link, though the headline differs
    assert stored(store) == ["example-herald"]


def test_a_headline_elsewhere_never_costs_a_country_its_copy(store):
    """Two countries' feeds, or a country's and a U.S. state's records, have no readers in
    common, so the same headline in one is no duplicate in the other."""
    title = "Budget passes the Senate"
    urls = {s: f"https://example.org/{s}" for s in COUNTRIES}
    law(store, "oh1", title)
    for source_id, url in urls.items():
        assert store.add_raw([feed_item(source_id, title, url)], NOW) == 1, source_id
        # Its own feed repeating the headline at a new link is still one story.
        assert store.add_raw([feed_item(source_id, title, url + "-2")], NOW) == 0, source_id


def test_country_feed_ids_differ_only_for_scoped_feeds():
    assert article_id(LINK) == article_id(LINK, None)
    assert article_id(LINK, "ca") != article_id(LINK)


def test_a_country_feed_s_late_entry_isn_t_listed_as_new():
    old = feed_item(CANADA, at=NOW - timedelta(days=5))
    assert listed_at(old, NOW, last_poll=NOW - timedelta(hours=1)) == old.published_at


def test_yields_count_country_feeds_apart():
    assert group(CANADA) == "country"
    assert group("oh-legislature") == "state"
    assert group("example-news") == "national"
