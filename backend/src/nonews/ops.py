"""Running NoNews on a server: one ingest at a time, nightly backups, and the worker loop that
schedules both and emails the editor about new problem reports and failing sources (wiki:
Hosting)."""

from __future__ import annotations

import fcntl
import logging
import os
import re
import subprocess
import sys
import time
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Literal, Protocol

from .store import Store

log = logging.getLogger(__name__)

BACKUP_GLOB = "nonews-*.db"
BACKUP_NAME = "nonews-%Y%m%d-%H%M.db"  # the UTC time it was started, which is how old it is
# A backup being written, and the files SQLite keeps beside it meanwhile.
PARTIAL_NAME = re.compile(r"nonews-[0-9]{8}-[0-9]{4}\.partial(-journal|-wal|-shm)?")


Part = Literal["fetch", "classify"]


@contextmanager
def ingest_lock(db: str, part: Part) -> Iterator[bool]:
    """Hold one part of the ingest for this database, if no other ingest holds it. Yields
    whether it was acquired. The two parts lock apart: classifying can wait hours for a batch,
    and fetching has to carry on meanwhile (#110). Two runs classifying at once would pay for
    the same articles twice; two fetching at once would spend the sources' request limits
    twice. A lock goes away with its process, so a crash never leaves it stuck."""
    with Path(f"{db}.{part}.lock").open("a") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            yield False
            return
        try:
            yield True
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def backup_folder(db: str) -> Path:
    """Where this database's backups go by default. /health looks only here (#386)."""
    return Path(db).parent / "backups"


def newest_backup(folder: Path, now: datetime) -> datetime | None:
    """When the newest finished backup in `folder` was started, from its name, or None without
    one. Anything else there is skipped: a .partial, a name with no time in it, a time after
    now. A folder that is missing or can't be read is empty to glob, so there is none in it."""
    times = []
    for path in folder.glob(BACKUP_GLOB):
        try:
            times.append(datetime.strptime(path.name, BACKUP_NAME).replace(tzinfo=UTC))
        except ValueError:
            continue  # a copy someone made by hand, for example
    return max((at for at in times if at <= now), default=None)


class BackupRunningError(RuntimeError):
    """Another backup is being written to the same folder."""


@contextmanager
def backup_lock(folder: Path) -> Iterator[None]:
    """Hold `folder` for one backup, or raise BackupRunningError if another process has it, so
    no backup deletes a file that another is still writing. The lock is on the folder itself: a
    lock file couldn't always be created on a full disk, which is when clearing up matters most.
    It goes away with its process, so a crash never leaves it stuck."""
    fd = os.open(folder, os.O_RDONLY)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as e:
            raise BackupRunningError(f"another backup is being written to {folder}") from e
        yield
    finally:
        os.close(fd)  # which releases the lock


def _delete_partials(folder: Path) -> None:
    """Delete the unfinished backups in `folder`, going by their names. The caller holds its
    lock. Not managing to is only logged: it mustn't stop a new backup, or hide why one failed."""
    try:
        for file in folder.iterdir():
            if PARTIAL_NAME.fullmatch(file.name):
                file.unlink(missing_ok=True)
    except OSError as e:
        log.warning("couldn't delete an unfinished backup: %s", e)


def backup(store: Store, folder: Path, keep_days: int, now: datetime) -> Path:
    """Write a consistent snapshot to `folder`, then delete snapshots older than `keep_days`.
    One that fails leaves nothing behind, and what a killed one left is deleted first. Raises
    BackupRunningError if another is being written there."""
    folder.mkdir(parents=True, exist_ok=True)
    with backup_lock(folder):
        _delete_partials(folder)
        try:
            return _write_backup(store, folder, keep_days, now)
        finally:
            _delete_partials(folder)


def _write_backup(store: Store, folder: Path, keep_days: int, now: datetime) -> Path:
    dest = folder / now.strftime(BACKUP_NAME)
    partial = dest.with_suffix(".partial")
    store.backup(partial)
    partial.replace(dest)  # never leave a half-written file that looks like a backup
    cutoff = (now - timedelta(days=keep_days)).strftime(BACKUP_NAME)
    for old in folder.glob(BACKUP_GLOB):
        if old.name < cutoff:
            old.unlink()
    return dest


def ingest_command(db: str, extra: list[str]) -> list[str]:
    return [sys.executable, "-m", "nonews.cli", "--db", db, "ingest", *extra]


def run_ingest_process(db: str, extra: list[str]) -> int:
    """Run `nonews ingest` as its own process, so a crash or a leak can't take the worker down."""
    return subprocess.run(ingest_command(db, extra), check=False).returncode  # noqa: S603 - our own CLI, fixed args


class Running(Protocol):
    """An ingest started and not waited for (a subprocess.Popen)."""

    def poll(self) -> int | None:
        """Its exit code, or None while it runs."""


def start_ingest_process(db: str, extra: list[str]) -> Running:
    """Start `nonews ingest` as its own process and return without waiting for it."""
    return subprocess.Popen(ingest_command(db, extra))  # noqa: S603 - our own CLI, fixed args


POLL_S = 5.0  # how often the worker looks whether the running ingest has ended


class Alert(Protocol):
    """An email to the editor, sent when it's due (alerts.py)."""

    def check(self, now: datetime) -> bool:
        """Send the email if it's due. Returns whether it was sent."""


class Worker:
    """Starts an ingest every `every` minutes and backs up once a day after `backup_hour` (UTC).

    An ingest that is still running when the next one is due is waiting for a batch, which
    can take hours. The worker doesn't wait with it: each time one is due it runs a fetch-only
    ingest instead, so feeds, laws, council decisions and final scores arrive on schedule
    (#110). The next full ingest starts as soon as the long one ends. Errors are logged and the
    loop carries on: the next run picks up whatever was left pending.
    """

    def __init__(  # noqa: PLR0913 - settings
        self,
        store: Store,
        *,
        every: timedelta,
        backup_hour: int,
        backup_dir: Path,
        keep_days: int,
        ingest_args: list[str],
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
        sleep: Callable[[float], None] = time.sleep,
        start: Callable[[str, list[str]], Running] = start_ingest_process,
        ingest: Callable[[str, list[str]], int] = run_ingest_process,
        alerts: Sequence[Alert] = (),
    ) -> None:
        self.store, self.every, self.backup_hour = store, every, backup_hour
        self.backup_dir, self.keep_days, self.ingest_args = backup_dir, keep_days, ingest_args
        self.clock, self.sleep, self.start, self.ingest = clock, sleep, start, ingest
        self.alerts = alerts  # the emails to the editor, when the mail settings are set
        self.running: Running | None = None  # the full ingest, while it runs
        # The newest one on disk, so a restart doesn't back up again. One taken before
        # backup_hour, by hand say, isn't that night's: the nightly one still runs at the hour.
        newest = newest_backup(backup_dir, clock())
        late = newest if newest and newest.hour >= backup_hour else None
        self.last_backup: date | None = late.date() if late else None

    def backup_due(self, now: datetime) -> bool:
        return now.hour >= self.backup_hour and self.last_backup != now.date()

    def once(self) -> None:
        """One round: a full ingest, or a fetch-only one while the last full ingest is still
        running; then a backup if one is due."""
        started = self.clock()
        overdue = self.running is not None
        try:
            if overdue:
                code = self.ingest(self.store.path, [*self.ingest_args, "--fetch-only"])
                if code != 0:
                    log.warning("fetch-only ingest exited with %s", code)
            else:
                self.running = self.start(self.store.path, self.ingest_args)
        except Exception:
            log.exception("couldn't run ingest")
        ended = self._wait_for_ingest(started + self.every)
        now = self.clock()
        if self.backup_due(now):
            self._nightly(now)
        self._check_alerts()
        if overdue and ended:
            return  # a long ingest just ended: the next one is already due
        wait = (started + self.every - self.clock()).total_seconds()
        if wait > 0:
            self.sleep(wait)

    def _nightly(self, now: datetime) -> None:
        """Delete old region notes and year-old answers, then back up. The notes go here too,
        so they go on a day no reader asks for a region, and both go before the backup copies
        them."""
        try:
            self.store.forget_wanted(now)
        except Exception:
            log.exception("couldn't delete old region notes")
        try:
            deleted = self.store.forget_old_answers(now)
        except Exception:
            log.exception("couldn't delete year-old feedback, reports and check-ins")
        else:
            if any(deleted.values()):
                log.info("deleted year-old answers, keeping weekly totals: %s", deleted)
        try:
            path = backup(self.store, self.backup_dir, self.keep_days, now)
        except Exception:
            log.exception("backup failed; trying again after the next ingest")
        else:
            self.last_backup = now.date()
            log.info("backup written: %s", path)

    def _check_alerts(self) -> None:
        """Send the emails to the editor that are due. A failure is only logged, and doesn't stop
        the other one: the next round tries again."""
        for alert in self.alerts:
            try:
                alert.check(self.clock())
            except Exception:
                log.exception("couldn't check whether to email the editor")

    def _wait_for_ingest(self, until: datetime) -> bool:
        """Wait for the full ingest to end, at most until `until`. Returns whether it has."""
        while self.running is not None:
            code = self.running.poll()
            if code is not None:
                if code != 0:
                    log.warning("ingest exited with %s", code)
                self.running = None
                break
            left = (until - self.clock()).total_seconds()
            if left <= 0:
                return False
            self.sleep(min(POLL_S, left))
        return True

    def run(self, rounds: int | None = None) -> None:
        """Loop forever, or for `rounds` rounds (tests)."""
        done = 0
        while rounds is None or done < rounds:
            self.once()
            done += 1
