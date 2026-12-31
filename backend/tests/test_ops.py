"""Running on a server: the ingest lock, backups, the worker loop, and serving behind a proxy."""

import json
import resource
import sqlite3
import sys
from contextlib import closing, contextmanager
from datetime import UTC, datetime, timedelta

import pytest

from nonews import backends, cli, ops, pipeline
from nonews.ops import BackupRunningError, Worker, backup, backup_lock, ingest_lock
from nonews.store import WANTED_FOR
from tests.test_merge import add


def test_wal_mode_lets_the_api_read_while_ingest_writes(store):
    with closing(sqlite3.connect(store.path)) as conn:
        assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"


@pytest.mark.parametrize("part", ["fetch", "classify"])
def test_only_one_ingest_does_each_part_at_a_time(store, part):
    with ingest_lock(store.path, part) as first:
        assert first
        with ingest_lock(store.path, part) as second:
            assert not second
    with ingest_lock(store.path, part) as again:
        assert again  # released when the first one ended


def _parts_run(store, monkeypatch, capsys, argv=()):
    """Run `nonews ingest` with both parts replaced; return which ran and the report."""
    ran = []
    monkeypatch.setattr(pipeline, "fetch_new", lambda *a, **k: ran.append("fetch"))
    monkeypatch.setattr(pipeline, "judge_new", lambda *a, **k: ran.append("classify"))
    monkeypatch.setattr(backends, "make_city_fetcher", lambda: None)
    monkeypatch.setattr(backends, "make_national_law_fetcher", lambda: None)
    monkeypatch.setattr(backends, "make_regulation_fetcher", lambda: None)
    monkeypatch.setattr(backends, "make_classifier", lambda meter: None)
    monkeypatch.setattr(sys, "argv", ["nonews", "--db", store.path, "ingest", *argv])
    cli.main()
    return ran, json.loads(capsys.readouterr().out)


def test_ingest_fetches_while_another_ingest_classifies(store, monkeypatch, capsys):
    with ingest_lock(store.path, "classify"):  # a full ingest waiting for its batch
        ran, report = _parts_run(store, monkeypatch, capsys)
        assert ran == ["fetch"]
        assert report["busy"] == ["classify"]
        ran, report = _parts_run(store, monkeypatch, capsys, ["--fetch-only"])
        assert ran == ["fetch"]
        assert report["busy"] == []
    ran, report = _parts_run(store, monkeypatch, capsys)
    assert ran == ["fetch", "classify"]
    assert report["busy"] == []


def test_ingest_doesnt_fetch_while_another_ingest_fetches(store, monkeypatch, capsys):
    with ingest_lock(store.path, "fetch"):
        ran, report = _parts_run(store, monkeypatch, capsys)
    assert ran == ["classify"]
    assert report["busy"] == ["fetch"]


def test_backup_is_a_readable_copy_and_old_ones_are_pruned(store, tmp_path):
    add(store, "a1", "example-news", "Council adopts water budget")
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


AT = datetime(2026, 12, 4, 3, 5, tzinfo=UTC)
# Names a backup's clearing up has to leave alone.
OTHER_FILES = [
    "nonews-20261203-0305.db",
    "nonews-20261203-0305.db-journal",
    "nonews-20261203-0305.partial.txt",
    "nonews-before-upgrade.partial",
    "notes.partial",
]


@contextmanager
def file_size_limit(size):
    """Fail this process's writes past `size` bytes in a file, as a full disk would."""
    soft, hard = resource.getrlimit(resource.RLIMIT_FSIZE)
    resource.setrlimit(resource.RLIMIT_FSIZE, (size, hard))
    try:
        yield
    finally:
        resource.setrlimit(resource.RLIMIT_FSIZE, (soft, hard))


def folder_with(tmp_path, names):
    folder = tmp_path / "backups"
    folder.mkdir()
    for name in names:
        (folder / name).write_text(name)
    return folder


def names_in(folder):
    return sorted(p.name for p in folder.iterdir())


def break_copying(store, monkeypatch, error):
    """Make each copy stop partway with `error`, leaving every file SQLite may have made."""

    def copy(dest):
        for suffix in ("", "-journal", "-wal", "-shm"):
            dest.with_name(dest.name + suffix).write_text("half")
        raise error

    monkeypatch.setattr(store, "backup", copy)


def test_a_failed_copy_leaves_nothing_behind(store, tmp_path):
    folder = folder_with(tmp_path, OTHER_FILES)
    with file_size_limit(64 * 1024):
        with pytest.raises(sqlite3.OperationalError):
            store.backup(tmp_path / "copy.partial")
        assert (tmp_path / "copy.partial").exists()  # SQLite leaves the file behind
        with pytest.raises(sqlite3.OperationalError):
            backup(store, folder, keep_days=7, now=AT)
    assert names_in(folder) == OTHER_FILES


def test_an_interrupted_copy_leaves_no_side_files(store, tmp_path, monkeypatch):
    folder = folder_with(tmp_path, OTHER_FILES)
    break_copying(store, monkeypatch, KeyboardInterrupt())  # Ctrl-C on `nonews backup`
    with pytest.raises(KeyboardInterrupt):
        backup(store, folder, keep_days=7, now=AT)
    assert names_in(folder) == OTHER_FILES


def test_a_backup_clears_what_a_crashed_one_left(store, tmp_path):
    left = [
        f"nonews-{at}.partial{suffix}"
        for at in ("20261204-0235", "20261204-0305")  # an earlier run's, and this minute's
        for suffix in ("", "-journal", "-wal", "-shm")
    ]
    folder = folder_with(tmp_path, OTHER_FILES + left)
    path = backup(store, folder, keep_days=7, now=AT)
    assert names_in(folder) == sorted([*OTHER_FILES, path.name])
    for name in OTHER_FILES:
        assert (folder / name).read_text() == name
    with closing(sqlite3.connect(path)) as conn:
        assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"


def test_a_backup_leaves_one_still_being_written_alone(store, tmp_path, monkeypatch):
    folder = tmp_path / "backups"
    copy = store.backup

    def copy_while_another_starts(dest):
        copy(dest)
        for later in (AT, AT + timedelta(minutes=1)):
            with pytest.raises(BackupRunningError, match="another backup"):
                backup(store, folder, keep_days=7, now=later)
        assert names_in(folder) == ["nonews-20261204-0305.partial"]

    monkeypatch.setattr(store, "backup", copy_while_another_starts)
    backup(store, folder, keep_days=7, now=AT)
    assert names_in(folder) == ["nonews-20261204-0305.db"]
    with backup_lock(folder):
        pass  # released when the backup ended


def test_failing_to_clear_up_doesnt_hide_why_the_backup_failed(
    store, tmp_path, monkeypatch, caplog
):
    break_copying(store, monkeypatch, sqlite3.OperationalError("database or disk is full"))

    def unlink(self, missing_ok=False):
        raise PermissionError(f"can't delete {self.name}")

    monkeypatch.setattr(ops.Path, "unlink", unlink)
    with pytest.raises(sqlite3.OperationalError, match="disk is full"):
        backup(store, tmp_path / "backups", keep_days=7, now=AT)
    assert "can't delete nonews-20261204-0305.partial" in caplog.text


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


class FakeIngest:
    """A full ingest running in the background: ended once the clock passes its end."""

    def __init__(self, clock, minutes, code):
        self.clock, self.code = clock, code
        self.ends = clock() + timedelta(minutes=minutes)

    def poll(self):
        return self.code if self.clock() >= self.ends else None


def make_worker(store, tmp_path, clock, ingest_minutes=5, code=0):
    """A worker whose full ingests take `ingest_minutes` and whose fetch-only ones take one.
    `calls` lists each ingest: when it started and its extra arguments."""
    calls = []

    def start(db, extra):
        calls.append((clock().strftime("%H:%M"), extra))
        if code == "crash":
            raise OSError("no such file")
        return FakeIngest(clock, ingest_minutes, code)

    def ingest(db, extra):
        calls.append((clock().strftime("%H:%M"), extra))
        clock.advance(60)
        return 0

    worker = Worker(
        store,
        every=timedelta(minutes=30),
        backup_hour=3,
        backup_dir=tmp_path / "backups",
        keep_days=7,
        ingest_args=[],
        clock=clock,
        sleep=clock.advance,
        start=start,
        ingest=ingest,
    )
    return worker, calls


def test_worker_runs_every_interval_and_backs_up_once_a_day(store, tmp_path):
    clock = Clock(datetime(2026, 12, 4, 2, 0, tzinfo=UTC))
    worker, calls = make_worker(store, tmp_path, clock)
    worker.run(rounds=6)  # 02:00 to 04:30
    assert calls == [(at, []) for at in ("02:00", "02:30", "03:00", "03:30", "04:00", "04:30")]
    backups = sorted(p.name for p in (tmp_path / "backups").iterdir())
    assert backups == ["nonews-20261204-0305.db"]  # after the first ingest past 03:00


def test_worker_fetches_on_schedule_while_a_long_ingest_waits(store, tmp_path):
    clock = Clock(datetime(2026, 12, 4, 12, 0, tzinfo=UTC))
    worker, calls = make_worker(store, tmp_path, clock, ingest_minutes=70)
    worker.run(rounds=5)
    assert calls == [
        ("12:00", []),
        ("12:30", ["--fetch-only"]),  # the full ingest is still waiting for its batch
        ("13:00", ["--fetch-only"]),
        ("13:10", []),  # it ended at 13:10: the next full ingest starts at once, no overlap
        ("13:40", ["--fetch-only"]),
    ]


def test_worker_backs_up_while_a_long_ingest_waits(store, tmp_path):
    clock = Clock(datetime(2026, 12, 4, 2, 45, tzinfo=UTC))
    worker, _ = make_worker(store, tmp_path, clock, ingest_minutes=170)
    worker.run(rounds=2)  # 02:45 and 03:15; the ingest runs until 05:35
    assert [p.name for p in (tmp_path / "backups").iterdir()] == ["nonews-20261204-0315.db"]


@pytest.mark.parametrize("code", [1, "crash"])
def test_a_failed_ingest_doesnt_stop_the_worker(store, tmp_path, code, caplog):
    clock = Clock(datetime(2026, 12, 4, 12, 0, tzinfo=UTC))
    worker, calls = make_worker(store, tmp_path, clock, code=code)
    worker.run(rounds=2)
    assert calls == [("12:00", []), ("12:30", [])]
    assert "ingest" in caplog.text


def test_a_failed_fetch_only_ingest_doesnt_stop_the_worker(store, tmp_path, caplog):
    clock = Clock(datetime(2026, 12, 4, 12, 0, tzinfo=UTC))
    worker, calls = make_worker(store, tmp_path, clock, ingest_minutes=70)

    def broken(db, extra):
        calls.append((clock().strftime("%H:%M"), extra))
        return 1

    worker.ingest = broken
    worker.run(rounds=3)
    assert [at for at, _ in calls] == ["12:00", "12:30", "13:00"]
    assert "fetch-only ingest exited with 1" in caplog.text


def test_a_restart_doesnt_back_up_twice_in_a_day(store, tmp_path):
    clock = Clock(datetime(2026, 12, 4, 3, 0, tzinfo=UTC))
    first, _ = make_worker(store, tmp_path, clock)
    first.run(rounds=1)
    by_hand = tmp_path / "backups" / "nonews-before-upgrade.db"  # sorts after every dated name
    by_hand.write_text("a copy")
    again, _ = make_worker(store, tmp_path, clock)
    assert again.last_backup == clock().date()
    again.run(rounds=1)
    by_hand.unlink()
    assert len(list((tmp_path / "backups").iterdir())) == 1


def test_a_backup_by_hand_before_the_hour_doesnt_skip_that_nights(store, tmp_path):
    clock = Clock(datetime(2026, 12, 4, 1, 0, tzinfo=UTC))
    backup(store, tmp_path / "backups", 7, clock())  # `nonews backup` at 01:00
    worker, _ = make_worker(store, tmp_path, clock)
    assert worker.last_backup is None
    worker.run(rounds=6)  # 01:00 to 03:30
    assert sorted(p.name for p in (tmp_path / "backups").iterdir()) == [
        "nonews-20261204-0100.db",
        "nonews-20261204-0305.db",  # the nightly one, at its hour
    ]


def test_the_worker_deletes_old_region_notes_each_night(store, tmp_path):
    clock = Clock(datetime(2026, 12, 4, 3, 0, tzinfo=UTC))
    store.want({"us-oh"}, clock() - WANTED_FOR - timedelta(days=1))
    store.want({"us-tx"}, clock() - WANTED_FOR)
    worker, _ = make_worker(store, tmp_path, clock)
    worker.run(rounds=1)  # no reader asked for a region today
    with closing(sqlite3.connect(store.path)) as conn:
        assert conn.execute("SELECT scope FROM wanted_scopes").fetchall() == [("us-tx",)]
    with closing(sqlite3.connect(tmp_path / "backups" / "nonews-20261204-0305.db")) as conn:
        assert conn.execute("SELECT scope FROM wanted_scopes").fetchall() == [("us-tx",)]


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


def test_backups_that_keep_failing_dont_pile_up(store, tmp_path, monkeypatch, caplog):
    clock = Clock(datetime(2026, 12, 4, 3, 0, tzinfo=UTC))
    worker, _ = make_worker(store, tmp_path, clock)
    with monkeypatch.context() as broken:
        break_copying(store, broken, sqlite3.OperationalError("database or disk is full"))
        worker.run(rounds=3)
    assert names_in(tmp_path / "backups") == []
    assert caplog.text.count("OperationalError: database or disk is full") == 3
    worker.run(rounds=1)
    assert names_in(tmp_path / "backups") == ["nonews-20261204-0435.db"]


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
    assert ops.run_ingest_process("/data/nonews.db", ["--fetch-only"]) == 0
    assert seen["cmd"][1:] == [
        "-m", "nonews.cli", "--db", "/data/nonews.db", "ingest", "--fetch-only",
    ]  # fmt: skip


def test_a_full_ingest_is_started_without_waiting_for_it(monkeypatch):
    started = []
    monkeypatch.setattr(ops.subprocess, "Popen", lambda cmd: started.append(cmd) or "process")
    assert ops.start_ingest_process("/data/nonews.db", []) == "process"
    assert started[0][1:] == ["-m", "nonews.cli", "--db", "/data/nonews.db", "ingest"]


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
    # The access log stays off either way: the privacy policy says no addresses are kept.
    assert seen == {**expected, "access_log": False}
