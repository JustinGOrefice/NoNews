"""Roadmap item 10: weekly returning readers, alongside useful taps and the report rate."""

import sys
from datetime import UTC, datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from nonews import api as api_module
from nonews import cli
from nonews.api import create_app
from nonews.store import week_start
from tests.conftest import NOW
from tests.test_merge import add


@pytest.fixture
def client(store):
    return TestClient(create_app(store))


def checkins(store):
    with store._conn() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM checkins ORDER BY id")]


def test_week_starts_on_monday_utc():
    assert week_start(datetime(2026, 12, 2, tzinfo=UTC)).isoformat() == "2026-11-30"
    assert week_start(datetime(2026, 11, 30, tzinfo=UTC)).isoformat() == "2026-11-30"
    assert week_start(datetime(2026, 11, 29, 23, tzinfo=UTC)).isoformat() == "2026-11-23"
    # Sunday night in New York is already Monday in UTC.
    new_york = timezone(timedelta(hours=-5))
    assert week_start(datetime(2026, 11, 29, 20, tzinfo=new_york)).isoformat() == "2026-11-30"


def test_checkin_keeps_only_the_week_and_flag(client, store):
    assert client.post("/v1/checkins", json={"returning": True}).status_code == 201
    [row] = checkins(store)
    assert set(row) == {"id", "week", "came_back"}
    assert row["week"] == week_start(datetime.now(UTC)).isoformat()
    assert row["came_back"] == 1


@pytest.mark.parametrize("body", [{}, {"returning": "maybe"}, {"returning": True, "id": "abc"}])
def test_bad_checkins_are_refused(client, store, body):
    assert client.post("/v1/checkins", json=body).status_code == 422
    assert checkins(store) == []


def test_checkins_are_rate_limited_per_address(client):
    for _ in range(api_module.CHECKINS_PER_HOUR):
        assert client.post("/v1/checkins", json={"returning": False}).status_code == 201
    assert client.post("/v1/checkins", json={"returning": False}).status_code == 429
    # Feedback has its own limit.
    assert client.post("/v1/feed/sports/feedback", json={"amount": "too_few"}).status_code == 201


def test_checkins_have_a_ceiling_across_addresses(store, monkeypatch):
    """#424: many addresses mustn't inflate the weekly count of returning readers."""
    monkeypatch.setattr(api_module, "CHECKINS_PER_HOUR_IN_ALL", 3)
    app = create_app(store)
    answers = [
        TestClient(app, client=(f"203.0.113.{n}", 50000))
        .post("/v1/checkins", json={"returning": True})
        .status_code
        for n in range(4)
    ]
    assert answers == [201, 201, 201, 429]
    assert len(checkins(store)) == 3


def test_weekly_metrics(store, monkeypatch, capsys):
    this_week = NOW  # Wednesday 2026-12-02
    last_week = NOW - timedelta(weeks=1)
    for returning in (False, False, True, False):
        store.add_checkin(returning, last_week)
    for returning in (True, True, False):
        store.add_checkin(returning, this_week)
    add(store, "a1", "example-news", "Council adopts water budget")  # published NOW
    add(store, "a2", "example-news", "Board sets bus fares", hours=-24 * 7)
    store.add_feedback("useful", "decisions", this_week, article_id="a1")
    store.add_feedback("not_for_me", "decisions", this_week, article_id="a1", reason="too_minor")
    store.add_feedback("section", "decisions", this_week, reason="about_right")
    store.add_report("a1", "slanted", "", this_week)

    weeks = store.weekly_metrics(NOW, weeks=3)
    assert [w["week"] for w in weeks] == ["2026-11-16", "2026-11-23", "2026-11-30"]
    assert weeks[0] == {"week": "2026-11-16", "readers": 0, "returning": 0, "useful": 0,
                        "not_for_me": 0, "reports": 0, "published": 0}  # fmt: skip
    assert weeks[1] == {"week": "2026-11-23", "readers": 4, "returning": 1, "useful": 0,
                        "not_for_me": 0, "reports": 0, "published": 1}  # fmt: skip
    assert weeks[2] == {"week": "2026-11-30", "readers": 3, "returning": 2, "useful": 1,
                        "not_for_me": 1, "reports": 1, "published": 1}  # fmt: skip

    cli.print_metrics(weeks)
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].split()[:3] == ["Week", "of", "Readers"]
    assert lines[1].split() == ["2026-11-16", "0", "0", "-", "0", "0", "0", "0", "-"]
    assert lines[2].split() == ["2026-11-23", "4", "1", "-", "0", "0", "0", "1", "0%"]
    # 2 of last week's 4 readers came back; 1 report on 1 story.
    assert lines[3].split() == ["2026-11-30", "3", "2", "50%", "1", "1", "1", "1", "100%"]


def test_metrics_command(store, monkeypatch, capsys):
    store.add_checkin(False, datetime.now(UTC))
    monkeypatch.setattr(sys, "argv", ["nonews", "--db", store.path, "metrics", "--weeks", "2"])
    cli.main()
    out = capsys.readouterr().out.splitlines()
    assert len(out) == 1 + 2 + 2
    assert out[2].split()[:3] == [week_start(datetime.now(UTC)).isoformat(), "1", "0"]


def test_stories_published_are_counted_as_the_feed_shows_them(store):
    # #166: three outlets' versions of one decision are one story; one below the bar is none.
    add(store, "a1", "example-news", "Council adopts water budget")
    add(store, "a2", "example-journal", "Council adopts water budget")
    add(store, "a3", "example-herald", "Council adopts water budget")
    for other in ("a2", "a3"):
        store.set_story(other, "a1")
    add(store, "thin", "example-news", "Board meets", substance=2)
    since = NOW - timedelta(days=1)
    assert store.report_rate(since) == (0, 1)
    assert store.feedback_summary(since)["published"] == {"decisions": 1}
    assert store.weekly_metrics(NOW, weeks=1)[0]["published"] == 1
