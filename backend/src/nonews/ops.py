"""Running NoNews on a server: one ingest at a time, nightly backups, and the worker loop that
schedules both (wiki: Hosting)."""

from __future__ import annotations

import fcntl
import logging
import subprocess
import sys
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from .store import Store

log = logging.getLogger(__name__)

BACKUP_GLOB = "nonews-*.db"


@contextmanager
def ingest_lock(db: str) -> Iterator[bool]:
    """Hold the ingest lock for this database, if no other ingest holds it. Yields whether it
    was acquired. An ingest can take hours (batches), and two at once would classify the same
    articles twice. The lock goes away with the process, so a crash never leaves it stuck."""
    with Path(f"{db}.ingest.lock").open("a") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            yield False
            return
        try:
            yield True
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def backup(store: Store, folder: Path, keep_days: int, now: datetime) -> Path:
    """Write a consistent snapshot to `folder`, then delete snapshots older than `keep_days`."""
    folder.mkdir(parents=True, exist_ok=True)
    dest = folder / f"nonews-{now:%Y%m%d-%H%M}.db"
    partial = dest.with_suffix(".partial")
    store.backup(partial)
    partial.replace(dest)  # never leave a half-written file that looks like a backup
    cutoff = f"nonews-{now - timedelta(days=keep_days):%Y%m%d-%H%M}.db"
    for old in folder.glob(BACKUP_GLOB):
        if old.name < cutoff:
            old.unlink()
    return dest


def run_ingest_process(db: str, extra: list[str]) -> int:
    """Run `nonews ingest` as its own process, so a crash or a leak can't take the worker down."""
    cmd = [sys.executable, "-m", "nonews.cli", "--db", db, "ingest", *extra]
    return subprocess.run(cmd, check=False).returncode  # noqa: S603 - our own CLI, fixed args


class Worker:
    """Runs ingest every `every` minutes and a backup once a day after `backup_hour` (UTC).

    If an ingest runs longer than `every`, the next one starts as soon as it ends. Errors are
    logged and the loop carries on: the next run picks up whatever was left pending.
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
        ingest: Callable[[str, list[str]], int] = run_ingest_process,
    ) -> None:
        self.store, self.every, self.backup_hour = store, every, backup_hour
        self.backup_dir, self.keep_days, self.ingest_args = backup_dir, keep_days, ingest_args
        self.clock, self.sleep, self.ingest = clock, sleep, ingest
        self.last_backup: date | None = self._latest_backup_day()

    def _latest_backup_day(self) -> date | None:
        """The day of the newest backup on disk, so a restart doesn't back up again."""
        names = sorted(p.name for p in self.backup_dir.glob(BACKUP_GLOB))
        if not names:
            return None
        try:
            return datetime.strptime(names[-1][7:15], "%Y%m%d").date()  # noqa: DTZ007
        except ValueError:
            return None

    def backup_due(self, now: datetime) -> bool:
        return now.hour >= self.backup_hour and self.last_backup != now.date()

    def once(self) -> None:
        """One round: an ingest, then a backup if one is due."""
        started = self.clock()
        try:
            code = self.ingest(self.store.path, self.ingest_args)
        except Exception:
            log.exception("couldn't run ingest")
        else:
            if code != 0:
                log.warning("ingest exited with %s", code)
        now = self.clock()
        if self.backup_due(now):
            try:
                path = backup(self.store, self.backup_dir, self.keep_days, now)
            except Exception:
                log.exception("backup failed; trying again after the next ingest")
            else:
                self.last_backup = now.date()
                log.info("backup written: %s", path)
        wait = (started + self.every - self.clock()).total_seconds()
        if wait > 0:
            self.sleep(wait)

    def run(self, rounds: int | None = None) -> None:
        """Loop forever, or for `rounds` rounds (tests)."""
        done = 0
        while rounds is None or done < rounds:
            self.once()
            done += 1
