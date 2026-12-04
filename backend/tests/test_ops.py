"""Running on a server: the ingest lock, backups, the worker loop, and serving behind a proxy."""

import sqlite3
import sys
from contextlib import closing
from datetime import UTC, datetime, timedelta

import pytest

from nonews import cli, ops
from nonews.ops import Worker, backup, ingest_lock
from tests.test_merge import add


def test_wal_mode_lets_the_api_read_while_ingest_writes(store):
    with closing(sqlite3.connect(store.path)) as conn:
        assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"


def test_only_one_ingest_at_a_time(store):
    with ingest_lock(store.path) as first:
        assert first
        with ingest_lock(store.path) as second:
            assert not second
    with ingest_lock(store.path) as again:
        assert again  # released when the first one ended


def test_ingest_is_skipped_while_another_runs(store, monkeypatch, capsys):
    ran = []
    monkeypatch.setattr(cli, "_ingest", lambda *_: ran.append(1))
    monkeypatch.setattr(sys, "argv", ["nonews", "--db", store.path, "ingest"])
    with ingest_lock(store.path):
        cli.main()
    assert ran == []
    assert "another ingest is running" in capsys.readouterr().out
    cli.main()
    assert ran == [1]


def test_backup_is_a_readable_copy_and_old_ones_are_pruned(store, tmp_path):
    add(store, "a1", "npr-politics", "Council adopts water budget")
    folder = tmp_path / "backups"
    folder.mkdir()
    (folder / "nonews-20261120-0300.db").write_text("old")
    (folder / "nonews-20261130-0300.db").write_text("recent")
    (folder / "notes.txt").write_text("not a backup")

    path = backup(store, folder, keep_days=7, now=datetime(2026, 12, 4, 3, 5, tzinfo=UTC))
    assert path.name == "nonews-20261204-0305.db"
    with closing(sqlite3.connect(path)) as conn:
        assert conn.execute("SELECT count(*) FROM articles").fetchone()[0] == 1
        assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "delete"
    assert sorted(p.name for p in folder.iterdir()) == [
        "nonews-20261130-0300.db",
        "nonews-20261204-0305.db",
        "notes.txt",
    ]


def test_backup_command(store, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["nonews", "--db", store.path, "backup"])
    cli.main()
    assert "backup written:" in capsys.readouterr().out
    assert len(list((ops.Path(store.path).parent / "backups").glob(ops.BACKUP_GLOB))) == 1


class Clock:
    def __init__(self, start):
        self.now = start

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += timedelta(seconds=seconds)


def make_worker(store, tmp_path, clock, ingest_minutes=5, code=0):
    calls = []

    def ingest(db, extra):
        calls.append(clock())
        clock.advance(ingest_minutes * 60)
        if code == "crash":
            raise OSError("no such file")
        return code

    worker = Worker(
        store,
        every=timedelta(minutes=30),
        backup_hour=3,
        backup_dir=tmp_path / "backups",
        keep_days=7,
        ingest_args=[],
        clock=clock,
        sleep=clock.advance,
        ingest=ingest,
    )
    return worker, calls


def test_worker_runs_every_interval_and_backs_up_once_a_day(store, tmp_path):
    clock = Clock(datetime(2026, 12, 4, 2, 0, tzinfo=UTC))
    worker, calls = make_worker(store, tmp_path, clock)
    worker.run(rounds=6)  # 02:00 to 04:30
    assert [c.strftime("%H:%M") for c in calls] == [
        "02:00", "02:30", "03:00", "03:30", "04:00", "04:30",
    ]  # fmt: skip
    backups = sorted(p.name for p in (tmp_path / "backups").iterdir())
    assert backups == ["nonews-20261204-0305.db"]  # after the first ingest past 03:00


def test_a_long_ingest_delays_the_next_without_overlap(store, tmp_path):
    clock = Clock(datetime(2026, 12, 4, 12, 0, tzinfo=UTC))
    worker, calls = make_worker(store, tmp_path, clock, ingest_minutes=70)
    worker.run(rounds=3)
    assert [c.strftime("%H:%M") for c in calls] == ["12:00", "13:10", "14:20"]


@pytest.mark.parametrize("code", [1, "crash"])
def test_a_failed_ingest_doesnt_stop_the_worker(store, tmp_path, code, caplog):
    clock = Clock(datetime(2026, 12, 4, 12, 0, tzinfo=UTC))
    worker, calls = make_worker(store, tmp_path, clock, code=code)
    worker.run(rounds=2)
    assert len(calls) == 2
    assert "ingest" in caplog.text


def test_a_restart_doesnt_back_up_twice_in_a_day(store, tmp_path):
    clock = Clock(datetime(2026, 12, 4, 3, 0, tzinfo=UTC))
    first, _ = make_worker(store, tmp_path, clock)
    first.run(rounds=1)
    again, _ = make_worker(store, tmp_path, clock)
    assert again.last_backup == clock().date()
    again.run(rounds=1)
    assert len(list((tmp_path / "backups").iterdir())) == 1


def test_a_failed_backup_is_retried_after_the_next_ingest(store, tmp_path, monkeypatch, caplog):
    clock = Clock(datetime(2026, 12, 4, 3, 0, tzinfo=UTC))
    worker, _ = make_worker(store, tmp_path, clock)
    real = ops.backup
    attempts = []

    def flaky(*args, **kwargs):
        attempts.append(1)
        if len(attempts) == 1:
            raise OSError("disk full")
        return real(*args, **kwargs)

    monkeypatch.setattr(ops, "backup", flaky)
    worker.run(rounds=2)
    assert len(attempts) == 2
    assert "backup failed" in caplog.text
    assert worker.last_backup == clock().date()


def test_worker_command_wires_the_settings(store, monkeypatch):
    seen = {}

    def run(self, rounds=None):
        seen.update(every=self.every, hour=self.backup_hour, keep=self.keep_days)

    monkeypatch.setattr(Worker, "run", run)
    argv = ["nonews", "--db", store.path, "worker", "--every", "60", "--backup-hour", "4"]
    monkeypatch.setattr(sys, "argv", argv)
    cli.main()
    assert seen == {"every": timedelta(minutes=60), "hour": 4, "keep": 7}


def test_ingest_runs_as_its_own_process(monkeypatch):
    seen = {}

    def fake_run(cmd, check):
        seen["cmd"] = cmd
        return ops.subprocess.CompletedProcess(cmd, 0)

    monkeypatch.setattr(ops.subprocess, "run", fake_run)
    assert ops.run_ingest_process("/data/nonews.db", []) == 0
    assert seen["cmd"][1:] == ["-m", "nonews.cli", "--db", "/data/nonews.db", "ingest"]


@pytest.mark.parametrize(
    ("flag", "expected"),
    [
        ([], {"proxy_headers": False, "forwarded_allow_ips": None}),
        (["--behind-proxy"], {"proxy_headers": True, "forwarded_allow_ips": "*"}),
    ],
)
def test_serve_trusts_the_proxy_only_when_asked(store, monkeypatch, flag, expected):
    import uvicorn

    seen = {}
    monkeypatch.setattr(uvicorn, "run", lambda app, host, port, **kw: seen.update(kw))
    monkeypatch.setattr(sys, "argv", ["nonews", "--db", store.path, "serve", *flag])
    cli.main()
    assert seen == expected
