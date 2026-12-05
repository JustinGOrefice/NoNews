"""Local decisions from city councils: Legistar items, the city screen, and city feeds."""

import json
import logging
import re
from datetime import date, timedelta
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from nonews import backends, pipeline
from nonews.api import create_app
from nonews.cities import Legistar, LegistarError
from nonews.fetch import RawArticle
from nonews.local_screen import CITY_SCREEN_PROMPT, SCREEN_PROMPT, HaikuScreen, routine_title
from nonews.sources import CITIES, CITY_SOURCES, SOURCES_BY_ID, US_STATES
from tests.conftest import NOW
from tests.test_merge import FakeMessagesClient, add

SEATTLE = SOURCES_BY_ID["seattle-council"]
NYC = SOURCES_BY_ID["nyc-council"]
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


class FakeCities:
    def __init__(self, fail_on=(), status=500):
        self.fail_on, self.status, self.calls = set(fail_on), status, []

    def ready(self, source):
        return source.id not in {"nyc-council", "philadelphia-council"}

    def passed(self, source, since, today):
        self.calls.append(source.id)
        if source.id in self.fail_on:
            request = httpx.Request("GET", "https://webapi.legistar.com/v1/x/matters")
            response = httpx.Response(self.status, request=request)
            raise LegistarError("Legistar x answered", request=request, response=response)
        url = f"https://{source.id}.legistar.com/LegislationDetail.aspx?ID=1&GUID=g"
        return [RawArticle(f"{source.id}-1", source.id, url, f"{source.name}: t", "", NOW)]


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
    assert later.calls == [c for c in OPEN if c != "boston-council"]


def test_a_rate_limit_stops_the_other_cities(store):
    cities = FakeCities(fail_on={"boston-council"}, status=429)
    pipeline.fetch_city_decisions(store, cities, pipeline.IngestReport(), NOW)
    assert cities.calls == ["baltimore-council", "boston-council"]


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
    add(store, "n1", "npr-politics", "Senate passes farm bill", hours=3)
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
    assert SEATTLE.scope == "us-wa-seattle"
    assert SEATTLE.homepage == "https://seattle.legistar.com"


def test_the_app_lists_the_same_cities():
    app = Path(__file__).parents[2] / "app" / "src" / "lib" / "interests.ts"
    block = app.read_text().split("export const US_CITIES")[1].split("};")[0]
    listed = dict(re.findall(r"'(us-[a-z]{2}-[a-z]+)': '([^']+)'", block))
    assert listed == {c.scope: c.name for c in CITIES}


def test_backends_pass_only_the_tokens_that_are_set(monkeypatch):
    monkeypatch.delenv("LEGISTAR_TOKEN_NYC", raising=False)
    monkeypatch.setenv("LEGISTAR_TOKEN_PHILA", "p")
    cities = backends.make_city_fetcher()
    assert cities.tokens == {"philadelphia": "p"}
    assert cities.ready(SOURCES_BY_ID["philadelphia-council"])
    assert not cities.ready(NYC)
