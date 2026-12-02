from datetime import UTC, datetime
from pathlib import Path

import pytest

from signal_news.fetch import parse_feed
from signal_news.sources import SOURCES_BY_ID
from signal_news.store import Store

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
