import os
import shutil
import tempfile
from datetime import UTC, datetime
from pathlib import Path

import pytest

from nonews import classify
from nonews.fetch import parse_feed
from nonews.sources import SOURCES_BY_ID
from nonews.store import Store
from tests import outlets

FIXTURES = Path(__file__).parent / "fixtures"
NOW = datetime(2026, 12, 2, tzinfo=UTC)
RAM_DIR = Path("/dev/shm")  # noqa: S108 - a parent for mkdtemp, which makes a private folder
RAM_TMP = pytest.StashKey[Path]()

outlets.register()


@pytest.hookimpl(tryfirst=True)
def pytest_configure(config: pytest.Config) -> None:
    """Put test databases on a RAM disk where there is one. Every store call commits, and each
    commit waits for a disk sync; on a slow disk that turns seconds into minutes (#111). Runs
    before pytest reads --basetemp, and leaves one given on the command line alone."""
    if config.option.basetemp or not os.access(RAM_DIR, os.W_OK):
        return
    temp = tempfile.mkdtemp(prefix="nonews-pytest-", dir=RAM_DIR)
    config.option.basetemp = temp
    config.stash[RAM_TMP] = Path(temp)
    config.add_cleanup(lambda: shutil.rmtree(temp, ignore_errors=True))


@pytest.fixture
def source():
    return SOURCES_BY_ID["example-news"]


@pytest.fixture
def raw_articles(source):
    return parse_feed(source, (FIXTURES / "sample_feed.xml").read_bytes(), NOW)


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "test.db")


@pytest.fixture(autouse=True)
def _no_real_keys(monkeypatch):
    """Keep tests off real services: ignore backend/.env and any keys in the shell."""
    from nonews import cli

    monkeypatch.setattr(cli, "load_env_file", lambda *a, **k: None)
    for key in (
        "OPENSTATES_API_KEY",
        "CONGRESS_API_KEY",
        "COURTLISTENER_TOKEN",
        "BALLDONTLIE_API_KEY",
        "FOOTBALL_DATA_API_KEY",
        "CFBD_API_KEY",
        "NONEWS_SMTP_HOST",  # the editor's email about reports (alerts.py): never real mail
    ):
        monkeypatch.delenv(key, raising=False)


@pytest.fixture(autouse=True)
def _one_call_per_article(monkeypatch):
    """Tests opt in to the reviewer, batches and cache warming explicitly, whatever the
    production defaults and the shell's settings."""
    monkeypatch.setattr(classify, "REVIEW", False)
    monkeypatch.setattr(classify, "BATCH", False)
    monkeypatch.setattr(classify, "WARM", False)
