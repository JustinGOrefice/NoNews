"""A mayor's veto after the council's vote (#278): the status names that mean a veto, the daily
read of recent vetoes from Legistar and eLMS, and what happens to a stored decision."""

from datetime import date, timedelta

import httpx
import pytest

from nonews import pipeline
from nonews.cities import Councils, is_veto
from nonews.classify import Rejection, Verdict
from nonews.fetch import RawArticle, article_id
from nonews.store import VETOED
from tests.conftest import NOW
from tests.test_cities import CHICAGO, SEATTLE, SINCE, TODAY, elms, elms_matter, legistar, matter
from tests.test_merge import add

DENVER = "denver-council"


@pytest.mark.parametrize(
    ("status", "veto"),
    [
        ("Vetoed", True),  # New York, Madison
        ("Mayoral Veto", True),  # Denver: "vetoed" alone missed it
        ("Veto Sustained", True),
        ("Veto Overridden", False),  # the council passed it over the veto
        ("Override Mayoral Veto", False),
        ("Passed", False),
        ("Enacted", False),
    ],
)
def test_veto_statuses(status, veto):
    assert is_veto(status) is veto


def test_a_vetoed_item_is_never_listed_and_an_overridden_one_is():
    client, _ = legistar(
        [
            matter(1, kind="Bill", status="Mayoral Veto"),
            matter(2, kind="Bill", status="Veto Overridden"),
            matter(3, kind="Bill", status="Passed"),
        ]
    )
    denver = pipeline.SOURCES_BY_ID[DENVER]
    assert [a.title.split(":")[0] for a in client.passed(denver, SINCE, TODAY)] == [
        "Denver CB 2",
        "Denver CB 3",
    ]


def test_legistar_names_the_items_vetoed_since_the_vote():
    client, requests = legistar(
        [
            matter(1, status="Vetoed"),
            matter(2, status="Passed"),
            matter(3, status="Veto Overridden"),
            matter(4, kind="Minutes (Min)", status="Vetoed"),  # not a decision type
        ]
    )
    [vetoed] = client.vetoed(SEATTLE, SINCE, TODAY)
    # The same id the article got when it was stored at the vote.
    assert vetoed == article_id(
        "https://seattle.legistar.com/LegislationDetail.aspx?ID=1&GUID=GUID-1"
    )
    assert requests[0].url.params["$filter"] == (
        "MatterPassedDate ge datetime'2026-11-25' and MatterPassedDate le datetime'2026-12-02'"
    )


def test_chicago_names_the_items_vetoed_since_the_vote():
    client, requests = elms(
        [[elms_matter(1, status="Vetoed"), elms_matter(2, kind="Claim", status="Vetoed")]]
    )
    assert client.vetoed(CHICAGO, SINCE, TODAY) == [
        article_id("https://chicityclerkelms.chicago.gov/Matter/?matterId=ID-1")
    ]
    [request] = requests
    assert request.url.params["filter"] == (
        "subStatus eq 'Vetoed' and finalActionDate ge 2026-11-25T00:00:00Z"
        " and finalActionDate le 2026-12-02T23:59:59Z"
    )


def test_minutes_cities_are_never_asked_about_vetoes():
    seattle, legistar_requests = legistar([])
    chicago, elms_requests = elms([])

    class NoMinutes:
        def passed(self, source, since, today):
            raise AssertionError("asked")

    minutes = {s: NoMinutes() for s in ("houston", "mesa", "sacramento", "sanjose")}
    councils = Councils(seattle, chicago, minutes)
    houston = pipeline.SOURCES_BY_ID["houston-council"]
    assert councils.vetoed(houston, SINCE, TODAY) == []
    assert legistar_requests == elms_requests == []


class Vetoes:
    """Seattle's council, which passed `stored` and has since seen `vetoed` vetoed."""

    def __init__(self, stored=(), vetoed=(), error=None):
        self.stored, self.vetoed_ids, self.error = stored, list(vetoed), error
        self.asked = []

    def ready(self, source):
        return source.id == SEATTLE.id

    def passed(self, source, since, today):
        return [
            RawArticle(aid, source.id, f"https://example.org/{aid}", aid, "", NOW)
            for aid in self.stored
        ]

    def vetoed(self, source, since, today):
        self.asked.append(since)
        if self.error:
            raise self.error
        return self.vetoed_ids

    def overridden(self, source, stories):
        return []  # overrides have their own tests (test_veto_overrides.py)


def statuses(store):
    with store._conn() as conn:
        rows = conn.execute("SELECT id, status, reject_reason, retracted_at FROM articles")
        return {r["id"]: (r["status"], r["reject_reason"], r["retracted_at"]) for r in rows}


def test_a_veto_retracts_the_published_story_and_stops_the_rest(store):
    add(store, "published", SEATTLE.id, "Seattle CB 1: a rent rule")
    add(store, "withdrawn", SEATTLE.id, "Seattle CB 2: a levy")
    store.retract("withdrawn", "wrong", NOW)
    store.add_raw(
        [RawArticle(a, SEATTLE.id, f"https://example.org/{a}", a, "", NOW) for a in ("waiting",)],
        NOW,
    )
    cities = Vetoes(vetoed=["published", "withdrawn", "waiting", "never-stored"])
    report = pipeline.IngestReport()
    pipeline.fetch_city_decisions(store, cities, report, NOW)

    assert cities.asked == [(NOW - timedelta(days=60)).date()]
    assert report.vetoed == 2
    found = statuses(store)
    assert found["published"][2] == NOW.isoformat()  # out of the feed, its page stays
    assert found["waiting"][:2] == ("rejected", VETOED)  # never sent to the classifier
    [correction] = [c for c in store.corrections() if c["article_id"] == "published"]
    assert correction["kind"] == "retraction"
    assert correction["note"] == pipeline.VETO_NOTE
    assert "never-stored" not in found


def test_vetoes_are_checked_once_a_day(store):
    pipeline.fetch_city_decisions(store, Vetoes(), pipeline.IngestReport(), NOW)
    later = Vetoes()
    pipeline.fetch_city_decisions(store, later, pipeline.IngestReport(), NOW + timedelta(hours=6))
    assert later.asked == []  # decisions were polled again, vetoes not
    next_day = Vetoes()
    pipeline.fetch_city_decisions(store, next_day, pipeline.IngestReport(), NOW + timedelta(days=1))
    assert len(next_day.asked) == 1


def answered(status):
    request = httpx.Request("GET", "https://webapi.legistar.com/v1/seattle/matters")
    return httpx.HTTPStatusError(
        f"Legistar seattle answered {status}",
        request=request,
        response=httpx.Response(status, request=request),
    )


def test_a_failed_veto_check_is_reported_and_tried_next_run(store):
    error = answered(500)
    report = pipeline.IngestReport()
    pipeline.fetch_city_decisions(store, Vetoes(stored=["a"], error=error), report, NOW)
    assert report.new == 1  # the decisions themselves were still stored
    assert report.source_errors == {SEATTLE.id: f"HTTPStatusError: {error}"}
    again = Vetoes()
    pipeline.fetch_city_decisions(store, again, pipeline.IngestReport(), NOW + timedelta(hours=1))
    assert len(again.asked) == 1  # not marked as checked


@pytest.mark.parametrize("status", [401, 403])
def test_a_refused_veto_check_waits_a_day(store, status):
    """#305: a city that says no isn't asked again every run."""
    error = answered(status)
    report = pipeline.IngestReport()
    pipeline.fetch_city_decisions(store, Vetoes(stored=["a"], error=error), report, NOW)
    assert report.new == 1
    assert report.source_errors == {SEATTLE.id: f"HTTPStatusError: {error}"}
    assert [f["source_id"] for f in store.failing_sources()] == [SEATTLE.id]
    again = Vetoes()
    pipeline.fetch_city_decisions(store, again, pipeline.IngestReport(), NOW + timedelta(hours=1))
    assert again.asked == []  # marked as checked
    next_day = Vetoes()
    pipeline.fetch_city_decisions(store, next_day, pipeline.IngestReport(), NOW + timedelta(days=1))
    assert len(next_day.asked) == 1


def test_chicago_vetoes_reach_the_story_stored_at_the_vote(store):
    """End to end with eLMS answers: stored at the vote, vetoed three weeks later."""
    chicago, _ = elms([[elms_matter(1)]])
    [article] = chicago.passed(CHICAGO, SINCE, TODAY)
    add(store, article.id, CHICAGO.id, article.title)
    later, _ = elms([[elms_matter(1, status="Vetoed")]])
    councils = Councils(legistar([])[0], later, {})
    ids = councils.vetoed(CHICAGO, date(2026, 10, 1), date(2026, 12, 22))
    assert store.withdraw_vetoed(ids, pipeline.VETO_NOTE, NOW) == 1
    assert statuses(store)[article.id][2] == NOW.isoformat()


def test_an_unexpected_veto_answer_fails_that_city_only(store):
    report = pipeline.IngestReport()
    broken = Vetoes(error=KeyError("MatterStatusName"))
    pipeline.fetch_city_decisions(store, broken, report, NOW)
    assert list(report.source_errors) == [SEATTLE.id]
    again = Vetoes()
    pipeline.fetch_city_decisions(store, again, pipeline.IngestReport(), NOW + timedelta(hours=1))
    assert again.asked == []  # waits its usual day, like any unexpected answer


def test_a_veto_that_comes_while_a_batch_is_awaited_wins(store):
    article = RawArticle("waiting", SEATTLE.id, "https://example.org/waiting", "t", "", NOW)
    store.add_raw([article], NOW)
    assert store.withdraw_vetoed(["waiting"], pipeline.VETO_NOTE, NOW) == 1
    verdict = Verdict(
        include=True, category="decisions", reject_reason="none", neutral_headline="t",
        summary="t", why_it_matters="t", substance=4, sensationalism=1,
        topics=[], leagues=[], teams=[], regions=[],
    )  # fmt: skip
    assert not store.save_verdict("waiting", verdict, "test", "test-model", judged=article)
    assert statuses(store)["waiting"][:2] == ("rejected", VETOED)


def test_a_veto_wins_over_an_answer_that_ended_at_its_reject_reason_too(store):
    """A classify.Rejection is stored by its own statement (#117), which keeps the veto too."""
    article = RawArticle("waiting", SEATTLE.id, "https://example.org/waiting", "t", "", NOW)
    store.add_raw([article], NOW)
    assert store.withdraw_vetoed(["waiting"], pipeline.VETO_NOTE, NOW) == 1
    rejection = Rejection(
        include=False, category="none", reject_reason="trivial", neutral_headline="",
        summary="", why_it_matters="", substance=0, sensationalism=0,
        topics=[], leagues=[], teams=[], regions=[],
    )  # fmt: skip
    assert not store.save_verdict("waiting", rejection, "test", "test-model", judged=article)
    assert statuses(store)["waiting"][:2] == ("rejected", VETOED)
