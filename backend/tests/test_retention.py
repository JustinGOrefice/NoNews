"""#421: feedback, problem reports and check-ins are deleted after 12 months, and only their
weekly totals stay, so the editor can still compare this year with last."""

import sqlite3
from contextlib import closing
from datetime import UTC, datetime, timedelta

from nonews.store import ANSWERS_KEPT, week_start
from tests.conftest import NOW
from tests.test_merge import add
from tests.test_ops import Clock, make_worker

YEAR_AGO = NOW - timedelta(days=380)  # Wednesday 2025-11-17's week, gone by NOW


def rows(store, table):
    with store._conn() as conn:
        return [dict(r) for r in conn.execute(f"SELECT * FROM {table} ORDER BY rowid")]  # noqa: S608


def test_answers_go_a_year_after_they_were_sent(store):
    sent = datetime(2025, 12, 3, 15, 30, tzinfo=UTC)  # a Wednesday
    store.add_feedback("useful", "decisions", sent)
    store.add_report("a1", "slanted", "", sent)
    store.add_checkin(True, sent)
    kept = sent + ANSWERS_KEPT
    assert kept - sent == timedelta(days=365)
    assert store.forget_old_answers(kept) == {"feedback": 0, "reports": 0, "checkins": 0}
    assert store.forget_old_answers(kept + timedelta(seconds=1)) == {
        "feedback": 1, "reports": 1, "checkins": 0}  # fmt: skip
    # A check-in keeps only its week (Monday 2025-12-01), so it goes once the whole week is a
    # year old: at the end of Sunday 2025-12-07's year.
    week_end = datetime(2025, 12, 8, tzinfo=UTC) + ANSWERS_KEPT
    assert store.forget_old_answers(week_end - timedelta(seconds=1))["checkins"] == 0
    assert store.forget_old_answers(week_end)["checkins"] == 1
    assert rows(store, "checkins") == []


def test_old_rows_become_weekly_totals_and_newer_ones_stay(store):
    add(store, "a1", "example-news", "Council adopts water budget", category="decisions")
    store.add_feedback("useful", "decisions", YEAR_AGO, article_id="a1")
    store.add_feedback("useful", "decisions", YEAR_AGO + timedelta(days=1), article_id="a1")
    store.add_feedback("not_for_me", "sports", YEAR_AGO, reason="not_interested",
                       tag="league:nfl")  # fmt: skip
    store.add_feedback("useful", "decisions", NOW, article_id="a1")
    store.add_report("a1", "slanted", "My name is in this note", YEAR_AGO)
    store.add_report("a1", "inaccurate", "", NOW)
    for returning in (True, False, False):
        store.add_checkin(returning, YEAR_AGO)
    store.add_checkin(True, NOW)

    assert store.forget_old_answers(NOW) == {"feedback": 3, "reports": 1, "checkins": 3}

    assert [r["at"] for r in rows(store, "feedback")] == [NOW.isoformat()]
    [report] = rows(store, "reports")
    assert report["reason"] == "inaccurate"
    assert [r["week"] for r in rows(store, "checkins")] == [week_start(NOW).isoformat()]
    week = week_start(YEAR_AGO).isoformat()
    totals = {
        (r["what"], r["kind"], r["category"], r["article_id"], r["reason"], r["tag"]): r["n"]
        for r in rows(store, "weekly_totals")
    }
    assert totals == {
        ("feedback", "useful", "decisions", "a1", "", ""): 2,
        ("feedback", "not_for_me", "sports", "", "not_interested", "league:nfl"): 1,
        ("report", "", "decisions", "a1", "slanted", ""): 1,
        ("checkin", "returning", "", "", "", ""): 1,
        ("checkin", "new", "", "", "", ""): 2,
    }
    assert {r["week"] for r in rows(store, "weekly_totals")} == {week}
    # The report's note isn't kept anywhere.
    with closing(sqlite3.connect(store.path)) as conn:
        assert conn.execute("SELECT count(*) FROM weekly_totals WHERE reason LIKE '%name%'"
                            ).fetchone()[0] == 0  # fmt: skip


def test_running_twice_adds_nothing_and_later_rows_of_a_week_add_up(store):
    store.add_feedback("useful", "decisions", YEAR_AGO)
    store.forget_old_answers(NOW)
    store.forget_old_answers(NOW)
    # A row of the same week written late (a restored backup, say) joins its week's total.
    store.add_feedback("useful", "decisions", YEAR_AGO)
    store.forget_old_answers(NOW)
    [total] = rows(store, "weekly_totals")
    assert total["n"] == 2


def test_the_editors_counts_still_cover_deleted_weeks(store):
    add(store, "a1", "example-news", "Council adopts water budget", category="decisions")
    store.add_feedback("useful", "decisions", YEAR_AGO, article_id="a1")
    store.add_feedback("section", "decisions", YEAR_AGO, reason="too_few")
    store.add_report("a1", "slanted", "", YEAR_AGO)
    store.add_checkin(True, YEAR_AGO)
    store.add_checkin(False, YEAR_AGO)
    store.add_feedback("useful", "decisions", NOW, article_id="a1")
    since = YEAR_AGO - timedelta(days=1)
    before = (store.feedback_summary(since), store.report_rate(since))
    weeks = (NOW - YEAR_AGO).days // 7 + 2
    metrics = store.weekly_metrics(NOW, weeks)

    store.forget_old_answers(NOW)

    assert rows(store, "checkins") == []
    assert (store.feedback_summary(since), store.report_rate(since)) == before
    assert store.weekly_metrics(NOW, weeks) == metrics
    old = next(w for w in metrics if w["week"] == week_start(YEAR_AGO).isoformat())
    assert (old["readers"], old["returning"], old["useful"], old["reports"]) == (2, 1, 1, 1)
    summary = store.feedback_summary(since)
    assert summary["useful"] == {"decisions": 2}
    assert summary["sections"] == {"decisions": {"too_few": 1}}
    assert summary["top"]["useful"][0]["n"] == 2
    # A summary of the last month doesn't reach back into the totals.
    assert store.feedback_summary(NOW - timedelta(days=30))["useful"] == {"decisions": 1}


def test_the_worker_deletes_year_old_answers_before_the_nightly_backup(store, tmp_path):
    clock = Clock(datetime(2026, 12, 4, 3, 0, tzinfo=UTC))
    store.add_feedback("useful", "decisions", clock() - timedelta(days=380))
    store.add_feedback("useful", "decisions", clock() - timedelta(days=30))
    worker, _ = make_worker(store, tmp_path, clock)
    worker.run(rounds=1)
    assert len(rows(store, "feedback")) == 1
    with closing(sqlite3.connect(tmp_path / "backups" / "nonews-20261204-0305.db")) as conn:
        assert conn.execute("SELECT count(*) FROM feedback").fetchone()[0] == 1
        assert conn.execute("SELECT sum(n) FROM weekly_totals").fetchone()[0] == 1


def test_a_failure_doesnt_stop_the_backup(store, tmp_path, monkeypatch, caplog):
    clock = Clock(datetime(2026, 12, 4, 3, 0, tzinfo=UTC))

    def fail(now):
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(store, "forget_old_answers", fail)
    worker, _ = make_worker(store, tmp_path, clock)
    worker.run(rounds=1)
    assert "couldn't delete year-old feedback" in caplog.text
    assert (tmp_path / "backups" / "nonews-20261204-0305.db").exists()
