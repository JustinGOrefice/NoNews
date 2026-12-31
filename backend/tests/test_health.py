"""/health reports a stalled ingest (#256) and backups that stopped (#386), not only whether the
API answers, and the feeds carry the newest story so the app can say so too (#270)."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from nonews import pipeline
from nonews.api import HealthLimits, create_app, ingest_health
from nonews.classify import Classifier
from nonews.env import hours
from nonews.fetch import RawArticle
from nonews.ops import backup, backup_folder
from tests.conftest import NOW
from tests.fakes import FakeClient, verdict_json

LIMITS = HealthLimits(
    fetch=timedelta(hours=3), publish=timedelta(hours=96), backup=timedelta(hours=48)
)


def _publish(store, aid, published_at, **verdict):
    """Store one article dated `published_at` and classify it with this verdict."""
    title = f"City council adopts 2027 water budget ({aid})"
    raw = RawArticle(aid, "example-news", f"https://example.org/{aid}", title, "", published_at)
    assert store.add_raw([raw], published_at) == 1
    client = FakeClient(verdict_json(**verdict))
    pipeline.classify_pending(store, Classifier(client), 50, pipeline.IngestReport())


def _backup_files(store, *names):
    """Put files with these names in the folder the worker backs up to."""
    folder = backup_folder(store.path)
    folder.mkdir()
    for name in names:
        (folder / name).write_text("a copy")


def test_a_running_worker_is_healthy(store):
    store.fetch_ok("example-news", NOW - timedelta(minutes=20))
    _publish(store, "a", NOW - timedelta(hours=5))
    backup(store, backup_folder(store.path), 7, NOW - timedelta(hours=21))
    report = ingest_health(store, NOW, NOW - timedelta(days=30), LIMITS)
    assert report == {
        "last_fetch": {
            "at": (NOW - timedelta(minutes=20)).isoformat(),
            "age_minutes": 20,
            "limit_minutes": 180,
            "ok": True,
        },
        "last_story": {
            "at": (NOW - timedelta(hours=5)).isoformat(),
            "age_minutes": 300,
            "limit_minutes": 96 * 60,
            "ok": True,
        },
        "last_backup": {
            "at": (NOW - timedelta(hours=21)).isoformat(),
            "age_minutes": 21 * 60,
            "limit_minutes": 48 * 60,
            "ok": True,
        },
    }


def test_the_newest_fetch_of_any_source_counts(store):
    store.fetch_ok("example-news", NOW - timedelta(hours=10))
    store.fetch_ok("example-herald", NOW - timedelta(hours=1))
    store.fetch_failed("example-herald", "timed out", NOW)  # a failure keeps its last_ok
    assert store.last_fetch() == NOW - timedelta(hours=1)


def test_fetching_stalls_after_its_limit(store):
    store.fetch_ok("example-news", NOW - timedelta(hours=3, minutes=1))
    _publish(store, "a", NOW - timedelta(hours=1))
    report = ingest_health(store, NOW, NOW - timedelta(days=30), LIMITS)
    assert (report["last_fetch"]["ok"], report["last_story"]["ok"]) == (False, True)


def test_publishing_stalls_after_its_limit(store):
    """Fetching works but nothing is published: classification keeps failing, for example."""
    store.fetch_ok("example-news", NOW)
    _publish(store, "a", NOW - timedelta(hours=97))
    report = ingest_health(store, NOW, NOW - timedelta(days=30), LIMITS)
    assert (report["last_fetch"]["ok"], report["last_story"]["ok"]) == (True, False)


def test_only_stories_in_the_feed_count(store):
    """Stories readers don't see (rejected, below the bar, retracted) or dated after now would
    hide a stall."""
    _publish(store, "listed", NOW - timedelta(days=2))
    _publish(store, "rejected", NOW - timedelta(hours=1), include=False, category="none")
    _publish(store, "minor", NOW - timedelta(hours=2), substance=2)
    _publish(store, "retracted", NOW - timedelta(hours=3))
    store.retract("retracted", "wrong", NOW)
    _publish(store, "future", NOW + timedelta(days=1))
    assert store.newest_listed(NOW) == NOW - timedelta(days=2)


def test_backups_stall_after_their_limit(store):
    """Ingest works but the nightly backup keeps failing. NOW is midnight on 2 December."""
    store.fetch_ok("example-news", NOW)
    _publish(store, "a", NOW)
    _backup_files(store, "nonews-20261128-0305.db", "nonews-20261129-2359.db")
    report = ingest_health(store, NOW, NOW - timedelta(days=30), LIMITS)
    assert [name for name, check in report.items() if not check["ok"]] == ["last_backup"]
    assert report["last_backup"]["age_minutes"] == 48 * 60 + 1


def test_only_finished_backups_count(store):
    """A half-written backup, another file and a time after now would hide a stall."""
    _backup_files(
        store,
        "nonews-20261130-0305.db",
        "nonews-20261201-0305.partial",
        "nonews-20261201-0335.db.partial",
        "nonews-before-upgrade.db",
        "nonews-20261399-0305.db",
        "nonews-20261203-0305.db",
        "notes.txt",
    )
    report = ingest_health(store, NOW, NOW - timedelta(days=30), LIMITS)
    assert report["last_backup"]["at"] == "2026-11-30T03:05:00+00:00"


@pytest.mark.parametrize("folder_is", ["missing", "a file", "unreadable"])
def test_a_backup_folder_that_cant_be_read_is_no_backup(store, folder_is):
    """/health answers all the same: 200 until the limit has passed since the API's start."""
    folder = backup_folder(store.path)
    if folder_is == "a file":
        folder.write_text("not a folder")
    elif folder_is == "unreadable":
        folder.mkdir(mode=0)
    answer = TestClient(create_app(store, health_limits=LIMITS)).get("/health")
    assert answer.status_code == 200
    assert answer.json()["last_backup"] == {
        "at": None,
        "age_minutes": None,
        "limit_minutes": 48 * 60,
        "ok": True,
    }
    later = ingest_health(store, NOW, NOW - timedelta(hours=49), LIMITS)
    assert later["last_backup"]["ok"] is False
    if folder_is == "unreadable":
        folder.chmod(0o700)  # so the test's files can be deleted


def test_health_answers_503_when_backups_stop_and_names_no_file(store):
    now = datetime.now(UTC)
    store.fetch_ok("example-news", now)
    _publish(store, "a", now - timedelta(hours=1))
    folder = backup_folder(store.path)
    api = TestClient(create_app(store, health_limits=LIMITS))
    old = backup(store, folder, 7, now - timedelta(hours=49))

    answer = api.get("/health")
    assert answer.status_code == 503
    assert answer.json()["ok"] is False
    assert answer.json()["last_backup"]["ok"] is False
    assert old.name not in answer.text
    assert str(folder.parent) not in answer.text
    assert api.get("/health/live").status_code == 200

    backup(store, folder, 7, now)
    assert api.get("/health").status_code == 200


def test_a_new_database_counts_from_the_apis_start(store):
    """Nothing fetched, listed or backed up yet: healthy until a limit has passed since the API
    started, so a worker that never ran is noticed too."""
    started = NOW - timedelta(hours=2)
    report = ingest_health(store, NOW, started, LIMITS)
    nothing = {"at": None, "age_minutes": None, "limit_minutes": 180, "ok": True}
    assert report["last_fetch"] == nothing
    assert report["last_story"]["ok"]
    assert report["last_backup"]["ok"]

    later = ingest_health(store, started + timedelta(hours=4), started, LIMITS)
    assert (later["last_fetch"]["ok"], later["last_story"]["ok"]) == (False, True)
    third_day = ingest_health(store, started + timedelta(hours=49), started, LIMITS)
    assert (third_day["last_story"]["ok"], third_day["last_backup"]["ok"]) == (True, False)
    fifth_day = ingest_health(store, started + timedelta(hours=97), started, LIMITS)
    assert not fifth_day["last_story"]["ok"]


def test_health_answers_503_on_a_stall_and_live_still_answers(store):
    now = datetime.now(UTC)
    store.fetch_ok("example-news", now - timedelta(hours=4))
    _publish(store, "a", now - timedelta(hours=1))
    api = TestClient(create_app(store, health_limits=LIMITS))

    answer = api.get("/health")
    assert answer.status_code == 503
    body = answer.json()
    assert body["ok"] is False
    assert body["last_fetch"]["ok"] is False
    assert body["last_story"]["ok"] is True
    assert body["articles"] == {"included": 1}
    assert "cache-control" not in answer.headers
    # Docker's healthcheck: a stalled worker mustn't make the API itself unhealthy.
    assert (api.get("/health/live").status_code, api.get("/health/live").json()) == (
        200,
        {"ok": True},
    )

    store.fetch_ok("example-news", now)
    assert api.get("/health").json()["ok"] is True


def test_a_new_server_answers_200(store):
    """The image's first start (CI's check, and a new server before its first ingest)."""
    answer = TestClient(create_app(store)).get("/health")
    assert answer.status_code == 200
    assert answer.json()["ok"] is True


def test_limits_come_from_the_environment(monkeypatch):
    assert HealthLimits.from_env() == LIMITS
    monkeypatch.setenv("NONEWS_HEALTH_FETCH_HOURS", "1.5")
    monkeypatch.setenv("NONEWS_HEALTH_PUBLISH_HOURS", " 48 ")
    monkeypatch.setenv("NONEWS_HEALTH_BACKUP_HOURS", "87600")
    assert HealthLimits.from_env() == HealthLimits(
        timedelta(hours=1.5), timedelta(hours=48), timedelta(days=3650)
    )


@pytest.mark.parametrize("value", ["0", "-2", "3h", "nan", "inf"])
def test_a_mistyped_limit_stops_the_api_at_start(monkeypatch, value):
    monkeypatch.setenv("NONEWS_HEALTH_FETCH_HOURS", value)
    with pytest.raises(ValueError, match="NONEWS_HEALTH_FETCH_HOURS"):
        hours("NONEWS_HEALTH_FETCH_HOURS", default=3)


def test_feeds_carry_the_newest_story_in_any_section(store):
    """The app says "No new stories since …" from this (#270): a quiet section alone can't
    tell a stall, so every section's feed carries the newest story of all of them."""
    now = datetime.now(UTC)
    _publish(store, "law", now - timedelta(days=3))
    _publish(store, "study", now - timedelta(hours=30), category="deep_dives")
    _publish(store, "minor", now - timedelta(hours=1), category="good_news", substance=2)
    api = TestClient(create_app(store, health_limits=LIMITS))

    newest = (now - timedelta(hours=30)).isoformat()
    for path in ("/v1/feed/decisions", "/v1/feed/good_news", "/v1/feed/sports"):
        answer = api.get(path, params={"region": "us-oh"})
        assert answer.json()["newest_story_at"] == newest
        # The same for every reader: the answer may still be reused.
        assert answer.headers["cache-control"] == "public, max-age=60"
    # On an earlier page too.
    earlier = api.get("/v1/feed/decisions", params={"before": now.isoformat()}).json()
    assert earlier["newest_story_at"] == newest
    assert api.get("/health").json()["last_story"]["at"] == newest


def test_a_feed_with_no_stories_anywhere_says_null(store):
    answer = TestClient(create_app(store)).get("/v1/feed/good_news").json()
    assert answer == {
        "items": [],
        "next_cursor": None,
        "newest_story_at": None,
        "newest_story_day": None,
    }
