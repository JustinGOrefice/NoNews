"""Balance counts and silent-gap checks (roadmap item 9; Philosophy 2.1 and 2.3)."""

import sys
from collections import Counter
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from nonews import cli
from nonews.api import create_app
from nonews.balance import Split, format_report, level, report, topic_gaps
from nonews.classify import Verdict, _normalize, _verdict_schema
from nonews.fetch import RawArticle
from tests.conftest import NOW


def verdict(category="decisions", include=True, **tags):
    return Verdict(
        include=include,
        category=category if include else "none",
        reject_reason="none" if include else "trivial",
        neutral_headline="Headline",
        summary="Summary.",
        why_it_matters="Why.",
        substance=4,
        sensationalism=1,
        topics=tags.pop("topics", []),
        leagues=[],
        teams=[],
        regions=tags.pop("regions", ["us"]),
        **tags,
    )


def save(store, aid, v, *, days_ago=1, source_id="npr-politics"):
    published = NOW - timedelta(days=days_ago)
    store.add_raw([RawArticle(aid, source_id, f"https://x.org/{aid}", aid, "", published)], NOW)
    store.save_verdict(aid, v, "test", "test-model")


def test_the_model_must_fill_every_field_and_sees_no_defaults():
    schema = _verdict_schema()
    assert set(schema["required"]) == set(schema["properties"])
    for name in ("decided_by", "advances", "body"):
        assert "default" not in schema["properties"][name]
    assert schema["properties"]["advances"]["enum"] == ["left", "right", "neither"]


@pytest.mark.parametrize(
    ("category", "include", "expected"),
    [
        ("decisions", True, ("left", "right", "court")),
        ("good_news", True, ("left", "right", "other")),  # bodies only for Decisions
        ("sports", True, ("none", "neither", "other")),
        ("decisions", False, ("none", "neither", "other")),  # rejected: nothing counted
    ],
)
def test_tags_are_kept_only_where_they_are_counted(category, include, expected):
    v = _normalize(verdict(category, include, decided_by="left", advances="right", body="court"))
    assert (v.decided_by, v.advances, v.body) == expected


def test_tags_are_stored_but_never_public(store):
    save(store, "d1", verdict(decided_by="right", advances="right", body="legislature"))
    [row] = store.balance_rows(NOW - timedelta(days=30))
    assert row == {
        "category": "decisions",
        "decided_by": "right",
        "advances": "right",
        "body": "legislature",
        "regions": ["us"],
    }
    api = TestClient(create_app(store))
    for item in (
        api.get("/v1/feed/decisions").json()["items"][0],
        api.get("/v1/articles/d1").json(),
    ):
        assert not {"decided_by", "advances", "body"} & set(item)


def test_report_counts_sides_and_spread(store):
    save(
        store,
        "a",
        verdict(decided_by="left", advances="left", body="legislature", regions=["us-ca"]),
    )
    save(store, "b", verdict(decided_by="right", body="government", regions=["us"]))
    save(store, "c", verdict(decided_by="none", body="court", regions=["gb"]))
    save(store, "g", verdict("good_news", decided_by="none", advances="right", regions=["us"]))
    save(store, "old", verdict(decided_by="left"), days_ago=40)  # outside the window
    save(store, "s", verdict("sports", regions=[]))  # not counted
    r = report(store, NOW)
    assert r.stories == 4
    assert r.decided_by.counts == Counter(left=1, right=1, none=2)
    assert r.advances.counts == Counter(left=1, right=1, neither=2)
    assert r.decided_by.left_share == 0.5
    assert r.bodies == Counter(legislature=1, government=1, court=1)  # Decisions only
    assert r.levels == Counter({"state or province": 1, "national": 2})
    assert r.countries == Counter(us=3, gb=1)
    text = format_report(r)
    assert "Who decided: left 1, right 1 (50% left / 50% right); none 2" in text
    assert "reported only: fewer than 20" in text
    assert "countries: us 3, gb 1" in text


@pytest.mark.parametrize(
    ("left", "right", "status"),
    [
        (12, 8, "within 60/40"),  # exactly 60%
        (13, 7, "REVIEW"),  # 65%
        (5, 15, "REVIEW"),
        (10, 5, "reported only"),  # 67%, but fewer than 20 with a side
        (0, 0, "reported only"),
    ],
)
def test_split_triggers_a_review_only_past_60_40_with_enough_stories(left, right, status):
    s = Split(Counter(left=left, right=right, none=30))
    assert s.status.startswith(status)


@pytest.mark.parametrize(
    ("regions", "expected"),
    [
        (["us-oh"], "state or province"),
        (["us"], "national"),
        (["eu"], "international"),
        (["us", "gb"], "international"),
        ([], "not stated"),
    ],
)
def test_level(regions, expected):
    assert level(regions) == expected


def test_topic_gaps():
    judged = (
        [(True, ["health"])] * 6
        + [(False, ["health"])] * 4  # 40% rejected: like overall
        + [(True, ["immigration"])] * 1
        + [(False, ["immigration"])] * 9  # 90%: 25 points or more above overall
        + [(False, ["housing"])] * 3  # none published
        + [(True, [])] * 20
    )
    overall = sum(not inc for inc, _ in judged) / len(judged)
    gaps = topic_gaps(judged, overall)
    assert [(g.topic, g.judged, g.included) for g in gaps] == [
        ("housing", 3, 0),
        ("immigration", 10, 1),
    ]
    assert gaps[0].reason.startswith("no published stories")
    assert gaps[1].reason.startswith("rejected")


def test_silent_gaps_count_only_classifier_verdicts(store):
    save(store, "i1", verdict(topics=["courts"]))
    save(store, "r1", verdict(include=False, topics=["courts"]))
    store.add_raw([RawArticle("p1", "npr-politics", "https://x.org/p1", "p1", "", NOW)], NOW)
    store.reject_without_llm("p1", "trivial")  # free rules: no topics, left out
    assert sorted(store.topic_rows(NOW - timedelta(days=30))) == [
        (False, ["courts"]),
        (True, ["courts"]),
    ]
    text = format_report(report(store, NOW))
    assert "Silent gaps (overall reject rate 50%)" in text
    assert "  none" in text


def test_empty_report(store):
    text = format_report(report(store, NOW))
    assert "no sided stories" in text
    assert "Silent gaps: no classified articles in the window" in text


def test_balance_command(store, monkeypatch, capsys):
    now = datetime.now(UTC)
    store.add_raw([RawArticle("d1", "npr-politics", "https://x.org/d1", "d1", "", now)], now)
    store.save_verdict("d1", verdict(decided_by="left"), "test", "m")
    monkeypatch.setattr(sys, "argv", ["nonews", "--db", store.path, "balance", "--days", "7"])
    cli.main()
    out = capsys.readouterr().out
    assert "1 published Decisions and Good News stories" in out
    assert "Who decided: left 1, right 0 (100% left / 0% right)" in out
