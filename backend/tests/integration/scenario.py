"""One ingest run end to end, shared by the recorder (live services) and the tests (recordings).

Everything real except Claude, the clock and the news outlet:
- The Federal Register's feed, Open States, the Federal Register, GovInfo, Congress.gov and
  CourtListener are reached through `urlopen` and `http`, which are live when recording and
  replayed in tests.
- The news outlet is a stand-in (tests/outlets.py) whose feed is made up here (OUTLET_STORIES),
  so no outlet's text is kept in the repository (#440). Its stories go through the whole
  pipeline: their document lookups are real requests, recorded and replayed like the rest.
- Claude calls (classifier, local screen, matcher, document finder) go to scripted stand-ins
  that decide from a hash of the headline, so the same input always gets the same answer.
- The clock is frozen at the recording time, so date windows match the recorded requests.
"""

from __future__ import annotations

import hashlib
import html
import io
import json
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from email.message import Message
from email.utils import format_datetime
from types import SimpleNamespace
from typing import Any
from unittest import mock
from urllib.response import addinfourl

import httpx

from nonews import classify, fetch, pipeline, states
from nonews.classify import Classifier
from nonews.documents import Congress, CourtListener, DocumentFinder, FederalRegister
from nonews.local_screen import HaikuScreen
from nonews.merge import ClaudeMatcher
from nonews.sources import SOURCES, SOURCES_BY_ID, STATE_SOURCES
from nonews.store import Store
from tests import outlets
from tests.fakes import fake_usage

FEEDS = ("federal-register-significant",)  # recorded from the live feeds
# A stand-in national outlet: not a primary source, so its Decisions stories are looked up in
# the official databases, and merged with each other.
OUTLET = "example-news"
# The outlet's feed: made-up stories, none of which happened, each published this long before
# the run. The scripted classifier leaves out the ferry timetable and takes the rest. The last is
# another version of the one before it, so the two merge. The finder searches each headline's two
# longest words (ScriptedFinder): in the recording, the bill search and the court ruling search
# each find a document. The two Federal Register answers for the zorbleflax story's made-up words
# were written by hand, as the Federal Register words its answer when nothing matches; the next
# recording replaces them.
OUTLET_STORIES = (
    (
        "Supreme Cheese Guild asks bakers to register by Friday",
        "The made-up guild wants a list of every bakery that sells its cheese.",
        timedelta(minutes=135),
    ),
    (
        "Glorbaxian council sets new zorbleflax rules",
        "An invented council limits how much zorbleflax a farm may grow.",
        timedelta(minutes=125),
    ),
    (
        "Glimmer Isles ferry timetable changes for the winter",
        "Ferries to the made-up islands will run later on weekdays until March.",
        timedelta(minutes=115),
    ),
    (
        "Republicans and Democrats in the Glimmer Isles government agree on a budget",
        "Both parties in the made-up islands' parliament voted for the spending plan.",
        timedelta(minutes=105),
    ),
    (
        "California election test counts pretend ballots in an hour",
        "A made-up trial run of a vote count finished its pretend ballots in an hour.",
        timedelta(minutes=35),
    ),
    (
        "Pretend ballots counted in an hour in California election test",
        "Another made-up report of the same trial run of a vote count.",
        timedelta(minutes=20),
    ),
)
STATES = ("ny", "oh", "ma")
PER_SOURCE = 6
STATE_LOOKBACK = timedelta(days=14)

# Document kinds the finder stand-in assigns, in turn, so every database is searched.
DOC_KINDS = ("us_bill", "federal_rule", "federal_court_ruling", "executive_order", "none")


def score(text: str) -> int:
    """A stable number from 0 to 255 for a piece of text."""
    return hashlib.sha256(text.encode()).digest()[0]


def _message(payload: dict[str, Any]) -> SimpleNamespace:
    block = SimpleNamespace(type="text", text=json.dumps(payload))
    return SimpleNamespace(
        stop_reason="end_turn", content=[block], model="scripted", usage=fake_usage()
    )


def _sent(kwargs: dict[str, Any]) -> dict[str, Any]:
    content: str = kwargs["messages"][0]["content"]
    loaded: dict[str, Any] = json.loads(content)
    return loaded


class ScriptedClassifier:
    """Includes about two thirds of stories, in the section their source leans to."""

    def __init__(self) -> None:
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._create))
        self.by_name = {s.name: s for s in (*SOURCES, *STATE_SOURCES, *outlets.STAND_INS)}

    def _create(self, **kwargs: Any) -> SimpleNamespace:
        sent = _sent(kwargs)
        source = self.by_name[sent["source"]]
        headline = sent["headline"]
        include = score(headline) < 170
        region = source.scope or "us"
        return _message(
            {
                "include": include,
                "category": source.leaning_category if include else "none",
                "reject_reason": "none" if include else "trivial",
                "neutral_headline": headline[:90] if include else "",
                "summary": f"Summary of: {headline}"[:300] if include else "",
                "why_it_matters": "It changes something for readers." if include else "",
                "substance": 3 + score(headline) % 3 if include else 1,
                "sensationalism": 1,
                "topics": ["government"] if include else [],
                "leagues": ["nfl"] if include and source.leaning_category == "sports" else [],
                "teams": [],
                "regions": [region] if include else [],
            }
        )


class ScriptedScreen:
    """Passes every other local law that the free title rules let through, the first one
    included: any recording with two such laws has one of each, whatever their titles."""

    def __init__(self) -> None:
        self.messages = SimpleNamespace(create=self._create)
        self.calls = 0

    def _create(self, **kwargs: Any) -> SimpleNamespace:
        self.calls += 1
        return _message({"significant": self.calls % 2 == 1})


class ScriptedMatcher:
    """Says the new story is the first candidate: text similarity already chose them."""

    def __init__(self) -> None:
        self.messages = SimpleNamespace(create=self._create)
        self.calls = 0

    def _create(self, **kwargs: Any) -> SimpleNamespace:
        self.calls += 1
        return _message({"same_as": 1})


class ScriptedFinder:
    """Identifies each story's document as the next kind in DOC_KINDS, searches the headline's
    two longest words, and picks the first result."""

    def __init__(self) -> None:
        self.messages = SimpleNamespace(create=self._create)
        self.identified = 0

    def _create(self, **kwargs: Any) -> SimpleNamespace:
        sent = _sent(kwargs)
        if "results" in sent:  # pick
            return _message({"result": 1})
        headline = sent["headline"]
        kind = DOC_KINDS[self.identified % len(DOC_KINDS)]
        self.identified += 1
        # Ties broken by the word itself: set order changes from one process to the next.
        words = sorted(
            {w.strip(".,:;'\"?!()") for w in headline.split()}, key=lambda w: (len(w), w)
        )
        words = words[-2:]
        query = " ".join(sorted(words))
        return _message(
            {
                "kind": kind,
                "name": "",
                "number": "",
                "issuer": "",
                "search_queries": [query] if kind != "none" else [],
            }
        )


class _FrozenDatetime(datetime):
    now_at: datetime

    @classmethod
    def now(cls, tz: Any = None) -> datetime:  # type: ignore[override]
        return cls.now_at if tz is None else cls.now_at.astimezone(tz)


@contextmanager
def frozen(now: datetime) -> Iterator[None]:
    """Freeze the clock the pipeline and the Open States client read."""
    clock = type("Frozen", (_FrozenDatetime,), {"now_at": now})
    with (
        mock.patch.object(pipeline, "datetime", clock),
        mock.patch.object(states, "datetime", clock),
    ):
        yield


def outlet_feed(now: datetime) -> bytes:
    """The stand-in outlet's RSS feed at `now`: OUTLET_STORIES, newest first."""
    home = SOURCES_BY_ID[OUTLET].homepage
    items = []
    for title, summary, age in sorted(OUTLET_STORIES, key=lambda story: story[2]):
        slug = "-".join(title.lower().split())
        items.append(
            f"<item><title>{html.escape(title)}</title><link>{home}/stories/{slug}</link>"
            f"<description>{html.escape(summary)}</description>"
            f"<pubDate>{format_datetime(now - age)}</pubDate></item>"
        )
    return (
        '<?xml version="1.0" encoding="utf-8"?><rss version="2.0"><channel>'
        f"<title>Example News</title><link>{home}</link>"
        "<description>Made-up stories for NoNews's tests. None of them happened.</description>"
        f"{''.join(items)}</channel></rss>"
    ).encode()


def run(  # noqa: PLR0913 - keyword-only settings
    store: Store,
    *,
    now: datetime,
    http: httpx.Client,
    urlopen: Callable[..., Any],
    keys: dict[str, str],
    gap_s: float = 0.0,
    sleep: Callable[[float], None] = lambda s: None,
) -> tuple[pipeline.IngestReport, ScriptedMatcher]:
    """Run one ingest over the scenario's feeds and states."""
    assert now.tzinfo is UTC
    outlets.register()  # also when recording, which runs without the tests' conftest.py
    outlet = SOURCES_BY_ID[OUTLET]

    def read_feed(req: Any, timeout: float | None = None) -> Any:
        if req.full_url == outlet.feed_url:  # made up: never fetched, never recorded
            return addinfourl(io.BytesIO(outlet_feed(now)), Message(), req.full_url, 200)
        return urlopen(req, timeout=timeout)

    matcher = ScriptedMatcher()
    finder = DocumentFinder(
        [
            FederalRegister(http),
            Congress(keys["CONGRESS_API_KEY"], http),
            CourtListener(keys["COURTLISTENER_TOKEN"], http),
        ],
        client=ScriptedFinder(),  # type: ignore[arg-type]
    )
    state_sources = tuple(SOURCES_BY_ID[f"{code}-legislature"] for code in STATES)
    # Readers in each state, so their laws are classified (#116).
    store.want({f"us-{code}" for code in STATES}, now)
    with (
        frozen(now),
        # Feeds are read through fetch's own opener, which checks redirects (#425).
        mock.patch.object(fetch, "_OPENER", SimpleNamespace(open=read_feed)),
        mock.patch.object(pipeline, "STATE_SOURCES", state_sources),
        # Open States records signatures a few days late: look back further than production.
        mock.patch.object(pipeline, "STATE_LOOKBACK", STATE_LOOKBACK),
        # One call per article, without the slant reviewer: batches are covered by unit tests.
        mock.patch.object(classify, "BATCH", False),
        mock.patch.object(classify, "REVIEW", False),
    ):
        report = pipeline.run_ingest(
            store,
            Classifier(ScriptedClassifier()),  # type: ignore[arg-type]
            per_source=PER_SOURCE,
            sources=(*(SOURCES_BY_ID[s] for s in FEEDS), outlet),
            matcher=ClaudeMatcher(matcher),  # type: ignore[arg-type]
            documents=finder,
            states=states.OpenStates(keys["OPENSTATES_API_KEY"], http, gap_s=gap_s, sleep=sleep),
            screen=HaikuScreen(ScriptedScreen()),  # type: ignore[arg-type]
        )
    return report, matcher
