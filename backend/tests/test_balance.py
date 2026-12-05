"""Balance counts and silent-gap checks (roadmap item 9; Philosophy 2.1 and 2.3)."""

import sys
from collections import Counter
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from nonews import cli
from nonews.api import create_app
from nonews.balance import Split, format_report, level, report, topic_gaps
from nonews.classify import Verdict
from nonews.fetch import RawArticle
from nonews.tagger import Tags
from tests.conftest import NOW


def verdict(category="decisions", include=True, regions=("us",), topics=()):
    return Verdict(
        include=include,
        category=category if include else "none",
        reject_reason="none" if include else "trivial",
        neutral_headline="Headline",
        summary="Summary.",
        why_it_matters="Why.",
        substance=4,
        sensationalism=1,
        topics=list(topics),
        leagues=[],
        teams=[],
        regions=list(regions),
    )


def save(  # noqa: PLR0913
    store, aid, v, *, days_ago=1, tagged=True, story_format=None, source="npr-politics", **tags
):
    """Store an article, its verdict and (unless tagged=False) the tagger's tags."""
    published = NOW - timedelta(days=days_ago)
    store.add_raw([RawArticle(aid, source, f"https://x.org/{aid}", aid, "", published)], NOW)
    store.save_verdict(aid, v, "test", "test-model")
    if tagged:
        store.save_tags(aid, Tags(**{**NO_SIDE, **tags}), "tag-model", story_format)


NO_SIDE = {"topics": [], "decided_by": "none", "advances": "neither", "body": "other"}


def test_tags_are_stored_but_never_public(store):
    save(store, "d1", verdict(), decided_by="right", advances="right", body="legislature")
    [row] = store.balance_rows(NOW - timedelta(days=30))
    assert row == {
        "category": "decisions",
        "decided_by": "right",
        "advances": "right",
        "body": "legislature",
        "regions": ["us"],
        "scope": None,
        "tagged": True,
    }
    api = TestClient(create_app(store))
    for item in (
        api.get("/v1/feed/decisions").json()["items"][0],
        api.get("/v1/articles/d1").json(),
    ):
        assert not {"decided_by", "advances", "body", "tag_topics", "tagged_by"} & set(item)


def test_a_new_verdict_clears_the_tags(store):
    save(store, "d1", verdict(), decided_by="left")
    store.save_verdict("d1", verdict(), "test2", "test-model")
    [row] = store.balance_rows(NOW - timedelta(days=30))
    assert (row["tagged"], row["decided_by"]) == (False, None)
    assert [a.id for a, _, _ in store.untagged(NOW - timedelta(days=30), 10)] == ["d1"]


def test_report_counts_sides_and_spread(store):
    save(
        store,
        "a",
        verdict(regions=["us-ca"]),
        decided_by="left",
        advances="left",
        body="legislature",
    )
    save(store, "b", verdict(), decided_by="right", body="government")
    save(store, "c", verdict(regions=["gb"]), body="court")
    save(store, "g", verdict("good_news"), advances="right")
    save(store, "old", verdict(), days_ago=40, decided_by="left")  # outside the window
    save(store, "s", verdict("sports", regions=[]))  # not counted
    save(store, "u", verdict(regions=["fr"]), tagged=False)  # waiting for the tagger
    save(store, "n", verdict(), decided_by="left", advances="left", body="legislature")
    r = report(store, NOW)
    assert (r.stories, r.untagged) == (6, 1)
    # The state law ("a") is reported apart and left out of the reviewed split.
    assert r.decided_by.counts == Counter(left=1, right=1, none=2)
    assert r.advances.counts == Counter(left=1, right=1, neither=2)
    assert r.decided_by.left_share == 0.5
    [(decided, advanced)] = r.local.values()
    assert list(r.local) == ["state or province"]
    assert (decided.counts, advanced.counts) == (Counter(left=1), Counter(left=1))
    assert r.bodies == Counter(legislature=2, government=1, court=1)  # Decisions only
    # Where a decision applies comes from the classifier, so untagged stories count there.
    assert r.levels == Counter({"state or province": 1, "national": 4})
    assert r.countries == Counter(us=4, gb=1, fr=1)
    text = format_report(r)
    assert "6 published Decisions and Good News stories (1 not tagged yet" in text
    assert "  Who decided: left 1, right 1 (50% left / 50% right); none 2" in text
    assert "reported only: fewer than 20" in text
    assert "  state or province: who decided left 1, right 0 (100% left / 0% right)" in text
    assert "countries: us 4, gb 1, fr 1" in text


def test_local_councils_are_reported_but_never_reviewed(store):
    """A city split past 60/40 is not a review: it follows which party runs the city (#91)."""
    for i in range(25):
        save(
            store,
            f"c{i}",
            verdict(),  # the classifier says "us"; the source says it is a city council
            source="seattle-council",
            decided_by="left",
            body="legislature",
        )
    save(store, "o", verdict(), source="oh-legislature", decided_by="right", body="legislature")
    r = report(store, NOW)
    assert r.decided_by.counts == Counter()
    assert r.local["city"][0].counts == Counter(left=25)
    assert r.local["state or province"][0].counts == Counter(right=1)
    assert r.levels == Counter({"city": 25, "state or province": 1})
    text = format_report(r)
    assert "REVIEW" not in text
    assert "Local stories (reported only" in text
    assert "  city: who decided left 25, right 0 (100% left / 0% right); no others" in text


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


@pytest.mark.parametrize(
    ("scope", "expected"),
    [("us-wa-seattle", "city"), ("us-oh", "state or province"), (None, "national")],
)
def test_level_from_a_local_source(scope, expected):
    assert level(["us"], scope) == expected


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


def test_silent_gaps_use_the_taggers_topics_on_classifier_verdicts(store):
    save(store, "i1", verdict(topics=["economy"]), topics=["courts"])  # the tagger's topics
    save(store, "r1", verdict(include=False), topics=["courts"])
    save(store, "r2", verdict(include=False), tagged=False)  # waiting: left out
    store.add_raw([RawArticle("p1", "npr-politics", "https://x.org/p1", "p1", "", NOW)], NOW)
    store.reject_without_llm("p1", "trivial")  # free rules: never judged, left out
    rows = store.topic_rows(NOW - timedelta(days=30))
    assert sorted(rows, key=str) == [(False, ["courts"]), (True, ["courts"]), None]
    text = format_report(report(store, NOW))
    assert "Silent gaps (overall reject rate 50%; 1 not tagged yet, left out)" in text
    assert "  none" in text


def test_empty_report(store):
    text = format_report(report(store, NOW))
    assert "no sided stories" in text
    assert "Silent gaps: no tagged articles in the window" in text


def test_balance_command(store, monkeypatch, capsys):
    now = datetime.now(UTC)
    store.add_raw([RawArticle("d1", "npr-politics", "https://x.org/d1", "d1", "", now)], now)
    store.save_verdict("d1", verdict(), "test", "m")
    store.save_tags("d1", Tags(**{**NO_SIDE, "decided_by": "left"}), "m")
    monkeypatch.setattr(sys, "argv", ["nonews", "--db", store.path, "balance", "--days", "7"])
    cli.main()
    out = capsys.readouterr().out
    assert "1 published Decisions and Good News stories" in out
    assert "  Who decided: left 1, right 0 (100% left / 0% right)" in out
