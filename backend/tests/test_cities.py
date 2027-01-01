"""Local decisions from city councils: Legistar and eLMS items, the city screen, and city
feeds."""

import json
import logging
import re
from dataclasses import asdict
from datetime import date, timedelta
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from nonews import backends, pipeline, sources
from nonews.api import create_app
from nonews.cities import MINUTES, Councils, Elms, Legistar, LegistarError, city_of
from nonews.fetch import RawArticle
from nonews.houston import HoustonMinutes
from nonews.local_screen import CITY_SCREEN_PROMPT, SCREEN_PROMPT, HaikuScreen, routine_title
from nonews.mesa import MesaMinutes
from nonews.sacramento import SacramentoMinutes
from nonews.sanjose import SanJoseMinutes
from nonews.sources import CITIES, CITIES_BY_SLUG, CITY_SOURCES, SOURCES_BY_ID, US_STATES
from nonews.store import BACKLOG, local_scopes
from tests.conftest import NOW
from tests.test_merge import FakeMessagesClient, add

SEATTLE = SOURCES_BY_ID["seattle-council"]
NYC = SOURCES_BY_ID["nyc-council"]
CHICAGO = SOURCES_BY_ID["chicago-council"]
SINCE, TODAY = date(2026, 11, 25), date(2026, 12, 2)
KEY = "s3cret"  # a city's API token


def matter(mid, kind="Ordinance (Ord)", status="Passed", passed="2026-12-01", **extra):
    return {
        "MatterId": mid,
        "MatterGuid": f"GUID-{mid}",
        "MatterFile": f"CB {mid}",
        "MatterName": f"CB {mid}",  # Seattle repeats the file number as the name
        "MatterTitle": f"An ordinance relating to item {mid}; amending the Municipal Code.",
        "MatterTypeName": kind,
        "MatterStatusName": status,
        "MatterPassedDate": f"{passed}T00:00:00" if passed else None,
        **extra,
    }


def legistar(matters, status=200, tokens=None):
    """A Legistar client whose API answers every city with `matters`."""
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(status, json=matters if status == 200 else {"Message": "no"})

    client = Legistar(tokens, httpx.Client(transport=httpx.MockTransport(handler)))
    return client, requests


def test_passed_decisions_become_articles():
    client, requests = legistar(
        [
            matter(1),
            matter(2, kind="Resolution (Res)", status="Adopted", MatterName="Transit levy plan"),
            matter(3, kind="Minutes (Min)", status="Approved"),  # not a decision type
            matter(4, status="Did Not Pass"),
            matter(5, status="Filed with City Clerk"),
            matter(6, passed="2030-01-01"),  # a test record from the future
            matter(7, passed="2026-11-01"),  # before `since`
            matter(8, passed=None),
        ]
    )
    articles = client.passed(SEATTLE, SINCE, TODAY)
    assert [a.title for a in articles] == [
        "Seattle CB 1: An ordinance relating to item 1; amending the Municipal Code.",
        "Seattle CB 2: Transit levy plan",  # a real name is the shorter headline
    ]
    first = articles[0]
    assert first.source_id == "seattle-council"
    assert first.url == "https://seattle.legistar.com/LegislationDetail.aspx?ID=1&GUID=GUID-1"
    assert first.published_at.date() == date(2026, 12, 1)
    assert first.description.endswith("Passed 2026-12-01 (Ordinance (Ord), Passed).")
    params = requests[0].url.params
    assert requests[0].url.path == "/v1/seattle/matters"
    assert params["$filter"] == (
        "MatterPassedDate ge datetime'2026-11-25' and MatterPassedDate le datetime'2026-12-02'"
    )
    assert "token" not in params


def test_each_city_counts_only_its_own_types():
    client, _ = legistar([matter(1, kind="Ordinance"), matter(2, kind="Bill")])
    denver = SOURCES_BY_ID["denver-council"]
    assert [a.title.split(":")[0] for a in client.passed(denver, SINCE, TODAY)] == ["Denver CB 2"]


def test_cities_that_need_a_token_wait_for_it():
    without, _ = legistar([])
    assert without.ready(SEATTLE)
    assert not without.ready(NYC)
    summary = "This bill would require the city to publish data on gender-based violence."
    nyc_item = matter(1, kind="Introduction", status="Enacted", MatterEXText5=summary)
    client, requests = legistar([nyc_item], tokens={"nyc": KEY})
    assert client.ready(NYC)
    [article] = client.passed(NYC, SINCE, TODAY)
    assert requests[0].url.params["token"] == KEY
    # New York's public site numbers items differently from the API: link through the gateway.
    assert article.url == "https://legistar.council.nyc.gov/gateway.aspx?M=L&ID=1"
    assert summary in article.description  # its plain-language summary helps the classifier
    assert article.description.endswith("Passed 2026-12-01 (Introduction, Enacted).")


def test_other_cities_link_to_the_item_and_have_no_summary_field():
    client, _ = legistar([matter(1, MatterEXText5="Not a summary in Seattle.")])
    [article] = client.passed(SEATTLE, SINCE, TODAY)
    assert "LegislationDetail.aspx?ID=1&GUID=GUID-1" in article.url
    assert "Not a summary" not in article.description


def test_errors_never_carry_the_token(store, caplog):
    client, _ = legistar([], status=403, tokens={"nyc": KEY})
    with pytest.raises(LegistarError) as e:
        client.passed(NYC, SINCE, TODAY)
    assert str(e.value) == "Legistar nyc answered 403"

    def broken(request):
        raise httpx.ConnectError(f"cannot reach {request.url}")

    offline = Legistar({"nyc": KEY}, httpx.Client(transport=httpx.MockTransport(broken)))
    with pytest.raises(httpx.TransportError) as e:
        offline.passed(NYC, SINCE, TODAY)
    assert KEY not in str(e.value)

    report = pipeline.IngestReport()
    with caplog.at_level(logging.INFO):
        pipeline.fetch_city_decisions(store, offline, report, NOW)
    assert "nyc-council" in report.source_errors
    assert KEY not in json.dumps(report.source_errors) + caplog.text
    failing = store.failing_sources()  # kept until a city next works: never with the token
    assert "nyc-council" in {f["source_id"] for f in failing}
    assert KEY not in json.dumps([f["last_error"] for f in failing])


def answering(response):
    """An httpx client whose every request gets `response` (status, body)."""
    status, body = response
    kind = "json" if not isinstance(body, str) else "text"
    return httpx.Client(
        transport=httpx.MockTransport(lambda r: httpx.Response(status, **{kind: body}))
    )


MAINTENANCE = (200, "<html><body>Down for maintenance</body></html>")


@pytest.mark.parametrize(
    ("response", "reason"),
    [(MAINTENANCE, "no JSON"), ((200, {"Message": "busy"}), "JSON of the wrong shape")],
)
def test_legistar_bodies_that_arent_a_list_raise_http_errors(response, reason):
    client = Legistar({"nyc": KEY}, answering(response))
    with pytest.raises(httpx.DecodingError) as e:
        client.passed(NYC, SINCE, TODAY)
    assert str(e.value) == f"Legistar nyc answered {reason}"  # never the URL or its token


def test_a_city_that_answers_no_json_doesnt_stop_the_others(store):
    sick = Legistar(None, answering(MAINTENANCE))
    report = pipeline.IngestReport()
    healthy = {system: FakeCities() for system in MINUTES}
    councils = Councils(sick, Elms(answering(MAINTENANCE)), healthy)
    pipeline.fetch_city_decisions(store, councils, report, NOW)
    legistar_cities = {f"{c.slug}-council" for c in CITIES if c.system in {"legistar", "elms"}}
    assert set(report.source_errors) == legistar_cities & set(OPEN)
    assert report.new == len(MINUTES)  # the minutes cities after them still ran


class FakeCities:
    def __init__(self, fail_on=(), status=500, fail_vetoes_of=()):
        self.fail_on, self.status, self.calls = set(fail_on), status, []
        self.fail_vetoes_of, self.veto_calls = set(fail_vetoes_of), []

    def ready(self, source):
        return source.id not in {"nyc-council", "philadelphia-council"}

    def passed(self, source, since, today):
        self.calls.append(source.id)
        self.answer(source, self.fail_on)
        url = f"https://{source.id}.legistar.com/LegislationDetail.aspx?ID=1&GUID=g"
        return [RawArticle(f"{source.id}-1", source.id, url, f"{source.name}: t", "", NOW)]

    def vetoed(self, source, since, today):
        self.veto_calls.append(source.id)
        self.answer(source, self.fail_vetoes_of)
        return []

    def answer(self, source, failing):
        if source.id in failing:
            request = httpx.Request("GET", "https://webapi.legistar.com/v1/x/matters")
            response = httpx.Response(self.status, request=request)
            raise LegistarError("Legistar x answered", request=request, response=response)


OPEN = [s.id for s in CITY_SOURCES if s.id not in {"nyc-council", "philadelphia-council"}]


def test_each_city_is_asked_at_most_every_six_hours(store):
    cities = FakeCities(fail_on={"boston-council"})
    report = pipeline.IngestReport()
    pipeline.fetch_city_decisions(store, cities, report, NOW)
    assert cities.calls == OPEN  # a failing city doesn't stop the others; no token, no request
    assert set(report.source_errors) == {"boston-council"}
    assert report.new == len(OPEN) - 1
    again = FakeCities()
    pipeline.fetch_city_decisions(store, again, pipeline.IngestReport(), NOW + timedelta(hours=1))
    assert again.calls == ["boston-council"]  # failed, so not marked as asked
    later = FakeCities()
    pipeline.fetch_city_decisions(store, later, pipeline.IngestReport(), NOW + timedelta(hours=6))
    daily = {f"{c.slug}-council" for c in CITIES if c.every}  # Houston, Mesa: once a day
    assert later.calls == [c for c in OPEN if c != "boston-council" and c not in daily]


@pytest.mark.parametrize("status", [401, 403])
def test_a_city_that_refuses_waits_its_usual_interval(store, status):
    """#305: asked again every run, a Legistar that turns every client away (#283) would get
    about 960 requests a day."""
    cities = FakeCities(fail_on={"boston-council"}, status=status)
    report = pipeline.IngestReport()
    pipeline.fetch_city_decisions(store, cities, report, NOW)
    assert cities.calls == OPEN  # the other cities were still asked
    assert set(report.source_errors) == {"boston-council"}
    assert [f["source_id"] for f in store.failing_sources()] == ["boston-council"]
    again = FakeCities()
    pipeline.fetch_city_decisions(store, again, pipeline.IngestReport(), NOW + timedelta(hours=1))
    assert again.calls == []  # told no, so marked as asked
    later = FakeCities()
    pipeline.fetch_city_decisions(store, later, pipeline.IngestReport(), NOW + timedelta(hours=6))
    assert "boston-council" in later.calls


ELSEWHERE = ["chicago-council", "houston-council", "mesa-council"]  # not read from Legistar


def test_a_rate_limit_stops_only_the_cities_on_that_service(store):
    """#489: it used to stop Chicago, Houston and Mesa too."""
    cities = FakeCities(fail_on={"boston-council"}, status=429)
    report = pipeline.IngestReport()
    pipeline.fetch_city_decisions(store, cities, report, NOW)
    # Sacramento's and San José's minutes are in Legistar too, so they wait with the others.
    assert cities.calls == ["baltimore-council", "boston-council", *ELSEWHERE]
    assert list(report.source_errors) == ["boston-council"]
    assert json.loads(json.dumps(asdict(report)))["limited"] == ["legistar"]  # as the CLI prints it
    # No city's service publishes a quota, so this one is turning NoNews away.
    assert [f["source_id"] for f in store.failing_sources()] == ["boston-council"]

    other = FakeCities(fail_on={"houston-council"}, status=429)
    pipeline.fetch_city_decisions(store, other, pipeline.IngestReport(), NOW + timedelta(days=1))
    assert other.calls == [c for c in OPEN if c != "boston-council"] + ["boston-council"]


def test_a_city_over_its_limit_every_time_doesnt_hold_up_the_rest(store):
    """It was asked first again on every run, and stopped the same cities again (#489)."""
    for run in range(2):
        cities = FakeCities(fail_on={"boston-council"}, status=429)
        now = NOW + timedelta(minutes=30 * run)
        pipeline.fetch_city_decisions(store, cities, pipeline.IngestReport(), now)
    assert cities.calls == [
        c for c in OPEN if c not in {"baltimore-council", "boston-council", *ELSEWHERE}
    ] + ["boston-council"]


def test_a_rate_limited_veto_check_stops_its_service_too(store):
    """#489: the veto checks are daily and a city's decisions every 6 hours, so a run can have
    only checks to make. Each was sent, and refused, every 30 minutes."""
    legistar = [c for c in OPEN if c not in ELSEWHERE]
    first = FakeCities()
    pipeline.fetch_city_decisions(store, first, pipeline.IngestReport(), NOW)
    refused = []
    for run in range(4):  # a day later every check is due, and a minute before every decision
        now = NOW + timedelta(days=1, minutes=30 * run)
        for source in OPEN:
            store.mark_polled(f"{city_of(SOURCES_BY_ID[source]).system}:{source}", now)
        cities = FakeCities(status=429, fail_vetoes_of=legistar)
        pipeline.fetch_city_decisions(store, cities, pipeline.IngestReport(), now)
        refused.append([c for c in cities.veto_calls if c in legistar])
    assert refused == [[c] for c in legistar[:4]]  # one a run, another city each time


def test_a_city_whose_veto_check_is_always_limited_doesnt_hold_up_the_rest(store):
    read = set()
    for run in range(4):
        cities = FakeCities(status=429, fail_vetoes_of={"boston-council"})
        now = NOW + timedelta(minutes=30 * run)
        pipeline.fetch_city_decisions(store, cities, pipeline.IngestReport(), now)
        read |= set(cities.calls)
    assert read == set(OPEN)
    assert [f["source_id"] for f in store.failing_sources()] == ["veto:boston-council"]


def test_a_service_over_its_limit_is_asked_once_a_run_and_every_city_is_listed(store):
    """One request a run, to another city each time, so that the editor learns of them all."""
    legistar = [c for c in OPEN if c not in ELSEWHERE]
    asked = []
    for run in range(2 * len(legistar)):
        cities = FakeCities(fail_on=legistar, status=429)
        now = NOW + timedelta(minutes=30 * run)
        pipeline.fetch_city_decisions(store, cities, pipeline.IngestReport(), now)
        [city] = [c for c in cities.calls if c not in ELSEWHERE]
        asked.append(city)
    assert asked == legistar * 2
    assert [f["source_id"] for f in store.failing_sources()] == legistar

    back = FakeCities()
    pipeline.fetch_city_decisions(store, back, pipeline.IngestReport(), NOW + timedelta(days=1))
    assert set(legistar) <= set(back.calls)
    assert store.failing_sources() == []


@pytest.mark.parametrize(
    ("title", "routine"),
    [
        ("Nashville RS2026-2385: A resolution recognizing Trevecca University on its 125th "
         "anniversary.", True),
        ("Boston 2026-2222: Message and order authorizing the City of Boston to accept and "
         "expend an in-kind donation of goods", True),
        ("Saint Paul RES 26-1913: Approving the Mayor's appointment of Kate Lowisz to a "
         "two-year term", True),
        ("Milwaukee 261042: Resolution authorizing settlement of claims in the lawsuit", True),
        ("Phoenix 26-2368: Electrical Services Contract 161190 - Amendment - Citywide", True),
        ("Nashville BL2026-1612: An ordinance authorizing the acquisition of easements", True),
        ("Fresno ID 26-1426: Approval of the Minutes for October 22, 2026, Regular Meeting", True),
        ("Seattle CB 121341: An ordinance relating to unfair housing practices", False),
        ("Seattle Res 32221: A resolution adopting a spending plan for the TNC tax", False),
        ("Oakland 27-0181: Declaration Of A Local Emergency On Homelessness", False),
        ("Fresno ID 26-1449: Increases to the schedule of rates for water service", False),
        ("Columbus 2949-2026: Contract award for 311 service request system", False),
    ],
)  # fmt: skip
def test_city_routine_titles(title, routine):
    assert routine_title(title, city=True) is routine


def test_city_rules_never_touch_state_laws():
    # A state law about contracts or appointments is judged by Haiku, as before.
    assert not routine_title("Ohio HB 5: Revises the appointment of school board members")
    assert routine_title("Ohio HB 5: Revises the appointment of school board members", city=True)


def test_the_screen_uses_the_city_prompt_for_city_items():
    client = FakeMessagesClient(json.dumps({"significant": True}))
    screen = HaikuScreen(client)
    screen.significant(RawArticle("c1", "seattle-council", "u", "Seattle CB 1: t", "", NOW))
    screen.significant(RawArticle("s1", "oh-legislature", "u", "Ohio HB 1: t", "", NOW))
    assert [r["system"] for r in client.requests] == [CITY_SCREEN_PROMPT, SCREEN_PROMPT]


def test_city_readers_get_their_city_and_state(store):
    add(store, "sea1", "seattle-council", "Seattle caps app-based delivery fees")
    add(store, "wa1", "wa-legislature", "Washington expands paid leave", hours=1)
    add(store, "oak1", "oakland-council", "Oakland declares a homelessness emergency", hours=2)
    add(store, "n1", "example-news", "Senate passes farm bill", hours=3)
    api = TestClient(create_app(store))

    def ids(**params):
        return [i["id"] for i in api.get("/v1/feed/decisions", params=params).json()["items"]]

    assert ids() == ["n1"]
    assert ids(region="us-wa") == ["n1", "wa1"]  # a state reader gets no city's decisions
    assert ids(region="us-wa-seattle") == ["n1", "wa1", "sea1"]
    assert ids(region="us-ca-oakland") == ["n1", "oak1"]
    assert api.get("/v1/feed/decisions", params={"region": "us-wa-"}).status_code == 422
    assert api.get("/v1/articles/sea1").json()["source"]["scope"] == "us-wa-seattle"


def test_city_sources_are_well_formed():
    assert len({c.slug for c in CITIES}) == len({c.client for c in CITIES}) == len(CITIES)
    for city in CITIES:
        assert city.state in US_STATES
        assert re.fullmatch(r"[a-z]{2,20}", city.slug)
        assert city.types
        # Categories are an eLMS field; a Legistar city filters by its types alone.
        assert bool(city.skip_categories) == (city.system == "elms")
        # A city read from minutes needs its client, or Councils would ask Legistar instead.
        assert city.system in {"legistar", "elms", *MINUTES}
    assert SEATTLE.scope == "us-wa-seattle"
    assert SEATTLE.homepage == "https://seattle.legistar.com"


def test_the_app_lists_the_same_cities():
    app = Path(__file__).parents[2] / "app" / "src" / "lib" / "interests.ts"
    block = app.read_text().split("export const US_CITIES")[1].split("};")[0]
    listed = dict(re.findall(r"'(us-[a-z]{2}-[a-z]+)': '([^']+)'", block))
    assert listed == {c.scope: c.name for c in CITIES}


def test_a_city_is_on_hold_while_its_service_refuses_or_it_has_no_token(monkeypatch):
    """#283, #81: readers aren't offered a city that gets no decisions for now."""
    monkeypatch.setattr(sources, "SERVICES_ON_HOLD", frozenset({"legistar"}))
    monkeypatch.setattr(sources, "TOKENS_NOT_SET", frozenset({"philadelphia"}))
    offered = {c.slug for c in CITIES if not sources.on_hold(c)}
    assert offered == {"chicago", "houston", "mesa"}  # read from the cities' own sites
    monkeypatch.setattr(sources, "SERVICES_ON_HOLD", frozenset())  # Legistar answers again
    assert {c.slug for c in CITIES if sources.on_hold(c)} == {"philadelphia"}  # still no token
    monkeypatch.setattr(sources, "TOKENS_NOT_SET", frozenset())  # and its token is set
    assert not any(sources.on_hold(c) for c in CITIES)


def test_a_city_waits_for_the_service_its_records_come_from():
    """Sacramento's and San José's minutes are read through Legistar's Web API, so they wait
    for it like its own cities (#283)."""
    from nonews import cities, houston, mesa, sacramento, sanjose

    read_from = {
        "legistar": cities.API,
        "elms": cities.ELMS_API,
        "houston": houston.SITE,
        "mesa": mesa.SITE,
        "sacramento": sacramento.API,
        "sanjose": sanjose.API,
    }
    for city in CITIES:
        through_legistar = read_from[city.system].startswith(cities.API)
        assert (city.service == "legistar") is through_legistar, city.slug
    assert CITIES_BY_SLUG["sanjose"].service == "legistar"
    assert CITIES_BY_SLUG["chicago"].service == "elms"


def test_the_app_is_offered_only_the_cities_not_on_hold(store, monkeypatch):
    """The app's city picker offers the councils /v1/sources marks as offered. A city on hold is
    still listed (About says stories come only from the list) and still fetched, and its stories
    still reach the readers who picked it before."""
    assert {f"{c.slug}-council" for c in CITIES if sources.on_hold(c)} == sources.HELD_SOURCE_IDS
    monkeypatch.setattr("nonews.api.HELD_SOURCE_IDS", frozenset({"seattle-council"}))
    add(store, "sea1", "seattle-council", "Seattle caps app-based delivery fees")
    api = TestClient(create_app(store))
    listed = {s["id"]: s["offered"] for s in api.get("/v1/sources").json()}
    assert {s.id for s in CITY_SOURCES} <= set(listed)
    assert {i for i, offered in listed.items() if not offered} == {"seattle-council"}
    assert "seattle-council" in SOURCES_BY_ID  # what ingest fetches and feeds show
    feed = api.get("/v1/feed/decisions", params={"region": "us-wa-seattle"}).json()
    assert [i["id"] for i in feed["items"]] == ["sea1"]
    assert api.get("/v1/articles/sea1").json()["source"]["name"] == "Seattle City Council"


def test_backends_pass_only_the_tokens_that_are_set(monkeypatch):
    monkeypatch.delenv("LEGISTAR_TOKEN_NYC", raising=False)
    monkeypatch.setenv("LEGISTAR_TOKEN_PHILA", "p")
    cities = backends.make_city_fetcher()
    assert cities.tokens == {"philadelphia": "p"}
    assert cities.ready(SOURCES_BY_ID["philadelphia-council"])
    assert not cities.ready(NYC)


# --- Chicago: the City Clerk's eLMS -------------------------------------------------------------


def elms_matter(n, kind="Ordinance", status="Passed as Substitute", final="2026-12-01", **extra):
    """An eLMS item, shaped like the API's (October 2026 records)."""
    return {
        "matterId": f"ID-{n}",
        "recordNumber": f"O2026-00{n}",
        "status": "90-Final",
        "subStatus": status,
        "type": kind,
        "title": f"Zoning Reclassification Map No. 2-J at {n} S Independence Blvd",
        "matterCategory": "ZONING RECLASSIFICATIONS",
        # The committee it was referred to, not who passed it: never relied on.
        "controllingBody": "Committee on Zoning, Landmarks and Building Standards",
        "finalActionDate": f"{final}T16:00:00+00:00" if final else None,
        **extra,
    }


def elms(pages):
    """An eLMS client whose API answers with `pages` in turn (each a list of items), or with an
    error status when a page is an int."""
    requests = []
    count = sum(len(p) for p in pages if isinstance(p, list))

    def handler(request):
        page = pages[len(requests)]
        requests.append(request)
        if isinstance(page, int):
            return httpx.Response(page, json={"statusCode": page})
        return httpx.Response(200, json={"data": page, "meta": {"count": count}})

    return Elms(httpx.Client(transport=httpx.MockTransport(handler))), requests


def test_chicago_passed_decisions_become_articles():
    client, requests = elms(
        [
            [
                elms_matter(1),
                elms_matter(
                    2,
                    kind="Resolution",
                    status="Adopted",
                    title="Call for hearing(s) on Amtrak Midwest Maintenance Facility site",
                    matterCategory="COMMITTEE/PUBLIC HEARINGS",
                ),
                elms_matter(
                    3,
                    title="Disabled Parking Permit No. 138148",
                    matterCategory="PARKING | Disabled",
                ),  # routine category
                elms_matter(
                    4,
                    title="Traffic sign(s)/signal(s) - establish and amend",
                    matterCategory="Various - TRAFFIC | Signs/Signals",
                ),
                elms_matter(5, kind="Claim"),  # not a decision type
                elms_matter(6, kind="Appointment", status="Approved"),
                elms_matter(7, status="Failed to Pass"),
                elms_matter(8, status="Vetoed"),
                elms_matter(9, final="2026-11-20"),  # before the look-back
                elms_matter(10, final="2030-01-01"),  # after today
                elms_matter(11, final=None),
                elms_matter(12, matterId=None),
            ]
        ]
    )
    articles = client.passed(CHICAGO, SINCE, TODAY)
    assert [a.title for a in articles] == [
        "Chicago O2026-001: Zoning Reclassification Map No. 2-J at 1 S Independence Blvd",
        "Chicago O2026-002: Call for hearing(s) on Amtrak Midwest Maintenance Facility site",
    ]
    first = articles[0]
    assert first.source_id == "chicago-council"
    assert first.url == "https://chicityclerkelms.chicago.gov/Matter/?matterId=ID-1"
    assert first.description == (
        "Zoning Reclassification Map No. 2-J at 1 S Independence Blvd Passed 2026-12-01 "
        "(Ordinance, Passed as Substitute; ZONING RECLASSIFICATIONS)."
    )
    assert first.published_at.date() == date(2026, 12, 1)
    [request] = requests
    assert request.url.host == "api.chicityclerkelms.chicago.gov"
    assert request.url.path == "/matter"
    assert request.url.params["filter"] == (
        "finalActionDate ge 2026-11-25T00:00:00Z and finalActionDate le 2026-12-02T23:59:59Z"
    )
    assert request.url.params["skip"] == "0"


def test_chicago_reads_every_page_up_to_a_limit(monkeypatch):
    client, requests = elms([[elms_matter(n) for n in range(3)], [elms_matter(3)]])
    monkeypatch.setattr("nonews.cities.ELMS_TOP", 3)
    assert len(client.passed(CHICAGO, SINCE, TODAY)) == 4
    assert [r.url.params["skip"] for r in requests] == ["0", "3"]

    monkeypatch.setattr("nonews.cities.ELMS_MAX_PAGES", 1)
    client, requests = elms([[elms_matter(n) for n in range(3)], [elms_matter(3)]])
    assert len(client.passed(CHICAGO, SINCE, TODAY)) == 3  # the oldest aren't read
    assert len(requests) == 1


def test_chicago_failures_raise_http_errors(caplog):
    client, _ = elms([503])
    with pytest.raises(httpx.HTTPStatusError) as e:
        client.passed(CHICAGO, SINCE, TODAY)
    assert str(e.value) == "eLMS chicago answered 503"

    def broken(request):
        raise httpx.ConnectError("down")

    offline = Elms(httpx.Client(transport=httpx.MockTransport(broken)))
    with pytest.raises(httpx.TransportError, match="eLMS chicago: ConnectError"):
        offline.passed(CHICAGO, SINCE, TODAY)

    for response, reason in [(MAINTENANCE, "no JSON"), ((200, []), "JSON of the wrong shape")]:
        with pytest.raises(httpx.DecodingError, match=f"^eLMS chicago answered {reason}$"):
            Elms(answering(response)).passed(CHICAGO, SINCE, TODAY)

    client, _ = elms([[elms_matter(1, kind="Claim")]])
    with caplog.at_level(logging.INFO):
        assert client.passed(CHICAGO, SINCE, TODAY) == []
    assert "Claim/Passed as Substitute" in caplog.text


def test_councils_ask_each_city_through_its_own_system():
    chicago, elms_requests = elms([[elms_matter(1)]])
    seattle, legistar_requests = legistar([matter(1)])
    councils = Councils(seattle, chicago)
    assert councils.ready(CHICAGO)  # eLMS needs no token
    assert not councils.ready(NYC)
    assert [a.source_id for a in councils.passed(CHICAGO, SINCE, TODAY)] == ["chicago-council"]
    assert [a.source_id for a in councils.passed(SEATTLE, SINCE, TODAY)] == ["seattle-council"]
    assert len(elms_requests) == len(legistar_requests) == 1


def test_chicago_is_polled_under_its_own_key(store):
    chicago, _ = elms([[elms_matter(1)], []])  # its decisions, then its vetoes
    seattle, _ = legistar([])
    report = pipeline.IngestReport()
    nothing = httpx.MockTransport(lambda request: httpx.Response(200, text=""))
    houston = HoustonMinutes(httpx.Client(transport=nothing))  # never the live sites
    mesa = MesaMinutes(httpx.Client(transport=nothing))
    no_minutes = httpx.MockTransport(lambda request: httpx.Response(200, json=[]))
    sanjose = SanJoseMinutes(httpx.Client(transport=no_minutes))
    sacramento = SacramentoMinutes(httpx.Client(transport=no_minutes))
    minutes = {"houston": houston, "mesa": mesa, "sacramento": sacramento, "sanjose": sanjose}
    councils = Councils(seattle, chicago, minutes)
    pipeline.fetch_city_decisions(store, councils, report, NOW)
    assert store.last_polled("elms:chicago-council") == NOW
    assert store.last_polled("legistar:seattle-council") == NOW
    assert report.new == 1


def test_an_unexpected_error_fails_that_city_only(store):
    """#164: a minutes reader's error other than an HTTP one used to end the ingest."""

    class BrokenMinutes(FakeCities):
        def passed(self, source, since, today):
            if source.id == "boston-council":
                self.calls.append(source.id)
                raise KeyError("Mover")
            return super().passed(source, since, today)

    cities = BrokenMinutes()
    report = pipeline.IngestReport()
    pipeline.fetch_city_decisions(store, cities, report, NOW)
    assert cities.calls == OPEN  # every city was still asked
    assert list(report.source_errors) == ["boston-council"]
    assert [f["source_id"] for f in store.failing_sources()] == ["boston-council"]
    again = BrokenMinutes()
    pipeline.fetch_city_decisions(store, again, pipeline.IngestReport(), NOW + timedelta(hours=1))
    assert again.calls == []  # waits its usual interval


class HoustonOnly:
    """Houston's council, answering with the decisions given (or failing); no other city."""

    def __init__(self, *dated, error=None):
        self.dated, self.error = dated, error

    def ready(self, source):
        return source.id == "houston-council"

    def passed(self, source, since, today):
        if self.error:
            raise self.error
        return [
            RawArticle(aid, source.id, f"https://example.org/{aid}", aid, "", when)
            for aid, when in self.dated
        ]


def test_only_decisions_posted_since_the_last_poll_are_listed_late(store):
    """#168: the first poll's 45 days aren't new; minutes posted late after it are."""
    first = HoustonOnly(("backlog", NOW - timedelta(days=40)))
    pipeline.fetch_city_decisions(store, first, pipeline.IngestReport(), NOW)
    later = NOW + timedelta(days=1)
    second = HoustonOnly(("backlog", NOW - timedelta(days=40)), ("late", NOW - timedelta(days=20)))
    pipeline.fetch_city_decisions(store, second, pipeline.IngestReport(), later)
    with store._conn() as conn:
        listed = dict(conn.execute("SELECT id, listed_at FROM articles").fetchall())
    assert listed == {
        "backlog": (NOW - timedelta(days=40)).isoformat(),
        "late": later.isoformat(),
    }


def test_a_failed_first_poll_checked_nothing(store):
    """A broken minutes file fails the first poll: the next one's backlog still isn't new."""
    broken = HoustonOnly(error=ValueError("a minutes file that doesn't parse"))
    pipeline.fetch_city_decisions(store, broken, pipeline.IngestReport(), NOW)
    later = NOW + timedelta(days=1)
    backlog = HoustonOnly(("backlog", NOW - timedelta(days=40)))
    pipeline.fetch_city_decisions(store, backlog, pipeline.IngestReport(), later)
    with store._conn() as conn:
        [listed] = conn.execute("SELECT listed_at FROM articles WHERE id = 'backlog'").fetchone()
    assert listed == (NOW - timedelta(days=40)).isoformat()


# --- After an outage: the look-back counts from the city's last answer (#283) --------------------

DAY = timedelta(days=1)


class OneCity:
    """One city's council, answering with those of its decisions (id: when) passed in the days
    asked about, or refusing every request. No other city."""

    def __init__(self, decisions=None, source=SEATTLE):
        self.decisions, self.source = decisions or {}, source
        self.refusing = False
        self.asked = []  # the first day of each poll

    def ready(self, source):
        return source is self.source

    def passed(self, source, since, today):
        self.asked.append(since)
        if self.refusing:
            request = httpx.Request("GET", "https://webapi.legistar.com/v1/x/matters")
            response = httpx.Response(403, request=request)
            raise LegistarError("Legistar x answered 403", request=request, response=response)
        return [
            RawArticle(aid, source.id, f"https://example.org/{aid}", aid, "", when)
            for aid, when in self.decisions.items()
            if since <= when.date() <= today
        ]

    def vetoed(self, source, since, today):
        return []


def poll(store, city, when):
    pipeline.fetch_city_decisions(store, city, pipeline.IngestReport(), when)


def listed(store):
    """Every stored article's id, and where it sits in the feed."""
    with store._conn() as conn:
        return dict(conn.execute("SELECT id, listed_at FROM articles").fetchall())


def refuse_until(store, city, start, end):
    """The city refuses every poll, one a day, from `start` until just before `end`."""
    city.refusing = True
    when = start
    while when < end:
        poll(store, city, when)
        when += DAY
    city.refusing = False


def test_a_first_run_and_a_normal_run_look_back_the_usual_time(store):
    city = OneCity()
    poll(store, city, NOW)
    poll(store, city, NOW + timedelta(hours=6))
    usual = (NOW - pipeline.CITY_LOOKBACK).date()
    assert city.asked == [usual, usual]  # counted from now, then from six hours before
    poll(store, city, NOW + timedelta(hours=30))
    assert city.asked[-1] == usual  # at most a day more than the look-back from now


def test_decisions_passed_in_a_long_outage_are_read_once_it_ends(store):
    back = NOW + 40 * DAY
    city = OneCity(
        {
            "early": NOW + 2 * DAY,  # 38 days old when the city answers again
            "recent": back - 3 * DAY,
            "older": NOW - 30 * DAY,  # before any look-back
        }
    )
    poll(store, city, NOW)
    assert listed(store) == {}
    refuse_until(store, city, NOW + DAY, back)
    poll(store, city, back)
    assert city.asked[-1] == (NOW - pipeline.CITY_LOOKBACK).date()
    assert set(listed(store)) == {"early", "recent"}
    # It has answered, so the next poll is a normal one again.
    poll(store, city, back + DAY)
    assert city.asked[-1] == (back - pipeline.CITY_LOOKBACK).date()


def test_a_city_that_never_answered_counts_from_when_it_was_first_asked(store):
    """Legistar was already refusing every request when the server first started."""
    back = NOW + 40 * DAY
    city = OneCity({"early": NOW - 5 * DAY, "later": NOW + 20 * DAY})
    refuse_until(store, city, NOW, back)
    assert store.last_ok(SEATTLE.id) is None
    poll(store, city, back)
    assert city.asked[-1] == (NOW - pipeline.CITY_LOOKBACK).date()
    # A backlog, not news: each keeps its own time in the feed (#168).
    assert listed(store) == {
        "early": (NOW - 5 * DAY).isoformat(),
        "later": (NOW + 20 * DAY).isoformat(),
    }


@pytest.mark.parametrize("source", [SEATTLE, SOURCES_BY_ID["sanjose-council"]])
def test_the_look_back_after_an_outage_has_a_limit(store, source):
    city = OneCity(source=source)
    poll(store, city, NOW)
    back = NOW + pipeline.CITY_GAP_MAX + 30 * DAY
    refuse_until(store, city, back - 3 * DAY, back)
    poll(store, city, back)
    lookback = next(c for c in CITIES if source.id == f"{c.slug}-council").lookback
    usual = lookback or pipeline.CITY_LOOKBACK  # San José's 45 days, for its late minutes
    assert city.asked[-1] == (back - pipeline.CITY_GAP_MAX - usual).date()


def test_after_an_outage_only_what_was_posted_late_is_listed_as_new(store):
    """#168's rule, over a long gap. Minutes for a meeting before the outage, posted during it,
    are late; what the council passed during it keeps its own time."""
    back = NOW + 60 * DAY
    city = OneCity(source=SOURCES_BY_ID["sanjose-council"])
    poll(store, city, NOW)
    refuse_until(store, city, NOW + DAY, back)
    city.decisions = {"posted-late": NOW - 14 * DAY, "during": NOW + 7 * DAY}
    poll(store, city, back)
    assert listed(store) == {
        "posted-late": back.isoformat(),
        "during": (NOW + 7 * DAY).isoformat(),
    }


def test_an_outages_backlog_costs_calls_only_for_a_city_someone_reads(store):
    """The whole outage is stored. Only a wanted city's last BACKLOG days are classified."""
    back = NOW + 60 * DAY
    city = OneCity({"old": back - BACKLOG - DAY, "recent": back - BACKLOG + DAY})
    refuse_until(store, city, NOW, back)
    poll(store, city, back)
    assert set(listed(store)) == {"old", "recent"}
    assert store.pending(50, back) == []
    store.want(local_scopes("us-wa-seattle"), back)
    assert [a.id for a in store.pending(50, back)] == ["recent"]


def dated_legistar(matters):
    """A Legistar client whose API answers with the `matters` in the filter's dates, newest
    first, as many as asked for. Also each request's last day and page size."""
    asked = []

    def handler(request):
        params = request.url.params
        first, last = re.findall(r"datetime'([\d-]+)'", params["$filter"])
        asked.append(last)
        within = [m for m in matters if first <= m["MatterPassedDate"][:10] <= last]
        within.sort(key=lambda m: m["MatterPassedDate"], reverse=True)
        return httpx.Response(200, json=within[: int(params["$top"])])

    return Legistar(None, httpx.Client(transport=httpx.MockTransport(handler))), asked


def test_a_long_look_back_reads_every_legistar_page(monkeypatch, caplog):
    monkeypatch.setattr("nonews.cities.TOP", 3)
    days = ["2026-12-01", "2026-11-30", "2026-11-28", "2026-11-28", "2026-11-26", "2026-11-25"]
    items = [matter(n, passed=day) for n, day in enumerate(days, 1)]
    client, asked = dated_legistar(items)
    files = [a.title.split(":")[0] for a in client.passed(SEATTLE, SINCE, TODAY)]
    assert files == [f"Seattle CB {n}" for n in range(1, 7)]  # each once
    assert asked == ["2026-12-02", "2026-11-28", "2026-11-26"]
    assert caplog.text == ""

    monkeypatch.setattr("nonews.cities.MAX_PAGES", 1)
    client, asked = dated_legistar(items)
    assert len(client.passed(SEATTLE, SINCE, TODAY)) == 3
    assert len(asked) == 1
    assert "seattle: items passed before 2026-11-28 weren't all read" in caplog.text


def test_a_full_legistar_page_of_one_day_ends_the_read(monkeypatch, caplog):
    monkeypatch.setattr("nonews.cities.TOP", 2)
    client, asked = dated_legistar([matter(n, passed="2026-12-01") for n in range(1, 4)])
    assert len(client.passed(SEATTLE, SINCE, TODAY)) == 2
    assert asked == ["2026-12-02", "2026-12-01"]  # not the same request again and again
    assert "weren't all read" in caplog.text
