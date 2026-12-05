from datetime import UTC, datetime
from pathlib import Path

import pytest

from nonews import classify
from nonews.fetch import parse_feed
from nonews.sources import SOURCES_BY_ID
from nonews.store import Store

FIXTURES = Path(__file__).parent / "fixtures"
NOW = datetime(2026, 12, 2, tzinfo=UTC)


@pytest.fixture
def source():
    return SOURCES_BY_ID["npr-politics"]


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
    ):
        monkeypatch.delenv(key, raising=False)


@pytest.fixture(autouse=True)
def _one_call_per_article(monkeypatch):
    """Tests opt in to the reviewer and batches explicitly, whatever the production defaults."""
    monkeypatch.setattr(classify, "REVIEW", False)
    monkeypatch.setattr(classify, "BATCH", False)
