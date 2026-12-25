"""The whole ingest, run against recorded responses from the real feeds and APIs, and a made-up
news outlet's feed (scenario.OUTLET_STORIES), then the API on the database it produced.
Re-record with: uv run python -m tests.integration.record

The assertions are invariants, computed from the recording itself, so a new recording needs no
new expectations.
"""

import json
import re
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from fastapi.testclient import TestClient

from nonews import yields
from nonews.api import create_app
from nonews.sources import SOURCES_BY_ID, US_STATES
from nonews.store import BAR, Store
from tests.integration import record, recordings, scenario
from tests.integration.recordings import DIR, Recordings

CATEGORIES = ("decisions", "good_news", "deep_dives", "sports")
KEYS = {"OPENSTATES_API_KEY": "k", "CONGRESS_API_KEY": "k", "COURTLISTENER_TOKEN": "k"}


class Run:
    def __init__(self, tmp_path_factory):
        self.rec = Recordings.load()
        self.now = datetime.fromisoformat(self.rec.now)
        self.store = Store(tmp_path_factory.mktemp("recorded") / "nonews.db")
        self.requests: list[httpx.Request] = []
        self.report, self.matcher = self.ingest()
        self.api = TestClient(create_app(self.store))

    def ingest(self):
        replay = self.rec.transport()

        def handle(request):
            self.requests.append(request)
            return replay.handle_request(request)

        http = httpx.Client(transport=httpx.MockTransport(handle))
        return scenario.run(
            self.store, now=self.now, http=http, urlopen=self.rec.urlopen, keys=KEYS
        )

    def feed(self, category, **params):
        response = self.api.get(f"/v1/feed/{category}", params={"limit": 100, **params})
        assert response.status_code == 200
        return response.json()["items"]

    def every_feed(self):
        """Each section, as everyone sees it and as readers in each state see it."""
        regions = [None, *(f"us-{code}" for code in scenario.STATES)]
        return {
            (category, region): self.feed(category, **({"region": region} if region else {}))
            for category in CATEGORIES
            for region in regions
        }


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    return Run(tmp_path_factory)


def test_every_source_was_read(run):
    assert run.report.source_errors == {}
    feeds = {SOURCES_BY_ID[s].feed_url for s in scenario.FEEDS}
    assert feeds <= set(run.rec.feeds)
    with run.store._conn() as conn:
        read = {r[0] for r in conn.execute("SELECT DISTINCT source_id FROM articles")}
    assert {*scenario.FEEDS, scenario.OUTLET} <= read
    # The outlet's feed is made up: no outlet's text is in the recording (#440).
    assert SOURCES_BY_ID[scenario.OUTLET].feed_url not in run.rec.feeds
    laws = [r for r in run.requests if r.url.host == "v3.openstates.org"]
    asked = {r.url.params["jurisdiction"].split(":")[-1].split("/")[0] for r in laws}
    assert asked == set(scenario.STATES)


def test_every_article_was_decided(run):
    report = run.report
    assert run.store.stats().get("pending", 0) == 0
    decided = report.included + report.rejected + report.prefiltered + report.screened_out
    assert decided == report.new
    assert report.failed == 0
    assert report.classifier_error is None


def test_the_sources_report_accounts_for_what_ingest_decided(run):
    """`nonews sources` reads what the pipeline wrote (#115): every rule and verdict it counted."""
    r = yields.report(run.store, run.now + timedelta(minutes=5))
    every = r.totals()[-1][1]
    assert every.fetched == run.report.new
    assert every.prefiltered + every.title_rules == run.report.prefiltered
    assert every.title_rules >= 1, "the recording has no law rejected by its title"
    assert every.screened_out == run.report.screened_out >= 1
    assert (every.classified, every.included) == (
        run.report.included + run.report.rejected,
        run.report.included,
    )


def test_state_laws_reach_only_readers_in_that_state(run):
    feeds = run.every_feed()
    local = {
        (category, region): [i for i in items if i["source"].get("scope")]
        for (category, region), items in feeds.items()
    }
    assert any(local.values()), "the recording has no state law that passed the screen"
    for (category, region), items in local.items():
        for item in items:
            assert region == item["source"]["scope"]  # never in another state's feed or everyone's
            code = region.removeprefix("us-")
            assert item["source"]["id"] == f"{code}-legislature"
            assert item["headline"].startswith(US_STATES[code])
            assert category == "decisions"


def test_feeds_keep_the_quality_bar_and_order(run):
    for items in run.every_feed().values():
        for i in items:
            least_substance, most_sensationalism = BAR[i["category"]]
            assert i["substance"] >= least_substance
            assert i["sensationalism"] <= most_sensationalism
        times = [i["listed_at"] for i in items]
        assert times == sorted(times, reverse=True)


def test_merged_versions_show_on_one_story(run):
    assert run.report.merged == run.matcher.calls  # the scripted matcher always says "same"
    assert run.report.merged >= 1, "the made-up outlet's last two stories should merge"
    stories = {i["id"]: i for items in run.every_feed().values() for i in items}
    versions = [a["id"] for i in stories.values() for a in i["also"]]
    assert len(versions) == run.report.merged
    shown = [*stories, *versions]
    assert len(shown) == len(set(shown))  # a version shows once, on one story
    for story in stories.values():  # versions never cross from one state, or national, to another
        assert {a["source"].get("scope") for a in story["also"]} <= {story["source"].get("scope")}


def test_documents_link_to_official_databases(run):
    report = run.report
    assert report.documents_failed == 0
    assert report.documents_linked >= 1, "the recording has no linked document"
    linked = [i for i in run.feed("decisions") if i["document"]]
    hosts = {"www.federalregister.gov", "www.congress.gov", "www.courtlistener.com"}
    # Two versions of one story can each find a document; the feed shows the story once.
    with run.store._conn() as conn:
        stories = conn.execute(
            "SELECT count(DISTINCT coalesce(story_id, id)) FROM articles WHERE document IS NOT NULL"
        ).fetchone()[0]
    assert len(linked) == stories
    for item in linked:
        doc = item["document"]
        assert httpx.URL(doc["url"]).host in hosts
        assert doc["database"] in {"the Federal Register", "Congress.gov", "CourtListener"}
        page = run.api.get(f"/v1/articles/{item['id']}").json()
        assert page["document"] == doc


def test_a_second_run_changes_nothing_and_asks_less(run):
    before = len(run.requests)
    report, _ = run.ingest()
    again = run.requests[before:]
    assert (report.new, report.included, report.merged, report.documents_linked) == (0, 0, 0, 0)
    assert not [r for r in again if r.url.host == "v3.openstates.org"]  # states: once a day
    assert not again  # documents already found or not found today: nothing to look up


def test_the_recording_holds_no_email_address():
    """The fixtures are public: record.py removes addresses a document quotes."""
    rec = Recordings.load()
    texts = [json.dumps(rec.http)] + [
        (DIR / "feeds" / name).read_text(errors="replace") for name in rec.feeds.values()
    ]
    assert not [m for t in texts for m in re.findall(record.EMAIL, t)]


def test_scrub_removes_addresses_wherever_they_are():
    body = {"text": "Via email only: a.b+c@example.org", "n": 3, "list": ["x@y.gov", None]}
    assert record.scrub(body) == {
        "text": "Via email only: [email removed]",
        "n": 3,
        "list": ["[email removed]", None],
    }
    assert record.scrub(b"<author>me@site.com</author>") == b"<author>[email removed]</author>"
    image = "https://cdn.example.org/logo@2x.png and photo@3x.JPG"
    assert record.scrub(image) == image


def test_recording_sees_the_responses_as_they_will_be_replayed():
    """A request built from a scrubbed field during recording is then one the recording has."""
    recorder = record.Recorder()
    recorder.live = httpx.MockTransport(lambda req: httpx.Response(200, json={"to": "me@x.org"}))
    answer = httpx.Client(transport=recorder).get("https://api.example/x").json()
    assert answer == {"to": "[email removed]"} == next(iter(recorder.saved.values()))["json"]


def test_a_new_recording_keeps_the_pages_saved_beside_it(tmp_path, monkeypatch):
    """recorded/ also holds pages saved by hand (gazette/, for test_canada_gazette.py):
    re-recording replaces only what it records."""
    page = tmp_path / "gazette" / "year-2026.html"
    page.parent.mkdir()
    page.write_bytes(b"<p>saved by hand</p>")
    old_feed = tmp_path / "feeds" / "000000000000.xml"
    old_feed.parent.mkdir()
    old_feed.write_bytes(b"<rss>last time</rss>")
    url = "https://example.org/feed.xml"
    exchange = {"status": 200, "json": {"ok": True}, "text": None}
    now = datetime(2026, 12, 21, 12, tzinfo=UTC)

    record.save(tmp_path, {"key": exchange}, {url: b"<rss>this time</rss>"}, now)

    assert page.read_bytes() == b"<p>saved by hand</p>"
    assert not old_feed.exists()  # a feed no longer recorded goes
    monkeypatch.setattr(recordings, "DIR", tmp_path)
    rec = Recordings.load()  # and the tests replay what was saved
    assert (rec.now, rec.http) == (now.isoformat(), {"key": exchange})
    assert rec.urlopen(url).read() == b"<rss>this time</rss>"
