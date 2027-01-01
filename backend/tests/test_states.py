"""Local decisions: state laws from Open States, the local screen, and scoped feeds."""

import json
from datetime import UTC, date, datetime, timedelta

import anthropic
import httpx
import pytest
from fastapi.testclient import TestClient

from nonews import backends, pipeline
from nonews.api import create_app
from nonews.fetch import RawArticle
from nonews.local_screen import HaikuScreen, routine_title
from nonews.merge import group_stories
from nonews.sources import SOURCES_BY_ID, STATE_SOURCES
from nonews.states import BULK_MARGIN, MAX_PAGES, OpenStates, Updates, _re_import, jurisdiction
from tests.conftest import NOW
from tests.test_merge import FakeMatcher, FakeMessagesClient, add

OHIO = SOURCES_BY_ID["oh-legislature"]
SINCE = datetime(2026, 11, 30, 6, 0, tzinfo=UTC)


def bill(identifier, title, actions, **extra):
    return {
        "identifier": identifier,
        "title": title,
        "openstates_url": f"https://openstates.org/oh/bills/136/{identifier.replace(' ', '')}/",
        "actions": actions,
        "abstracts": [{"abstract": f"<p>About {identifier}.</p>"}],
        "sources": [{"url": f"https://legislature.ohio.gov/{identifier.replace(' ', '')}"}],
        "classification": ["bill"],
        "updated_at": "2026-12-03T10:00:00.123456+00:00",
        **extra,
    }


def signed(day, kind="executive-signature"):
    return {"date": day, "classification": [kind], "description": "Signed by the Governor"}


PASSED = {"date": "2026-12-01", "classification": ["passage"], "description": "Passed"}


def open_states(pages):
    """An OpenStates client over a fake API holding these bills (one list per page of 20)."""
    live = LiveStates([b for page in pages for b in page])
    return live.client(), live.requests


def test_enacted_bills_become_articles():
    client, requests = open_states(
        [
            [
                bill("HB 96", "Caps insulin copays", [PASSED, signed("2026-12-02")]),
                bill("SB 2", "Changes a filing date", [PASSED]),  # passed, not yet law
                bill("HB 7", "Old law", [signed("2026-11-01")]),  # over SIGNED_WITHIN ago
            ],
            [
                bill("HB 8", "Law without signature", [signed("2026-12-01", "became-law")]),
                # Signed over SIGNED_WITHIN ago; the later "became law" is only its effective date.
                bill(
                    "HB 9",
                    "Signed earlier",
                    [signed("2026-10-24"), signed("2027-02-23", "became-law")],
                ),
                bill("HB 10", "Bad date", [signed("2028-03-27")]),  # in the future: a data error
                bill(
                    "HR 5", "Honoring a team", [signed("2026-12-01")], classification=["resolution"]
                ),
            ],
        ]
    )
    articles = client.enacted(OHIO, SINCE, today=date(2026, 12, 4)).laws
    assert [a.title for a in articles] == [
        "Ohio HB 96: Caps insulin copays",
        "Ohio HB 8: Law without signature",
    ]
    first = articles[0]
    assert first.source_id == "oh-legislature"
    assert first.url == "https://legislature.ohio.gov/HB96"  # the legislature's own page
    assert first.description == "About HB 96. Became law 2026-12-02 (Signed by the Governor)."
    assert first.published_at.date() == date(2026, 12, 2)
    assert len(requests) == 1  # seven bills: one page
    assert requests[0].headers["X-API-KEY"] == "secret"
    assert "secret" not in str(requests[0].url)  # the key never goes in a URL
    assert requests[0].url.params["jurisdiction"] == jurisdiction("oh")
    assert requests[0].url.params.get_list("include") == ["actions", "abstracts", "sources"]
    assert jurisdiction("dc") == "ocd-jurisdiction/country:us/district:dc/government"


class FakeStates:
    def __init__(self, fail_on=(), status=500, body=""):
        self.fail_on, self.status, self.body, self.calls = set(fail_on), status, body, []

    def enacted(self, source, since):
        self.calls.append(source.id)
        if source.id in self.fail_on:
            request = httpx.Request("GET", "https://v3.openstates.org/bills")
            response = httpx.Response(self.status, text=self.body, request=request)
            raise httpx.HTTPStatusError("failed", request=request, response=response)
        if source.id != "oh-legislature":
            return Updates([], None, done=True)
        url = "https://legislature.ohio.gov/hb96"
        law = RawArticle("oh1", source.id, url, "Ohio HB 96: Caps insulin copays", "", NOW)
        return Updates([law], None, done=True)


@pytest.mark.parametrize(
    ("sources", "expected"),
    [
        (  # New York lists its API first, then the page readers can use
            [
                "https://legislation.nysenate.gov/api/3/bills/2025-2026/A10411?summary=&detail=",
                "http://www.nysenate.gov/legislation/bills/2025/A10411",
            ],
            "https://www.nysenate.gov/legislation/bills/2025/A10411",  # moved to HTTPS (#495)
        ),
        (  # only API addresses: Open States' own page instead
            ["https://search-prod.lis.state.oh.us/api/v2/general_assembly_136/legislation/hb96/"],
            "https://openstates.org/oh/bills/136/HB96/",
        ),
        (  # links no reader can use are passed over for the next one
            ["javascript:alert(1)", "/bills/hb96", "https://legislature.ohio.gov/HB96"],
            "https://legislature.ohio.gov/HB96",
        ),
        (  # and with none left, Open States' own page
            ["ftp://legislature.ohio.gov/HB96", "https://[legislature.ohio.gov/HB96"],
            "https://openstates.org/oh/bills/136/HB96/",
        ),
    ],
)
def test_a_law_links_to_a_page_not_an_api(sources, expected):
    def handler(request):
        b = bill("HB 96", "Caps insulin copays", [signed("2026-12-02")])
        b["sources"] = [{"url": u} for u in sources]
        return httpx.Response(200, json={"results": [b], "pagination": {"max_page": 1}})

    client = OpenStates("k", httpx.Client(transport=httpx.MockTransport(handler)), gap_s=0)
    [law] = client.enacted(OHIO, SINCE, today=date(2026, 12, 4)).laws
    assert law.url == expected


def test_a_law_with_no_https_page_is_left_out():
    unusable = {"sources": [], "openstates_url": "javascript:alert(1)"}
    client, _ = open_states([[bill("HB 96", "Caps copays", [signed("2026-12-02")], **unusable)]])
    assert client.enacted(OHIO, SINCE, today=date(2026, 12, 4)).laws == []


def test_fetch_skips_a_failing_state_and_stops_at_the_rate_limit(store):
    report = pipeline.IngestReport()
    pipeline.fetch_state_laws(store, FakeStates(fail_on={"ak-legislature"}), report, NOW)
    assert (report.fetched, report.new) == (1, 1)
    assert list(report.source_errors) == ["ak-legislature"]

    limited = FakeStates(fail_on={"al-legislature"}, status=429)
    later = NOW + pipeline.STATE_EVERY  # every state is due again
    pipeline.fetch_state_laws(store, limited, pipeline.IngestReport(), later)
    assert limited.calls == ["al-legislature"]  # the first state hit the limit: stop
    # The quota ran out, not Alabama: only Alaska's error counts as the source failing.
    assert [f["source_id"] for f in store.failing_sources()] == ["ak-legislature"]


@pytest.mark.parametrize("status", [401, 403])
def test_a_refused_key_stops_the_states_at_the_first_answer(store, status):
    """#182: a revoked key made 51 failing requests, 12 seconds apart, on every run."""
    refused = FakeStates(fail_on={s.id for s in STATE_SOURCES}, status=status)
    report = pipeline.IngestReport()
    pipeline.fetch_state_laws(store, refused, report, NOW)
    assert refused.calls == ["al-legislature"]
    assert list(report.source_errors) == ["al-legislature"]
    fixed = FakeStates()
    pipeline.fetch_state_laws(store, fixed, pipeline.IngestReport(), NOW + timedelta(minutes=30))
    assert len(fixed.calls) == len(STATE_SOURCES)  # a new key: every state is asked next run


def test_a_state_that_answers_an_error_waits_its_usual_day(store):
    """#182: a state answering 500 or 400 was asked again every 30 minutes."""
    pipeline.fetch_state_laws(
        store, FakeStates(fail_on={"ak-legislature"}), pipeline.IngestReport(), NOW
    )
    states = FakeStates()
    pipeline.fetch_state_laws(store, states, pipeline.IngestReport(), NOW + timedelta(hours=1))
    assert states.calls == []
    pipeline.fetch_state_laws(store, states, pipeline.IngestReport(), NOW + pipeline.STATE_EVERY)
    assert "ak-legislature" in states.calls


def test_a_network_error_is_asked_again_next_run(store):
    class Offline(FakeStates):
        def enacted(self, source, since):
            if source.id == "ak-legislature":
                self.calls.append(source.id)
                raise httpx.ConnectError("no route")
            return super().enacted(source, since)

    pipeline.fetch_state_laws(store, Offline(), pipeline.IngestReport(), NOW)
    states = FakeStates()
    pipeline.fetch_state_laws(store, states, pipeline.IngestReport(), NOW + timedelta(minutes=30))
    assert states.calls == ["ak-legislature"]


@pytest.mark.parametrize(
    ("title", "routine"),
    [
        ("Ohio HB 12: Designates a portion of State Route 4 as the Smith Memorial Highway", True),
        ("Texas SB 3: Designating the second week of May as Bee Week", True),
        ("Ohio HB 30: Makes technical corrections to the Revised Code", True),
        ("Ohio HB 13: Designate Roy Rogers Day", True),
        (
            "District of Columbia CER 26-0269: Barbara D. Morgan Recognition Resolution of 2026",
            True,
        ),
        ("District of Columbia PR 26-0842: Local Rent Supplement Program Contract No. 2026", True),
        ("Ohio HB 14: Designates funding for day care centers in rural counties", False),
        ("Iowa SF 9: An Act for the relief of John Doe", True),
        ("Ohio HB 96: Provides property tax relief of up to $500 for seniors", False),
        ("Ohio HB 50: Names the state's new health insurance exchange", False),
    ],
)
def test_routine_titles(title, routine):
    assert routine_title(title) is routine


class FakeScreen:
    def __init__(self, answer=True, error=None):
        self.answer, self.error, self.seen = answer, error, []

    def significant(self, article):
        self.seen.append(article.id)
        if self.error:
            raise self.error
        return self.answer


def law(store, aid, title):
    """An Ohio law, with a reader in Ohio so it is classified (#116)."""
    url = f"https://legislature.ohio.gov/{aid}"
    store.add_raw([RawArticle(aid, "oh-legislature", url, title, "", NOW)], NOW)
    store.want({"us-oh"}, NOW)


@pytest.mark.parametrize(
    ("screen", "kept"),
    [(FakeScreen(True), True), (FakeScreen(False), False), (FakeScreen(error=ValueError()), True)],
)
def test_local_screen(store, screen, kept):
    law(store, "oh1", "Ohio HB 96: Caps insulin copays")
    law(store, "oh2", "Ohio HB 12: Names the Smith Memorial Bridge")
    add(store, "n1", "example-news", "Senate passes farm bill")  # national: never screened
    store.add_raw(
        [
            RawArticle(
                "n2", "example-news", "https://example.org/n2", "Congress passes bill", "", NOW
            )
        ],
        NOW,
    )
    report = pipeline.IngestReport()
    remaining = pipeline._screen(store, store.pending(50, NOW), report, screen)
    assert [a.id for a in remaining] == (["n2", "oh1"] if kept else ["n2"])  # national first
    assert screen.seen == ["oh1"]  # the bridge was dropped by its title, for free
    assert (report.prefiltered, report.screened_out) == (1, 0 if kept else 1)


class StoppingScreen(FakeScreen):
    """Answers `ok` calls, then raises `error` on every call after."""

    def __init__(self, error, ok=0):
        super().__init__(answer=True)
        self.stop, self.ok = error, ok

    def significant(self, article):
        self.seen.append(article.id)
        if len(self.seen) > self.ok:
            raise self.stop
        return self.answer


def api_error(cls, status):
    request = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
    return cls("refused", response=httpx.Response(status, request=request), body=None)


@pytest.mark.parametrize(
    "error",
    [
        api_error(anthropic.RateLimitError, 429),
        api_error(anthropic.AuthenticationError, 401),
        api_error(anthropic.PaymentRequiredError, 402),
    ],
)
def test_a_stopped_screen_leaves_local_laws_pending(store, error):
    """#173: a rate-limited screen used to send every local law on to the classifier."""
    law(store, "oh1", "Ohio HB 96: Caps insulin copays")
    law(store, "oh2", "Ohio HB 97: Funds rural clinics")
    law(store, "oh3", "Ohio HB 98: Sets school bus standards")
    law(store, "oh4", "Ohio HB 12: Names the Smith Memorial Bridge")
    national = RawArticle("n1", "example-news", "https://example.org/n1", "Farm bill", "", NOW)
    store.add_raw([national], NOW)
    screen = StoppingScreen(error, ok=1)
    report = pipeline.IngestReport()
    remaining = pipeline._screen(store, store.pending(50, NOW), report, screen)
    assert [a.id for a in remaining] == ["n1", "oh1"]  # national first; screened before the stop
    assert screen.seen == ["oh1", "oh2"]  # one failed call, then no more
    assert report.prefiltered == 1  # the bridge, by its free title rule
    assert {a.id for a in store.pending(50, NOW)} >= {"oh2", "oh3"}  # still waiting, not rejected


def test_a_screen_without_a_stop_still_passes_each_failure_on(store):
    law(store, "oh1", "Ohio HB 96: Caps insulin copays")
    law(store, "oh2", "Ohio HB 97: Funds rural clinics")
    screen = FakeScreen(error=api_error(anthropic.InternalServerError, 500))
    remaining = pipeline._screen(store, store.pending(50, NOW), pipeline.IngestReport(), screen)
    assert [a.id for a in remaining] == ["oh1", "oh2"]
    assert screen.seen == ["oh1", "oh2"]


@pytest.mark.parametrize(("answer", "expected"), [(True, True), (False, False)])
def test_haiku_screen_reads_the_answer(answer, expected):
    client = FakeMessagesClient(json.dumps({"significant": answer}))
    article = RawArticle("oh1", "oh-legislature", "u", "Ohio HB 96: Caps insulin copays", "", NOW)
    assert HaikuScreen(client).significant(article) is expected
    assert client.requests[0]["model"] == "claude-haiku-5-5"


@pytest.mark.parametrize(
    ("text", "stop"), [("nope", "end_turn"), ('{"significant": 1}', "max_tokens")]
)
def test_haiku_screen_raises_on_unusable_answers(text, stop):
    article = RawArticle("oh1", "oh-legislature", "u", "t", "", NOW)
    with pytest.raises(ValueError, match="screen"):
        HaikuScreen(FakeMessagesClient(text, stop)).significant(article)


def test_local_stories_reach_only_readers_there(store):
    add(store, "oh1", "oh-legislature", "Ohio caps insulin copays at $35")
    add(store, "n1", "example-news", "Senate passes farm bill", hours=1)
    api = TestClient(create_app(store))

    def ids(**params):
        return [i["id"] for i in api.get("/v1/feed/decisions", params=params).json()["items"]]

    assert ids() == ["n1"]
    assert ids(region="us") == ["n1"]  # a country alone adds no state's laws
    assert ids(region="us-tx") == ["n1"]
    assert ids(region="us-oh") == ["n1", "oh1"]
    assert api.get("/v1/feed/decisions", params={"region": "Ohio"}).status_code == 422
    page = api.get("/v1/articles/oh1").json()  # a direct link works for anyone
    assert page["source"] == {
        "id": "oh-legislature",
        "name": "Ohio Legislature",
        "kind": "primary",
        "homepage": "https://openstates.org/oh/",
        "scope": "us-oh",
        "league": None,
        "postseason": False,
        "outlet": "Ohio Legislature",
        "licence": None,
    }


def test_local_and_national_versions_never_merge(store):
    add(store, "n1", "example-news", "Ohio caps insulin copays at $35 a month")
    group_stories(store, None)
    add(store, "oh1", "oh-legislature", "Ohio caps insulin copays at $35 a month", hours=1)
    matcher = FakeMatcher(answer=0)
    group_stories(store, matcher)
    assert matcher.calls == []  # no candidate across scopes


def test_backends_build_the_state_fetcher_only_with_a_key(monkeypatch):
    monkeypatch.delenv("OPENSTATES_API_KEY", raising=False)
    assert backends.make_state_fetcher() is None
    monkeypatch.setenv("OPENSTATES_API_KEY", "k")
    assert isinstance(backends.make_state_fetcher(), OpenStates)
    monkeypatch.setenv("NONEWS_BACKEND", "ollama")
    assert backends.make_local_screen() is None
    monkeypatch.setenv("NONEWS_BACKEND", "anthropic")
    assert isinstance(backends.make_local_screen(), HaikuScreen)


def test_haiku_screen_records_its_cost():
    calls = []

    class Meter:
        def record(self, task, requested, message, **kw):
            calls.append((task, requested))

    client = FakeMessagesClient(json.dumps({"significant": True}))
    article = RawArticle("oh1", "oh-legislature", "u", "t", "", NOW)
    HaikuScreen(client, meter=Meter()).significant(article)
    assert calls == [("screen", "claude-haiku-5-5")]


def test_rate_limit_waits_once_then_fails():
    answers = [429, 200, 429, 429]
    waits = []

    def handler(request):
        status = answers.pop(0)
        body = {"results": [], "pagination": {"max_page": 1}}
        return httpx.Response(status, json=body if status == 200 else {})

    client = OpenStates(
        "k", httpx.Client(transport=httpx.MockTransport(handler)), gap_s=0, sleep=waits.append
    )
    assert client.enacted(OHIO, SINCE).laws == []  # 429, wait, then 200
    assert 60.0 in waits
    with pytest.raises(httpx.HTTPStatusError):
        client.enacted(OHIO, SINCE)  # 429 twice: give up until the next run


def test_a_later_effective_date_is_kept():
    client, _ = open_states(
        [
            [
                bill(
                    "SB 214",
                    "Suppressors",
                    [signed("2026-12-01"), signed("2027-02-23", "became-law")],
                )
            ]
        ]
    )
    [law] = client.enacted(OHIO, SINCE, today=date(2026, 12, 4)).laws
    assert law.published_at.date() == date(2026, 12, 1)
    assert law.description.endswith(
        "Became law 2026-12-01 (Signed by the Governor). Takes effect 2027-02-23."
    )


def test_each_state_is_asked_at_most_once_a_day(store):
    states = FakeStates(fail_on={"az-legislature"}, status=429)
    pipeline.fetch_state_laws(store, states, pipeline.IngestReport(), NOW)
    assert states.calls == ["al-legislature", "ak-legislature", "az-legislature"]
    states = FakeStates()
    pipeline.fetch_state_laws(store, states, pipeline.IngestReport(), NOW + timedelta(hours=1))
    assert states.calls[0] == "az-legislature"  # cut off by the minute's limit: asked again
    assert len(states.calls) == len(STATE_SOURCES) - 2  # Alabama and Alaska: asked an hour ago
    later = FakeStates()
    pipeline.fetch_state_laws(
        store, later, pipeline.IngestReport(), NOW + timedelta(hours=24, minutes=30)
    )
    assert later.calls == ["al-legislature", "ak-legislature"]  # the rest were asked 23.5h ago


def test_the_daily_limit_stops_state_laws_until_the_next_day(store):
    used_up = FakeStates(fail_on={"ak-legislature"}, status=429, body="exceeded limit of 250/day")
    pipeline.fetch_state_laws(store, used_up, pipeline.IngestReport(), NOW)
    assert used_up.calls == ["al-legislature", "ak-legislature"]
    same_day = FakeStates()
    pipeline.fetch_state_laws(store, same_day, pipeline.IngestReport(), NOW + timedelta(hours=23))
    assert same_day.calls == []  # no requests wasted on a limit that's still reached
    next_day = FakeStates()
    pipeline.fetch_state_laws(store, next_day, pipeline.IngestReport(), NOW + timedelta(hours=24))
    assert next_day.calls[:2] == ["al-legislature", "ak-legislature"]  # both due again


def test_a_daily_limit_answer_fails_without_waiting():
    waits = []

    def handler(request):
        return httpx.Response(429, json={"detail": "exceeded limit of 250/day: 251"})

    client = OpenStates(
        "k", httpx.Client(transport=httpx.MockTransport(handler)), gap_s=0, sleep=waits.append
    )
    with pytest.raises(httpx.HTTPStatusError):
        client.enacted(OHIO, SINCE)
    assert 60.0 not in waits  # waiting a minute wouldn't help


def test_an_unexpected_answer_fails_that_state_only(store):
    """#164: a JSONDecodeError (a maintenance page with status 200) used to end the ingest."""

    class Maintenance(FakeStates):
        def enacted(self, source, since):
            if source.id == "ak-legislature":
                self.calls.append(source.id)
                raise json.JSONDecodeError("Expecting value", "<html>", 0)
            return super().enacted(source, since)

    states = Maintenance()
    report = pipeline.IngestReport()
    pipeline.fetch_state_laws(store, states, report, NOW)
    assert (report.fetched, report.new) == (1, 1)  # Ohio, after Alaska failed
    assert report.source_errors["ak-legislature"].startswith("JSONDecodeError")
    assert [f["source_id"] for f in store.failing_sources()] == ["ak-legislature"]
    states.calls.clear()
    pipeline.fetch_state_laws(store, states, pipeline.IngestReport(), NOW + timedelta(hours=1))
    assert states.calls == []  # waits its usual day, like the states that answered


# --- reading by update time, from where the last poll stopped (#165, #183) ------------------


def test_bills_are_read_by_update_time_from_the_given_point():
    client, requests = open_states([[bill("HB 96", "Caps insulin copays", [signed("2026-12-02")])]])
    updates = client.enacted(OHIO, SINCE, today=date(2026, 12, 4))
    params = requests[0].url.params
    assert params["updated_since"] == "2026-11-30T06:00:00"  # UTC, as Open States keeps it
    assert params["sort"] == "updated_asc"
    assert "action_since" not in params
    assert updates.cursor == datetime(2026, 12, 3, 10, 0, 0, 123456, tzinfo=UTC)
    assert updates.done


def test_a_signing_recorded_late_is_still_a_law():
    """#183: signed Friday, listed the next Wednesday dated Friday: five days back."""
    client, _ = open_states([[bill("HB 12", "Late", [signed("2026-11-27")])]])
    since = datetime(2026, 12, 1, tzinfo=UTC)  # the last poll was after the signing's date
    [law] = client.enacted(OHIO, since, today=date(2026, 12, 2)).laws
    assert law.published_at.date() == date(2026, 11, 27)


def _pages(n):
    """n full pages of bills, updated one minute apart, the last bill of each signed."""
    pages = []
    for p in range(n):
        page = []
        for i in range(20):
            k = p * 20 + i
            when = (SINCE + timedelta(minutes=k + 1)).isoformat()
            actions = [signed("2026-12-02")] if i == 19 else [PASSED]
            page.append(bill(f"HB {k}", f"Bill {k}", actions, updated_at=when))
        pages.append(page)
    return pages


class LiveStates:
    """A fake Open States /bills: bills updated since a time, oldest update first, in pages,
    as the service answers. `between` runs before each request, to change the bills."""

    def __init__(self, bills, between=None):
        self.bills, self.between, self.requests = bills, between, []

    def client(self):
        def handler(request):
            if self.between:
                self.between(len(self.requests))
            self.requests.append(request)
            params = request.url.params
            since = datetime.fromisoformat(params["updated_since"]).replace(tzinfo=UTC)
            found = sorted(
                (b for b in self.bills if datetime.fromisoformat(b["updated_at"]) >= since),
                key=lambda b: b["updated_at"],
            )
            page, per = int(params["page"]), int(params["per_page"])
            pagination = {"max_page": max(1, -(-len(found) // per)), "total_items": len(found)}
            body = {"results": found[(page - 1) * per : page * per], "pagination": pagination}
            return httpx.Response(200, json=body)

        transport = httpx.MockTransport(handler)
        return OpenStates("secret", httpx.Client(transport=transport), sleep=lambda s: None)


def test_a_busy_state_stops_at_the_page_cap_and_says_where():
    """#165: newest-first, a signing behind 100 later actions was never read."""
    live = LiveStates([b for page in _pages(MAX_PAGES + 2) for b in page])
    updates = live.client().enacted(OHIO, SINCE, today=date(2026, 12, 4))
    assert len(live.requests) == MAX_PAGES
    assert not updates.done
    # Each request after the first starts at the last bill read (inclusive): 19 new bills.
    read = 20 + 19 * (MAX_PAGES - 1)
    assert len(updates.laws) == read // 20
    assert updates.cursor == SINCE + timedelta(minutes=read)
    rest = live.client().enacted(OHIO, updates.cursor, today=date(2026, 12, 4))
    assert rest.done
    titles = {law.title for law in updates.laws} | {law.title for law in rest.laws}
    assert len(titles) == MAX_PAGES + 2  # every signed bill, over two polls


def test_a_bill_updated_during_the_poll_does_not_hide_another():
    """Review of #217: with offset pages, a bill from page 1 updated again before page 2 is
    asked moves to the end, and the bill that was first on page 2 slips back onto page 1."""
    bills = [b for page in _pages(2) for b in page]
    first_of_page_2 = bills[20]
    first_of_page_2["actions"] = [signed("2026-12-02")]

    def between(asked):
        if asked == 1:  # after page 1: its first bill gets another action
            bills[0]["updated_at"] = (SINCE + timedelta(days=1)).isoformat()

    live = LiveStates(bills, between)
    updates = live.client().enacted(OHIO, SINCE, today=date(2026, 12, 4))
    assert "Ohio HB 20: Bill 20" in {law.title for law in updates.laws}
    assert updates.done


def test_a_page_updated_at_one_instant_moves_on_by_page_number():
    when = (SINCE + timedelta(minutes=5)).isoformat()
    bills = [bill(f"HB {k}", f"Bill {k}", [PASSED], updated_at=when) for k in range(30)]
    bills[29]["actions"] = [signed("2026-12-02")]
    live = LiveStates(bills)
    updates = live.client().enacted(OHIO, SINCE, today=date(2026, 12, 4))
    assert [r.url.params["page"] for r in live.requests] == ["1", "1", "2"]
    assert [law.title for law in updates.laws] == ["Ohio HB 29: Bill 29"]
    assert updates.done


class CursorStates:
    """Answers each state with set Updates, and records where each poll started."""

    def __init__(self, updates):
        self.updates, self.since = updates, {}

    def enacted(self, source, since):
        self.since[source.id] = since
        return self.updates.get(source.id, Updates([], None, done=True))


def test_a_poll_starts_where_the_last_one_stopped(store):
    stopped = NOW - timedelta(hours=2)
    first = CursorStates({"oh-legislature": Updates([], stopped, done=True)})
    pipeline.fetch_state_laws(store, first, pipeline.IngestReport(), NOW)
    assert first.since["oh-legislature"] == NOW - pipeline.STATE_LOOKBACK  # a first poll
    assert first.since["al-legislature"] == NOW - pipeline.STATE_LOOKBACK
    later = CursorStates({})
    pipeline.fetch_state_laws(store, later, pipeline.IngestReport(), NOW + pipeline.STATE_EVERY)
    assert later.since["oh-legislature"] == stopped
    assert later.since["al-legislature"] == NOW - pipeline.STATE_LOOKBACK  # read nothing yet


def test_a_state_with_more_updates_continues_next_run(store):
    stopped = NOW - timedelta(hours=20)
    busy = CursorStates({"oh-legislature": Updates([], stopped, done=False)})
    pipeline.fetch_state_laws(store, busy, pipeline.IngestReport(), NOW)
    rest = CursorStates({})
    pipeline.fetch_state_laws(store, rest, pipeline.IngestReport(), NOW + timedelta(minutes=30))
    assert list(rest.since) == ["oh-legislature"]  # the others were done for the day
    assert rest.since["oh-legislature"] == stopped
    again = CursorStates({})
    pipeline.fetch_state_laws(store, again, pipeline.IngestReport(), NOW + timedelta(hours=1))
    assert again.since == {}  # read to the end: waits its day


def test_a_page_cap_of_one_update_time_steps_past_it(store):
    start = NOW - pipeline.STATE_LOOKBACK
    stuck = CursorStates({"oh-legislature": Updates([], start, done=False)})
    pipeline.fetch_state_laws(store, stuck, pipeline.IngestReport(), NOW)
    after = CursorStates({})
    pipeline.fetch_state_laws(store, after, pipeline.IngestReport(), NOW + timedelta(minutes=30))
    assert after.since["oh-legislature"] == start + timedelta(seconds=1)


def test_a_re_import_is_read_by_latest_action_instead():
    """New York re-imported 10,265 bills in a week: about 500 requests by update time."""
    requests = []
    by_action = [bill("HB 96", "Caps insulin copays", [signed("2026-12-02")])]

    def handler(request):
        requests.append(request)
        if "updated_since" in request.url.params:  # bills with no action for months
            stale = [
                bill(f"HB {k}", f"Old {k}", [{**PASSED, "date": "2026-06-01"}]) for k in range(20)
            ]
            body = {"results": stale, "pagination": {"max_page": 514, "total_items": 10265}}
        else:
            body = {"results": by_action, "pagination": {"max_page": 1, "total_items": 1}}
        return httpx.Response(200, json=body)

    client = OpenStates(
        "k", httpx.Client(transport=httpx.MockTransport(handler)), sleep=lambda s: None
    )
    before = datetime.now(UTC)
    updates = client.enacted(OHIO, SINCE, today=date(2026, 12, 4))
    assert len(requests) == 2  # one to see the count, one by latest action
    params = requests[1].url.params
    assert (params["action_since"], params["sort"]) == ("2026-11-30", "latest_action_desc")
    assert [law.title for law in updates.laws] == ["Ohio HB 96: Caps insulin copays"]
    assert updates.done
    assert before - BULK_MARGIN <= updates.cursor <= datetime.now(UTC) - BULK_MARGIN


def test_a_busy_day_is_not_a_re_import():
    client, requests = open_states(_pages(3))
    updates = client.enacted(OHIO, SINCE, today=date(2026, 12, 4))
    assert all("action_since" not in r.url.params for r in requests)
    assert updates.done


def test_a_backlog_is_not_a_re_import():
    """Review of #217: a state unpolled for a week (or a signing day in session) also has more
    than 400 updated bills, but each was updated because it had an action. Read by latest
    action, the signings behind the newest 100 would be lost for good."""
    bills = []
    for k in range(500):  # seven days of real activity
        when = SINCE + timedelta(minutes=20 * k)
        acted = {**PASSED, "date": when.date().isoformat()}
        bills.append(bill(f"HB {k}", f"Bill {k}", [acted], updated_at=when.isoformat()))
    live = LiveStates(bills)
    updates = live.client().enacted(OHIO, SINCE, today=date(2026, 12, 8))
    assert all("action_since" not in r.url.params for r in live.requests)
    assert len(live.requests) == MAX_PAGES
    assert not updates.done  # the rest next run, from the last bill read
    assert updates.cursor == SINCE + timedelta(minutes=20 * (20 + 19 * (MAX_PAGES - 1) - 1))


@pytest.mark.parametrize(("stale", "re_import"), [(20, True), (15, True), (14, False), (1, False)])
def test_a_re_import_is_told_by_bills_without_recent_actions(stale, re_import):
    old = {**PASSED, "date": "2026-06-01"}
    new = {**PASSED, "date": "2026-12-01"}
    page = [bill(f"HB {k}", "T", [old if k < stale else new]) for k in range(20)]
    assert _re_import(page, date(2026, 11, 30)) is re_import
