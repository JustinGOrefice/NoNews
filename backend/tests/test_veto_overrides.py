"""A council overriding the mayor's veto (#285): which records say so, the daily check on the
stories NoNews took out for a veto, and the retracted story coming back with a public note.

Every record here is made up. The Legistar names marked with a city are that city's own, read from
its lists and from real overridden items on 2026-12-26 (#285). No Chicago override had been
recorded, so what one looks like there is a guess."""

from datetime import timedelta

import httpx
import pytest
from fastapi.testclient import TestClient

from nonews import pipeline
from nonews.api import create_app
from nonews.cities import OVERRIDE_LOOKBACK_DAYS, Councils, Elms, Legistar, is_override
from nonews.classify import Verdict
from nonews.fetch import RawArticle, article_id
from nonews.sources import SOURCES_BY_ID
from nonews.store import VETOED
from tests.conftest import NOW
from tests.test_cities import CHICAGO, KEY, NYC, SEATTLE, SINCE, TODAY, elms_matter, matter
from tests.test_city_vetoes import statuses

SEATTLE_PAGE = "https://seattle.legistar.com/LegislationDetail.aspx?ID=42&GUID=GUID-42"
CHICAGO_PAGE = "https://chicityclerkelms.chicago.gov/Matter/?matterId=ID-1"
NO_NUMBER = "https://seattle.legistar.com/LegislationDetail.aspx?ID=abc&GUID=GUID-42"
DAY = timedelta(days=1)


@pytest.mark.parametrize(
    ("action", "passed", "result", "override"),
    [
        ("overridden", 1, "Pass", True),  # Seattle
        ("Overridden", 1, "Pass", True),  # Pittsburgh
        ("Overriden", None, "", True),  # Pittsburgh's spelling
        ("Veto was Overridden", None, "", True),  # Pittsburgh
        ("VETO OVERRIDDEN", None, "", True),  # Milwaukee
        ("MAYORAL VETO OVERRIDDEN", None, "", True),  # Fresno
        ("veto overridden", 1, "Pass", True),  # Denver
        # Denver, bills 23-1960 and 21-1182
        ("passed notwithstanding the disapproval or objections of the Mayor", 1, "Pass", True),
        ("passed notwithstanding the disapproval or objections of the Mayor", 0, "Fail", False),
        ("Passed Over the Mayor's Veto", 1, "Pass", True),  # Columbus, Pittsburgh
        ("Passed Over the Mayor's Veto", None, "", True),
        ("Passed Over the Mayor's Veto", 0, "Fail", False),
        ("Adopt Not Withstanding the Mayor's Veto", 1, "Pass", True),  # Madison
        ("Adopt Not Withstanding the Mayor's Veto", None, "", False),
        ("Enacted by an Override of Mayor's Veto", None, "", True),  # Baltimore
        ("Override of Mayor's Veto", 1, "Pass", True),  # Saint Paul
        ("Override of Mayor's Veto", None, "", False),
        ("Override of Mayor's Line Items Veto", 1, "Pass", False),  # the item had passed
        ("Passed Over Mayor's Veto", 1, "Pass", True),
        ("Veto Overridden on Reconsideration", 1, "Pass", True),
        ("Overridden by Council", None, "", True),  # New York
        ("Overridden by Council", 1, "Pass", True),
        ("Override Mayoral Veto", 1, "Pass", True),  # Madison names the motion
        ("Override Mayoral Veto", None, "", False),  # with no word on how it went
        ("Override Mayoral Veto", 0, "Fail", False),
        ("Veto Overridden", 0, "Fail", False),
        ("Failed to Override Veto", None, "", False),
        ("VETO SUSTAINED", 1, "Pass", False),  # Milwaukee
        ("MAYORAL VETO UPHELD", 1, "Pass", False),  # Fresno
        ("Sustained  the Mayor's Veto", 1, "Pass", False),  # Saint Paul
        ("Move to Consider Override of Veto", 1, "Pass", False),  # Kansas City
        ("override of indefinite deferral", 1, "Pass", False),  # Nashville: not a veto's
        ("Override the Ruling of the Chair", 1, "Pass", False),  # Madison
        ("not passed", 1, "Pass", False),  # Seattle's failed override (CB 120325)
        ("Withdraw Veto", 1, "Pass", False),  # Madison
        ("Veto not overridden", None, "", False),
        ("Vetoed by Mayor", None, "", False),
        ("Passed", 1, "Pass", False),
        ("", None, "", False),
    ],
)
def test_history_rows_that_say_the_veto_was_overridden(action, passed, result, override):
    assert is_override(action, passed, result) is override


def history(*actions):
    """An item's history, shaped like Legistar's documentation: one row an action."""
    blank = {"MatterHistoryPassedFlag": None, "MatterHistoryPassedFlagName": None}
    return [{"MatterHistoryActionName": a, **blank} for a in actions]


def legistar_items(answers, tokens=None):
    """A Legistar client whose API answers each path's last part ("histories", or the item's
    id) with the value given for it, or with an error status when that is an int."""
    requests = []

    def handler(request):
        requests.append(request)
        answer = answers[request.url.path.rsplit("/", 1)[-1]]
        if isinstance(answer, int):
            return httpx.Response(answer, json={"Message": "no"})
        return httpx.Response(200, json=answer)

    return Legistar(tokens, httpx.Client(transport=httpx.MockTransport(handler))), requests


def test_legistar_finds_the_override_in_the_items_history():
    signed_then_overridden = history("Passed", "Vetoed by Mayor", "Veto Overridden")
    client, requests = legistar_items({"histories": signed_then_overridden})
    assert client.overridden(SEATTLE, {"a": SEATTLE_PAGE}) == ["a"]
    assert [r.url.path for r in requests] == ["/v1/seattle/matters/42/histories"]


def test_legistar_reads_the_status_when_the_history_doesnt_say():
    vetoed = history("Passed", "Vetoed by Mayor")
    client, requests = legistar_items(
        {"histories": vetoed, "42": matter(42, status="Veto Overridden")}
    )
    assert client.overridden(SEATTLE, {"a": SEATTLE_PAGE}) == ["a"]
    assert [r.url.path for r in requests] == [
        "/v1/seattle/matters/42/histories",
        "/v1/seattle/matters/42",
    ]


def test_a_veto_that_stands_is_not_an_override():
    client, _ = legistar_items(
        {"histories": history("Passed", "Vetoed by Mayor"), "42": matter(42, status="Vetoed")}
    )
    assert client.overridden(SEATTLE, {"a": SEATTLE_PAGE}) == []
    sustained, _ = legistar_items(
        {"histories": history("MAYOR VETOED", "COMMON COUNCIL VETO SUSTAINED"), "42": matter(42)}
    )
    assert sustained.overridden(SEATTLE, {"a": SEATTLE_PAGE}) == []


DENVER = SOURCES_BY_ID["denver-council"]
OVER_THE_VETO = "passed notwithstanding the disapproval or objections of the Mayor"


def denver_bill(flag, result):
    """A Legistar client with one Denver bill as its API gives it after the council votes on the
    veto: the status still says it was vetoed (bills 23-1960 and 21-1182)."""
    rows = history("ordered published", "passed", "veto")
    rows.append(
        {
            "MatterHistoryActionName": OVER_THE_VETO,
            "MatterHistoryPassedFlag": flag,
            "MatterHistoryPassedFlagName": result,
        }
    )
    bill = matter(42, kind="Bill", status="Mayoral Veto")
    return legistar_items({"matters": [bill], "42": bill, "histories": rows})


def test_denvers_bill_passed_over_a_veto_is_read_though_its_status_says_vetoed():
    client, requests = denver_bill(1, "Pass")
    [article] = client.passed(DENVER, SINCE, TODAY)
    assert article.overridden
    assert article.mayor_until is None  # nothing left to wait for
    assert article.description.endswith("(Bill, Veto Overridden).")
    assert [r.url.path for r in requests] == [
        "/v1/denver/matters",
        "/v1/denver/matters/42/histories",
    ]
    assert client.overridden(DENVER, {"a": SEATTLE_PAGE}) == ["a"]  # and one already taken out


def test_denvers_bill_whose_veto_stood_is_left_out():
    client, _ = denver_bill(0, "Fail")
    assert client.passed(DENVER, SINCE, TODAY) == []
    assert client.overridden(DENVER, {"a": SEATTLE_PAGE}) == []


def test_a_vetoed_item_outside_the_poll_isnt_asked_about():
    """Not a decision type, or passed before the look-back: its history doesn't matter."""
    items = [
        matter(1, kind="Proclamation", status="Mayoral Veto"),
        matter(2, kind="Bill", status="Mayoral Veto", passed="2026-11-01"),
    ]
    client, requests = legistar_items({"matters": items})
    assert client.passed(DENVER, SINCE, TODAY) == []
    assert [r.url.path for r in requests] == ["/v1/denver/matters"]


@pytest.mark.parametrize("answer", [403, 404, 500, {"Message": "maintenance"}])
def test_a_veto_that_cant_be_checked_doesnt_cost_the_other_decisions(answer):
    items = [
        matter(42, kind="Bill", status="Mayoral Veto"),
        matter(43, kind="Bill"),
    ]
    client, _ = legistar_items({"matters": items, "histories": answer})
    assert [a.title.split(":")[0] for a in client.passed(DENVER, SINCE, TODAY)] == ["Denver CB 43"]


def test_a_decision_first_read_after_its_override_is_never_retracted(store):
    """Its status goes on saying "Mayoral Veto", so the daily check still names it."""
    client, _ = denver_bill(1, "Pass")
    [article] = client.passed(DENVER, SINCE, TODAY)
    publish(store, article)
    assert client.vetoed(DENVER, SINCE, TODAY) == [article.id]
    assert store.withdraw_vetoed([article.id], pipeline.VETO_NOTE, NOW + DAY) == 0
    assert store.get(article.id)["state"] == "published"


def test_a_page_without_an_item_number_is_never_asked_about():
    client, requests = legistar_items({})
    assert client.overridden(SEATTLE, {"a": "https://example.org/a", "b": NO_NUMBER}) == []
    assert client.overridden(SEATTLE, {}) == []
    assert requests == []


def test_new_yorks_token_is_sent_and_never_in_an_error():
    page = "https://legistar.council.nyc.gov/gateway.aspx?M=L&ID=7"
    client, requests = legistar_items({"histories": history("Overridden by Council")}, {"nyc": KEY})
    assert client.overridden(NYC, {"a": page}) == ["a"]
    assert requests[0].url.path == "/v1/nyc/matters/7/histories"
    assert requests[0].url.params["token"] == KEY

    refused, _ = legistar_items({"histories": 403}, {"nyc": KEY})
    with pytest.raises(httpx.HTTPStatusError) as error:
        refused.overridden(NYC, {"a": page})
    assert KEY not in str(error.value)
    assert "webapi" not in str(error.value)


def by_item(answers):
    """A transport that answers each item's requests with the value for its id (the path part
    after "matters" or "matter"), or with an error status when that is an int."""
    requests = []

    def handler(request):
        requests.append(request)
        parts = request.url.path.split("/")
        item = parts[parts.index("matters" if "matters" in parts else "matter") + 1]
        answer = answers[item]
        if isinstance(answer, int):
            return httpx.Response(answer, json={"Message": "no"})
        return httpx.Response(200, json=answer)

    return httpx.Client(transport=httpx.MockTransport(handler)), requests


def test_an_item_legistar_no_longer_has_doesnt_stop_the_citys_others():
    """A clerk can delete or renumber an item: its 404 is that item's, not the service's."""
    http, requests = by_item({"41": 404, "42": history("Veto Overridden"), "43": 410})
    pages = {n: SEATTLE_PAGE.replace("42", n) for n in ("41", "42", "43")}
    assert Legistar(None, http).overridden(SEATTLE, pages) == ["42"]
    assert [r.url.path.split("/")[4] for r in requests] == ["41", "42", "43"]


@pytest.mark.parametrize("status", [403, 429, 500])
def test_a_failing_service_is_still_an_error(status):
    http, _ = by_item({"41": status, "42": history("Veto Overridden")})
    pages = {n: SEATTLE_PAGE.replace("42", n) for n in ("41", "42")}
    with pytest.raises(httpx.HTTPStatusError):
        Legistar(None, http).overridden(SEATTLE, pages)
    chicago, _ = by_item({"ID-1": status})
    with pytest.raises(httpx.HTTPStatusError):
        Elms(chicago).overridden(CHICAGO, {"a": CHICAGO_PAGE})


def test_an_item_chicago_no_longer_has_doesnt_stop_the_others():
    http, requests = by_item({"ID-1": 404, "ID-2": elms_matter(2, status="Veto Overridden")})
    pages = {"a": CHICAGO_PAGE, "b": CHICAGO_PAGE.replace("ID-1", "ID-2")}
    assert Elms(http).overridden(CHICAGO, pages) == ["b"]
    assert [r.url.path for r in requests] == ["/matter/ID-1", "/matter/ID-2"]


def test_an_unexpected_history_is_an_error_not_an_override():
    client, _ = legistar_items({"histories": {"Message": "maintenance"}})
    with pytest.raises(httpx.DecodingError):
        client.overridden(SEATTLE, {"a": SEATTLE_PAGE})


VETO_ROW = [{"actionName": "Vetoed"}]


def elms_item(item):
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(200, json=item)

    return Elms(httpx.Client(transport=httpx.MockTransport(handler))), requests


@pytest.mark.parametrize(
    ("item", "override"),
    [
        (elms_matter(1, status="Veto Overridden"), True),
        (elms_matter(1, status="Vetoed", actions=VETO_ROW), False),
        (
            elms_matter(1, status="Vetoed", actions=[*VETO_ROW, {"actionName": "Veto Overridden"}]),
            True,
        ),
        (elms_matter(1, status="Vetoed", actions=None), False),
        (elms_matter(1, status="Passed"), False),
    ],
)
def test_chicago_is_asked_about_each_item(item, override):
    client, requests = elms_item(item)
    assert client.overridden(CHICAGO, {"a": CHICAGO_PAGE}) == (["a"] if override else [])
    assert [r.url.path for r in requests] == ["/matter/ID-1"]


def test_chicago_skips_a_page_without_an_item_id():
    client, requests = elms_item(elms_matter(1, status="Veto Overridden"))
    assert client.overridden(CHICAGO, {"a": "https://example.org/a"}) == []
    assert requests == []


def test_each_city_is_asked_through_its_own_system_and_minutes_cities_never():
    seattle, legistar_requests = legistar_items({"histories": history("Veto Overridden")})
    chicago, elms_requests = elms_item(elms_matter(1, status="Veto Overridden"))
    councils = Councils(seattle, chicago, {})
    assert councils.overridden(SEATTLE, {"a": SEATTLE_PAGE}) == ["a"]
    assert councils.overridden(CHICAGO, {"b": CHICAGO_PAGE}) == ["b"]
    assert len(legistar_requests) == len(elms_requests) == 1
    houston = SOURCES_BY_ID["houston-council"]
    assert councils.overridden(houston, {"c": SEATTLE_PAGE}) == []  # no mayoral veto there
    assert len(legistar_requests) == len(elms_requests) == 1


# --- the store ---------------------------------------------------------------------------------

VERDICT = Verdict(
    include=True, category="decisions", reject_reason="none", neutral_headline="A rent rule",
    summary="A summary.", why_it_matters="It matters.", substance=4, sensationalism=1,
    topics=[], leagues=[], teams=[], regions=[],
)  # fmt: skip


def decision(aid, page=SEATTLE_PAGE, source=SEATTLE, when=NOW, mayor_until=None):
    return RawArticle(aid, source.id, page, f"Seattle CB {aid}", "", when, mayor_until=mayor_until)


def publish(store, article, at=NOW):
    store.add_raw([article], at)
    assert store.save_verdict(article.id, VERDICT, "test", "test-model")


def feed_ids(store):
    return [a["id"] for a in store.feed("decisions", region="us-wa-seattle")]


def test_an_override_restores_the_story_with_a_note_at_the_top_of_the_feed(store):
    publish(store, decision("vetoed", when=NOW - 20 * DAY, mayor_until=(NOW + DAY).date()))
    publish(store, decision("newer", page="https://example.org/newer"), NOW)
    assert feed_ids(store) == ["newer", "vetoed"]
    assert store.withdraw_vetoed(["vetoed"], pipeline.VETO_NOTE, NOW + DAY) == 1
    assert feed_ids(store) == ["newer"]
    assert store.vetoed_stories(SEATTLE.id, NOW) == {"vetoed": SEATTLE_PAGE}

    assert store.restore_overridden(["vetoed"], pipeline.OVERRIDE_NOTE, NOW + 9 * DAY) == 1

    assert feed_ids(store) == ["vetoed", "newer"]  # back, and above what came in meanwhile
    page = store.get("vetoed")
    assert page["state"] == "published"
    assert page["published_at"] == (NOW - 20 * DAY).isoformat()  # still dated at the vote
    assert page["mayor_until"] is None  # the override is final
    assert [(c["kind"], c["note"]) for c in page["corrections"]] == [
        ("retraction", pipeline.VETO_NOTE),
        ("restoration", pipeline.OVERRIDE_NOTE),
    ]
    assert store.corrections()[0]["kind"] == "restoration"
    assert store.vetoed_stories(SEATTLE.id, NOW) == {}  # not asked about again
    assert store.restore_overridden(["vetoed"], pipeline.OVERRIDE_NOTE, NOW + 10 * DAY) == 0


def test_a_record_that_still_says_vetoed_doesnt_retract_it_again(store):
    """Seattle's and Milwaukee's status never changes; New York's may stay "Vetoed"."""
    publish(store, decision("a"))
    store.withdraw_vetoed(["a"], pipeline.VETO_NOTE, NOW + DAY)
    store.restore_overridden(["a"], pipeline.OVERRIDE_NOTE, NOW + 2 * DAY)
    assert store.withdraw_vetoed(["a"], pipeline.VETO_NOTE, NOW + 3 * DAY) == 0
    assert store.get("a")["state"] == "published"


def test_only_a_story_taken_out_for_a_veto_comes_back(store):
    publish(store, decision("editors"))
    store.retract("editors", "Wrong city.", NOW)
    publish(store, decision("published", page="https://example.org/p"))
    ids = ["editors", "published", "never-stored"]
    assert store.restore_overridden(ids, pipeline.OVERRIDE_NOTE, NOW + DAY) == 0
    assert store.get("editors")["state"] == "retracted"
    assert [c["kind"] for c in store.corrections()] == ["retraction"]
    assert store.vetoed_stories(SEATTLE.id, NOW - DAY) == {}


def test_a_story_the_veto_stopped_before_it_was_judged_is_judged_after_all(store):
    article = decision("waiting")
    store.add_raw([article], NOW)
    store.withdraw_vetoed(["waiting"], pipeline.VETO_NOTE, NOW + DAY)
    assert statuses(store)["waiting"][:2] == ("rejected", VETOED)
    assert store.vetoed_stories(SEATTLE.id, NOW) == {"waiting": SEATTLE_PAGE}

    assert store.restore_overridden(["waiting"], pipeline.OVERRIDE_NOTE, NOW + 5 * DAY) == 1
    assert statuses(store)["waiting"] == ("pending", None, None)
    # Listed now, so a vote from before the classifier's backlog window still gets its turn.
    store.want({"us-wa-seattle"}, NOW + 40 * DAY)
    assert [a.id for a in store.pending(10, NOW + 40 * DAY)] == []
    store.want({"us-wa-seattle"}, NOW + 5 * DAY)
    assert [a.id for a in store.pending(10, NOW + 5 * DAY)] == ["waiting"]
    assert store.corrections() == []  # it was never published, so there's nothing to note
    assert store.save_verdict("waiting", VERDICT, "test", "test-model", judged=article)
    assert feed_ids(store) == ["waiting"]


def test_only_recent_vetoes_of_that_city_are_asked_about(store):
    publish(store, decision("old"))
    publish(store, decision("recent", page="https://example.org/recent"))
    publish(store, decision("chicago", page=CHICAGO_PAGE, source=CHICAGO))
    store.withdraw_vetoed(["old"], pipeline.VETO_NOTE, NOW)
    store.withdraw_vetoed(["recent", "chicago"], pipeline.VETO_NOTE, NOW + 30 * DAY)
    assert store.vetoed_stories(SEATTLE.id, NOW + DAY) == {"recent": "https://example.org/recent"}
    assert store.vetoed_stories(CHICAGO.id, NOW + DAY) == {"chicago": CHICAGO_PAGE}


def test_the_restored_story_and_its_note_reach_readers(store):
    publish(store, decision("a"))
    store.withdraw_vetoed(["a"], pipeline.VETO_NOTE, NOW + DAY)
    store.restore_overridden(["a"], pipeline.OVERRIDE_NOTE, NOW + 2 * DAY)
    api = TestClient(create_app(store))

    [item] = api.get("/v1/feed/decisions", params={"region": "us-wa-seattle"}).json()["items"]
    assert (item["id"], item["corrected"]) == ("a", True)
    page = api.get("/v1/articles/a").json()
    assert page["state"] == "published"
    assert [c["kind"] for c in page["corrections"]] == ["retraction", "restoration"]
    newest = api.get("/v1/corrections").json()[0]
    assert (newest["kind"], newest["note"]) == ("restoration", pipeline.OVERRIDE_NOTE)


# --- the daily check -----------------------------------------------------------------------------


class Overrides:
    """Seattle's council, which has vetoed `vetoed` and overridden the vetoes of `overridden`."""

    def __init__(self, vetoed=(), overridden=(), error=None):
        self.vetoed_ids, self.overridden_ids, self.error = list(vetoed), list(overridden), error
        self.asked = []

    def ready(self, source):
        return source.id == SEATTLE.id

    def passed(self, source, since, today):
        return []

    def vetoed(self, source, since, today):
        return self.vetoed_ids

    def overridden(self, source, stories):
        self.asked.append(dict(stories))
        if self.error:
            raise self.error
        return self.overridden_ids


def run(store, cities, at):
    report = pipeline.IngestReport()
    pipeline.fetch_city_decisions(store, cities, report, at)
    return report


def test_a_veto_then_an_override_end_to_end(store):
    publish(store, decision("a"))
    assert run(store, Overrides(vetoed=["a"]), NOW + DAY).vetoed == 1
    assert store.get("a")["state"] == "retracted"

    sustained = Overrides(vetoed=["a"])
    assert run(store, sustained, NOW + 2 * DAY).restored == 0
    assert sustained.asked == [{"a": SEATTLE_PAGE}]

    # Seattle's status stays "Passed", but suppose it still said "Vetoed": the story stays back.
    overridden = Overrides(vetoed=["a"], overridden=["a"])
    report = run(store, overridden, NOW + 3 * DAY)
    assert (report.vetoed, report.restored) == (0, 1)
    assert store.get("a")["state"] == "published"
    after = Overrides(vetoed=["a"], overridden=["a"])
    assert run(store, after, NOW + 4 * DAY).restored == 0
    assert after.asked == []  # nothing left out for a veto


def test_a_veto_overridden_before_nonews_saw_it_never_takes_the_story_out(store):
    """Both can happen between two checks, and Denver's status still says "Mayoral Veto"."""
    client, _ = denver_bill(1, "Pass")
    councils = Councils(client, Elms(httpx.Client(transport=httpx.MockTransport(lambda r: None))))
    page = "https://denver.legistar.com/LegislationDetail.aspx?ID=42&GUID=GUID-42"
    bill = RawArticle(
        article_id(page), DENVER.id, page, "Denver CB 42", "", NOW, mayor_until=(NOW + DAY).date()
    )
    publish(store, bill)
    report = pipeline.IngestReport()
    pipeline.withdraw_vetoed(store, councils, DENVER, report, NOW)
    assert (report.vetoed, store.corrections()) == (0, [])
    assert store.get(bill.id)["state"] == "published"
    assert store.get(bill.id)["mayor_until"] is None
    assert store.withdrawable([bill.id]) == {}  # settled: its history isn't asked for again

    # One whose veto stands is taken out.
    sustained, _ = denver_bill(0, "Fail")
    councils.legistar = sustained
    other = RawArticle("other", DENVER.id, page, "Denver CB 42", "", NOW)
    publish(store, other)
    sustained.vetoed = lambda *_: ["other"]
    pipeline.withdraw_vetoed(store, councils, DENVER, report, NOW + DAY)
    assert store.get("other")["state"] == "retracted"


@pytest.mark.parametrize("status", [403, 500])
def test_a_story_isnt_taken_out_while_its_override_cant_be_checked(store, status):
    publish(store, decision("a"))
    report = run(store, Overrides(vetoed=["a"], error=answered(status)), NOW)
    assert list(report.source_errors) == [SEATTLE.id]
    assert store.get("a")["state"] == "published"
    assert run(store, Overrides(vetoed=["a"]), NOW + DAY).vetoed == 1


def test_no_city_is_asked_when_nothing_was_taken_out_for_a_veto(store):
    publish(store, decision("a"))
    cities = Overrides()
    assert run(store, cities, NOW).restored == 0
    assert cities.asked == []


def test_overrides_are_checked_once_a_day_and_for_ninety_days(store):
    assert OVERRIDE_LOOKBACK_DAYS == 90
    publish(store, decision("a"))
    run(store, Overrides(vetoed=["a"]), NOW)
    same_day = Overrides()
    run(store, same_day, NOW + timedelta(hours=6))
    assert same_day.asked == []
    next_day = Overrides()
    run(store, next_day, NOW + DAY)
    assert len(next_day.asked) == 1
    last_day = Overrides()
    run(store, last_day, NOW + 90 * DAY)
    assert len(last_day.asked) == 1
    too_late = Overrides()
    run(store, too_late, NOW + 91 * DAY)
    assert too_late.asked == []


def answered(status):
    request = httpx.Request("GET", "https://webapi.legistar.com/v1/seattle/matters/42/histories")
    return httpx.HTTPStatusError(
        f"Legistar seattle answered {status}",
        request=request,
        response=httpx.Response(status, request=request),
    )


def test_a_failed_override_check_is_reported_and_tried_next_run(store):
    publish(store, decision("a"))
    run(store, Overrides(vetoed=["a"]), NOW)
    error = answered(500)
    report = run(store, Overrides(error=error), NOW + DAY)
    assert report.source_errors == {SEATTLE.id: f"HTTPStatusError: {error}"}
    assert store.get("a")["state"] == "retracted"
    again = Overrides(overridden=["a"])
    assert run(store, again, NOW + DAY + timedelta(hours=1)).restored == 1


@pytest.mark.parametrize("status", [401, 403])
def test_a_refused_override_check_waits_a_day(store, status):
    """#305: a city that says no isn't asked again every run."""
    publish(store, decision("a"))
    run(store, Overrides(vetoed=["a"]), NOW)
    error = answered(status)
    report = run(store, Overrides(error=error), NOW + DAY)
    assert report.source_errors == {SEATTLE.id: f"HTTPStatusError: {error}"}
    assert store.get("a")["state"] == "retracted"
    again = Overrides(overridden=["a"])
    assert run(store, again, NOW + DAY + timedelta(hours=1)).restored == 0
    assert again.asked == []  # marked as checked
    # Kept as that check's failure, though the veto check and the decisions work.
    assert [f["source_id"] for f in store.failing_sources()] == [f"override:{SEATTLE.id}"]
    assert run(store, Overrides(overridden=["a"]), NOW + 2 * DAY).restored == 1
    assert store.failing_sources() == []


def test_an_unexpected_override_answer_fails_that_city_only(store):
    publish(store, decision("a"))
    run(store, Overrides(vetoed=["a"]), NOW)
    report = run(store, Overrides(error=KeyError("actions")), NOW + DAY)
    assert list(report.source_errors) == [SEATTLE.id]
    assert [f["source_id"] for f in store.failing_sources()] == [f"override:{SEATTLE.id}"]
    again = Overrides(overridden=["a"])
    run(store, again, NOW + DAY + timedelta(hours=1))
    assert again.asked == []  # waits its usual day, like any unexpected answer


def test_a_real_client_restores_through_the_pipeline(store):
    """The Legistar client and the store together, on made-up records."""
    client, _ = legistar_items(
        {"matters": [matter(42, status="Vetoed")], "histories": history("Veto Overridden")}
    )
    cities = Councils(client, Elms(httpx.Client(transport=httpx.MockTransport(lambda r: None))), {})
    article = decision("x")
    [vetoed_id] = client.vetoed(SEATTLE, SINCE, TODAY)
    publish(store, RawArticle(vetoed_id, SEATTLE.id, SEATTLE_PAGE, article.title, "", NOW))
    assert store.withdraw_vetoed([vetoed_id], pipeline.VETO_NOTE, NOW) == 1

    report = pipeline.IngestReport()
    pipeline.restore_overridden(store, cities, SEATTLE, report, NOW + DAY)
    assert report.restored == 1
    assert store.get(vetoed_id)["state"] == "published"
