"""Houston City Council decisions, from the City Secretary's minutes PDFs."""

import io
import logging
from datetime import date, timedelta

import httpx
import pytest
from pypdf import PdfReader

from nonews import pipeline
from nonews.cities import Councils, Legistar
from nonews.fetch import http_client
from nonews.houston import HoustonMinutes, decisions, minutes_links, session_end
from nonews.national_laws import UnexpectedAnswerError
from nonews.sources import SOURCES_BY_ID
from tests.conftest import NOW

HOUSTON = SOURCES_BY_ID["houston-council"]
SITE = "https://www.houstontx.gov"
NEW = f"{SITE}/sites/default/files/citysec/2026/20261110.pdf"
OLD = f"{SITE}/sites/default/files/migrated/citysec/agenda/2026/20260915.pdf"


def make_pdf(pages: list[list[str]]) -> bytes:
    """A minimal PDF with one line of text per entry, which pypdf reads back line by line."""

    def literal(line: str) -> str:
        return line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    font = "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"
    objects = ["<< /Type /Catalog /Pages 2 0 R >>", "", font]  # the page list (2) comes last
    kids = []
    for lines in pages:
        stream = (
            "BT /F1 9 Tf 11 TL 40 800 Td "
            + " ".join(f"({literal(line)}) Tj T*" for line in lines)
            + " ET"
        )
        objects.append(f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream")
        content = len(objects)
        objects.append(
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 842] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {content} 0 R >>"
        )
        kids.append(f"{len(objects)} 0 R")
    objects[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(kids)} >>"
    out, offsets = "%PDF-1.4\n", []
    for n, body in enumerate(objects, 1):
        offsets.append(len(out.encode("latin-1")))
        out += f"{n} 0 obj\n{body}\nendobj\n"
    xref = len(out.encode("latin-1"))
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n"
    out += "".join(f"{o:010d} 00000 n \n" for o in offsets)
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n"
    return out.encode("latin-1")


# Real wording from the September and November 2026 minutes, shortened. Speakers are listed as
# "13 - NAME" before the items; the parser must never take them for items.
MINUTES = [
    [
        "No. 2026-0512-1 City Hall Council Chamber September 15 - 16, 2026 2:00 p.m.",
        "13 - A MEMBER OF THE PUBLIC",
        "CONSENT AGENDA",
        "1. APPROVE spending authority in the amount of $1,500,000.00 for Purchase of",
        "Miscellaneous Security Equipment - was presented, all voting aye, nays none.",
        "MOTION 2026-0600 ADOPTED",
        "ORDINANCES",
        "18. ORDINANCE approving and authorizing Loan Agreement between City of Houston and",
        "PLEASANT HILL VILLAGE 2023, LP to provide Disaster Recovery Funds for Acquisition and",
        "September 15 - 16, 2026, Page 1",
    ],
    [
        "Rehabilitation of an existing affordable multifamily community - $6,000,000.00 -",
        "DISTRICT B - JACKSON - was presented, all voting aye, nays none. Council Members",
        "Castillo and Davis absent. ORDINANCE 2026-0988 ADOPTED",
        "19. RESOLUTION approving Issuance and Sale of Multifamily Housing Revenue Bonds",
        "- was presented, all voting aye, nays none. RESOLUTION 2026-0036 ADOPTED",
        "20. ORDINANCE granting to WASTE HAULER LLC the right to collect solid waste - FIRST",
        "READING - was presented, all voting aye, nays none. ORDINANCE 2026-0870 PASSED FIRST",
        "READING",
        "21. ORDINANCE granting to OTHER HAULER LLC the right to collect solid waste - THIRD AND",
        "FINAL READING - was presented, all voting aye, nays none.",
        "ORDINANCE 2026-0700 THIRD AND FINAL READING IN FULL",
        "22. ORDINANCE designating 2306 Tangley Street as a Protected Landmark - was presented,",
        "all voting aye, nays none. ORDINANCE 2026- 1016 ADOPTED",
        "23. ORDINANCE amending Chapter 28 of the Code regarding sidewalk vending - was",
        "presented, 11 voting aye, 6 voting no. ORDINANCE 2026-0825-1 ADOPTED AS AMENDED",
        "24. ORDINANCE appropriating $830,000.00 for Airport Projects - TAGGED",
        "25. MOTION to suspend the rules - was presented. MOTION 2026-0585 FAILED",
        "September 15 - 16, 2026, Page 2",
    ],
]


def test_decisions_are_the_adopted_ordinances_and_resolutions():
    found = decisions(_pages(make_pdf(MINUTES)))
    assert [(d.kind, d.number) for d in found] == [
        ("Ordinance", "2026-0988"),
        ("Resolution", "2026-0036"),
        ("Ordinance", "2026-0700"),  # third and final reading; the first reading doesn't count
        ("Ordinance", "2026-1016"),  # a stray space in the number
        ("Ordinance", "2026-0825"),  # a suffix on the number
    ]  # not the motions, the first reading, or the tagged item
    loan, _, franchise, _, vending = found
    # Across the page break, without the footer.
    assert " ".join(loan.caption.split()) == (
        "approving and authorizing Loan Agreement between City of Houston and PLEASANT HILL "
        "VILLAGE 2023, LP to provide Disaster Recovery Funds for Acquisition and "
        "Rehabilitation of an existing affordable multifamily community - $6,000,000.00 - "
        "DISTRICT B - JACKSON"
    )
    assert loan.page == 1  # where the item starts
    assert loan.vote == "all voting aye, nays none. Council Members Castillo and Davis absent"
    assert franchise.caption.split()[-3:] == ["collect", "solid", "waste"]
    assert franchise.page == 2
    assert vending.vote == "11 voting aye, 6 voting no"


@pytest.mark.parametrize(
    ("heading", "voted"),
    [
        ("City Hall Council Chamber November 10, 2026 9:00 a.m.", date(2026, 11, 10)),
        ("City Hall Council Chamber September 22 -23, 2026 2:00 p.m.", date(2026, 9, 23)),
        ("City Hall September 30 - October 1, 2026", date(2026, 10, 1)),
        ("No heading here", None),
    ],
)
def test_votes_fall_on_the_last_day_of_the_session(heading, voted):
    assert session_end(heading) == voted


def test_minutes_links_come_from_the_archive_page():
    index = f"""
        <a href="/sites/default/files/migrated/citysec/agenda/2026/Sep1526.pdf">agenda</a>
        <a href="/sites/default/files/migrated/citysec/agenda/2026/20260915.pdf">minutes</a>
        <a href="{NEW}">Minutes </a>
        <a href="{SITE}/sites/default/files/citysec/2026/Nov1026.pdf">agenda</a>
        <a href="/x/20269999.pdf">minutes</a>
    """
    assert minutes_links(index) == [(NEW, date(2026, 11, 10)), (OLD, date(2026, 9, 15))]


def test_relative_minutes_links_stay_on_the_citys_own_site():
    """#495: a relative link was joined to the site's address as text, so ".evil.example/..."
    pointed at www.houstontx.gov.evil.example."""
    index = """
        <a href="2026/20261103.pdf">minutes</a>
        <a href=".evil.example/20261104.pdf">minutes</a>
        <a href="@evil.example/20261105.pdf">minutes</a>
        <a href="//evil.example/20261106.pdf">minutes</a>
        <a href="//www.houstontx.gov/a/20261107.pdf">minutes</a>
        <a href="//[x/20261108.pdf">minutes</a>
        <a href="https://[www.houstontx.gov/a/20261109.pdf">minutes</a>
    """
    folder = f"{SITE}/citysec/agenda"  # the archive page's own
    assert minutes_links(index) == [
        (f"{SITE}/a/20261107.pdf", date(2026, 11, 7)),
        (f"{folder}/@evil.example/20261105.pdf", date(2026, 11, 5)),
        (f"{folder}/.evil.example/20261104.pdf", date(2026, 11, 4)),
        (f"{folder}/2026/20261103.pdf", date(2026, 11, 3)),
    ]


def houston(files: dict[str, object]):
    """A Houston client whose site answers each URL from `files`: bytes, text, or a status."""
    requests = []

    def handler(request):
        requests.append(str(request.url))
        body = files.get(str(request.url), 404)
        if isinstance(body, int):
            return httpx.Response(body, text="Page not found")
        return httpx.Response(200, content=body if isinstance(body, bytes) else body.encode())

    return HoustonMinutes(httpx.Client(transport=httpx.MockTransport(handler))), requests


INDEX = f"{SITE}/citysec/agenda/agendaindex"
LATER = f"{SITE}/sites/default/files/citysec/2026/20261117.pdf"
ARCHIVE = f'<a href="{LATER}">minutes</a><a href="{NEW}">minutes</a><a href="{OLD}">minutes</a>'


def test_houston_decisions_become_articles(caplog):
    client, requests = houston({INDEX: ARCHIVE, NEW: make_pdf(MINUTES)})  # LATER: 404
    with caplog.at_level(logging.WARNING):
        articles = client.passed(HOUSTON, date(2026, 10, 20), date(2026, 12, 2))
    assert OLD not in requests  # before the look-back
    assert "minutes 2026-11-17 skipped: HTTPStatusError: Houston City Secretary answered 404" in (
        caplog.text
    )
    assert len(articles) == 5
    loan = articles[0]
    assert loan.source_id == "houston-council"
    assert loan.url == f"{NEW}#page=1"
    assert loan.title.startswith(
        "Houston Ordinance 2026-0988: Approving and authorizing Loan Agreement between City"
    )
    assert loan.description.endswith(
        "Adopted 2026-09-16 (Ordinance 2026-0988; all voting aye, nays none. Council Members "
        "Castillo and Davis absent)."
    )
    assert loan.published_at.date() == date(2026, 9, 16)  # from the heading, not the file

    # The same decision in minutes posted again keeps its id.
    again, _ = houston({INDEX: f'<a href="{LATER}">minutes</a>', LATER: make_pdf(MINUTES)})
    assert again.passed(HOUSTON, date(2026, 10, 20), date(2026, 12, 2))[0].id == loan.id


def test_houston_failures(caplog):
    client, _ = houston({INDEX: 503})
    with pytest.raises(httpx.HTTPStatusError, match="Houston City Secretary answered 503"):
        client.passed(HOUSTON, date(2026, 10, 1), date(2026, 12, 2))

    def broken(request):
        raise httpx.ConnectError("down")

    offline = HoustonMinutes(httpx.Client(transport=httpx.MockTransport(broken)))
    with pytest.raises(httpx.TransportError, match="Houston City Secretary: ConnectError: down"):
        offline.passed(HOUSTON, date(2026, 10, 1), date(2026, 12, 2))

    client, _ = houston({INDEX: f'<a href="{NEW}">minutes</a>', NEW: b"not a pdf"})
    with caplog.at_level(logging.WARNING):
        assert client.passed(HOUSTON, date(2026, 10, 1), date(2026, 12, 2)) == []
    assert "skipped" in caplog.text

    empty = make_pdf([["City Hall Council Chamber November 10, 2026", "No items."]])
    client, _ = houston({INDEX: f'<a href="{NEW}">minutes</a>', NEW: empty})
    with caplog.at_level(logging.INFO):
        assert client.passed(HOUSTON, date(2026, 10, 1), date(2026, 12, 2)) == []
    assert "no adopted ordinances or resolutions" in caplog.text


@pytest.mark.parametrize(
    "page",
    [
        "<html>The archive has moved.</html>",
        f'<a href="{NEW}">view the record</a>',  # the links' text changed
        '<a href="/citysec/2026/november-10.pdf">minutes</a>',  # the files' names did
        '<a href="https://evil.example/citysec/2026/20261110.pdf">minutes</a>',
    ],
)
def test_an_archive_page_without_minutes_is_an_unexpected_answer(store, page):
    """#490: it used to look like a council with nothing new."""
    client, _ = houston({INDEX: page})
    with pytest.raises(UnexpectedAnswerError, match="the archive page lists no council minutes"):
        client.passed(HOUSTON, date(2026, 10, 1), date(2026, 12, 2))

    class OnlyHouston(Recorder):
        def passed(self, source, since, today):
            if source.id == "houston-council":
                return client.passed(source, since, today)
            return super().passed(source, since, today)

    report = pipeline.IngestReport()
    pipeline.fetch_city_decisions(store, OnlyHouston(), report, NOW)
    assert list(report.source_errors) == ["houston-council"]
    assert [f["source_id"] for f in store.failing_sources()] == ["houston-council"]


def test_minutes_older_than_the_look_back_are_a_quiet_council():
    client, requests = houston({INDEX: f'<a href="{OLD}">minutes</a>'})
    assert client.passed(HOUSTON, date(2026, 10, 1), date(2026, 12, 2)) == []
    assert requests == [INDEX]


def test_a_refused_redirect_says_where_it_went():
    """#449: the old archive address redirects to plain HTTP. The error names the address and
    why it was refused, and the archive is asked for at its HTTPS address."""
    old_index = f"{SITE}/citysec/agenda/agendaindex.html"

    def handler(request):
        if str(request.url) == old_index:
            return httpx.Response(301, headers={"location": INDEX.replace("https:", "http:")})
        return httpx.Response(200, text=ARCHIVE if str(request.url) == INDEX else "")

    http = http_client(5, follow_redirects=True, transport=httpx.MockTransport(handler))
    with pytest.raises(httpx.TransportError) as refused:
        HoustonMinutes(http)._get(old_index)
    assert str(refused.value) == (
        "Houston City Secretary: RedirectRefusedError: "
        "refused http://www.houstontx.gov/citysec/agenda/agendaindex: not HTTPS (http)"
    )
    assert HoustonMinutes(http)._get(INDEX).text == ARCHIVE


def test_councils_send_houston_to_its_minutes():
    client, requests = houston({INDEX: f'<a href="{NEW}">minutes</a>', NEW: make_pdf(MINUTES)})
    councils = Councils(Legistar(), minutes={"houston": client})
    assert councils.ready(HOUSTON)  # no token needed
    assert len(councils.passed(HOUSTON, date(2026, 11, 1), date(2026, 12, 2))) == 5
    assert requests == [INDEX, NEW]


class Recorder:
    """Councils that record when each city was asked, and from when."""

    def __init__(self):
        self.asked = {}

    def ready(self, source):
        return source.id not in {"nyc-council", "philadelphia-council"}

    def passed(self, source, since, today):
        self.asked[source.id] = since
        return []

    def vetoed(self, source, since, today):
        return []


def test_houston_looks_back_45_days_once_a_day(store):
    first = Recorder()
    pipeline.fetch_city_decisions(store, first, pipeline.IngestReport(), NOW)
    assert first.asked["houston-council"] == (NOW - timedelta(days=45)).date()
    assert first.asked["seattle-council"] == (NOW - pipeline.CITY_LOOKBACK).date()
    later = Recorder()
    pipeline.fetch_city_decisions(store, later, pipeline.IngestReport(), NOW + timedelta(hours=6))
    assert "seattle-council" in later.asked
    assert "houston-council" not in later.asked
    next_day = Recorder()
    pipeline.fetch_city_decisions(store, next_day, pipeline.IngestReport(), NOW + timedelta(days=1))
    assert "houston-council" in next_day.asked


def _pages(pdf: bytes) -> list[str]:
    return [p.extract_text() or "" for p in PdfReader(io.BytesIO(pdf)).pages]
