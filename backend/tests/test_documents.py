"""Primary-document links: identify, search, pick, retries, and what the API shows."""

import json
from datetime import date, timedelta
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

import anthropic
import httpx
import pytest
from fastapi.testclient import TestClient

from nonews.api import create_app
from nonews.backends import make_document_finder
from nonews.cli import load_env_file
from nonews.documents import (
    RETRY_FOR,
    Congress,
    CourtListener,
    DocRef,
    DocumentFinder,
    FederalRegister,
    StoredNationalActs,
    StoredStateLaws,
    SupremeCourt,
    bill_digits,
    canadian_bill,
    congress_for,
    court_list,
    court_terms,
    link_documents,
    names_supreme_court,
    parliament_source,
    parse_bill_number,
    state_code,
)
from nonews.fetch import RawArticle
from nonews.merge import group_stories
from nonews.sources import US_STATES
from nonews.store import MAX_ATTEMPTS
from tests.conftest import NOW
from tests.test_merge import add

RULE = {
    "title": "Child Nutrition Programs: Aligning Program Requirements",
    "html_url": "https://www.federalregister.gov/d/2026-1",
    "publication_date": "2026-12-01",
    "agencies": [{"name": "Agriculture Department"}],
    "type": "Proposed Rule",
}


def ref(kind="federal_rule", queries=("child nutrition programs",), number=""):
    return json.dumps(
        {"kind": kind, "name": "", "number": number, "issuer": "", "search_queries": list(queries)}
    )


class FakeClaude:
    """Answers identify calls with `identify` and pick calls with `pick`."""

    def __init__(self, identify=None, pick=1, error=None):
        self.identify, self.pick, self.error, self.systems = identify or ref(), pick, error, []
        self.messages = SimpleNamespace(create=self._create)

    def _create(self, system, **kwargs):
        self.systems.append(system)
        if self.error:
            raise self.error
        text = json.dumps({"result": self.pick}) if "search results" in system else self.identify
        return SimpleNamespace(
            stop_reason="end_turn", content=[SimpleNamespace(type="text", text=text)]
        )


def register(results=(RULE,), status=200):
    """A Federal Register client whose API answers every search with `results`."""
    seen = []

    def handler(request):
        seen.append(parse_qs(urlsplit(str(request.url)).query))
        return httpx.Response(status, json={"results": list(results)})

    resolver = FederalRegister(httpx.Client(transport=httpx.MockTransport(handler)))
    return resolver, seen


def finder(claude, resolver=None):
    return DocumentFinder([resolver or register()[0]], client=claude)


def doc_status(store, aid):
    import sqlite3
    from contextlib import closing

    with closing(sqlite3.connect(store.path)) as conn:
        return conn.execute("SELECT doc_status FROM articles WHERE id = ?", (aid,)).fetchone()[0]


def test_federal_register_runs_each_query_and_merges_results():
    resolver, seen = register()
    found = resolver.search(
        DocRef.model_validate_json(
            ref(queries=["school meals", "child nutrition"], number="2026-1")
        ),
        NOW.date(),
    )
    queries = [["2026-1"], ["school meals"], ["child nutrition"]]
    assert [q["conditions[term]"] for q in seen] == queries * 2  # rules, then notices
    assert seen[0]["conditions[type][]"] == ["RULE", "PRORULE"]
    assert seen[0]["conditions[publication_date][gte]"] == ["2026-10-03"]
    assert [c.url for c in found] == [RULE["html_url"]]  # the same document once


NOTICE = {
    "title": "Termination of the Designation of Sudan for Temporary Protected Status",
    "html_url": "https://www.federalregister.gov/d/2026-9",
    "publication_date": "2026-12-17",
    "agencies": [{"name": "Homeland Security Department"}],
    "type": "Notice",
}


def by_type(seen):
    """A Federal Register client that answers a search for notices with NOTICE, and any
    other search with RULE."""

    def handler(request):
        query = parse_qs(urlsplit(str(request.url)).query)
        seen.append(query)
        notices = query["conditions[type][]"] == ["NOTICE"]
        return httpx.Response(200, json={"results": [NOTICE if notices else RULE]})

    return FederalRegister(httpx.Client(transport=httpx.MockTransport(handler)))


def test_federal_register_reads_notices_after_every_rule():
    """An agency's action can be a notice, not a rule (#84). Notices come after every rule,
    fewer of them, so they can't push a rule out of the results."""
    seen = []
    found = by_type(seen).search(
        DocRef.model_validate_json(ref(queries=["school meals", "child nutrition"])), NOW.date()
    )
    assert [(q["conditions[type][]"], q["conditions[term]"], q["per_page"]) for q in seen] == [
        (["RULE", "PRORULE"], ["school meals"], ["5"]),
        (["RULE", "PRORULE"], ["child nutrition"], ["5"]),
        (["NOTICE"], ["school meals"], ["3"]),
        (["NOTICE"], ["child nutrition"], ["3"]),
    ]
    assert [(c.url, c.kind) for c in found] == [
        (RULE["html_url"], ""),
        (NOTICE["html_url"], "federal_notice"),
    ]


def test_executive_order_search_reads_no_notices():
    seen = []
    by_type(seen).search(DocRef.model_validate_json(ref(kind="executive_order")), NOW.date())
    assert [q["conditions[type][]"] for q in seen] == [["PRESDOCU"]]


def test_story_links_its_notice(store):
    add(store, "a1", "pbs-newshour-politics", "Administration ends protected status for Sudanese")
    report = link_documents(store, finder(FakeClaude(pick=2), by_type([])), NOW)
    assert report.linked == 1
    doc = TestClient(create_app(store)).get("/v1/articles/a1").json()["document"]
    assert doc == {
        "kind": "federal_notice",
        "title": NOTICE["title"],
        "url": NOTICE["html_url"],
        "database": "the Federal Register",
    }


def test_story_gets_its_rule(store):
    add(store, "a1", "npr-politics", "USDA proposes school lunch rules")
    claude = FakeClaude(pick=1)
    report = link_documents(store, finder(claude), NOW)
    assert (report.linked, report.not_found, report.failed) == (1, 0, 0)
    doc = TestClient(create_app(store)).get("/v1/articles/a1").json()["document"]
    assert doc == {
        "kind": "federal_rule",
        "title": RULE["title"],
        "url": RULE["html_url"],
        "database": "the Federal Register",
    }
    assert link_documents(store, finder(FakeClaude()), NOW).linked == 0  # done, not repeated


def test_state_and_foreign_decisions_are_skipped_after_one_call(store):
    add(store, "a1", "pbs-newshour-politics", "City council bans e-bikes")
    claude = FakeClaude(identify=ref(kind="other", queries=()))
    link_documents(store, finder(claude), NOW)
    assert len(claude.systems) == 1
    assert doc_status(store, "a1") == "skipped"
    assert link_documents(store, finder(claude), NOW).linked == 0
    assert len(claude.systems) == 1


def test_kind_without_a_database_waits_for_one(store):
    add(store, "a1", "npr-politics", "Senate passes farm bill")
    claude = FakeClaude(identify=ref(kind="us_bill"))
    link_documents(store, finder(claude), NOW)
    assert doc_status(store, "a1") is None  # identification kept; no lookup yet
    link_documents(store, finder(claude), NOW)
    assert len(claude.systems) == 1  # not identified again


def test_no_match_is_searched_again_for_a_week(store):
    add(store, "a1", "npr-politics", "USDA proposes school lunch rules")
    assert link_documents(store, finder(FakeClaude(pick=0)), NOW).not_found == 1
    assert link_documents(store, finder(FakeClaude(pick=1)), NOW + timedelta(hours=2)).linked == 0
    assert link_documents(store, finder(FakeClaude(pick=1)), NOW + timedelta(days=2)).linked == 1


def test_old_story_not_found_is_left_alone(store):
    add(store, "a1", "npr-politics", "USDA proposes school lunch rules")
    link_documents(store, finder(FakeClaude(pick=0)), NOW)
    assert link_documents(store, finder(FakeClaude(pick=1)), NOW + timedelta(days=9)).linked == 0


def test_empty_search_needs_no_pick_call(store):
    add(store, "a1", "npr-politics", "USDA proposes school lunch rules")
    claude = FakeClaude()
    assert link_documents(store, finder(claude, register(results=())[0]), NOW).not_found == 1
    assert len(claude.systems) == 1


@pytest.mark.parametrize("failure", ["claude", "register"])
def test_failures_are_retried_next_run(store, failure):
    add(store, "a1", "npr-politics", "USDA proposes school lunch rules")
    claude = FakeClaude(error=ValueError("bad answer") if failure == "claude" else None)
    resolver = register(status=503)[0] if failure == "register" else None
    assert link_documents(store, finder(claude, resolver), NOW).failed == 1
    assert link_documents(store, finder(FakeClaude()), NOW).linked == 1


def test_only_decisions_from_non_primary_sources(store):
    add(store, "fr", "federal-register-significant", "Child nutrition programs rule")
    add(store, "gn", "npr-politics", "Town opens library", category="good_news")
    claude = FakeClaude()
    link_documents(store, finder(claude), NOW)
    assert claude.systems == []


def test_story_shares_a_document_found_by_another_version(store):
    add(store, "a1", "npr-politics", "USDA proposes school lunch rules for ultraprocessed food")
    add(
        store,
        "a2",
        "pbs-newshour-politics",
        "USDA proposes school lunch rules on ultraprocessed food",
        1,
    )
    group_stories(store, None)
    store.save_document(
        "a2", {"kind": "federal_rule", "title": "T", "url": "U", "database": "D"}, NOW
    )
    item = TestClient(create_app(store)).get("/v1/feed/decisions").json()["items"][0]
    assert item["id"] == "a1"
    assert item["document"]["url"] == "U"
    assert "document" not in item["also"][0]


@pytest.mark.parametrize(("text", "stop"), [("nope", "end_turn"), ('{"result": 1}', "max_tokens")])
def test_unusable_answers_raise(store, text, stop):
    add(store, "a1", "npr-politics", "USDA proposes school lunch rules")
    item = store.needing_documents(NOW)[0].item
    client = SimpleNamespace(
        messages=SimpleNamespace(
            create=lambda **_: SimpleNamespace(
                stop_reason=stop, content=[SimpleNamespace(type="text", text=text)]
            )
        )
    )
    with pytest.raises(ValueError, match="document"):
        DocumentFinder([], client=client).identify(item)


# --- bills and court rulings ---------------------------------------------------------------


def congress(bills=None, govinfo=("BILLS-119hr185enr", "BILLS-119hr185eh"), missing=()):
    """A Congress resolver over fake GovInfo and Congress.gov APIs."""
    calls = []
    bills = bills or {
        "hr/185": {
            "title": "Epstein Files Transparency Act II",
            "latestAction": {"actionDate": "2026-12-03", "text": "Signed by President."},
            "policyArea": {"name": "Crime and Law Enforcement"},
        }
    }

    def handler(request):
        calls.append(request)
        if request.url.host == "api.govinfo.gov":
            return httpx.Response(200, json={"results": [{"packageId": p} for p in govinfo]})
        key = "/".join(request.url.path.split("/")[-2:])
        if key in missing or key not in bills:
            return httpx.Response(404, json={})
        return httpx.Response(200, json={"bill": bills[key]})

    return Congress("k", httpx.Client(transport=httpx.MockTransport(handler))), calls


def test_bills_come_from_enrolled_list_title_search_and_number():
    resolver, calls = congress(missing=("hr/999",))
    found = resolver.search(
        DocRef.model_validate_json(
            ref(kind="us_bill", queries=["Epstein files"], number="H.R. 999")
        ),
        NOW.date(),
    )
    searches = [json.loads(c.content)["query"] for c in calls if c.url.host == "api.govinfo.gov"]
    assert searches[0].endswith("title:(Epstein files)")
    assert "billversion:enr" in searches[1]
    assert all(c.headers["X-Api-Key"] == "k" for c in calls)
    assert [(c.title, c.url) for c in found] == [
        (
            "Epstein Files Transparency Act II",
            "https://www.congress.gov/bill/119th-congress/house-bill/185",
        )
    ]  # H.R. 999 doesn't exist; the two versions of H.R. 185 are one bill
    assert found[0].status == "Signed by President. Policy area: Crime and Law Enforcement."


def test_a_bill_named_by_title_comes_before_the_bills_that_just_passed():
    """In the last weeks of a session more bills pass than there are places for candidates. A
    veto overridden on 17 December 2026 named H.R. 185, enrolled on 4 December: past the 10
    days around the story, and behind ten other bills (#84's first production data)."""
    passed = [f"BILLS-119s{n}enr" for n in range(3001, 3011)]
    searches = []

    def handler(request):
        if request.url.host == "api.govinfo.gov":
            query = json.loads(request.content)["query"]
            searches.append(query)
            found = passed if "billversion:enr" in query else ["BILLS-119hr185enr"]
            return httpx.Response(200, json={"results": [{"packageId": p} for p in found]})
        kind, number = request.url.path.split("/")[-2:]
        return httpx.Response(200, json={"bill": {"title": f"{kind} {number}"}})

    resolver = Congress("k", httpx.Client(transport=httpx.MockTransport(handler)))
    found = resolver.search(
        DocRef.model_validate_json(ref(kind="us_bill", queries=["Epstein files transparency"])),
        date(2026, 12, 17),
    )
    assert [c.title for c in found] == ["hr 185", *(f"s {n}" for n in range(3001, 3008))]
    assert "publishdate:range(2026-09-18,2026-12-27)" in searches[0]  # 90 days back
    assert "publishdate:range(2026-12-07,2026-12-27)" in searches[1]  # 10 days either side


def test_a_bill_that_just_passed_keeps_a_place_when_many_titles_match():
    """The reverse: over 90 days a story's words can match many bills other than the one it's
    about, whose title says little ("An Act to provide for reconciliation..."). Half the
    places go to bills named by title, then the bills that just passed."""
    named = [f"BILLS-119hr{n}ih" for n in range(1, 11)]

    def handler(request):
        if request.url.host == "api.govinfo.gov":
            enrolled = "billversion:enr" in json.loads(request.content)["query"]
            found = ["BILLS-119hr1enr", "BILLS-119s3001enr"] if enrolled else named
            return httpx.Response(200, json={"results": [{"packageId": p} for p in found]})
        kind, number = request.url.path.split("/")[-2:]
        return httpx.Response(200, json={"bill": {"title": f"{kind} {number}"}})

    resolver = Congress("k", httpx.Client(transport=httpx.MockTransport(handler)))
    found = resolver.search(
        DocRef.model_validate_json(ref(kind="us_bill", queries=["tax cuts", "border security"])),
        date(2026, 12, 17),
    )
    # H.R. 1 is in both lists and counts once.
    assert [c.title for c in found] == ["hr 1", "hr 2", "hr 3", "hr 4", "s 3001", "hr 5", "hr 6",
                                        "hr 7"]  # fmt: skip


@pytest.mark.parametrize(
    ("published", "congresses"),
    [
        (date(2027, 1, 2), [119]),  # the 119th's last day
        (date(2027, 1, 6), [120, 119]),  # passed in December, signed in January
        (date(2027, 4, 2), [120, 119]),
        (date(2027, 4, 3), [120]),
        (date(2028, 1, 6), [120]),  # a new year, but the same Congress
    ],
)
def test_a_bill_number_is_looked_up_in_the_congress_before_too_early_in_a_new_one(
    published, congresses
):
    """Each Congress numbers its bills from 1, so the number alone doesn't say which (#379)."""
    asked = []

    def handler(request):
        if request.url.host == "api.govinfo.gov":
            return httpx.Response(200, json={"results": []})
        congress, kind, number = request.url.path.split("/")[-3:]
        asked.append(int(congress))
        if congress == "120":  # no such bill there yet
            return httpx.Response(404, json={})
        return httpx.Response(200, json={"bill": {"title": f"{kind} {number}"}})

    resolver = Congress("k", httpx.Client(transport=httpx.MockTransport(handler)))
    found = resolver.search(
        DocRef.model_validate_json(ref(kind="us_bill", queries=["a"], number="H.R. 7147")),
        published,
    )
    assert asked == congresses
    old = ["https://www.congress.gov/bill/119th-congress/house-bill/7147"]
    assert [c.url for c in found] == (old if 119 in congresses else [])


def test_bill_status_reaches_the_pick_call(store):
    add(store, "a1", "npr-politics", "Epstein bill heads to Trump")
    claude = FakeClaude(identify=ref(kind="us_bill"))
    seen = []
    original = claude._create

    def spy(system, **kwargs):
        seen.append(kwargs["messages"][0]["content"])
        return original(system, **kwargs)

    claude.messages.create = spy
    resolver = congress()[0]
    assert link_documents(store, DocumentFinder([resolver], client=claude), NOW).linked == 1
    assert json.loads(seen[1])["results"]["1"]["status"].startswith("Signed by President")


@pytest.mark.parametrize(
    ("text", "parsed"),
    [("H.R. 185", ("hr", 185)), ("S. 5653", ("s", 5653)), ("H.J.Res. 12", ("hjres", 12)),
     ("S.Con.Res. 3", ("sconres", 3)), ("H 185", None), ("Section 5", None)],
)  # fmt: skip
def test_bill_numbers(text, parsed):
    assert parse_bill_number(text) == parsed


def test_congress_number_changes_on_january_3():
    assert [congress_for(date(*d)) for d in [(2026, 12, 4), (2027, 1, 2), (2027, 1, 3)]] == [
        119,
        119,
        120,
    ]


def test_court_rulings_search_courtlistener_with_the_token():
    seen = []

    def handler(request):
        seen.append(request)
        result = {
            "caseName": "Doe v. Maine",
            "absolute_url": "/opinion/1/doe-v-maine/",
            "dateFiled": "2026-12-03",
            "court": "Supreme Court of the United States",
        }
        return httpx.Response(200, json={"results": [result]})

    resolver = CourtListener("t", httpx.Client(transport=httpx.MockTransport(handler)))
    found = resolver.search(
        DocRef.model_validate_json(ref(kind="federal_court_ruling", queries=["a", "b", "c"])),
        NOW.date(),
    )
    assert len(seen) == 2  # the search limit is low; two queries at most
    assert seen[0].headers["Authorization"] == "Token t"
    assert seen[0].url.params["filed_after"] == "2026-11-18"
    assert [c.url for c in found] == ["https://www.courtlistener.com/opinion/1/doe-v-maine/"]


def test_courtlistener_searches_only_the_supreme_court_for_its_rulings():
    seen = []

    def handler(request):
        seen.append(request.url.params)
        return httpx.Response(200, json={"results": []})

    resolver = CourtListener("t", httpx.Client(transport=httpx.MockTransport(handler)))
    resolver.search(court_ref("Supreme Court of the United States"), NOW.date())
    resolver.search(court_ref("U.S. Court of Appeals for the Ninth Circuit"), NOW.date())
    assert [params.get("court") for params in seen] == ["scotus", "scotus", None, None]  # 2 each


# --- Supreme Court rulings: the Court's own lists, saved on 21 December 2026 -------------------
# The pages without their scripts (one holds the site's analytics key), and their whitespace
# normalized by the commit hooks; the tables are as the Court served them.

COURT = Path(__file__).parent / "fixtures" / "supreme_court"
# The production story's identification (PBS NewsHour, 17 December 2026). The ruling is Allen v.
# Caster, an unsigned order with a dissent of 16 December, on the Court's list of opinions
# relating to orders. CourtListener didn't have it five days later.
ALABAMA = [
    "Alabama congressional map",
    "Alabama voting rights decision",
    "Voting Rights Act Alabama",
]
ALABAMA_DAY = date(2026, 12, 17)


def court_ref(issuer, queries=ALABAMA, kind="federal_court_ruling"):
    return DocRef(kind=kind, name="", number="", issuer=issuer, search_queries=list(queries))


def supreme_court(fallback=None, refused=(), answer=403):
    """A SupremeCourt resolver over the saved pages; other terms' lists are empty, and only Allen
    v. Caster's docket is saved (trimmed to the fields read). Paths in `refused` answer with the
    status `answer`, or fail to connect when it's None."""
    seen, pauses = [], []

    def handler(request):
        seen.append(request.url.path)
        if request.url.path in refused:
            if answer is None:
                raise httpx.ConnectError("no route")
            return httpx.Response(answer, text="Access Denied")
        if request.url.path.startswith("/opinions/"):
            page, term = request.url.path.split("/")[2:4]
            saved = COURT / f"{page}_{term}.html"
            return httpx.Response(200, text=saved.read_text() if saved.exists() else "<table/>")
        if request.url.path == "/RSS/Cases/JSON/26-116.json":
            return httpx.Response(200, text=(COURT / "docket_26-116.json").read_text())
        return httpx.Response(404, text="Not found")

    client = httpx.Client(transport=httpx.MockTransport(handler))
    return SupremeCourt(fallback, client, pause=pauses.append), seen, pauses


def test_the_courts_lists_are_read_from_its_pages():
    site = "https://www.supremecourt.gov"
    slip = court_list((COURT / "slipopinion_26.html").read_text(), "opinion", site)
    orders = court_list((COURT / "relatingtoorders_26.html").read_text(), "on an order", site)
    assert [(d.day, d.docket, d.name) for d in slip] == [
        (date(2026, 12, 9), "25-459", "Salazar v. Paramount Global"),
        (date(2026, 11, 9), "26A560", "Mullin v. Friends of the Ruidosa Church"),
        (date(2026, 10, 14), "26A476", "FCC v. Brown"),
    ]
    assert slip[0].url == f"{site}/opinions/26pdf/25-459_new_o7jp.pdf"  # not the revision's
    assert slip[0].summary.startswith("An individual qualifies as a “consumer” under the Video")
    assert len(orders) == 10
    assert (orders[0].day, orders[0].docket, orders[0].name, orders[0].summary) == (
        date(2026, 12, 16), "26-116", "Allen v. Caster", ""
    )  # fmt: skip
    assert orders[0].url == f"{site}/opinions/26pdf/26-116_10n2.pdf"
    assert "25-6989" in [d.docket for d in orders]  # written with an en dash on the page


def test_a_supreme_court_ruling_is_found_on_the_courts_own_list():
    resolver, seen, pauses = supreme_court()
    found = resolver.search(court_ref("Supreme Court of the United States"), ALABAMA_DAY)
    # Every decision from 14 days before the story to 3 after, newest first: no list gives
    # the subject, so the pick call chooses among them.
    assert [(c.title, c.published) for c in found] == [
        ("Allen v. Caster", "2026-12-16"),
        ("K. M. K. v. Washington Interscholastic Activities Assn.", "2026-12-15"),
        ("Salazar v. Paramount Global", "2026-12-09"),
        ("Brown v. United States", "2026-12-07"),
        ("Pheasant v. United States", "2026-12-07"),
    ]
    allen = found[0]
    assert allen.url == "https://www.supremecourt.gov/opinions/26pdf/26-116_10n2.pdf"
    assert allen.doc_type == "opinion relating to an order"
    assert allen.status == (  # the docket's parties, where the list has no summary
        "Wes Allen, Alabama Secretary of State, et al. v. Marcus Caster, et al. "
        "From the United States Court of Appeals for the Eleventh Circuit."
    )
    assert found[2].status.startswith("An individual qualifies")  # the Court's summary
    assert found[1].status == ""  # a docket that can't be read leaves no status
    assert {c.database for c in found} == {"the Supreme Court's records"}
    assert seen[:2] == ["/opinions/slipopinion/26", "/opinions/relatingtoorders/26"]
    assert len(pauses) == len(seen) - 1  # a second apart, as robots.txt asks
    assert all(0 < p <= SupremeCourt.CRAWL_DELAY_S for p in pauses)
    requests = len(seen)
    resolver.search(court_ref("Supreme Court of the United States"), ALABAMA_DAY)
    assert len(seen) == requests  # each list and docket is read once a run


def test_more_decisions_than_places_go_by_shared_words():
    resolver = supreme_court()[0]
    resolver.MAX_RULINGS = 1
    found = resolver.search(court_ref("Supreme Court", ["video privacy consumer"]), ALABAMA_DAY)
    assert [c.title for c in found] == ["Salazar v. Paramount Global"]  # in its summary


def test_with_nothing_on_the_lists_courtlistener_searches_the_supreme_court():
    searched = []

    def handler(request):
        searched.append(request.url.params)
        result = {"caseName": "Doe v. Maine", "absolute_url": "/opinion/1/doe-v-maine/"}
        return httpx.Response(200, json={"results": [result]})

    courtlistener = CourtListener("t", httpx.Client(transport=httpx.MockTransport(handler)))
    september = date(2026, 9, 1)  # the term before: the saved lists have nothing for it
    found = supreme_court(courtlistener)[0].search(court_ref("Supreme Court"), september)
    assert [(c.title, c.database) for c in found] == [("Doe v. Maine", "CourtListener")]
    assert {p["court"] for p in searched} == {"scotus"}
    assert supreme_court()[0].search(court_ref("Supreme Court"), september) == []  # no token


def test_a_list_that_cant_be_read_counts_as_empty():
    searched = []

    def handler(request):
        searched.append(request.url.params)
        result = {"caseName": "Allen v. Caster", "absolute_url": "/opinion/3/allen-v-caster/"}
        return httpx.Response(200, json={"results": [result]})

    courtlistener = CourtListener("t", httpx.Client(transport=httpx.MockTransport(handler)))
    both = ("/opinions/slipopinion/26", "/opinions/relatingtoorders/26")
    resolver, seen, _ = supreme_court(courtlistener, refused=both)
    found = resolver.search(court_ref("Supreme Court"), ALABAMA_DAY)  # raises nothing
    assert [(c.title, c.database) for c in found] == [("Allen v. Caster", "CourtListener")]
    assert {p["court"] for p in searched} == {"scotus"}
    requests = len(seen)
    resolver.search(court_ref("Supreme Court"), ALABAMA_DAY)
    assert len(seen) == requests  # the refused lists aren't asked again this run

    # One list refused: the other's decisions are still the candidates, with no fallback.
    resolver = supreme_court(courtlistener, refused=("/opinions/slipopinion/26",))[0]
    found = resolver.search(court_ref("Supreme Court"), ALABAMA_DAY)
    assert found[0].title == "Allen v. Caster"
    assert "Salazar v. Paramount Global" not in [c.title for c in found]
    assert {c.database for c in found} == {"the Supreme Court's records"}


@pytest.mark.parametrize("answer", [None, 429, 503])
def test_a_list_that_fails_for_a_while_is_tried_again_next_run(store, answer):
    add(
        store,
        "a1",
        "pbs-newshour-politics",
        "Supreme Court tosses out Alabama map finding",
        15 * 24,
    )
    identify = court_ref("Supreme Court of the United States").model_dump_json()
    slip = ("/opinions/slipopinion/26",)
    finder = DocumentFinder(
        [supreme_court(refused=slip, answer=answer)[0]], client=FakeClaude(identify=identify)
    )
    report = link_documents(store, finder, NOW + timedelta(days=15, hours=1))
    assert (report.failed, report.not_found) == (1, 0)  # not "not found": that waits a day
    assert (doc_status(store, "a1"), _attempts(store, "a1")) == (None, 0)


@pytest.mark.parametrize(
    ("start", "end", "terms"),
    [
        (date(2026, 12, 3), date(2026, 12, 20), [2026]),
        (date(2027, 6, 14), date(2027, 7, 1), [2026]),
        (date(2026, 9, 20), date(2026, 10, 7), [2026, 2025]),
        (date(2026, 10, 2), date(2026, 10, 19), [2026, 2025]),  # before the first Monday
        (date(2026, 11, 2), date(2026, 11, 19), [2026]),
    ],
)
def test_court_terms(start, end, terms):
    assert court_terms(start, end) == terms


@pytest.mark.parametrize(
    ("issuer", "kind", "supreme"),
    [
        ("Supreme Court of the United States", "federal_court_ruling", True),
        ("U.S. Supreme Court", "federal_court_ruling", True),
        ("SCOTUS", "federal_court_ruling", True),
        ("U.S. Court of Appeals for the Fifth Circuit", "federal_court_ruling", False),
        ("", "federal_court_ruling", False),
        ("Ohio Supreme Court", "state_court_ruling", False),
    ],
)
def test_only_the_supreme_courts_rulings_go_to_its_lists(issuer, kind, supreme):
    lists, courtlistener = supreme_court()[0], CourtListener("t")
    finder = DocumentFinder([lists, courtlistener], client=FakeClaude())
    assert names_supreme_court(court_ref(issuer, kind=kind)) is supreme
    expected = lists if supreme else courtlistener
    assert finder.resolver_for(court_ref(issuer, kind=kind)) is expected


def test_a_supreme_court_story_links_to_the_courts_pdf(store):
    add(
        store,
        "a1",
        "pbs-newshour-politics",
        "Supreme Court tosses out Alabama map finding",
        15 * 24,
    )
    identify = json.dumps(
        {
            "kind": "federal_court_ruling",
            "name": "",
            "number": "",
            "issuer": "Supreme Court of the United States",
            "search_queries": ALABAMA,
        }
    )
    claude = FakeClaude(identify=identify, pick=1)
    finder = DocumentFinder([supreme_court()[0]], client=claude)
    assert link_documents(store, finder, NOW + timedelta(days=15, hours=1)).linked == 1
    doc = TestClient(create_app(store)).get("/v1/articles/a1").json()["document"]
    assert doc == {
        "kind": "federal_court_ruling",
        "title": "Allen v. Caster",
        "url": "https://www.supremecourt.gov/opinions/26pdf/26-116_10n2.pdf",
        "database": "the Supreme Court's records",
    }


def test_state_court_rulings_link_through_courtlistener(store):
    add(store, "a1", "npr-politics", "Ohio Supreme Court strikes down abortion waiting period")
    ruling = {
        "caseName": "Preterm-Cleveland v. Yost",
        "absolute_url": "/opinion/2/preterm-cleveland-v-yost/",
        "dateFiled": "2026-12-01",
        "court": "Ohio Supreme Court",
    }
    resolver = CourtListener(
        "t",
        httpx.Client(
            transport=httpx.MockTransport(lambda r: httpx.Response(200, json={"results": [ruling]}))
        ),
    )
    claude = FakeClaude(
        identify=ref(kind="state_court_ruling", queries=["abortion waiting period"])
    )
    assert link_documents(store, DocumentFinder([resolver], client=claude), NOW).linked == 1
    assert "state_court_ruling" in claude.systems[0]  # the identify prompt offers the kind
    page = TestClient(create_app(store)).get("/v1/articles/a1").json()
    assert page["document"] == {
        "kind": "state_court_ruling",
        "title": "Preterm-Cleveland v. Yost",
        "url": "https://www.courtlistener.com/opinion/2/preterm-cleveland-v-yost/",
        "database": "CourtListener",
    }


def test_rate_limit_is_a_failure_to_retry(store):
    add(store, "a1", "npr-politics", "Supreme Court rules on vaccine exemptions")
    limited = CourtListener(
        "t", httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(429)))
    )
    claude = FakeClaude(identify=ref(kind="federal_court_ruling"))
    assert link_documents(store, DocumentFinder([limited], client=claude), NOW).failed == 1


def test_keys_choose_the_databases(monkeypatch, tmp_path):
    monkeypatch.delenv("NONEWS_BACKEND", raising=False)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    monkeypatch.delenv("CONGRESS_API_KEY", raising=False)
    monkeypatch.delenv("COURTLISTENER_TOKEN", raising=False)
    env = tmp_path / ".env"
    env.write_text("# keys\nCONGRESS_API_KEY='from-file'\nCOURTLISTENER_TOKEN=from-file\n")
    monkeypatch.setenv("COURTLISTENER_TOKEN", "from-shell")
    load_env_file(env)
    import os

    assert os.environ["CONGRESS_API_KEY"] == "from-file"
    assert os.environ["COURTLISTENER_TOKEN"] == "from-shell"  # noqa: S105 - the shell wins
    names = [r.name for r in make_document_finder().resolvers]
    assert names == [
        "the Federal Register",
        "Congress.gov",
        "the Supreme Court's records",  # no key: before CourtListener, which takes the rest
        "CourtListener",
    ]
    names = [r.name for r in make_document_finder(store=object()).resolvers]
    assert "the state legislature's records" in names  # state laws need only the store
    assert "the national parliament's records" in names  # and so do other countries' Acts
    monkeypatch.setenv("NONEWS_BACKEND", "ollama")
    assert make_document_finder() is None


# --- state laws: matched against the laws the state legislature sources stored (#83) ---------


def law(store, aid, code, identifier, title, *, days_ago=3, abstract=""):  # noqa: PLR0913
    """A law stored from a state legislature source, as states.py stores it."""
    when = NOW - timedelta(days=days_ago)
    article = RawArticle(
        aid,
        f"{code}-legislature",
        f"https://legislature.example/{code}/{identifier.replace(' ', '').lower()}",
        f"{US_STATES[code]} {identifier}: {title}",
        f"{abstract} Became law {when.date()} (Signed by the governor).".strip(),
        when,
    )
    store.add_raw([article], NOW)


def state_ref(issuer="Ohio", number="", queries=(), name=""):
    return json.dumps(
        {
            "kind": "state_law",
            "name": name,
            "number": number,
            "issuer": issuer,
            "search_queries": list(queries),
        }
    )


def state_finder(store, claude):
    return DocumentFinder([StoredStateLaws(store)], client=claude)


def test_state_law_links_to_the_stored_law_by_its_number(store):
    law(store, "l1", "oh", "HB 96", "Make operating appropriations")
    law(store, "l2", "oh", "SB 96", "Designate Roy Rogers Day")  # same number, other chamber
    law(store, "l3", "oh", "HB 13", "Regards firearm suppressors")
    add(store, "a1", "npr-politics", "Ohio governor signs two-year budget, House Bill 96")
    claude = FakeClaude(identify=state_ref(number="House Bill 96"), pick=1)
    assert link_documents(store, state_finder(store, claude), NOW).linked == 1
    assert "state_law" in claude.systems[0]  # the identify prompt offers the kind
    doc = TestClient(create_app(store)).get("/v1/articles/a1").json()["document"]
    assert doc["kind"] == "state_law"
    assert doc["database"] == "the Ohio Legislature's records"
    assert doc["url"] in {
        "https://legislature.example/oh/hb96",
        "https://legislature.example/oh/sb96",
    }


@pytest.mark.parametrize(
    ("code", "issuer", "stored", "number"),
    [
        ("co", "Colorado", "HB 24-1001", "House Bill 1001"),
        ("co", "Colorado", "HB 24-1001", "HB24-1001"),
        ("dc", "District of Columbia", "B 25-0345", "Bill 345"),
    ],
)
def test_a_session_prefix_still_matches_the_bill_number(store, code, issuer, stored, number):
    """#181: the session's digits came first, so "HB 24-1001" was compared as 24."""
    law(store, "l1", code, stored, "Concerning the budget")
    law(store, "l2", code, stored.replace(stored.split("-")[1], "0024"), "Concerning parks")
    found = StoredStateLaws(store).search(
        DocRef.model_validate_json(state_ref(issuer=issuer, number=number)), NOW.date()
    )
    assert [c.title for c in found] == [f"{US_STATES[code]} {stored}: Concerning the budget"]


def test_state_law_search_finds_candidates_without_requests(store):
    law(store, "l1", "oh", "HB 96", "Make operating appropriations", days_ago=2)
    law(store, "l2", "oh", "SB 96", "Designate Roy Rogers Day", days_ago=5)
    law(store, "l3", "oh", "HB 13", "Regards firearm suppressors", abstract="Removes mufflers")
    law(store, "old", "oh", "HB 7", "Regards firearms", days_ago=400)  # before the lookback
    law(store, "wv", "wv", "HB 13", "Regards firearm suppressors")
    resolver = StoredStateLaws(store)

    def titles(**kw):
        return [
            c.title
            for c in resolver.search(DocRef.model_validate_json(state_ref(**kw)), NOW.date())
        ]

    # A number: every bill with it, most recent first, and nothing else.
    assert titles(number="HB96") == [
        "Ohio HB 96: Make operating appropriations",
        "Ohio SB 96: Designate Roy Rogers Day",
    ]
    assert titles(number="House Bill 5") == []  # not stored (yet): no other bill instead
    # No number: laws sharing words with the queries, best first.
    assert titles(queries=["firearm suppressors", "mufflers"]) == [
        "Ohio HB 13: Regards firearm suppressors"
    ]
    assert titles(issuer="West Virginia", queries=["firearm suppressors"]) == [
        "West Virginia HB 13: Regards firearm suppressors"
    ]
    assert titles(issuer="", queries=["firearm suppressors"]) == []  # no state named
    # The state's name and words like "bill" match every law: they don't count.
    assert titles(queries=["Ohio bill", "Ohio state law"]) == []


def test_state_law_stored_later_links_on_a_retry(store):
    add(store, "a1", "npr-politics", "Massachusetts expands autism care standards")
    claude = FakeClaude(identify=state_ref(issuer="Massachusetts", number="S 3312"), pick=1)
    assert link_documents(store, state_finder(store, claude), NOW).not_found == 1
    law(store, "l1", "ma", "S 3312", "An Act to enhance standards of care for autism", days_ago=0)
    assert (
        link_documents(store, state_finder(store, claude), NOW + timedelta(days=1, hours=1)).linked
        == 1
    )


@pytest.mark.parametrize(
    ("issuer", "name", "expected"),
    [
        ("West Virginia", "", "wv"),
        ("Virginia General Assembly", "", "va"),
        ("Governor", "Ohio budget bill", "oh"),
        ("District of Columbia", "", "dc"),
        ("Ontario", "", None),
        ("New York City", "", None),  # a city, not the state
        ("Kansas City Council", "", None),
    ],
)
def test_state_code(issuer, name, expected):
    ref_ = DocRef(kind="state_law", name=name, number="", issuer=issuer, search_queries=[])
    assert state_code(ref_) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("House Bill 96", 96),
        ("HB0096", 96),
        ("S. 3312", 3312),
        ("the budget", None),
        ("Colorado HB 24-1001", 1001),  # #181: the session comes first
        ("HB24-1001", 1001),
        ("District of Columbia B 25-0345", 345),
    ],
)
def test_bill_digits(text, expected):
    assert bill_digits(text) == expected


# --- other countries' Acts: matched against the Acts the parliament sources stored (#84) ------
# Every record here is made up, in the shapes national_laws.py stores.


def act(store, aid, source_id, title, description, *, days_ago=3):  # noqa: PLR0913
    """An Act stored from a national parliament source, as national_laws.py stores it."""
    article = RawArticle(
        aid,
        source_id,
        f"https://parliament.example/{source_id}/{aid}",
        title,
        description,
        NOW - timedelta(days=days_ago),
    )
    store.add_raw([article], NOW)


def act_ref(issuer="Canada", number="", queries=(), name=""):
    return json.dumps(
        {
            "kind": "national_act",
            "name": name,
            "number": number,
            "issuer": issuer,
            "search_queries": list(queries),
        }
    )


def acts_found(store, **kw):
    resolver = StoredNationalActs(store)
    return [c.title for c in resolver.search(DocRef.model_validate_json(act_ref(**kw)), NOW.date())]


def test_a_story_links_to_the_stored_act_by_its_bill_number(store):
    act(
        store,
        "c42",
        "ca-parliament",
        "C-42: An Act respecting the Port of Example",
        "Short title: Example Port Act. Received Royal Assent on 2026-12-07.",
    )
    act(store, "s4", "ca-parliament", "S-4: An Act to amend the Example Ports Act", "")
    add(store, "a1", "pbs-newshour-politics", "Canada's port bill, C-42, becomes law")
    claude = FakeClaude(identify=act_ref(number="Bill C-42"), pick=1)
    finder = DocumentFinder([StoredNationalActs(store)], client=claude)
    assert link_documents(store, finder, NOW).linked == 1
    assert "national_act" in claude.systems[0]  # the identify prompt offers the kind
    doc = TestClient(create_app(store)).get("/v1/articles/a1").json()["document"]
    assert doc == {
        "kind": "national_act",
        "title": "C-42: An Act respecting the Port of Example",
        "url": "https://parliament.example/ca-parliament/c42",
        "database": "the Parliament of Canada's records",
    }


def test_act_search_finds_candidates_without_requests(store):
    act(store, "c42", "ca-parliament", "C-42: An Act respecting the Port of Example", "")
    act(store, "c4", "ca-parliament", "C-4: An Act to amend the Example Fisheries Act", "")
    act(
        store,
        "uk1",
        "gb-legislation",
        "Example Tenancies Act 2026",
        "An Act to make provision about rented homes. An Act of the UK Parliament (2026 c. 30),",
    )
    act(store, "uk2", "gb-legislation", "Example Harbours Act 2026", "An Act about harbours.")
    act(store, "old", "gb-legislation", "Example Tenancies Act 2025", "", days_ago=400)
    act(store, "ie1", "ie-oireachtas", "Example Tenancies Act 2026", "Signed into law.")
    act(store, "au1", "au-legislation", "Example Fisheries Act 2026", "Received Royal Assent.")

    # Canada, with a bill number: that bill and nothing else, whatever the words say.
    assert acts_found(store, number="c-4", queries=["port of example"]) == [
        "C-4: An Act to amend the Example Fisheries Act"
    ]
    assert acts_found(store, number="C-7") == []  # not stored (yet): no other bill instead
    # No number: Acts sharing words with the name and the queries, best first.
    assert acts_found(store, queries=["fisheries"]) == [
        "C-4: An Act to amend the Example Fisheries Act"
    ]
    assert acts_found(store, issuer="United Kingdom", name="Example Tenancies Act") == [
        "Example Tenancies Act 2026",
        "Example Harbours Act 2026",  # shares one word; the pick call decides
    ]
    assert acts_found(store, issuer="UK", queries=["rented homes"]) == [
        "Example Tenancies Act 2026"
    ]
    # Each country reads its own parliament's Acts only.
    assert acts_found(store, issuer="Ireland", queries=["tenancies", "harbours"]) == [
        "Example Tenancies Act 2026"
    ]
    assert acts_found(store, issuer="Australia", queries=["fisheries"]) == [
        "Example Fisheries Act 2026"
    ]
    # A number means a bill only in Canada: elsewhere the words decide.
    assert acts_found(store, issuer="Australia", number="C-4", queries=["fisheries"]) == [
        "Example Fisheries Act 2026"
    ]
    assert acts_found(store, issuer="", queries=["tenancies"]) == []  # no country named
    assert acts_found(store, issuer="New Zealand", queries=["tenancies"]) == []  # none stored
    # The country's name and words like "act" match every Act: they don't count.
    assert acts_found(store, issuer="United Kingdom", queries=["UK act", "British law"]) == []


def test_an_act_stored_later_links_on_a_retry(store):
    add(store, "a1", "pbs-newshour-politics", "UK tenancy reforms become law")
    claude = FakeClaude(identify=act_ref(issuer="United Kingdom", queries=["tenancies"]), pick=1)
    finder = DocumentFinder([StoredNationalActs(store)], client=claude)
    assert link_documents(store, finder, NOW).not_found == 1
    act(store, "uk1", "gb-legislation", "Example Tenancies Act 2026", "", days_ago=0)
    report = link_documents(store, finder, NOW + timedelta(days=1, hours=1))
    assert report.linked == 1
    doc = TestClient(create_app(store)).get("/v1/articles/a1").json()["document"]
    assert doc["database"] == "legislation.gov.uk"


@pytest.mark.parametrize(
    ("issuer", "expected"),
    [
        ("Canada", "ca-parliament"),
        ("Parliament of Canada", "ca-parliament"),
        ("Canadian Parliament", "ca-parliament"),
        ("Australia", "au-legislation"),
        ("Australian Parliament", "au-legislation"),
        ("Ireland", "ie-oireachtas"),
        ("Irish government", "ie-oireachtas"),
        ("United Kingdom", "gb-legislation"),
        ("UK Parliament", "gb-legislation"),
        ("U.K.", "gb-legislation"),
        ("Britain", "gb-legislation"),
        ("Northern Ireland Assembly", None),  # neither Ireland's nor a UK Act stored here
        ("Ukraine", None),
        ("New Zealand", None),
        ("", None),
    ],
)
def test_parliament_source(issuer, expected):
    ref_ = DocRef(kind="national_act", name="", number="", issuer=issuer, search_queries=[])
    assert parliament_source(ref_) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("C-42", "C-42"),
        ("Bill C-42", "C-42"),
        ("c42", "C-42"),
        ("S-004", "S-4"),
        ("C-42: An Act respecting the Port of Example", "C-42"),
        ("2026 c. 30", None),  # a UK chapter number, not a bill
        ("the budget", None),
    ],
)
def test_canadian_bill(text, expected):
    assert canadian_bill(text) == expected


# --- lookups that keep failing (#180) ------------------------------------------------------


def _attempts(store, aid):
    with store._conn() as conn:
        return conn.execute("SELECT doc_attempts FROM articles WHERE id = ?", (aid,)).fetchone()[0]


def test_a_lookup_that_keeps_failing_is_left_without_a_link(store):
    add(store, "a1", "npr-politics", "USDA proposes school lunch rules")
    claude = FakeClaude(error=ValueError("bad answer"))
    for _ in range(MAX_ATTEMPTS):
        assert link_documents(store, finder(claude), NOW).failed == 1
    assert doc_status(store, "a1") == "failed"
    assert link_documents(store, finder(claude), NOW).failed == 0
    assert len(claude.systems) == MAX_ATTEMPTS


def test_a_failing_search_again_counts_too(store):
    add(store, "a1", "npr-politics", "USDA proposes school lunch rules")
    link_documents(store, finder(FakeClaude(pick=0)), NOW)  # not found: searched again daily
    broken = register(status=400)[0]
    for run in range(MAX_ATTEMPTS):  # a failed search leaves it due: asked every run
        link_documents(store, finder(FakeClaude(), broken), NOW + timedelta(days=2, hours=run))
    assert doc_status(store, "a1") == "failed"


def test_an_unexpected_answer_shape_fails_that_story_only(store):
    add(store, "a1", "npr-politics", "Senate passes farm bill")
    add(store, "a2", "pbs-newshour-politics", "Epstein bill heads to Trump", 1)

    def handler(request):
        if request.url.host == "api.govinfo.gov":
            return httpx.Response(200, json={"results": [{"id": "no packageId"}]})
        return httpx.Response(200, json={})

    shapeless = Congress("k", httpx.Client(transport=httpx.MockTransport(handler)))
    claude = FakeClaude(identify=ref(kind="us_bill", number="H.R. 185"))
    report = link_documents(store, DocumentFinder([shapeless], client=claude), NOW)
    assert report.failed == 2  # a KeyError each, and the run went on to the second story
    assert (_attempts(store, "a1"), _attempts(store, "a2")) == (1, 1)


def _api_error(cls, status):
    request = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
    return cls("no", response=httpx.Response(status, request=request), body=None)


@pytest.mark.parametrize(
    "error",
    [_api_error(anthropic.RateLimitError, 429), _api_error(anthropic.AuthenticationError, 401)],
)
def test_a_claude_rate_limit_or_account_error_stops_the_lookups(store, error):
    add(store, "a1", "npr-politics", "USDA proposes school lunch rules")
    add(
        store,
        "a2",
        "pbs-newshour-politics",
        "USDA proposes school lunch rules on ultraprocessed food",
        1,
    )
    claude = FakeClaude(error=error)
    link_documents(store, finder(claude), NOW)
    assert len(claude.systems) == 1  # the second story waits for the next run
    assert (_attempts(store, "a1"), _attempts(store, "a2")) == (0, 0)


@pytest.mark.parametrize("status", [None, 429, 503])
def test_a_network_error_a_server_error_or_a_rate_limit_does_not_count(store, status):
    add(store, "a1", "npr-politics", "Supreme Court rules on vaccine exemptions")

    def handler(request):
        if status is None:
            raise httpx.ConnectError("no route")
        return httpx.Response(status)

    down = CourtListener("t", httpx.Client(transport=httpx.MockTransport(handler)))
    claude = FakeClaude(identify=ref(kind="federal_court_ruling"))
    for _ in range(MAX_ATTEMPTS + 1):
        assert link_documents(store, DocumentFinder([down], client=claude), NOW).failed == 1
    assert (doc_status(store, "a1"), _attempts(store, "a1")) == (None, 0)


@pytest.mark.parametrize(
    "error",
    [_api_error(anthropic.InternalServerError, 500), _api_error(anthropic.APIStatusError, 529)],
)
def test_claude_being_down_or_overloaded_does_not_count(store, error):
    add(store, "a1", "npr-politics", "USDA proposes school lunch rules")
    for _ in range(MAX_ATTEMPTS + 1):
        assert link_documents(store, finder(FakeClaude(error=error)), NOW).failed == 1
    assert (doc_status(store, "a1"), _attempts(store, "a1")) == (None, 0)


def test_a_story_never_looked_up_is_left_after_a_week(store):
    add(store, "a1", "npr-politics", "USDA proposes school lunch rules")
    claude = FakeClaude()
    later = NOW + RETRY_FOR + timedelta(hours=1)
    assert link_documents(store, finder(claude), later).linked == 0
    assert claude.systems == []


def test_a_title_search_is_plain_words():
    resolver, calls = congress()
    resolver.search(
        DocRef.model_validate_json(ref(kind="us_bill", queries=['H.R. 1: "lower costs" (2026)'])),
        NOW.date(),
    )
    searches = [json.loads(c.content)["query"] for c in calls if c.url.host == "api.govinfo.gov"]
    assert searches[0].endswith("title:(H.R. 1 lower costs 2026)")
