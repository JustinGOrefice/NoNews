"""Readers' feedback: "this was useful", "not for me", and section length. Counted, never ranked."""

import sys

import pytest
from fastapi.testclient import TestClient

from nonews import api as api_module
from nonews import cli
from nonews.api import create_app
from nonews.classify import Verdict
from nonews.fetch import RawArticle
from tests.conftest import NOW
from tests.test_merge import add


def add_tagged(store, aid, topics, teams=()):
    """A Sports story with tags, like the classifier's."""
    store.add_raw(
        [RawArticle(aid, "example-news", f"https://example.org/{aid}", "Title", "", NOW)], NOW
    )
    verdict = Verdict(
        include=True,
        category="sports",
        reject_reason="none",
        neutral_headline="Celtics sign a guard",
        summary="Celtics sign a guard",
        why_it_matters="It matters.",
        substance=4,
        sensationalism=1,
        topics=list(topics),
        leagues=["nba"],
        teams=list(teams),
        regions=["us"],
    )
    store.save_verdict(aid, verdict, "test", "test-model")


@pytest.fixture
def client(store):
    add(store, "a1", "example-news", "Council adopts water budget")
    add_tagged(store, "s1", ["work"], ["Boston Celtics"])
    return TestClient(create_app(store))


def story(client, article="a1", **body):
    return client.post(f"/v1/articles/{article}/feedback", json=body)


def section(client, category="decisions", **body):
    return client.post(f"/v1/feed/{category}/feedback", json=body)


def rows(store):
    with store._conn() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM feedback ORDER BY id")]


def test_feedback_is_stored_without_reader_data(client, store):
    assert story(client, kind="useful").status_code == 201
    less = {"kind": "not_for_me", "reason": "see_less", "tag": "team:Boston Celtics"}
    assert story(client, "s1", **less).status_code == 201
    assert story(client, "s1", kind="not_for_me", reason="too_minor").status_code == 201
    assert section(client, "sports", amount="too_many").status_code == 201
    keys = ("kind", "category", "article_id", "reason", "tag")
    stored = [{k: r[k] for k in keys} for r in rows(store)]
    assert stored == [
        {"kind": "useful", "category": "decisions", "article_id": "a1", "reason": "", "tag": ""},
        {"kind": "not_for_me", "category": "sports", "article_id": "s1", "reason": "see_less",
         "tag": "team:Boston Celtics"},
        {"kind": "not_for_me", "category": "sports", "article_id": "s1", "reason": "too_minor",
         "tag": ""},
        {"kind": "section", "category": "sports", "article_id": None, "reason": "too_many",
         "tag": ""},
    ]  # fmt: skip
    assert set(rows(store)[0]) == {"id", "at", "kind", "category", "article_id", "reason", "tag"}


@pytest.mark.parametrize(
    ("article", "body", "status"),
    [
        ("nope", {"kind": "useful"}, 404),
        ("a1", {"kind": "love"}, 422),
        ("a1", {"kind": "useful", "reason": "too_minor"}, 422),
        ("a1", {"kind": "not_for_me"}, 422),
        ("a1", {"kind": "not_for_me", "reason": "boring"}, 422),
        ("a1", {"kind": "not_for_me", "reason": "see_less"}, 422),
        ("a1", {"kind": "not_for_me", "reason": "too_minor", "tag": "topic:work"}, 422),
        # The tag must be one of the story's own interests.
        ("a1", {"kind": "not_for_me", "reason": "see_less", "tag": "topic:work"}, 422),
        ("s1", {"kind": "not_for_me", "reason": "see_less", "tag": "topic:health"}, 422),
        ("s1", {"kind": "useful", "device": "abc"}, 422),
    ],
)
def test_bad_story_feedback_is_refused(client, store, article, body, status):
    assert story(client, article, **body).status_code == status
    assert rows(store) == []


@pytest.mark.parametrize(
    ("category", "body"),
    [("weather", {"amount": "about_right"}), ("sports", {"amount": "lots"}), ("sports", {})],
)
def test_bad_section_feedback_is_refused(client, store, category, body):
    assert section(client, category, **body).status_code == 422
    assert rows(store) == []


def test_story_tags_match_the_app(client, store):
    assert api_module.story_interests(store.get("s1")) == {
        "topic:work",
        "league:nba",
        "team:Boston Celtics",
    }


def test_feedback_is_rate_limited_per_address(client):
    for _ in range(api_module.FEEDBACK_PER_HOUR):
        assert story(client, kind="useful").status_code == 201
    assert story(client, kind="useful").status_code == 429
    assert section(client, amount="about_right").status_code == 429
    # Feedback has its own limit: reports still go through.
    assert client.post("/v1/articles/a1/reports", json={"reason": "slanted"}).status_code == 201


def test_feedback_has_a_ceiling_across_addresses(store, client, monkeypatch):
    """#424: many addresses (an IPv6 /48 is 65,536 /64s) mustn't inflate the editor's counts
    or fill the disk."""
    monkeypatch.setattr(api_module, "FEEDBACK_PER_HOUR_IN_ALL", 3)
    api = TestClient(create_app(store))
    answers = [
        story(TestClient(api.app, client=(f"2001:db8:{n}::1", 50000)), kind="useful").status_code
        for n in range(3)
    ]
    other = TestClient(api.app, client=("203.0.113.9", 50000))
    assert answers == [201, 201, 201]
    assert story(other, kind="useful").status_code == 429
    assert section(other, amount="about_right").status_code == 429
    assert len(rows(store)) == 3


def test_feedback_never_changes_the_feed(client):
    before = client.get("/v1/feed/sports").json()
    for _ in range(5):
        story(client, "s1", kind="not_for_me", reason="not_interesting")
    assert client.get("/v1/feed/sports").json() == before


def test_editor_summary(client, store, monkeypatch, capsys):
    story(client, kind="useful")
    story(client, kind="useful")
    story(client, "s1", kind="not_for_me", reason="see_less", tag="league:nba")
    story(client, "s1", kind="not_for_me", reason="not_interesting")
    section(client, "sports", amount="too_few")
    section(client, "sports", amount="about_right")

    s = store.feedback_summary(NOW)
    assert s["useful"] == {"decisions": 2}
    assert s["published"] == {"decisions": 1, "sports": 1}
    assert s["not_for_me"] == {"see_less": 1, "not_interesting": 1}
    assert s["see_less"] == {"league:nba": 1}
    assert s["sections"] == {"sports": {"too_few": 1, "about_right": 1}}
    assert [(t["article_id"], t["n"]) for t in s["top"]["useful"]] == [("a1", 2)]
    assert [(t["article_id"], t["n"]) for t in s["top"]["not_for_me"]] == [("s1", 2)]

    monkeypatch.setattr(sys, "argv", ["nonews", "--db", store.path, "feedback", "--days", "3"])
    cli.main()
    out = capsys.readouterr().out
    assert "Last 3 days" in out
    assert "decisions: 2 / " in out  # stories published depends on the real clock
    assert "league:nba: 1" in out
    assert "sports: 1 / 1 / 0" in out
    assert "2  a1 example-news: Council adopts water budget" in out
