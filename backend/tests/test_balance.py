"""Balance counts and silent-gap checks (roadmap item 9; Philosophy 2.1 and 2.3)."""

import sys
from collections import Counter
from datetime import UTC, datetime, timedelta
from functools import partial

import pytest
from fastapi.testclient import TestClient

from nonews import cli
from nonews.api import create_app
from nonews.balance import (
    Split,
    country_only,
    format_report,
    level,
    public,
    report,
    sample,
    topic_gaps,
    topic_rates,
)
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
    store,
    aid,
    v,
    *,
    now=NOW,
    days_ago=1,
    tagged=True,
    story_format=None,
    source="example-news",
    **tags,
):
    """Store an article, its verdict and (unless tagged=False) the tagger's tags."""
    published = now - timedelta(days=days_ago)
    store.add_raw([RawArticle(aid, source, f"https://x.org/{aid}", aid, "", published)], now)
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
    assert r.countries == Counter(us=3, gb=1, fr=1)  # decisions only: not "g"
    text = format_report(r)
    assert "6 published Decisions and Good News stories (1 not tagged yet" in text
    assert "  Who decided: left 1, right 1 (50% left / 50% right); none 2" in text
    assert "reported only: fewer than 20" in text
    assert "  state or province: who decided left 1, right 0 (100% left / 0% right)" in text
    assert "countries: us 3, gb 1, fr 1" in text


def test_a_story_counts_once_and_only_if_the_feed_shows_it(store):
    # #166: one ruling carried by three outlets is one story in the feed, so one count, by
    # the version the feed leads with (a primary source first).
    save(store, "npr", verdict(), decided_by="right")
    save(store, "pbs", verdict(), source="example-herald", decided_by="right")
    save(store, "fr", verdict(), source="federal-register-significant", decided_by="left")
    for other in ("npr", "pbs"):
        store.set_story(other, "fr")
    # Below the feed's bar: not shown, so not counted.
    thin = verdict().model_copy(update={"substance": 2})
    loud = verdict().model_copy(update={"sensationalism": 3, "category": "good_news"})
    save(store, "thin", thin, source="example-herald", decided_by="right")
    save(store, "loud", loud, source="example-herald", decided_by="right")
    r = report(store, NOW)
    assert r.stories == 1
    assert r.decided_by.counts == Counter(left=1)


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
    assert s.state == {"within 60/40": "within", "REVIEW": "review"}.get(status, "reported_only")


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
    store.add_raw([RawArticle("p1", "example-news", "https://x.org/p1", "p1", "", NOW)], NOW)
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
    store.add_raw([RawArticle("d1", "example-news", "https://x.org/d1", "d1", "", now)], now)
    store.save_verdict("d1", verdict(), "test", "m")
    store.save_tags("d1", Tags(**{**NO_SIDE, "decided_by": "left"}), "m")
    monkeypatch.setattr(sys, "argv", ["nonews", "--db", store.path, "balance", "--days", "7"])
    cli.main()
    out = capsys.readouterr().out
    assert "1 published Decisions and Good News stories" in out
    assert "  Who decided: left 1, right 0 (100% left / 0% right)" in out


def test_topic_rates_list_every_topic_by_name():
    judged = [(True, ["schools", "health"]), (False, ["health"]), (False, ["health", "health"])]
    rates = topic_rates(judged)
    assert [(t.topic, t.judged, t.included) for t in rates] == [("health", 3, 1), ("schools", 1, 1)]
    assert rates[0].reject_rate == pytest.approx(2 / 3)


def balanced_store(store, now=NOW):
    """Enough national stories with a side for a verdict, one city story, and topics. All are
    from the day before `now`: the API counts back from the real clock, so its tests pass that."""
    add = partial(save, store, now=now)
    for i in range(13):
        add(f"l{i}", verdict(), decided_by="left", advances="left", body="legislature")
    for i in range(7):
        add(f"r{i}", verdict(regions=["gb"]), decided_by="right", body="government")
    add("c", verdict(), source="seattle-council", decided_by="left", body="legislature")
    add("x1", verdict(include=False), topics=["public-safety"])
    add("x2", verdict(include=False), topics=["public-safety", "economy"])
    add("x3", verdict(), topics=["economy"])
    add("g", verdict("good_news", regions=["fr"]))


def test_public_counts_are_totals_and_rules_only(store):
    balanced_store(store)
    p = public(report(store, NOW))
    assert p["window_days"] == 30
    assert p["rules"] == {"min_sided": 20, "max_share": 0.6}
    assert (p["stories"], p["untagged"]) == (23, 0)
    decided = p["national"]["decided_by"]
    assert decided["counts"] == {"left": 13, "none": 2, "right": 7}
    assert (decided["sided"], decided["state"]) == (20, "review")  # 65% left
    assert decided["left_share"] == pytest.approx(0.65)
    advances = p["national"]["advances"]
    assert (advances["sided"], advances["state"]) == (13, "reported_only")
    # The city story is reported apart, never in the national split (#91).
    [city] = p["local"]
    assert city["level"] == "city"
    assert city["decided_by"]["counts"] == {"left": 1}
    # The spread counts decisions only: the Good News story in France is in none of it.
    assert p["spread"]["countries"] == {"us": 15, "gb": 7}
    assert p["spread"]["levels"] == {"national": 21, "city": 1}
    assert sum(p["spread"]["countries"].values()) == sum(p["spread"]["levels"].values())
    # Every topic, by name, with what the rate is out of; the gap flags stay with the editor.
    assert p["topics"] == {
        "overall_reject_rate": pytest.approx(2 / 25),
        "judged": 25,
        "items": [
            {"topic": "economy", "judged": 2, "published": 1},
            {"topic": "public-safety", "judged": 2, "published": 0},
        ],
    }
    assert "gaps" not in str(p)
    assert not {"l0", "r0", "c", "x1"} & set(str(p).replace("'", " ").split())


def test_balance_route_is_off_until_the_editor_turns_it_on(store, monkeypatch):
    balanced_store(store, datetime.now(UTC))
    monkeypatch.delenv("NONEWS_PUBLISH_BALANCE", raising=False)
    off = TestClient(create_app(store)).get("/v1/balance")
    assert off.status_code == 404
    assert "cache-control" not in off.headers  # nothing keeps the "not yet" once it's on

    monkeypatch.setenv("NONEWS_PUBLISH_BALANCE", "1")
    on = TestClient(create_app(store)).get("/v1/balance")
    assert on.status_code == 200
    assert on.headers["cache-control"] == "public, max-age=3600"
    assert on.json()["national"]["decided_by"]["state"] == "review"
    forced_off = TestClient(create_app(store, publish_balance=False))
    assert forced_off.get("/v1/balance").status_code == 404


def test_a_publish_balance_value_other_than_0_or_1_stops_the_api(store, monkeypatch):
    monkeypatch.setenv("NONEWS_PUBLISH_BALANCE", "true")
    with pytest.raises(ValueError, match="NONEWS_PUBLISH_BALANCE must be 0 or 1"):
        create_app(store)


def test_sample_gives_each_side_an_equal_share(store):
    for n in range(8):
        save(store, f"l{n}", verdict(), decided_by="left", advances="left")
    for n in range(3):
        save(store, f"r{n}", verdict(), advances="right", body="court")
    save(store, "b1", verdict(), decided_by="left", advances="right")
    save(store, "b2", verdict(), decided_by="both")  # passed with both sides' support
    save(store, "b3", verdict(), decided_by="both", advances="left")
    for n in range(5):
        save(store, f"n{n}", verdict("good_news"))
    save(store, "u1", verdict(), tagged=False)  # not tagged yet: nothing to check
    save(store, "o1", verdict(), days_ago=40, decided_by="right")  # before the window

    picked, total = sample(store, NOW, 14)
    assert total == 19
    assert {group: len(stories) for group, stories in picked.items()} == {
        "left": 4,  # a share each, and the places the smaller groups couldn't fill
        "right": 3,
        "both sides": 3,
        "no side": 4,
    }
    assert {s["id"][0] for s in picked["left"]} == {"l"}
    assert sorted(s["id"] for s in picked["both sides"]) == ["b1", "b2", "b3"]
    assert {s["id"][0] for s in picked["no side"]} == {"n"}
    assert sample(store, NOW, 14)[0] == picked  # the same stories each time
    everything, _ = sample(store, NOW, 500)
    assert sum(len(stories) for stories in everything.values()) == 19
    assert sample(store, NOW, 0)[0] == {group: [] for group in picked}


def test_sample_command_shows_what_the_tagger_read_and_its_tags(store, monkeypatch, capsys):
    now = datetime.now(UTC)
    title, summary = "Senate passes farm bill", "The vote was 60 to 40."
    store.add_raw([RawArticle("d1", "example-news", "https://x.org/d1", title, summary, now)], now)
    store.save_verdict("d1", verdict(), "test", "m")  # NoNews's rewrite: "h" and "s"
    tags = {**NO_SIDE, "decided_by": "right", "advances": "left", "body": "legislature"}
    store.save_tags("d1", Tags(**tags), "m")
    args = ["nonews", "--db", store.path, "balance", "--days", "7", "--sample", "30"]
    monkeypatch.setattr(sys, "argv", args)
    cli.main()
    out = capsys.readouterr().out
    assert "1 of 1 (0 left, 0 right, 1 both sides, 0 no side)" in out
    # Both files the tagger goes by are named: its rules and the owner's table of who governs.
    assert "backend/src/nonews/tagging_policy.md" in out
    assert "backend/src/nonews/who_governs.md" in out
    assert "Tagged both sides\n" in out
    assert "Tagged left\n" not in out  # empty groups aren't listed
    assert f"  d1  {now:%Y-%m-%d}  example-news  decisions" in out
    assert "    decided by right, advances left, body legislature" in out
    assert f"    headline: {title}" in out
    assert f"    summary: {summary}" in out
    assert "Who decided" not in out  # the sample replaces the counts


def test_a_country_only_source_stays_out_of_the_main_split_and_is_reviewed_on_its_own(store):
    """Canada's Acts are shown only to readers in Canada: they are counted with Canada, never
    in the split every reader's stories are reviewed by, and Canada's split gets the same
    60/40 review on its own (#218, owner decision 2026-12-10). A Canadian decision from a
    source everyone reads still counts in the main split."""
    for i in range(25):
        save(
            store,
            f"ca{i}",
            verdict(regions=["ca"]),
            source="ca-parliament",
            decided_by="left",
            advances="left",
            body="legislature",
        )
    save(store, "world", verdict(regions=["ca"]), decided_by="left", body="government")
    r = report(store, NOW)
    assert r.decided_by.counts == Counter(left=1)
    assert r.decided_by.state == "reported_only"
    assert list(r.other_countries) == ["ca"]
    decided, advanced = r.other_countries["ca"]
    assert decided.counts == Counter(left=25)
    assert advanced.counts == Counter(left=25)
    assert not r.local
    # The spread still counts them: 26 national decisions in Canada.
    assert r.levels == Counter({"national": 26})
    assert r.countries == Counter({"ca": 26})
    assert (decided.state, advanced.state) == ("review", "review")
    text = format_report(r)
    main, _, countries = text.partition("Other countries' own sources")
    assert "REVIEW" not in main  # the 25 Acts don't move the split everyone's stories get
    assert "each country reviewed past 60/40 on its own" in countries
    assert "ca: who decided left 25, right 0 (100% left / 0% right); no others" in countries
    assert countries.count("REVIEW: past 60/40. Check this country's own sources first") == 2
    [canada] = public(r)["other_countries"]
    assert canada["country"] == "ca"
    assert canada["decided_by"]["counts"] == {"left": 25}
    assert canada["decided_by"]["state"] == "review"
    assert public(r)["national"]["decided_by"]["counts"] == {"left": 1}
    assert public(r)["national"]["decided_by"]["state"] == "reported_only"


def test_each_country_is_reviewed_by_the_same_rules_as_the_main_split(store):
    """One country past 60/40 is flagged, one inside it is not, and one with fewer than 20
    stories with a side is only reported: the main split's own thresholds (#218)."""
    sides = {
        "ca": ("ca-parliament", 13, 7),  # 65% left of 20: review
        "au": ("au-legislation", 12, 8),  # exactly 60%: within
        "ie": ("ie-oireachtas", 10, 5),  # 67%, but only 15 with a side: reported only
    }
    for country, (source, left, right) in sides.items():
        for i in range(left + right):
            save(
                store,
                f"{country}{i}",
                verdict(regions=[country]),
                source=source,
                decided_by="left" if i < left else "right",
                body="legislature",
            )
    r = report(store, NOW)
    assert list(r.other_countries) == ["au", "ca", "ie"]
    states = {c: decided.state for c, (decided, _) in r.other_countries.items()}
    assert states == {"au": "within", "ca": "review", "ie": "reported_only"}
    # None of them advances a cause here, so that split is only reported for each.
    assert {advanced.state for _, advanced in r.other_countries.values()} == {"reported_only"}
    assert r.decided_by.state == "reported_only"  # nothing from a source everyone reads
    text = format_report(r)
    assert text.count("REVIEW") == 1
    assert "  ca: who decided left 13, right 7 (65% left / 35% right); no others" in text
    assert (
        "        REVIEW: past 60/40. Check this country's own sources first, then ranking" in text
    )
    assert "  au: who decided left 12, right 8 (60% left / 40% right); no others" in text
    assert "        within 60/40" in text
    assert {c["country"]: c["decided_by"]["state"] for c in public(r)["other_countries"]} == states


@pytest.mark.parametrize(
    ("scope", "expected"),
    [("ca", "ca"), ("gb", "gb"), (None, None), ("us-oh", None), ("us-wa-seattle", None)],
)
def test_country_only(scope, expected):
    assert country_only(scope) == expected
