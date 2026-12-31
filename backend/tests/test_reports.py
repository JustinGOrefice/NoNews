"""Readers' "report a problem": the API, its limits, and the editor's commands."""

import sqlite3
import sys
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi import Request
from fastapi.testclient import TestClient

from nonews import api as api_module
from nonews import cli
from nonews.api import create_app
from nonews.store import Store
from tests.conftest import NOW
from tests.test_merge import add


@pytest.fixture
def client(store):
    add(store, "a1", "example-news", "Council adopts water budget")
    return TestClient(create_app(store))


def report(client, article="a1", **body):
    return client.post(f"/v1/articles/{article}/reports", json={"reason": "slanted", **body})


def from_address(client, host):
    """The same API, called from another address."""
    return TestClient(client.app, client=(host, 50000))


def test_report_is_stored_without_reader_data(client, store):
    assert report(client, note="  The headline takes a side. ").status_code == 201
    [r] = store.reports()
    assert (r["article_id"], r["reason"], r["note"]) == (
        "a1",
        "slanted",
        "The headline takes a side.",
    )
    assert set(r) == {"id", "article_id", "at", "reason", "note", "resolved_at", "resolution",
                      "headline", "source_id", "url"}  # fmt: skip


@pytest.mark.parametrize(
    ("article", "body", "status"),
    [
        ("nope", {}, 404),
        ("a1", {"reason": "boring"}, 422),
        ("a1", {"note": "x" * 1001}, 422),
        ("a1", {"email": "a@b.c"}, 422),
    ],
)
def test_bad_reports_are_refused(client, article, body, status):
    assert report(client, article, **body).status_code == status


def test_reports_are_rate_limited_per_address(client, monkeypatch):
    for _ in range(api_module.REPORTS_PER_HOUR):
        assert report(client).status_code == 201
    assert report(client).status_code == 429


def test_reports_have_a_ceiling_across_addresses(store, monkeypatch):
    monkeypatch.setattr(api_module, "REPORTS_PER_HOUR_IN_ALL", 3)
    add(store, "a1", "example-news", "Council adopts water budget")
    api = TestClient(create_app(store))
    answers = [report(from_address(api, f"203.0.113.{n}")).status_code for n in range(4)]
    assert answers == [201, 201, 201, 429]
    assert len(store.reports()) == 3


def test_ipv6_addresses_in_one_network_share_a_limit(client):
    for n in range(api_module.REPORTS_PER_HOUR):
        assert report(from_address(client, f"2001:db8:1:2::{n + 1:x}")).status_code == 201
    assert report(from_address(client, "2001:db8:1:2:a:b:c:d")).status_code == 429
    assert report(from_address(client, "2001:db8:1:3::1")).status_code == 201  # another /64


@pytest.mark.parametrize(
    ("host", "key"),
    [
        ("203.0.113.7", "203.0.113.7"),
        ("2001:db8:1:2:aaaa:bbbb:cccc:dddd", "2001:db8:1:2::/64"),
        ("2001:db8:1:2::1", "2001:db8:1:2::/64"),
        ("::ffff:203.0.113.7", "203.0.113.7"),  # an IPv4 client, written as IPv6
        ("testclient", "testclient"),
    ],
)
def test_rate_limit_key_is_the_address_or_its_ipv6_network(host, key):
    assert api_module.client_key(Request({"type": "http", "client": (host, 50000)})) == key
    assert api_module.client_key(Request({"type": "http"})) == "unknown"


def test_rate_limit_window_slides(monkeypatch):
    clock = [0.0]
    monkeypatch.setattr(api_module.time, "monotonic", lambda: clock[0])
    limit = api_module.RateLimit(2)
    assert [limit.allow("x") for _ in range(3)] == [True, True, False]
    assert limit.allow("y")
    clock[0] = 3601
    assert limit.allow("x")


def test_rate_limit_total_counts_every_key(monkeypatch):
    clock = [0.0]
    monkeypatch.setattr(api_module.time, "monotonic", lambda: clock[0])
    limit = api_module.RateLimit(2, total=3)
    assert [limit.allow(key) for key in "aabbc"] == [True, True, True, False, False]
    clock[0] = 3601
    assert [limit.allow("b") for _ in range(3)] == [True, True, False]  # refusals didn't count


def test_rate_limit_forgets_addresses_after_an_hour(monkeypatch):
    clock = [0.0]
    monkeypatch.setattr(api_module.time, "monotonic", lambda: clock[0])
    limit = api_module.RateLimit(2)
    for n in range(100):
        assert limit.allow(f"address-{n}")
    clock[0] = 3601
    assert limit.allow("x")
    assert list(limit.calls) == ["x"]


def test_rate_limit_holds_a_bounded_number_of_addresses(monkeypatch):
    monkeypatch.setattr(api_module.RateLimit, "MAX_KEYS", 3)
    limit = api_module.RateLimit(1)
    assert all(limit.allow(key) for key in "abcde")
    assert list(limit.calls) == ["c", "d", "e"]  # the oldest were forgotten
    assert not limit.allow("e")


def test_rate_limit_forgets_the_least_recently_used_address(monkeypatch):
    monkeypatch.setattr(api_module.RateLimit, "MAX_KEYS", 3)
    limit = api_module.RateLimit(2)
    assert all(limit.allow(key) for key in "abc")
    assert limit.allow("a")  # the first address, still calling
    assert limit.allow("d")  # b is forgotten, not a
    assert list(limit.calls) == ["c", "a", "d"]
    assert limit.allow("c")
    assert not limit.allow("a")  # at its limit; a refused call still counts as use
    assert limit.allow("e")  # so d is forgotten, not a
    assert list(limit.calls) == ["c", "a", "e"]
    assert not limit.allow("a")  # a kept its count


def test_editor_lists_and_resolves_reports(client, store, monkeypatch, capsys):
    report(client, note="Wrong vote count")
    run = ["nonews", "--db", store.path]
    monkeypatch.setattr(sys, "argv", [*run, "reports"])
    cli.main()
    out = capsys.readouterr().out
    assert "#1" in out
    assert "slanted [open]" in out
    assert "note: Wrong vote count" in out
    assert "last 7 days: 1 reports on" in out

    monkeypatch.setattr(sys, "argv", [*run, "resolve", "1", "--note", "corrected"])
    cli.main()
    assert store.reports() == []
    assert store.reports(include_resolved=True)[0]["resolution"] == "corrected"
    with pytest.raises(SystemExit):
        cli.main()  # already resolved
    assert "no open report 1" in capsys.readouterr().err


def test_a_note_cant_change_what_the_editors_terminal_shows(client, store, monkeypatch, capsys):
    note = "Fine\x1b[2J\x1b]0;title\x07\r\n#2 2026-12-01 slanted [open]\u202eevil"
    assert report(client, note=note).status_code == 201
    monkeypatch.setattr(sys, "argv", ["nonews", "--db", store.path, "reports"])
    cli.main()
    out = capsys.readouterr().out
    assert not {"\x1b", "\x07", "\r", "\u202e"} & set(out)
    [line] = [x for x in out.splitlines() if "note:" in x]
    assert line == "    note: Fine [2J ]0;title   #2 2026-12-01 slanted [open] evil"
    assert store.reports()[0]["note"] == note.strip()  # stored as the reader sent it


def test_report_rate_counts_stories_published_since(client, store):
    report(client)
    assert store.report_rate(NOW) == (1, 1)


def run_cli(monkeypatch, store, *args, answer=None):
    monkeypatch.setattr(sys, "argv", ["nonews", "--db", store.path, *args])
    if answer is not None:
        monkeypatch.setattr("builtins.input", lambda prompt: answer)
    cli.main()


def test_editor_finds_reports_by_days_story_and_note(client, store, monkeypatch, capsys):
    add(store, "a2", "example-news", "Council adopts water budget, revised")
    add(store, "b1", "example-news", "Senate passes farm bill")
    with sqlite3.connect(store.path) as conn:
        conn.execute("UPDATE articles SET story_id = 'a1' WHERE id = 'a2'")  # a later version
    now = datetime.now(UTC)
    store.add_report("a1", "slanted", "Old note", now - timedelta(days=10))
    store.add_report("a2", "error", "Wrong VOTE count", now - timedelta(days=1))
    store.add_report("b1", "slanted", "", now)

    def ids(**filters):
        return [r["id"] for r in store.reports(**filters)]

    assert ids() == [1, 2, 3]
    assert ids(since=now - timedelta(days=2)) == [2, 3]
    assert ids(story="a1") == ids(story="a2") == [1, 2]  # any version of the story
    assert ids(story="b1") == [3]
    assert ids(note="vote") == [2]
    store.resolve_report(2, "corrected", now)
    assert ids(note="vote") == []
    assert ids(include_resolved=True, note="vote") == [2]

    run_cli(monkeypatch, store, "reports", "--all", "--days", "2", "--story", "a1")
    out = capsys.readouterr().out
    assert "#2 " in out
    assert "[resolved: corrected]" in out
    assert "note: Wrong VOTE count" in out
    assert "#1 " not in out
    assert "#3 " not in out


def test_report_on_a_missing_article_is_still_listed(store):
    store.add_report("gone", "slanted", "note", NOW)
    [r] = store.reports()
    assert (r["article_id"], r["headline"]) == ("gone", None)
    assert store.report(1)["note"] == "note"
    assert store.report(2) is None


def test_delete_report_asks_first(client, store, monkeypatch, capsys):
    report(client, note="My note")
    run_cli(monkeypatch, store, "delete-report", "1", answer="n")
    out = capsys.readouterr().out
    assert "note: My note" in out
    assert "not deleted" in out
    assert len(store.reports()) == 1

    def no_terminal(prompt):
        raise EOFError

    monkeypatch.setattr("builtins.input", no_terminal)
    run_cli(monkeypatch, store, "delete-report", "1")
    assert "not deleted" in capsys.readouterr().out
    assert len(store.reports()) == 1

    run_cli(monkeypatch, store, "delete-report", "1", answer="y")
    out = capsys.readouterr().out
    assert "#1 " in out
    assert "deleted #1" in out
    assert "database compacted" in out
    assert store.reports(include_resolved=True) == []


def test_delete_report_with_yes_and_a_missing_id(client, store, monkeypatch, capsys):
    report(client, note="one")
    report(client, note="two")
    monkeypatch.setattr("builtins.input", lambda prompt: pytest.fail("asked"))
    run_cli(monkeypatch, store, "delete-report", "2", "--yes")
    assert "deleted #2" in capsys.readouterr().out
    assert [r["note"] for r in store.reports()] == ["one"]
    with pytest.raises(SystemExit):
        run_cli(monkeypatch, store, "delete-report", "2", "--yes")
    assert "no report 2" in capsys.readouterr().err
    with pytest.raises(LookupError):
        store.delete_report(2)


def database_bytes(store):
    """Everything SQLite keeps on disk for the database: the file, its log and shared memory."""
    return b"".join(
        Path(store.path + suffix).read_bytes()
        for suffix in ("", "-wal", "-shm")
        if Path(store.path + suffix).exists()
    )


def test_deleted_report_leaves_no_copy_in_the_database(client, store, monkeypatch, capsys):
    personal = "my neighbour Pat Example at 12 Elm Street"
    report(client, note=personal)
    report(client, note="keep me")
    store.resolve_report(1, "no change", NOW)  # rewrites the row: the old copy is free space
    assert database_bytes(store).count(personal.encode()) >= 1

    run_cli(monkeypatch, store, "delete-report", "1", "--yes")
    assert "no copy of deleted data is left" in capsys.readouterr().out
    assert personal.encode() not in database_bytes(store)
    assert [r["note"] for r in store.reports()] == ["keep me"]


def test_compact_reports_a_busy_database(store, monkeypatch, capsys):
    monkeypatch.setattr(Store, "compact", lambda self: False)
    with pytest.raises(SystemExit):
        run_cli(monkeypatch, store, "compact")
    assert "run `nonews compact` again" in capsys.readouterr().out

    def locked(self):
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(Store, "compact", locked)
    with pytest.raises(SystemExit):
        run_cli(monkeypatch, store, "compact")
    assert "couldn't compact the database (database is locked)" in capsys.readouterr().out


def test_compact_room_is_twice_the_database(store):
    free, needed = store.compact_room()
    size = sum(
        Path(store.path + suffix).stat().st_size
        for suffix in ("", "-wal")
        if Path(store.path + suffix).exists()
    )
    assert needed == 2 * size > 0
    assert free > 0


def test_compact_stops_when_the_disk_is_too_full(client, store, monkeypatch, capsys):
    report(client, note="My note")
    monkeypatch.setattr(Store, "compact_room", lambda self: (5_000_000, 12_000_000))
    monkeypatch.setattr(Store, "compact", lambda self: pytest.fail("compacted"))
    with pytest.raises(SystemExit):
        run_cli(monkeypatch, store, "compact")
    out = capsys.readouterr().out
    assert "needs about 12 MB of free disk and 5 MB is free" in out
    assert "run `nonews compact` again" in out

    # A deletion still deletes; only the compaction waits for room.
    with pytest.raises(SystemExit):
        run_cli(monkeypatch, store, "delete-report", "1", "--yes")
    out = capsys.readouterr().out
    assert "deleted #1" in out
    assert "not compacted" in out
    assert store.reports(include_resolved=True) == []


def trial_files(store):
    return sorted(p.name for p in Path(store.path).parent.glob("*.compact-trial*"))


def query(store, statement):
    with closing(sqlite3.connect(store.path)) as conn, conn:
        return conn.execute(statement).fetchall()


def free_pages(store):
    return query(store, "PRAGMA freelist_count")[0][0]


def test_compact_trial_times_a_copy_and_leaves_the_database_alone(store, monkeypatch, capsys):
    for n in range(300):
        add(store, f"a{n}", "example-news", f"Council adopts budget {n}", desc="x" * 2000)
    query(store, "DELETE FROM articles WHERE id != 'a0'")  # leaves free pages to compact
    before = free_pages(store)
    assert before > 0
    Path(store.path + ".compact-trial").write_bytes(b"left by a trial that was killed")

    run_cli(monkeypatch, store, "compact", "--trial")
    out = capsys.readouterr().out
    assert "Compact trial on a copy of the database" in out
    assert "That's within the 30 s an ingest write waits" in out
    assert free_pages(store) == before  # the database itself wasn't compacted
    assert trial_files(store) == []
    assert query(store, "SELECT id FROM articles") == [("a0",)]

    seconds, after = store.compact_trial()
    assert seconds > 0
    assert after < Path(store.path).stat().st_size  # the copy had the free pages, and lost them


def test_compact_trial_needs_room_for_the_copy_too(store, monkeypatch, capsys):
    monkeypatch.setattr(Store, "compact_room", lambda self: (29_000_000, 20_000_000))
    monkeypatch.setattr(Store, "compact_trial", lambda self: pytest.fail("ran"))
    with pytest.raises(SystemExit):
        run_cli(monkeypatch, store, "compact", "--trial")
    out = capsys.readouterr().out
    assert "not run: the trial needs about 30 MB of free disk and 29 MB is free" in out


def test_compact_trial_says_when_ingest_would_have_to_be_held(store, monkeypatch, capsys):
    monkeypatch.setattr(Store, "compact_room", lambda self: (90_000_000, 20_000_000))
    monkeypatch.setattr(Store, "compact_trial", lambda self: (41.26, 8_000_000))
    monkeypatch.setattr(Store, "compact", lambda self: pytest.fail("compacted"))
    run_cli(monkeypatch, store, "compact", "--trial")
    out = capsys.readouterr().out
    assert "database with its log: 10.0 MB (8.0 MB compacted)" in out
    assert "free disk: 90 MB (a compact needs about 20 MB)" in out
    assert "time: 41.3 s" in out
    assert "longer than the 30 s an ingest write waits" in out
    assert "Hold ingest during one (#277)" in out


def test_compact_trial_removes_the_copy_when_it_fails(store, monkeypatch):
    def broken():
        raise RuntimeError("clock")

    monkeypatch.setattr("nonews.store.time.perf_counter", broken)
    with pytest.raises(RuntimeError):
        store.compact_trial()
    assert trial_files(store) == []
