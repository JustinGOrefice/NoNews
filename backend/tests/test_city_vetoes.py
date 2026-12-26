"""A mayor's veto after the council's vote (#278): the status names that mean a veto, the daily
read of recent vetoes from Legistar and eLMS, and what happens to a stored decision.

The Legistar names are the cities' own, read from its lists and from real vetoed items on
2026-12-26 (#285). The items are made up."""

from datetime import date, timedelta

import httpx
import pytest

from nonews import pipeline
from nonews.cities import Councils, Legistar, is_veto, is_veto_action
from nonews.classify import Rejection, Verdict
from nonews.fetch import RawArticle, article_id
from nonews.sources import CITIES
from nonews.store import VETOED
from tests.conftest import NOW
from tests.test_cities import CHICAGO, SEATTLE, SINCE, TODAY, elms, elms_matter, legistar, matter
from tests.test_merge import add

DENVER = "denver-council"
DAY = timedelta(days=1)


@pytest.mark.parametrize(
    ("status", "veto"),
    [
        ("Vetoed", True),  # Saint Paul, Madison, Newark
        ("Vetoed ", True),  # Pittsburgh, with its space
        ("Mayoral Veto", True),  # Denver: "vetoed" alone missed it
        ("Vetoed by Mayor", True),  # Baltimore
        ("Veto was Sustained", True),  # Pittsburgh
        ("Veto Sustained", True),
        ("Veto not overridden", True),
        ("Veto was Overridden", False),
        ("Overriden", False),  # Pittsburgh's spelling
        ("Passed with Line Item(s) Veto", False),  # Saint Paul: the item itself passed
        ("Passed Unsigned by Mayor", False),
        ("Veto Overridden", False),  # the council passed it over the veto
        ("Override Mayoral Veto", False),
        ("Passed", False),
        ("Enacted", False),
    ],
)
def test_veto_statuses(status, veto):
    assert is_veto(status) is veto


@pytest.mark.parametrize(
    ("action", "veto"),
    [
        ("vetoed", True),  # Seattle, Nashville
        ("VETOED", True),  # Milwaukee
        ("Vetoed", True),  # Columbus
        ("Vetoed ", True),  # names can end in a space
        ("Mayor veto", True),  # Kansas City
        ("veto", True),  # Denver
        ("Vetoed by the Mayor", True),  # Pittsburgh
        ("Vetoed by Mayor", True),
        ("MAYORAL VETO", True),
        ("returned unsigned", False),  # Seattle: in force without the signature
        ("returned unsigned by the Mayor", False),
        ("Withdraw Veto", False),  # Madison
        ("Move to Consider Override of Veto", False),  # Kansas City
        ("VETO OVERRIDDEN", False),
        ("VETO SUSTAINED", False),  # its veto has a row of its own
        ("Override of Mayor's Veto", False),
        ("Signed with Line Item(s) Veto", False),  # Saint Paul
        ("passed", False),
        ("", False),
    ],
)
def test_history_rows_that_are_the_mayors_veto(action, veto):
    assert is_veto_action(action) is veto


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


def test_an_item_with_a_line_vetoed_or_left_unsigned_still_passed():
    client, _ = legistar(
        [
            matter(1, kind="Ordinance", status="Passed with Line Item(s) Veto"),
            matter(2, kind="Ordinance", status="Returned Unsigned By Mayor"),
            matter(3, kind="Ordinance", status="Returned to Committee"),
        ]
    )
    for slug in ("stpaul-council", "columbus-council"):
        source = pipeline.SOURCES_BY_ID[slug]
        assert [a.url[-13:] for a in client.passed(source, SINCE, TODAY)] == [
            "1&GUID=GUID-1",
            "2&GUID=GUID-2",
        ]
        assert client.vetoed(source, SINCE, TODAY) == []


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


def rows(*actions):
    """An item's history as Legistar gives it: who acted, the action, and how a motion went. Each
    action is "Mayor: vetoed", or that and the motion's flag, one day after another."""
    found = []
    for day, a in enumerate(actions, start=1):
        text, flag = a if isinstance(a, tuple) else (a, None)
        body, _, name = text.rpartition(": ")
        found.append(
            {
                "MatterHistoryActionBodyName": body or None,
                "MatterHistoryActionName": name,
                "MatterHistoryPassedFlag": flag,
                "MatterHistoryActionDate": f"2026-12-{day:02}T00:00:00",
            }
        )
    return found


def undated(history):
    return [{**row, "MatterHistoryActionDate": None} for row in history]


COLUMBUS_PASSED = rows(
    ("Columbus City Council: Approved", 1), "COUNCIL PRESIDENT: Signed"
)  # its president signs each item before the mayor gets it
SEATTLE_PASSED = rows(
    ("City Council: passed as amended", 1), "City Clerk: submitted for Mayor's signature"
)


def page(number):
    return f"https://seattle.legistar.com/LegislationDetail.aspx?ID={number}&GUID=GUID-{number}"


def histories(answers):
    """A Legistar client that answers each item's history with its value in `answers`, or with
    an error status when that is an int."""
    asked = []

    def handler(request):
        *_, item, last = request.url.path.split("/")
        assert last == "histories"
        asked.append(item)
        answer = answers[item]
        if isinstance(answer, int):
            return httpx.Response(answer, json={"Message": "no"})
        if isinstance(answer, str):
            return httpx.Response(200, text=answer)
        return httpx.Response(200, json=answer)

    return Legistar(None, httpx.Client(transport=httpx.MockTransport(handler))), asked


@pytest.mark.parametrize(
    ("history", "vetoed"),
    [
        (SEATTLE_PASSED + rows("Mayor: vetoed", "Mayor: returned"), True),
        # CB 120325 (2022): the override failed, in a row whose flag says "Pass".
        (
            SEATTLE_PASSED
            + rows("Mayor: vetoed", "Mayor: returned", ("City Council: not passed", 1)),
            True,
        ),
        # CB 119825 (2020)
        (SEATTLE_PASSED + rows("Mayor: vetoed", ("City Council: overridden", 1)), False),
        # rows of one day can come in any order
        (rows(("City Council: overridden", 1), "Mayor: vetoed"), False),
        (SEATTLE_PASSED + rows("Mayor: returned unsigned"), False),
        (SEATTLE_PASSED + rows("Mayor: Signed", "City Clerk: attested by City Clerk"), False),
        (rows("MAYOR: VETOED", ("COMMON COUNCIL: VETO SUSTAINED", None)), True),  # Milwaukee
        (rows("MAYOR: VETOED", ("COMMON COUNCIL: VETO OVERRIDDEN", 1)), False),
        (rows("MAYOR: VETOED", ("COMMON COUNCIL: VETO OVERRIDDEN", 0)), True),
        (COLUMBUS_PASSED + rows("MAYOR: Vetoed"), True),
        (COLUMBUS_PASSED + rows("MAYOR: Returned Unsigned", "CITY CLERK: Attest"), False),
        (COLUMBUS_PASSED + rows("MAYOR: Vetoed", ("Passed Over the Mayor's Veto", 1)), False),
        (COLUMBUS_PASSED + rows("MAYOR: Vetoed", ("Passed Over the Mayor's Veto", 0)), True),
        # Kansas City: agreeing to vote on an override isn't one.
        (rows("Mayor veto", ("Council: Move to Consider Override of Veto", 1)), True),
        (rows("Mayor: vetoed", ("override of indefinite deferral", 1)), True),  # Nashville
        (rows("Mayor: vetoed", "Mayor: approved"), False),  # only lines of it, or passed again
        # The council's usual vote after the veto passes it over the veto; before it, or in a
        # committee, or lost, it doesn't.
        (rows("Mayor: vetoed", ("Metropolitan Council: approved", 1)), False),
        (rows("Mayor veto", ("City Council: Passed as amended", 1)), False),
        (rows(("Metropolitan Council: approved", 1), "Mayor: vetoed"), True),
        (rows("Mayor: vetoed", ("Metropolitan Council: approved", 0)), True),
        (rows("Mayor: vetoed", ("Council Budget Committee: approved", 1)), True),
        (undated(rows("Mayor: vetoed", ("Metropolitan Council: approved", 1))), True),
        # Nashville's council president is the Vice Mayor.
        (rows("Mayor: vetoed", "Vice Mayor: signed", "Mayor Pro Tem: signed"), True),
        # A mayor's office can approve a draft before the council votes.
        (rows("Mayor's Office: Approved", ("Council: Passed", 1), "Mayor: vetoed"), True),
        (undated(rows("Mayor: vetoed", "Mayor: signed")), False),
        (rows("MAYOR: VETOED", "MAYOR: RETURNED NOT SIGNED"), True),
        (rows("Mayor: vetoed", "Mayor: returned unsigned"), True),
        (rows("MAYOR VETOED", "MAYOR SIGNED"), False),
        ([], False),
        ([None, "vetoed"], False),
    ],
)
def test_a_veto_is_read_from_the_items_history(history, vetoed):
    client, asked = histories({"7": history})
    assert list(client.vetoed_in_history(SEATTLE, {"a": page(7)})) == (["a"] if vetoed else [])
    assert asked == ["7"]


def test_a_history_that_cant_be_read_is_that_items_alone():
    """An item the clerk deleted, or one whose history the service can't give today."""
    veto = rows("vetoed")
    answers = {"1": 404, "2": 500, "3": "<html>", "4": veto, "5": 500, "6": 500, "7": veto}
    client, asked = histories(answers)
    stories = {f"s{n}": page(n) for n in range(1, 8)} | {"none": "https://example.org/a"}
    # Four failures, but never three in a row.
    assert list(client.vetoed_in_history(SEATTLE, stories)) == ["s4", "s7"]
    assert asked == ["1", "2", "3", "4", "5", "6", "7"]


def test_a_failing_service_is_asked_three_times_and_one_that_says_no_once():
    stories = {f"s{n}": page(n) for n in range(1, 6)}
    down, asked = histories(dict.fromkeys("12345", 503))
    with pytest.raises(httpx.HTTPStatusError):
        list(down.vetoed_in_history(SEATTLE, stories))
    assert asked == ["1", "2", "3"]
    for status in (401, 403, 429):
        refusing, asked = histories(dict.fromkeys("12345", status))
        with pytest.raises(httpx.HTTPStatusError):
            list(refusing.vetoed_in_history(SEATTLE, stories))
        assert asked == ["1"]


def test_a_city_none_of_whose_histories_can_be_read_is_failing():
    """With one or two published stories there are never three failures in a row."""
    for stories in ({"s1": page(1)}, {"s1": page(1), "s2": page(2)}):
        down, asked = histories(dict.fromkeys("12", 500))
        with pytest.raises(httpx.HTTPStatusError):
            list(down.vetoed_in_history(SEATTLE, stories))
        assert len(asked) == len(stories)
    # One answer is enough to say the service works, even that an item is gone.
    for answer in (404, SEATTLE_PASSED):
        client, _ = histories({"1": 500, "2": answer})
        assert list(client.vetoed_in_history(SEATTLE, {"s1": page(1), "s2": page(2)})) == []
    client, _ = histories({"1": 404})
    assert list(client.vetoed_in_history(SEATTLE, {"s1": page(1)})) == []


def test_a_service_that_times_out_is_asked_three_times():
    asked = []

    def slow(request):
        asked.append(request)
        raise httpx.ConnectTimeout("slow")

    client = Legistar(None, httpx.Client(transport=httpx.MockTransport(slow)))
    with pytest.raises(httpx.TransportError):
        list(client.vetoed_in_history(SEATTLE, {f"s{n}": page(n) for n in range(1, 6)}))
    assert len(asked) == 3


def test_only_the_cities_whose_statuses_dont_show_a_veto_are_asked_for_histories():
    cities = {c.slug for c in CITIES if c.veto_in_history}
    assert cities == {"columbus", "kansascity", "milwaukee", "nashville", "seattle"}
    assert all(c.system == "legistar" and c.veto_days for c in CITIES if c.veto_in_history)
    client, asked = histories({"7": rows("vetoed")})
    councils = Councils(client, elms([])[0], {})
    assert list(councils.vetoed_in_history(SEATTLE, {"a": page(7)})) == ["a"]
    for other in (DENVER, "houston-council", CHICAGO.id):
        assert not list(councils.vetoed_in_history(pipeline.SOURCES_BY_ID[other], {"a": page(7)}))
    assert asked == ["7"]


def test_milwaukees_budget_is_never_taken_for_vetoed(store):
    """The mayor vetoes lines of it, most years, and its history says "VETOED" for each. When
    they stood, as in 2021 (210001), that history reads like a whole item's."""
    milwaukee = pipeline.SOURCES_BY_ID["milwaukee-council"]
    client, _ = legistar([matter(1, kind="Budget"), matter(2, kind="Resolution")])
    budget, resolution = client.passed(milwaukee, SINCE, TODAY)
    assert budget.mayor_until is None
    assert resolution.mayor_until is not None
    for article in (budget, resolution):
        publish(store, article.id, article.published_at, milwaukee, article.mayor_until is not None)
    assert list(store.vetoable_stories(milwaukee.id, NOW - 60 * DAY)) == [resolution.id]
    [city] = [c for c in CITIES if c.slug == "milwaukee"]
    assert city.veto_types == city.types - {"Budget"}  # the mayor can veto everything else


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

    def __init__(self, stored=(), vetoed=(), error=None, in_history=(), history_error=None):
        self.stored, self.vetoed_ids, self.error = stored, list(vetoed), error
        self.in_history, self.history_error = list(in_history), history_error
        self.asked = []
        self.histories = []  # the stories whose histories were asked for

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

    def vetoed_in_history(self, source, stories):
        self.histories.append(dict(stories))
        yield from self.in_history
        if self.history_error:
            raise self.history_error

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


def answered(status):
    request = httpx.Request("GET", "https://webapi.legistar.com/v1/seattle/matters")
    return httpx.HTTPStatusError(
        f"Legistar seattle answered {status}",
        request=request,
        response=httpx.Response(status, request=request),
    )


def publish(store, aid, passed=NOW, source=SEATTLE, waits=True):
    """A published decision the council passed at `passed`, which the mayor could veto."""
    until = passed.date() + 15 * DAY if waits else None
    url = f"https://example.org/{aid}"
    article = RawArticle(aid, source.id, url, aid, "", passed, mayor_until=until)
    store.add_raw([article], passed)
    verdict = Verdict(
        include=True, category="decisions", reject_reason="none", neutral_headline=aid,
        summary="t", why_it_matters="t", substance=4, sensationalism=1,
        topics=[], leagues=[], teams=[], regions=[],
    )  # fmt: skip
    assert store.save_verdict(aid, verdict, "test", "test-model")


def test_a_veto_only_in_the_history_retracts_the_story(store):
    publish(store, "a")
    publish(store, "b")
    cities = Vetoes(in_history=["a"])
    report = pipeline.IngestReport()
    pipeline.fetch_city_decisions(store, cities, report, NOW + DAY)
    assert cities.histories == [{"a": "https://example.org/a", "b": "https://example.org/b"}]
    assert report.vetoed == 1
    assert store.get("a")["state"] == "retracted"
    assert [c["note"] for c in store.corrections()] == [pipeline.VETO_NOTE]
    assert store.get("b")["state"] == "published"

    same_day = Vetoes()
    pipeline.fetch_city_decisions(store, same_day, pipeline.IngestReport(), NOW + 1.5 * DAY)
    assert same_day.histories == []
    next_day = Vetoes()
    pipeline.fetch_city_decisions(store, next_day, pipeline.IngestReport(), NOW + 2 * DAY)
    assert next_day.histories == [{"b": "https://example.org/b"}]  # "a" is out already


def test_only_published_stories_the_mayor_can_veto_are_asked_about(store):
    publish(store, "newer", NOW - DAY)
    publish(store, "sixty", NOW - 60 * DAY)
    publish(store, "too-old", NOW - 61 * DAY)
    publish(store, "resolution", waits=False)  # Seattle's mayor can't veto one
    publish(store, "withdrawn")
    store.retract("withdrawn", "Wrong city.", NOW)
    publish(store, "restored")
    store.withdraw_vetoed(["restored"], pipeline.VETO_NOTE, NOW)
    store.restore_overridden(["restored"], pipeline.OVERRIDE_NOTE, NOW)
    waiting = RawArticle("waiting", SEATTLE.id, "https://example.org/w", "w", "", NOW,
                         mayor_until=TODAY)  # fmt: skip
    store.add_raw([waiting], NOW)
    publish(store, "denver", source=pipeline.SOURCES_BY_ID[DENVER])
    assert list(store.vetoable_stories(SEATTLE.id, NOW - 60 * DAY)) == ["newer", "sixty"]


def test_no_history_is_asked_for_when_nothing_is_published(store):
    cities = Vetoes(stored=["a"])
    pipeline.fetch_city_decisions(store, cities, pipeline.IngestReport(), NOW)
    assert len(cities.asked) == 1
    assert cities.histories == []


def test_a_city_whose_status_shows_a_veto_isnt_asked_for_histories(store):
    denver = pipeline.SOURCES_BY_ID[DENVER]
    publish(store, "bill", source=denver)
    cities = Vetoes()
    pipeline.withdraw_vetoed(store, cities, denver, pipeline.IngestReport(), NOW)
    assert len(cities.asked) == 1
    assert cities.histories == []


@pytest.mark.parametrize("error", [answered(500), answered(403), KeyError("x")])
def test_a_history_check_that_fails_part_way_keeps_what_it_read_and_waits_a_day(store, error):
    publish(store, "read")
    publish(store, "unread")
    report = pipeline.IngestReport()
    cities = Vetoes(in_history=["read"], history_error=error)
    pipeline.fetch_city_decisions(store, cities, report, NOW)
    assert list(report.source_errors) == [SEATTLE.id]
    assert [f["source_id"] for f in store.failing_sources()] == [f"veto:{SEATTLE.id}"]
    assert report.vetoed == 1
    assert store.get("read")["state"] == "retracted"
    assert store.get("unread")["state"] == "published"
    same_day = Vetoes()
    later = NOW + timedelta(hours=1)
    pipeline.fetch_city_decisions(store, same_day, pipeline.IngestReport(), later)
    assert same_day.histories == []
    next_day = Vetoes(in_history=["unread"])
    pipeline.fetch_city_decisions(store, next_day, pipeline.IngestReport(), NOW + DAY)
    assert store.get("unread")["state"] == "retracted"


def test_vetoes_by_status_and_by_history_are_both_taken_out(store):
    publish(store, "published")
    store.add_raw([RawArticle("w", SEATTLE.id, "https://example.org/w", "w", "", NOW)], NOW)
    report = pipeline.IngestReport()
    cities = Vetoes(vetoed=["w"], in_history=["published"])
    pipeline.fetch_city_decisions(store, cities, report, NOW)
    assert report.vetoed == 2
    assert statuses(store)["w"][:2] == ("rejected", VETOED)
    assert store.get("published")["state"] == "retracted"


def test_vetoes_are_checked_once_a_day(store):
    pipeline.fetch_city_decisions(store, Vetoes(), pipeline.IngestReport(), NOW)
    later = Vetoes()
    pipeline.fetch_city_decisions(store, later, pipeline.IngestReport(), NOW + timedelta(hours=6))
    assert later.asked == []  # decisions were polled again, vetoes not
    next_day = Vetoes()
    pipeline.fetch_city_decisions(store, next_day, pipeline.IngestReport(), NOW + timedelta(days=1))
    assert len(next_day.asked) == 1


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
    assert [f["source_id"] for f in store.failing_sources()] == [f"veto:{SEATTLE.id}"]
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
