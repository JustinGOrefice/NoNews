"""Acts newly enacted in Canada, Australia, Ireland and the UK (national_laws.py). The
fixtures are trimmed from the services' real answers of 2026-12-10, except the UK's: its
records are made up, in the feed format legislation.gov.uk documents, because the site could
not be reached where the reader was written."""

import json
import re
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from nonews import backends, pipeline, yields
from nonews.act_texts import NotPublishedError, UnreadableTextError
from nonews.api import create_app
from nonews.fetch import USER_AGENT, RawArticle
from nonews.national_laws import COMPANION, NationalLaws, UnexpectedAnswerError
from nonews.sources import NATIONAL_LAW_SOURCES, SOURCES_BY_ID
from nonews.store import local_scopes
from tests.test_merge import add

FIXTURES = Path(__file__).parent / "fixtures" / "national_laws"
CANADA = SOURCES_BY_ID["ca-parliament"]
AUSTRALIA = SOURCES_BY_ID["au-legislation"]
IRELAND = SOURCES_BY_ID["ie-oireachtas"]
UK = SOURCES_BY_ID["gb-legislation"]
UK_FEED = (FIXTURES / "legislation_gov_uk_acts_made_up.atom").read_text()
TODAY = date(2026, 12, 10)
NOW = datetime(2026, 12, 10, 12, tzinfo=UTC)


def fixture(name):
    return json.loads((FIXTURES / name).read_text())


def service(body, status=200):
    """NationalLaws whose services all answer `body`, and the requests they got."""
    requests = []

    def handler(request):
        requests.append(request)
        if isinstance(body, str):
            return httpx.Response(status, text=body)
        return httpx.Response(status, json=body)

    return NationalLaws(httpx.Client(transport=httpx.MockTransport(handler))), requests


def test_canadian_bills_with_royal_assent_become_articles():
    laws, requests = service(fixture("legisinfo_bills.json"))
    acts = laws.enacted(CANADA, TODAY)
    assert [str(r.url) for r in requests] == ["https://www.parl.ca/legisinfo/en/bills/json"]
    # C-38's assent (2026-10-29) is older than the look-back; S-1 was only introduced.
    assert [a.title for a in acts] == [
        "C-10: An Act respecting the Commissioner for Modern Treaty Implementation",
        "C-234: An Act respecting the establishment and award of a Living Donor Recognition Medal",
    ]
    first = acts[0]
    assert first.url == "https://www.parl.ca/legisinfo/en/bill/45-1/c-10"
    assert first.source_id == "ca-parliament"
    assert first.description == (
        "Short title: Commissioner for Modern Treaty Implementation Act. "
        "Received Royal Assent on 2026-11-19."
    )
    assert first.published_at == datetime(2026, 11, 19, 10, 55, tzinfo=UTC)


def test_a_canadian_summary_is_used_when_there_is_one():
    bills = fixture("legisinfo_bills.json")
    for bill in bills:
        bill["ShortLegislativeSummaryEn"] = "<p>This enactment establishes a Commissioner.</p>"
        bill["ShortTitleEn"] = ""
    laws, _ = service(bills)
    act = laws.enacted(CANADA, TODAY)[0]
    assert act.description == (
        "This enactment establishes a Commissioner. Received Royal Assent on 2026-11-19."
    )


def test_canadian_assent_dates_outside_the_window_or_unreadable_are_left_out():
    bills = fixture("legisinfo_bills.json")
    bills[-1]["ReceivedRoyalAssentDateTime"] = "2030-01-01T10:00:00-05:00"  # a wrong future date
    bills[-2]["ReceivedRoyalAssentDateTime"] = "not a date"
    laws, _ = service(bills)
    assert laws.enacted(CANADA, TODAY) == []
    assert len(laws.enacted(CANADA, date(2026, 11, 1))) == 1  # C-38 is in that window


def test_australian_acts_are_read_by_registration_without_companion_acts():
    laws, requests = service(fixture("legislation_gov_au_acts.json"))
    acts = laws.enacted(AUSTRALIA, TODAY)
    params = requests[0].url.params
    assert requests[0].url.host == "api.prod.legislation.gov.au"
    # No "Z": the register answers 400 to a time with an offset.
    assert params["$filter"] == "collection eq 'Act' and asMadeRegisteredAt ge 2026-11-10T00:00:00"
    assert params["$orderby"] == "asMadeRegisteredAt desc"
    # The levy, charges and consequential-amendments Acts come with a main Act sent anyway.
    assert sorted(a.title for a in acts) == [
        "Counter-Terrorism Legislation Amendment Act 2026",
        "Domestic Gas Reservation Act 2026",
        "Online Safety Amendment (Digital Duty of Care) Act 2026",
    ]
    gas = next(a for a in acts if a.title.startswith("Domestic"))
    assert gas.url == "https://www.legislation.gov.au/C2026A00119/asmade"
    assert gas.description == "Received Royal Assent on 2026-12-02."
    assert gas.published_at == datetime(2026, 12, 2, tzinfo=UTC)


@pytest.mark.parametrize(
    ("name", "companion"),
    [
        ("Domestic Gas Reservation Levy Act 2026", True),
        ("Domestic Gas Reservation (Consequential Amendments) Act 2026", True),
        ("Commonwealth Parole Board (Consequential and Transitional Provisions) Act 2026", True),
        ("Treasury Laws Amendment (News Media Bargaining) (Consequential) Act 2026", True),
        ("Therapeutic Goods (Charges) Amendment Act 2026", True),
        ("Interactive Gambling (Cost Recovery Levy) Act 2026", True),
        ("Private Health Insurance (National Joint Replacement Register Levy) Amendment Act", True),
        ("Superannuation (Building a Stronger and Fairer Super System) Imposition Act 2026", True),
        ("Domestic Gas Reservation Act 2026", False),
        ("Medicare Levy Amendment (Low Income Thresholds for Families) Act 2026", False),
        ("Social Security and Other Legislation Amendment (Technical Changes No. 2) Act", False),
        ("Appropriation Act (No. 1) 2026-2027", False),
    ],
)
def test_australian_companion_acts(name, companion):
    assert bool(COMPANION.search(name)) == companion


def test_an_australian_act_assented_before_the_window_is_left_out():
    body = fixture("legislation_gov_au_acts.json")
    for title in body["value"]:
        title["makingDate"] = "2026-10-01T00:00:00"  # registered late: assent too long ago
    laws, _ = service(body)
    assert laws.enacted(AUSTRALIA, TODAY) == []


def test_irish_acts_signed_in_the_window_become_articles():
    laws, requests = service(fixture("oireachtas_enacted.json"))
    acts = laws.enacted(IRELAND, TODAY)
    params = requests[0].url.params
    assert (params["bill_status"], params["date_start"]) == ("Enacted", "2026-11-10")
    # Act 38 was signed 2026-10-27, before the window.
    assert sorted(a.title for a in acts) == [
        "Broadcasting (Amendment) Act 2026",
        "Media Regulation Act 2026",
        "Short-Term Letting and Tourism Act 2026",
    ]
    letting = next(a for a in acts if a.title.startswith("Short-Term"))
    assert letting.url == "https://www.oireachtas.ie/en/bills/bill/2026/101/"
    assert letting.description.startswith(
        "Act to give full effect to Regulation (EU) 2024/1028 of the European Parliament"
    )
    assert "<" not in letting.description
    assert "&nbsp;" not in letting.description
    assert "manage and enforce registration" in letting.description  # &nbsp; is a space
    assert letting.description.endswith("Signed into law on 2026-11-29.")
    assert letting.published_at == datetime(2026, 11, 29, tzinfo=UTC)


def test_uk_acts_published_in_the_window_become_articles():
    laws, requests = service(UK_FEED)
    acts = laws.enacted(UK, TODAY)
    assert [str(r.url) for r in requests] == ["https://www.legislation.gov.uk/ukpga/data.feed"]
    # Chapter 44 was published 2026-10-22, before the window, and chapter 49 gives no date.
    # The Scottish Act and the statutory instrument are not UK Public General Acts.
    assert [a.title for a in acts] == [
        "Tenancy Deposits (Protection) Act 2026",
        "Finance (No. 2) Act 2026",
        "Reservoirs (Safety and Inspection) Act 2026",
    ]
    deposits, _, reservoirs = acts
    assert deposits.source_id == "gb-legislation"
    assert deposits.url == "https://www.legislation.gov.uk/ukpga/2026/52"
    assert deposits.description == (
        "An Act to require landlords in England to place tenancy deposits in an approved scheme "
        "within 14 days; to cap deposits at five weeks' rent; and for connected purposes. "
        "An Act of the UK Parliament (2026 c. 52), "
        "published as enacted on legislation.gov.uk on 2026-12-04."
    )
    assert deposits.published_at == datetime(2026, 12, 4, 15, 31, 7, tzinfo=UTC)
    # No summary and no first-published time: the entry's last change dates it.
    assert reservoirs.description == (
        "An Act of the UK Parliament (2026 c. 50), "
        "published as enacted on legislation.gov.uk on 2026-11-12."
    )
    assert reservoirs.published_at == datetime(2026, 11, 12, 11, 45, tzinfo=UTC)


def test_an_old_uk_act_whose_entry_changed_is_not_new():
    feed = UK_FEED.replace("ukpga/2026/52", "ukpga/2019/17")  # dated 2026-12-04 all the same
    laws, _ = service(feed)
    assert "Tenancy Deposits (Protection) Act 2026" not in [
        a.title for a in laws.enacted(UK, TODAY)
    ]
    # In January the Acts of the year before are still new.
    laws, _ = service(UK_FEED)
    assert len(laws.enacted(UK, date(2027, 1, 2))) == 1  # chapter 52, published 2026-12-04


@pytest.mark.parametrize(
    ("change", "problem"),
    [
        (lambda feed: feed.replace("/ukpga/", "/asp/"), "no feed of UK Acts"),  # other Acts only
        (lambda feed: re.sub(r"(?s)<entry>.*</entry>", "", feed), "no feed of UK Acts"),
        (lambda feed: re.sub(r"<(updated|published)>[^<]*</\1>", "", feed), "gave no dates"),
        (lambda feed: " ", "no feed of UK Acts"),
    ],
)
def test_a_uk_answer_that_is_not_a_dated_feed_of_uk_acts_is_unexpected(change, problem):
    laws, _ = service(change(UK_FEED))
    with pytest.raises(UnexpectedAnswerError, match=problem):
        laws.enacted(UK, TODAY)


def test_incomplete_records_are_skipped():
    canada = fixture("legisinfo_bills.json")
    canada[-1]["ReceivedRoyalAssentDateTime"] = "2026-11-19T10:00:00"  # no offset: taken as UTC
    canada[-2]["NumberCode"] = None
    laws, _ = service(canada)
    assert [a.published_at for a in laws.enacted(CANADA, TODAY)] == [
        datetime(2026, 11, 19, 10, tzinfo=UTC)
    ]
    australia = fixture("legislation_gov_au_acts.json")
    australia["value"][0]["makingDate"] = "unknown"
    australia["value"][1]["id"] = None
    laws, _ = service(australia)
    assert len(laws.enacted(AUSTRALIA, TODAY)) == 1
    ireland = fixture("oireachtas_enacted.json")
    ireland["results"][0]["bill"]["act"] = None
    ireland["results"].append({})
    laws, _ = service(ireland)
    assert len(laws.enacted(IRELAND, TODAY)) == 2


def test_requests_name_nonews():
    assert backends.make_national_law_fetcher().http.headers["User-Agent"] == USER_AGENT


@pytest.mark.parametrize("source", NATIONAL_LAW_SOURCES)
@pytest.mark.parametrize("body", ["<html>Down for maintenance</html>", {"unexpected": True}, 7])
def test_an_answer_that_is_not_the_expected_json_is_unexpected(source, body):
    if source is CANADA and isinstance(body, dict):
        body = {"value": []}  # Canada answers a list
    laws, _ = service(body)
    with pytest.raises(UnexpectedAnswerError):
        laws.enacted(source, TODAY)


def test_an_error_answer_raises():
    laws, _ = service("Forbidden", status=403)
    with pytest.raises(httpx.HTTPStatusError):
        laws.enacted(IRELAND, TODAY)


def test_a_full_page_is_logged(caplog):
    body = fixture("legislation_gov_au_acts.json")
    body["value"] = body["value"] * 15
    laws, _ = service(body)
    laws.enacted(AUSTRALIA, TODAY)
    ireland = fixture("oireachtas_enacted.json")
    ireland["results"] = ireland["results"] * 25
    laws, _ = service(ireland)
    laws.enacted(IRELAND, TODAY)
    assert "Federal Register of Legislation: more Acts than one read" in caplog.text
    assert "more enacted bills than one read" in caplog.text
    assert "legislation.gov.uk" not in caplog.text
    entry = re.search(r"(?s)<entry>.*?</entry>", UK_FEED)[0]  # chapter 52, in the window
    laws, _ = service(re.sub(r"(?s)<entry>.*</entry>", entry * 20, UK_FEED))
    assert len(laws.enacted(UK, TODAY)) == 20
    assert "legislation.gov.uk: more Acts than one read" in caplog.text


def act(source, n):
    return RawArticle(
        id=f"{source.id}-{n}",
        source_id=source.id,
        url=f"https://example.org/{source.id}/{n}",
        title=f"Act {n}",
        description="Received Royal Assent on 2026-12-02.",
        published_at=datetime(2026, 12, 2, tzinfo=UTC),
    )


class FakeLaws:
    def __init__(self, errors=None, summaries=None):
        self.errors = errors or {}
        self.summaries = summaries or {}
        self.calls = []
        self.asked = []

    def enacted(self, source, today):
        self.calls.append((source.id, today))
        if source.id in self.errors:
            raise self.errors[source.id]
        return [act(source, 1), act(source, 2)]

    def summary(self, article):
        self.asked.append(article.id)
        answer = self.summaries.get(article.id, "")
        if isinstance(answer, Exception):
            raise answer
        return answer


def status_error(status):
    request = httpx.Request("GET", "https://api.oireachtas.ie/v1/legislation")
    return httpx.HTTPStatusError(
        f"{status}", request=request, response=httpx.Response(status, request=request)
    )


def test_each_country_is_asked_at_most_every_six_hours(store):
    laws = FakeLaws()
    report = pipeline.IngestReport()
    pipeline.fetch_national_laws(store, laws, report, NOW)
    assert [c[0] for c in laws.calls] == [
        "ca-parliament",
        "au-legislation",
        "ie-oireachtas",
        "gb-legislation",
    ]
    assert laws.calls[0][1] == TODAY
    assert (report.fetched, report.new) == (8, 8)
    pipeline.fetch_national_laws(store, laws, report, NOW + timedelta(hours=5))
    assert len(laws.calls) == 4
    again = pipeline.IngestReport()
    pipeline.fetch_national_laws(store, laws, again, NOW + pipeline.NATIONAL_LAWS_EVERY)
    assert len(laws.calls) == 8
    assert (again.fetched, again.new) == (8, 0)  # stored already


def test_a_failing_country_waits_its_interval_unless_the_network_failed(store):
    laws = FakeLaws(
        {
            "ca-parliament": status_error(403),  # a block: never asked around it
            "au-legislation": httpx.ConnectError("unreachable"),
            "ie-oireachtas": UnexpectedAnswerError("The Oireachtas API answered no JSON"),
        }
    )
    report = pipeline.IngestReport()
    pipeline.fetch_national_laws(store, laws, report, NOW)
    assert set(report.source_errors) == {"ca-parliament", "au-legislation", "ie-oireachtas"}
    assert report.source_errors["ie-oireachtas"] == (
        "UnexpectedAnswerError: The Oireachtas API answered no JSON"
    )
    assert {f["source_id"] for f in store.failing_sources()} == set(report.source_errors)
    laws.calls.clear()
    pipeline.fetch_national_laws(store, laws, pipeline.IngestReport(), NOW + timedelta(hours=1))
    assert [c[0] for c in laws.calls] == ["au-legislation"]  # only the network error


def test_a_rate_limit_is_not_a_broken_source_and_waits_its_interval(store):
    laws = FakeLaws({"au-legislation": status_error(429)})
    report = pipeline.IngestReport()
    pipeline.fetch_national_laws(store, laws, report, NOW)
    assert "au-legislation" in report.source_errors
    assert store.failing_sources() == []
    assert report.new == 6  # the other three countries
    laws.calls.clear()
    pipeline.fetch_national_laws(store, laws, pipeline.IngestReport(), NOW + timedelta(hours=1))
    assert laws.calls == []


def stored(store):
    with store._conn() as conn:
        rows = conn.execute("SELECT id, description FROM articles WHERE source_id LIKE 'ca-%'")
        return {r["id"]: r["description"] for r in rows}


TITLE_ONLY = "Received Royal Assent on 2026-12-02."


def test_a_new_act_is_stored_with_its_summary_and_asked_for_once(store):
    laws = FakeLaws(summaries={"ca-parliament-1": "This enactment creates a registry."})
    pipeline.fetch_national_laws(store, laws, pipeline.IngestReport(), NOW)
    assert stored(store) == {
        "ca-parliament-1": f"This enactment creates a registry. {TITLE_ONLY}",
        "ca-parliament-2": TITLE_ONLY,  # nothing to add
    }
    assert len(laws.asked) == 8
    again = pipeline.IngestReport()
    pipeline.fetch_national_laws(store, laws, again, NOW + pipeline.NATIONAL_LAWS_EVERY)
    assert (len(laws.asked), again.fetched, again.new) == (8, 8, 0)


@pytest.mark.parametrize("problem", [NotPublishedError("c-9"), UnreadableTextError("no SUMMARY")])
def test_an_act_waits_for_its_summary_then_goes_in_without_it(store, problem):
    laws = FakeLaws(summaries={"ca-parliament-1": problem})
    pipeline.fetch_national_laws(store, laws, pipeline.IngestReport(), NOW)
    assert list(stored(store)) == ["ca-parliament-2"]
    # Published by the next poll: it goes in, and is listed as new then (#168).
    later = NOW + timedelta(days=3)
    waiting = dict(laws.summaries)
    laws.summaries = {"ca-parliament-1": "This enactment creates a registry."}
    pipeline.fetch_national_laws(store, laws, pipeline.IngestReport(), later)
    assert stored(store)["ca-parliament-1"].startswith("This enactment creates a registry.")
    with store._conn() as conn:
        row = conn.execute("SELECT listed_at FROM articles WHERE id = 'ca-parliament-1'").fetchone()
    assert row["listed_at"] == later.isoformat()
    # Never published: its title alone, once SUMMARY_WAIT has passed since it was enacted.
    laws.summaries = {"au-legislation-3": waiting["ca-parliament-1"]}
    acts = [act(AUSTRALIA, 3)]
    enacted = acts[0].published_at
    for wait, kept in (
        (pipeline.SUMMARY_WAIT - timedelta(hours=1), []),
        (pipeline.SUMMARY_WAIT, acts),
    ):
        assert pipeline.with_summaries(store, laws, acts, enacted + wait) == kept


def test_a_failing_text_service_is_not_asked_again_in_that_poll(store):
    laws = FakeLaws(summaries={"ca-parliament-1": status_error(429)})
    report = pipeline.IngestReport()
    pipeline.fetch_national_laws(store, laws, report, NOW)
    assert stored(store) == {}  # both wait for a later poll
    assert "ca-parliament-2" not in laws.asked
    assert report.new == 6  # the other countries go on
    assert report.source_errors == {}  # the list itself answered


def test_the_laws_reader_takes_summaries_from_the_act_s_text():
    laws, requests = service("<html>")
    laws.texts.sleep = lambda _: None
    with pytest.raises(UnreadableTextError):
        laws.summary(replace(act(CANADA, 1), url="https://www.parl.ca/legisinfo/en/bill/45-1/c-10"))
    assert requests[0].url.path == "/DocumentViewer/en/45-1/bill/C-10/royal-assent"


def test_fetch_new_reads_national_laws_only_when_given(store, monkeypatch):
    monkeypatch.setattr(pipeline, "fetch_all", lambda *a, **k: None)
    report = pipeline.IngestReport()
    pipeline.fetch_new(store, report)
    assert report.fetched == 0
    pipeline.fetch_new(store, report, laws=FakeLaws())
    assert report.new == 8


def test_a_country_s_acts_reach_only_readers_there(store):
    add(store, "ca1", "ca-parliament", "Canada creates a Commissioner for Modern Treaties")
    add(store, "ie1", "ie-oireachtas", "Ireland registers short-term lets", hours=1)
    add(store, "gb1", "gb-legislation", "UK caps tenancy deposits", hours=3)
    add(store, "n1", "npr-politics", "Senate passes farm bill", hours=2)
    api = TestClient(create_app(store))

    def ids(**params):
        return [i["id"] for i in api.get("/v1/feed/decisions", params=params).json()["items"]]

    assert ids() == ["n1"]
    assert ids(region="us") == ["n1"]
    assert ids(region="ca") == ["n1", "ca1"]
    assert ids(region="ie") == ["n1", "ie1"]
    assert ids(region="gb") == ["gb1", "n1"]  # newest first
    assert ids(region="au") == ["n1"]


def test_a_country_s_acts_are_classified_only_once_it_has_readers(store):
    store.add_raw([act(AUSTRALIA, 1)], NOW)
    assert store.pending(10, NOW) == []
    store.want({"au"}, NOW)
    assert [a.id for a in store.pending(10, NOW)] == ["au-legislation-1"]
    # A reader in each of these countries unlocks its Acts.
    assert [local_scopes(s.scope) for s in NATIONAL_LAW_SOURCES] == [{"ca"}, {"au"}, {"ie"}, {"gb"}]


def test_the_sources_report_groups_other_countries_apart():
    assert yields.group("ca-parliament") == "country"
    assert yields.group("oh-legislature") == "state"
    assert yields.group("seattle-council") == "city"
    assert yields.group("npr-politics") == "national"
    assert all(s.kind == "primary" and not s.feed_url for s in NATIONAL_LAW_SOURCES)
    assert [s.scope for s in NATIONAL_LAW_SOURCES] == ["ca", "au", "ie", "gb"]
