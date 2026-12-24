"""Merging coverage of the same event: candidate search, the matcher, and the merged feed."""

import json
from datetime import timedelta
from types import SimpleNamespace
from urllib.parse import urlsplit

import anthropic
import httpx
import pytest
from fastapi.testclient import TestClient

from nonews import merge, pipeline
from nonews.api import create_app
from nonews.classify import Verdict
from nonews.fetch import RawArticle
from nonews.merge import ClaudeMatcher, group_stories
from nonews.sources import ALL_SOURCES_BY_ID, SOURCES_BY_ID, STATE_SOURCES
from nonews.store import MAX_ATTEMPTS
from tests.conftest import NOW

HEARING = "Senate committee questions chip maker chief over smuggled AI chips to China"


def add(store, aid, source_id, title, hours=0, category="decisions", substance=4, desc=""):  # noqa: PLR0913, PLR0917
    """Store an article and an included verdict for it."""
    published = NOW + timedelta(hours=hours)
    article = RawArticle(aid, source_id, f"https://example.org/{aid}", title, desc, published)
    store.add_raw([article], published)
    verdict = Verdict(
        include=True,
        category=category,
        reject_reason="none",
        neutral_headline=title,
        summary=desc or title,
        why_it_matters="It matters.",
        substance=substance,
        sensationalism=1,
        topics=[],
        leagues=[],
        teams=[],
        regions=[],
    )
    store.save_verdict(aid, verdict, "test", "test-model")


class FakeMatcher:
    def __init__(self, answer=0, error=None):
        self.answer, self.error, self.calls = answer, error, []

    def same_event(self, item, candidates):
        self.calls.append((item.id, [c.id for c in candidates]))
        if self.error:
            raise self.error
        return self.answer


def stories(store):
    return {
        i.id: i.story_id for i in store.included_between(NOW - merge.WINDOW, NOW + merge.WINDOW)
    }


def test_first_version_starts_a_story_without_a_model_call(store):
    add(store, "a1", "example-news", HEARING)
    matcher = FakeMatcher()
    assert group_stories(store, matcher) == (0, 0)
    assert stories(store) == {"a1": "a1"}
    assert matcher.calls == []  # nothing to compare with


def test_matcher_confirms_a_candidate(store):
    add(store, "a1", "example-news", HEARING)
    add(
        store,
        "a2",
        "example-herald",
        "Chip maker chief tells Senate committee AI chips were smuggled",
        2,
    )
    add(store, "a3", "example-herald", "Congress passes farm bill", 3)
    merged, failed = group_stories(store, FakeMatcher(answer=0))
    assert (merged, failed) == (1, 0)
    assert stories(store) == {"a1": "a1", "a2": "a1", "a3": "a3"}


def test_matcher_can_say_none(store):
    add(store, "a1", "example-news", HEARING)
    add(
        store,
        "a2",
        "example-herald",
        "Chip maker's lawyer contradicts chief's Senate testimony",
        2,
    )
    group_stories(store, FakeMatcher(answer=None))
    assert stories(store) == {"a1": "a1", "a2": "a2"}


def test_failed_match_is_retried_next_run(store):
    add(store, "a1", "example-news", HEARING)
    add(
        store,
        "a2",
        "example-herald",
        "Chip maker chief tells Senate committee AI chips were smuggled",
        2,
    )
    assert group_stories(store, FakeMatcher(error=ValueError("bad answer"))) == (0, 1)
    assert stories(store)["a2"] is None
    assert group_stories(store, FakeMatcher(answer=0)) == (1, 0)
    assert stories(store)["a2"] == "a1"


def test_an_article_the_matcher_keeps_failing_becomes_its_own_story(store):
    """#163: a refused match call was repeated on every run with no end."""
    add(store, "a1", "example-news", HEARING)
    add(
        store,
        "a2",
        "example-herald",
        "Chip maker chief tells Senate committee AI chips were smuggled",
        2,
    )
    matcher = FakeMatcher(error=ValueError("match stopped with refusal"))
    for _ in range(MAX_ATTEMPTS - 1):
        assert group_stories(store, matcher) == (0, 1)
        assert stories(store)["a2"] is None
    assert group_stories(store, matcher) == (0, 1)
    assert stories(store)["a2"] == "a2"  # given up: its own story, as the feed showed it
    assert group_stories(store, matcher) == (0, 0)
    assert len(matcher.calls) == MAX_ATTEMPTS


def _api_error(cls, status):
    request = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
    return cls("no", response=httpx.Response(status, request=request), body=None)


@pytest.mark.parametrize(
    "error",
    [
        _api_error(anthropic.RateLimitError, 429),
        _api_error(anthropic.AuthenticationError, 401),
        _api_error(anthropic.InternalServerError, 500),
        _api_error(anthropic.APIStatusError, 529),
        anthropic.APIConnectionError(request=httpx.Request("POST", "https://api.anthropic.com")),
    ],
)
def test_a_rate_limit_account_error_or_outage_stops_grouping_without_counting(store, error):
    add(store, "a1", "example-news", HEARING)
    add(
        store,
        "a2",
        "example-herald",
        "Chip maker chief tells Senate committee AI chips were smuggled",
        2,
    )
    add(store, "a3", "example-herald", "Chip maker chief says AI chips were smuggled", 3)
    matcher = FakeMatcher(error=error)
    for _ in range(MAX_ATTEMPTS + 1):
        assert group_stories(store, matcher) == (0, 0)
    assert len(matcher.calls) == MAX_ATTEMPTS + 1  # one call a run: the rest wait
    assert stories(store)["a2"] is None  # still to be matched
    assert group_stories(store, FakeMatcher(answer=0)) == (2, 0)


def test_a_reclassified_article_is_matched_afresh(store):
    add(store, "a1", "example-news", HEARING)
    add(
        store,
        "a2",
        "example-herald",
        "Chip maker chief tells Senate committee AI chips were smuggled",
        2,
    )
    for _ in range(MAX_ATTEMPTS - 1):
        group_stories(store, FakeMatcher(error=ValueError("bad answer")))
    with store._conn() as conn:
        assert conn.execute("SELECT match_attempts FROM articles WHERE id = 'a2'").fetchone()[0]
    revised = RawArticle(
        "a2",
        "example-herald",
        "https://example.org/a2",
        "Chip maker chief admits smuggling",
        "",
        NOW + timedelta(hours=2),
    )
    store.apply_source_updates([revised], NOW + timedelta(hours=3))
    with store._conn() as conn:
        row = conn.execute("SELECT status, match_attempts FROM articles WHERE id = 'a2'").fetchone()
    assert tuple(row) == ("pending", 0)


def test_a_revised_first_version_can_leave_its_story(store):
    """The other versions keep a story of their own, so the revised article rejoins them only
    when the matcher says it's still the same event."""
    add(store, "a1", "example-news", HEARING)
    add(store, "a2", "example-herald", HEARING + " on Tuesday", 1)
    add(store, "a3", "example-herald", HEARING + " this week", 2)
    group_stories(store, FakeMatcher(answer=0))
    assert stories(store) == {"a1": "a1", "a2": "a1", "a3": "a1"}

    title = "Senate passes chip export bill"
    revised = RawArticle("a1", "example-news", "https://example.org/a1", title, "", NOW)
    assert store.apply_source_updates([revised], NOW + timedelta(hours=3)) == 1
    assert stories(store) == {"a2": "a2", "a3": "a2"}  # a1 waits to be reclassified
    add(store, "a1", "example-news", title)  # reclassified and published again
    group_stories(store, FakeMatcher(answer=None))  # now a different event
    assert stories(store) == {"a1": "a1", "a2": "a2", "a3": "a2"}


def test_candidates_stay_in_section_and_window(store):
    add(store, "a1", "example-news", HEARING)
    add(store, "s1", "espn", HEARING + " (sports desk)", 1, category="sports")
    add(store, "old", "example-herald", HEARING + " last week", hours=-24 * 5)
    group_stories(store, None)
    matcher = FakeMatcher()
    add(store, "a2", "example-herald", HEARING + " today", 2)
    group_stories(store, matcher)
    assert matcher.calls == [("a2", ["a1"])]


def test_without_a_matcher_only_near_identical_wording_merges(store):
    add(store, "a1", "example-news", HEARING)
    add(store, "a2", "example-herald", HEARING + " on Tuesday", 1)
    add(store, "a3", "example-herald", "Senate hearing on chips ends", 2)
    group_stories(store, None)
    assert stories(store) == {"a1": "a1", "a2": "a1", "a3": "a3"}


def test_feed_shows_each_story_once_led_by_the_primary_source(store):
    add(store, "a1", "example-news", HEARING, substance=5)
    add(store, "fr", "federal-register-significant", HEARING + " rule", 1, substance=3)
    add(store, "a3", "example-herald", HEARING + " again", 2, substance=4)
    add(store, "x", "example-news", "Congress passes farm bill", 3)
    group_stories(store, FakeMatcher(answer=0))
    api = TestClient(create_app(store))

    items = api.get("/v1/feed/decisions").json()["items"]
    assert [i["id"] for i in items] == ["x", "fr"]
    assert [o["id"] for o in items[1]["also"]] == ["a1", "a3"]
    assert items[1]["also"][0]["source"]["name"] == "Example News"
    assert items[0]["also"] == []

    one = api.get("/v1/articles/a1").json()
    assert [o["id"] for o in one["also"]] == ["fr", "a3"]


def test_each_version_names_its_outlet(store):
    """Two of one outlet's feeds aren't two outlets: the app counts by this (#382)."""
    add(store, "a1", "example-herald", HEARING, substance=5)
    add(store, "a2", "example-news", HEARING + " again", 1)
    add(store, "a3", "example-health", HEARING + " once more", 2)
    group_stories(store, FakeMatcher(answer=0))
    [story] = TestClient(create_app(store)).get("/v1/feed/decisions").json()["items"]
    assert story["source"]["outlet"] == "Example Herald"  # its only source: its name
    assert [(o["source"]["name"], o["source"]["outlet"]) for o in story["also"]] == [
        ("Example News", "Example"),
        ("Example Health", "Example"),
    ]


def test_sources_of_one_site_share_an_outlet():
    """So a feed added later from an outlet already listed can't be missed. Not the results:
    their leagues share a site, but a score never joins another version's story."""
    sites = {}
    for s in ALL_SOURCES_BY_ID.values():
        if s.kind != "results" and s not in STATE_SOURCES:  # Open States lists every legislature
            site = urlsplit(s.homepage).hostname.removeprefix("www.")
            sites.setdefault(site.replace("bbc.co.uk", "bbc.com"), []).append(s)
    assert {site: {s.outlet for s in found} for site, found in sites.items() if found[1:]} == {
        "npr.org": {"NPR"},
        "bbc.com": {"BBC"},
        "legislation.gov.au": {"Federal Register of Legislation"},
    }


def test_other_versions_must_meet_the_feed_bar(store):
    add(store, "a1", "example-news", HEARING, substance=5)
    add(store, "a2", "example-herald", HEARING + " again", 1, substance=2)
    group_stories(store, FakeMatcher(answer=0))
    items = TestClient(create_app(store)).get("/v1/feed/decisions").json()["items"]
    assert [(i["id"], i["also"]) for i in items] == [("a1", [])]


def test_pagination_cursor_follows_story_leads(store):
    titles = ["Senate passes farm bill", "Court upholds water rule", "Agency sets ozone limit"]
    for n, title in enumerate(titles):
        add(store, f"s{n}", "example-news", title, hours=n)
    group_stories(store, None)
    api = TestClient(create_app(store))
    first = api.get("/v1/feed/decisions", params={"limit": 2}).json()
    assert [i["id"] for i in first["items"]] == ["s2", "s1"]
    rest = api.get("/v1/feed/decisions", params={"before": first["next_cursor"]}).json()
    assert [i["id"] for i in rest["items"]] == ["s0"]


def test_ingest_merges_after_classifying(store, raw_articles, monkeypatch):
    from nonews.classify import Classifier
    from tests.fakes import FakeClient

    add(store, "earlier", "example-herald", "Council adopts the 2027 water budget", hours=-1)
    group_stories(store, None)
    monkeypatch.setattr(pipeline, "fetch_source", lambda source, now: raw_articles)
    report = pipeline.run_ingest(
        store,
        Classifier(FakeClient()),
        sources=(SOURCES_BY_ID["example-news"],),
        matcher=FakeMatcher(answer=0),
    )
    assert report.included == 1
    assert report.merged == 1


class FakeMessagesClient:
    def __init__(self, text, stop_reason="end_turn"):
        self.text, self.stop_reason, self.requests = text, stop_reason, []
        self.messages = SimpleNamespace(create=self._create)

    def _create(self, **kwargs):
        self.requests.append(kwargs)
        block = SimpleNamespace(type="text", text=self.text)
        return SimpleNamespace(stop_reason=self.stop_reason, content=[block])


def _items(store):
    add(store, "a1", "example-news", HEARING)
    add(store, "a2", "example-herald", HEARING + " today", 1)
    return {i.id: i for i in store.included_between(NOW - merge.WINDOW, NOW + merge.WINDOW)}


@pytest.mark.parametrize(("answer", "expected"), [(1, 0), (0, None), (7, None)])
def test_claude_matcher_reads_the_number(store, answer, expected):
    items = _items(store)
    client = FakeMessagesClient(json.dumps({"same_as": answer}))
    assert (
        ClaudeMatcher(client, "claude-haiku-5-5").same_event(items["a2"], [items["a1"]]) == expected
    )
    sent = json.loads(client.requests[0]["messages"][0]["content"])
    assert sent["candidates"]["1"]["source"] == "example-news"
    assert client.requests[0]["model"] == "claude-haiku-5-5"


@pytest.mark.parametrize(
    ("text", "stop"), [("not json", "end_turn"), ('{"same_as": 1}', "max_tokens")]
)
def test_claude_matcher_raises_on_unusable_answers(store, text, stop):
    items = _items(store)
    with pytest.raises(ValueError, match="match"):
        ClaudeMatcher(FakeMessagesClient(text, stop)).same_event(items["a2"], [items["a1"]])


def test_a_story_sent_back_for_reclassifying_isnt_grouped(store):
    """A fetch can take in a revision while another ingest is grouping stories (#110)."""
    add(store, "a1", "example-news", "Council adopts water budget")
    with store._conn() as conn:
        conn.execute("UPDATE articles SET status = 'pending', story_id = NULL WHERE id = 'a1'")
    store.set_story("a1", "a1")
    with store._conn() as conn:
        assert conn.execute("SELECT story_id FROM articles").fetchone()[0] is None
