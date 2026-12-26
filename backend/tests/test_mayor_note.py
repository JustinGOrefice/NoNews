"""The "waiting for the mayor" note (#273): which city decisions carry it, until when, and that
the day reaches the feed and the story's page."""

import sqlite3
from dataclasses import replace
from datetime import date

import pytest
from fastapi.testclient import TestClient

from nonews import pipeline
from nonews.api import create_app
from nonews.cities import PRESENTED_WITHIN_DAYS, mayor_until
from nonews.classify import Verdict
from nonews.fetch import RawArticle
from nonews.sources import CITIES, CITIES_BY_SLUG
from nonews.store import Store
from tests.conftest import NOW
from tests.test_cities import (
    CHICAGO,
    NYC,
    SEATTLE,
    SINCE,
    TODAY,
    elms,
    elms_matter,
    legistar,
    matter,
)

PASSED = date(2026, 12, 1)
NO_VETO = {"houston", "mesa", "oakland", "phoenix", "sacramento", "sanjose"}


def until(slug, kind, status="Passed", title="An ordinance"):
    return mayor_until(CITIES_BY_SLUG[slug], kind, status, title, PASSED)


def test_a_decision_waits_for_the_mayors_days_plus_the_days_to_reach_the_mayor():
    assert PRESENTED_WITHIN_DAYS == 5
    assert until("seattle", "Ordinance (Ord)") == date(2026, 12, 16)  # 10 days, plus 5
    assert until("nyc", "Introduction") == date(2027, 1, 5)  # 30 days, plus 5
    assert until("chicago", "Ordinance") == date(2027, 1, 5)


def test_cities_without_a_mayoral_veto_never_wait():
    assert {c.slug for c in CITIES if c.veto_days is None} == NO_VETO
    assert until("houston", "Ordinance") is None
    assert until("phoenix", "Ordinance-G") is None


@pytest.mark.parametrize(
    ("slug", "kind", "waits"),
    [
        ("seattle", "Resolution (Res)", False),  # only ordinances go to Seattle's mayor
        ("denver", "Bill", True),
        ("denver", "Resolution", False),
        ("nyc", "Resolution", False),
        ("newark", "Ordinance", True),
        ("newark", "Resolution", False),
        ("richmond", "Resolution", False),
        ("philadelphia", "Bill", True),
        ("philadelphia", "Resolution", False),
        ("milwaukee", "Resolution", True),
        ("milwaukee", "Budget", False),  # the mayor vetoes lines of it, not the budget (#285)
        ("pittsburgh", "Resolution", True),
    ],
)
def test_only_the_types_a_mayor_can_veto_wait(slug, kind, waits):
    assert (until(slug, kind) is not None) is waits


@pytest.mark.parametrize(
    ("status", "waits"),
    [
        ("Passed", True),
        ("Enacted (Mayor's Desk for Signature)", True),  # New York: not signed yet
        ("Enacted", False),  # signed, or law without a signature
        ("Signed", False),  # Chicago
        ("Signed by the Mayor", False),
        # The mayor has sent it back. Not a veto: cities with this have "vetoed" too (#285).
        ("Returned Unsigned by Mayor", False),
        ("Passed Unsigned by Mayor", False),  # Saint Paul
        ("Passed Over the Mayor's Veto", False),
        ("Veto Overridden", False),  # the mayor has acted, and the council has answered
        ("Passed with Line Item(s) Veto", False),  # Saint Paul: signed, less the struck lines
    ],
)
def test_a_status_that_says_the_mayor_acted_ends_the_wait(status, waits):
    assert (until("nyc", "Introduction", status) is not None) is waits


def test_fresno_waits_only_for_items_its_titles_mark():
    assert until("fresno", "Action Item", title="Rezone 12 acres (Subject to Mayor's Veto)")
    assert until("fresno", "Action Item", title="Approve the minutes") is None


def test_every_veto_type_is_one_of_the_citys_decision_types():
    for city in CITIES:
        assert (city.veto_types or frozenset()) <= city.types, city.slug
        assert city.veto_days is not None or not (city.veto_types or city.veto_title), city.slug


def test_legistar_and_elms_items_carry_the_day():
    client, _ = legistar([matter(1), matter(2, kind="Resolution (Res)", status="Adopted")])
    ordinance, resolution = client.passed(SEATTLE, SINCE, TODAY)
    assert ordinance.mayor_until == date(2026, 12, 16)
    assert resolution.mayor_until is None

    nyc, _ = legistar(
        [
            matter(1, kind="Introduction", status="Enacted (Mayor's Desk for Signature)"),
            matter(2, kind="Introduction", status="Enacted"),
        ],
        tokens={"nyc": "token"},
    )
    assert [a.mayor_until for a in nyc.passed(NYC, SINCE, TODAY)] == [date(2027, 1, 5), None]

    chicago, _ = elms([[elms_matter(1, status="Passed"), elms_matter(2, status="Signed")]])
    assert [a.mayor_until for a in chicago.passed(CHICAGO, SINCE, TODAY)] == [
        date(2027, 1, 5),
        None,
    ]


def publish(store, article):
    store.add_raw([article], NOW)
    verdict = Verdict(
        include=True, category="decisions", reject_reason="none", neutral_headline=article.title,
        summary="A summary.", why_it_matters="It matters.", substance=4, sensationalism=1,
        topics=[], leagues=[], teams=[], regions=[],
    )  # fmt: skip
    assert store.save_verdict(article.id, verdict, "test", "test-model")


def test_the_day_reaches_the_feed_and_the_storys_page(store):
    client, _ = legistar([matter(1), matter(2, kind="Resolution (Res)", status="Adopted")])
    ordinance, resolution = client.passed(SEATTLE, SINCE, TODAY)
    publish(store, ordinance)
    publish(store, resolution)
    national = RawArticle("n1", "example-news", "https://example.org/n1", "Farm bill", "", NOW)
    publish(store, national)
    api = TestClient(create_app(store))

    items = api.get("/v1/feed/decisions", params={"region": "us-wa-seattle"}).json()["items"]
    assert {i["id"]: i["mayor_until"] for i in items} == {
        ordinance.id: "2026-12-16",
        resolution.id: None,
        "n1": None,
    }
    assert api.get(f"/v1/articles/{ordinance.id}").json()["mayor_until"] == "2026-12-16"
    assert api.get("/v1/articles/n1").json()["mayor_until"] is None


def test_a_vetoed_story_no_longer_waits(store):
    client, _ = legistar([matter(1)])
    [ordinance] = client.passed(SEATTLE, SINCE, TODAY)
    publish(store, ordinance)
    assert store.withdraw_vetoed([ordinance.id], pipeline.VETO_NOTE, NOW) == 1
    page = store.get(ordinance.id)
    assert page["state"] == "retracted"
    assert page["mayor_until"] is None


def test_a_database_from_before_the_note_gains_the_column(tmp_path):
    path = tmp_path / "old.db"
    Store(path)
    with sqlite3.connect(path) as conn:
        conn.execute("ALTER TABLE articles DROP COLUMN mayor_until")
    store = Store(path)  # opening it again adds the column back
    article = replace(
        RawArticle("a", SEATTLE.id, "https://example.org/a", "t", "", NOW),
        mayor_until=date(2026, 12, 16),
    )
    publish(store, article)
    assert store.get("a")["mayor_until"] == "2026-12-16"
