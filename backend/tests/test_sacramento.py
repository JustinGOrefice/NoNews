"""Sacramento City Council decisions, from the council's minutes attached in Legistar."""

import io
import logging
from datetime import date, timedelta

import httpx
import pytest
from pypdf import PdfReader

from nonews import pipeline
from nonews.cities import Councils, Legistar
from nonews.national_laws import UnexpectedAnswerError
from nonews.sacramento import (
    SacramentoMinutes,
    decisions,
    is_council_minutes,
    minutes_pdfs,
    strip_header,
)
from nonews.sources import SOURCES_BY_ID
from tests.conftest import NOW
from tests.test_houston import Recorder, make_pdf

SACRAMENTO = SOURCES_BY_ID["sacramento-council"]
API = "https://webapi.legistar.com/v1/sacramento"
FILES = "https://sacramento.legistar1.com/sacramento/attachments"
NEW = f"{FILES}/new-bundle.pdf"
OLD = f"{FILES}/old-bundle.pdf"

# Real wording from the September to November 2026 draft minutes, shortened, without the
# names of members of the public or staff. The bundle opens with the consent item's staff
# report; each meeting starts on a cover page with its date on a line of its own, and every
# other page carries a header naming the meeting.
MINUTES = [
    [
        "City of Sacramento",
        "File ID: 2026-01967 12/1/2026",
        "Approval of City Council Meeting Minutes",
        "Recommendation: Pass a Motion approving City Council Meeting Minutes dated September 1",
    ],
    [
        "Regular Meeting DRAFT Minutes",
        "Tuesday, September 1, 2026",
        "2:00 PM",
        "City Council - 2PM",
    ],
    [
        "City Council - 2PM",
        "Regular Meeting",
        "DRAFT Minutes September 1, 2026",
        "City of Sacramento Page 2",
        "Regular session called to order by the Mayor at 2:02 p.m. Tuesday, September 15,",
        "2026, at the Sacramento City Hall Council Chamber.",
        "Consent Calendar",
        "1. Confirm 2026 Mayoral Appointments of City Councilmembers to Council Standing",
        " Committees and Various Regional Authorities",
        "File ID: 2026-01538",
        "Location: Citywide/Regional",
        "Action: Adopted Resolution No. 2026-0234 confirming mayoral appointments of city",
        "councilmembers to council standing committees.",
        "Contact: City Clerk, Office of the City Clerk",
        "2. Confirmation of Public Financing Authority Appointments",
        "File ID: 2026-01559",
        "Action: Passed Motion No. 2026-0237 confirming the following appointment.",
        "3. [Pass for Publication] Ordinance Amending Section 12.50.040 Relating to",
        " Entertainment Zones",
        "File ID: 2026-01426",
        "Action: Passed Motion No. 2026-0238 to: 1) bypass the Law and Legislation Committee;",
        "and 2) pass for publication the ordinance title for consideration on September 15, 2026.",
        "4. [Contract] Richards Boulevard Storm Drainage Improvements [Published for",
        " 10-Day Review 08/21/2026]",
        "File ID: 2026-01311",
        "Action: Adopted Resolution No. 2026-0236: 1) approving the contract plans and",
        "specifications; and 2) awarding the contract to ARB, Inc.",
        "Contact: Department of Utilities",
    ],
    [
        "City Council - 2PM Regular Meeting DRAFT Minutes September 1, 2026",
        "City of Sacramento Page 3",
        "Public Hearings",
        "5. Railyards Special Sign District - Static Digital Signs [Passed for Publication",
        " 08/25/2026]",
        "File ID: 2026-01470",
        "Action: Moved/Seconded: Member A / Member B.",
        "Yes: Members A, B, and C.",
        "No: Member D.",
        "Conduct a public hearing and upon conclusion, 1) passed Motion No. 2026-0245",
        "determining the Ordinance is exempt from CEQA; and 2) adopted Ordinance",
        "No. 2026-0020 amending subsection 15.148.193.F of the Sacramento City Code,",
        "relating to signs in the Railyards.",
        "Contact: Community Development Department",
        "6. Rescind Declaration of Surplus Property for 3630 Larchwood Drive",
        "File ID: 2026-01861",
        "Action: Adopted Resolution No. 2026-0283: 1) rescinding the declaration of surplus",
        "property, in Resolution No. 2022-0352; and 2) declaring the property exempt surplus land.",
        "7. Approval of the 2027 One-Year Action Plan",
        "File ID: 2026-01800",
        "Adopted: 1) City Council Resolution No. 2026-0273: a) approving the 2027 One-Year",
        "Action Plan; and b) authorizing SHRA to submit it to HUD; and 2) City Council",
    ],
    [
        "City Council - 2PM September 1, 2026 Regular Meeting DRAFT Minutes",
        "City of Sacramento Page 4",
        "Resolution No. 2026-0274 authorizing budget increases for CDBG projects.",
        "Contact: Sacramento Housing and Redevelopment Agency",
        "8. 2027 Regular Meeting Calendars for the Legislative Bodies",
        "File ID: 2026-01949",
        "Action: Adopted: 1) City Council Resolution No. 2026-0290 approving its 2027 meeting",
        "calendar; 2) a Canopy Housing, Inc. Resolution No. 2026-0001 approving its 2027 meeting",
        "calendar; 3) Housing Authority Resolution No. 2026-0010 approving its calendar; and 4)",
        "Resolution No. 2026-0291 approving the standing committees 2027 meeting calendars.",
        "9. Ordinance Revisions Relating to Tobacco Retailers [Published 07/10/2026]",
        "File ID: 2026-01229",
        "Conducted a public hearing and upon conclusion: 1) adopted Ordinances No. 2026-",
        "0014 and No. 2026-0015 amending chapter 5.138 relating to tobacco retailers; and 2)",
        "publish the ordinance in full.",
        "10. Neighborhood Parking Program",
        "File ID: 2026-01999",
        "Action: Item continued to September 15, 2026.",
    ],
    [
        "Regular Meeting DRAFT Minutes",
        "Tuesday, September 15, 2026",
        "5:00 PM",
    ],
    [
        "City Council - 5PM",
        "Regular Meeting",
        "Draft Minutes September 15, 2026",
        "City of Sacramento Page 2",
        "1. Budget Adjustment for Office of Violence Prevention Projects",
        "File ID: 2026-01544",
        "Action: Adopted City Council Resolution No. 2026-0275 as amended authorizing the",
        "transfer of $680,598 to the Office of Violence Prevention.",
        "2. Canopy Housing Formation",
        "File ID: 2026-01770",
        "Action: Adopted Housing Authority Resolution No. 2026-0007 authorizing the formation",
        "of Canopy Housing, Inc.",
        "3. Greenbriar Special Tax Bonds",
        "File ID: 2026-01700",
        "Action: 1) Passed Motion No. 2026-0281 waiving the posting requirement; and 2) adopted",
        "Resolution No. 2026-0234 authorizing the issuance of special tax bonds.",
        "4. Approval of City Council Meeting Minutes",
        "File ID: 2026-01967",
        "Action: Passed Motion No. 2026-0300 approving City Council Meeting Minutes.",
        "5. Tenant Protections",
        "File ID: 2026-01801",
        "Action: Adopted Urgency Ordinance No. 2026-0026 extending tenant protections.",
    ],
]


def _pages(pdf: bytes) -> list[str]:
    return [p.extract_text() or "" for p in PdfReader(io.BytesIO(pdf)).pages]


def test_decisions_are_the_councils_adopted_ordinances_and_resolutions():
    found = decisions(_pages(make_pdf(MINUTES)))
    sep1, sep15 = date(2026, 9, 1), date(2026, 9, 15)
    assert [(d.kind, d.number, d.voted, d.page) for d in found] == [
        ("Resolution", "2026-0234", sep1, 3),
        ("Resolution", "2026-0236", sep1, 3),
        ("Ordinance", "2026-0020", sep1, 4),  # in a hearing, after a motion
        ("Resolution", "2026-0283", sep1, 4),  # not the one it rescinds
        ("Resolution", "2026-0273", sep1, 4),
        ("Resolution", "2026-0274", sep1, 4),  # across the page's header; the item starts on 4
        ("Resolution", "2026-0290", sep1, 5),  # not the other bodies' calendars
        ("Resolution", "2026-0291", sep1, 5),
        ("Ordinance", "2026-0014", sep1, 5),  # two numbers in one phrase
        ("Ordinance", "2026-0015", sep1, 5),
        ("Resolution", "2026-0275", sep15, 7),
        ("Resolution", "2026-0234", sep15, 7),  # the minutes reuse a number at a later meeting
        ("Ordinance", "2026-0026", sep15, 7),
    ]  # not the motions, the first reading, the continued item, or the Housing Authority's
    by_number = {(d.number, d.voted): d for d in found}
    appointments = by_number["2026-0234", sep1]
    assert appointments.item == (
        "Confirm 2026 Mayoral Appointments of City Councilmembers to Council Standing "
        "Committees and Various Regional Authorities"
    )
    assert appointments.action == (
        "confirming mayoral appointments of city councilmembers to council standing committees."
    )
    assert not appointments.shared
    drainage = by_number["2026-0236", sep1]
    assert drainage.item == "Richards Boulevard Storm Drainage Improvements"  # without the tags
    assert drainage.action == (
        "1) approving the contract plans and specifications; and 2) awarding the contract to "
        "ARB, Inc."
    )  # up to the contact
    signs = by_number["2026-0020", sep1]
    assert signs.action == (
        "amending subsection 15.148.193.F of the Sacramento City Code, relating to signs in the "
        "Railyards."
    )
    assert by_number["2026-0283", sep1].action.endswith(
        "in Resolution No. 2022-0352; and 2) declaring the property exempt surplus land."
    )
    plan, budget = by_number["2026-0273", sep1], by_number["2026-0274", sep1]
    assert plan.action == (
        "a) approving the 2027 One-Year Action Plan; and b) authorizing SHRA to submit it to HUD"
    )
    assert budget.action == "authorizing budget increases for CDBG projects."
    assert plan.shared
    assert budget.shared
    assert by_number["2026-0290", sep1].action == "approving its 2027 meeting calendar"
    assert by_number["2026-0291", sep1].action == (
        "approving the standing committees 2027 meeting calendars."
    )
    tobacco = by_number["2026-0015", sep1]
    assert tobacco.action == (
        "amending chapter 5.138 relating to tobacco retailers; and 2) publish the ordinance in "
        "full."
    )
    assert by_number["2026-0275", sep15].action.startswith("authorizing the transfer")


def test_decisions_need_a_meeting_and_a_current_number():
    pages = [
        [  # the staff report, before any meeting
            "1. Approval of City Council Meeting Minutes",
            "File ID: 2026-01967",
            "Action: Adopted Resolution No. 2026-0900 approving nothing.",
        ],
        [
            "City Council - 2PM Regular Meeting DRAFT Minutes February 30, 2026",
            "1. Fee Schedule",
            "File ID: 2026-00100",
            "Action: Adopted Resolution No. 2026-0901 approving fees.",
        ],
        [
            "City Council - 2PM Regular Meeting DRAFT Minutes March 3, 2026",
            "1. Fee Schedule",
            "File ID: 2026-00101",
            "Action: Adopted: 1) Resolution No. 2026-0902 approving fees; and 2) Resolution",
            "No. 2019-0101 as amended in 2020.",
        ],
    ]
    found = decisions(_pages(make_pdf(pages)))
    assert [(d.number, d.voted) for d in found] == [("2026-0902", date(2026, 3, 3))]


@pytest.mark.parametrize(
    ("page", "voted"),
    [
        ("City Council - 2PM\nRegular Meeting\nDRAFT Minutes September 1, 2026\n"
         "City of Sacramento Page 3 \n \nConsent Calendar", date(2026, 9, 1)),
        ("City Council - 5PM Regular Meeting Draft Minutes November 10, 2026\n"
         "City of Sacramento Page 2\nConsent Calendar", date(2026, 11, 10)),
        ("City Council - 2PM September 15, 2026 Regular Meeting DRAFT Minutes\n"
         "City of Sacramento Page 8\nConsent Calendar", date(2026, 9, 15)),
        ("City Council - 10:30AM\nSpecial Meeting DRAFT Minutes August 7, 2026\nConsent Calendar",
         date(2026, 8, 7)),
        ("City Council - 5PM August 18, 2026\nRegular Meeting\nDRAFT Minutes\n"
         "City of Sacramento Page 2\nConsent Calendar", date(2026, 8, 18)),
        ("Consent Calendar\nDRAFT Minutes September 1, 2026", None),  # only at the top
    ],
)  # fmt: skip
def test_headers_name_the_meeting_and_are_left_out(page, voted):
    body, header_date = strip_header(page)
    assert header_date == voted
    assert body.startswith("Consent Calendar")


@pytest.mark.parametrize(
    ("title", "council"),
    [
        ("Approval of City Council Meeting Minutes", True),
        ("City Council Meeting Minutes", True),
        ("Approval of the City Council Meeting Minutes ", True),
        ("Approval of Personnel and Public Employees Committee Meeting Minutes", False),
        ("Approval of the Railyards Public Financing Authority Meeting Minutes", False),
        ("Budget and Audit Committee Meeting Minutes", False),
        ("WKJ Test File - Approval of City Council Meeting Minutes", False),
        ("Approval of City Council Meeting Minutes and Housing Authority Minutes", False),
    ],
)
def test_only_the_councils_own_minutes(title, council):
    assert is_council_minutes(title) is council


def attachment(url, name="2026-01967 STAFF REPORT", changed="2026-11-20T22:09:11.21"):
    return {
        "MatterAttachmentName": name,
        "MatterAttachmentHyperlink": url,
        "MatterAttachmentLastModifiedUtc": changed,
    }


def test_minutes_files_are_staff_reports_changed_since():
    attachments = [
        attachment(NEW),
        attachment(f"{FILES}/agenda.pdf", name="2026-01967 AGENDA ITEM"),
        attachment(f"{FILES}/report.docx"),
        attachment(OLD, changed="2026-09-16T20:39:12.417"),  # every meeting in it is older
        attachment(f"{FILES}/undated.pdf", changed=None),
    ]
    assert minutes_pdfs(attachments, date(2026, 10, 1)) == [NEW, f"{FILES}/undated.pdf"]


@pytest.mark.parametrize(
    "url",
    [
        "https://evil.example/sacramento/attachments/new-bundle.pdf",
        "http://evil.example/new-bundle.pdf",
        "https://sacramento.legistar1.com.evil.example/new-bundle.pdf",
        "ftp://sacramento.legistar1.com/new-bundle.pdf",
    ],
)
def test_minutes_on_another_site_are_an_unexpected_answer(url):
    """#495: read, the file could be anyone's; skipped, the council would look quiet."""
    client, requests = sacramento(
        {
            f"{API}/matters": [minutes_matter(21984)],
            f"{API}/matters/21984/attachments": [attachment(NEW), attachment(url)],
            NEW: make_pdf(MINUTES),
            url: make_pdf(MINUTES),
        }
    )
    with pytest.raises(UnexpectedAnswerError, match=r"not https://sacramento\.legistar1\.com$"):
        client.passed(SACRAMENTO, date(2026, 9, 10), date(2026, 12, 2))
    assert {r.host for r in requests} == {"webapi.legistar.com"}  # no file was fetched


def test_only_minutes_that_would_be_read_are_checked():
    elsewhere = "https://evil.example/file.pdf"
    attachments = [
        attachment(elsewhere, name="2026-01967 AGENDA ITEM"),
        attachment(elsewhere, changed="2026-09-16T20:39:12.417"),  # older than the look-back
        attachment(NEW.replace("https://", "http://")),
    ]
    assert minutes_pdfs(attachments, date(2026, 10, 1)) == [NEW]  # moved to HTTPS


def minutes_matter(mid, title="Approval of City Council Meeting Minutes"):
    return {"MatterId": mid, "MatterTitle": title, "MatterIntroDate": "2026-10-23T00:00:00"}


def sacramento(files: dict[str, object]):
    """A Sacramento client whose Legistar answers each path from `files`: JSON-ready data,
    bytes, or a status."""
    requests = []

    def handler(request):
        requests.append(request.url)
        body = files.get(f"{request.url.scheme}://{request.url.host}{request.url.path}", 404)
        if isinstance(body, int):
            return httpx.Response(body, text="Not found")
        if isinstance(body, bytes):
            return httpx.Response(200, content=body)
        return httpx.Response(200, json=body)

    return SacramentoMinutes(httpx.Client(transport=httpx.MockTransport(handler))), requests


LISTING = {
    f"{API}/matters": [
        minutes_matter(21984),
        minutes_matter(22084, "Personnel and Public Employees Committee Meeting Minutes"),
        minutes_matter(21717),
    ],
    f"{API}/matters/21984/attachments": [attachment(NEW)],
    f"{API}/matters/21717/attachments": [attachment(OLD, changed="2026-09-05T20:39:12")],
}


def test_sacramento_decisions_become_articles():
    client, requests = sacramento({**LISTING, NEW: make_pdf(MINUTES)})
    articles = client.passed(SACRAMENTO, date(2026, 9, 10), date(2026, 12, 2))
    first = requests[0]
    assert first.path == "/v1/sacramento/matters"
    assert first.params["$filter"] == (
        "substringof('City Council Meeting Minutes',MatterTitle) and "
        "MatterIntroDate ge datetime'2026-07-12'"  # filed up to 60 days before its meetings
    )
    paths = [r.path for r in requests]
    assert "/v1/sacramento/matters/22084/attachments" not in paths  # a committee's minutes
    assert "/sacramento/attachments/old-bundle.pdf" not in paths  # last changed before since
    assert [a.title.split(":")[0] for a in articles] == [
        "Sacramento Resolution 2026-0275",
        "Sacramento Resolution 2026-0234",
        "Sacramento Ordinance 2026-0026",
    ]  # only the meeting since September 10
    bonds = articles[1]
    assert bonds.source_id == "sacramento-council"
    assert bonds.url == f"{NEW}#page=7"
    assert bonds.title == "Sacramento Resolution 2026-0234: Greenbriar Special Tax Bonds"
    assert bonds.description == (
        "Greenbriar Special Tax Bonds. Authorizing the issuance of special tax bonds. "
        "Adopted 2026-09-15 (Resolution 2026-0234)."
    )
    assert bonds.published_at.date() == date(2026, 9, 15)

    everything = client.passed(SACRAMENTO, date(2026, 8, 1), date(2026, 12, 2))
    assert len(everything) == 13
    assert len({a.id for a in everything}) == 13  # 2026-0234 twice, at two meetings
    calendar = next(a for a in everything if "2026-0290" in a.title)
    # One of several decisions in an item: its own words name it.
    assert calendar.title == (
        "Sacramento Resolution 2026-0290: 2027 Regular Meeting Calendars for the Legislative "
        "Bodies: approving its 2027 meeting calendar"
    )
    plan = next(a for a in everything if "2026-0273" in a.title)
    assert plan.title == (  # without its own list's "a)"
        "Sacramento Resolution 2026-0273: Approval of the 2027 One-Year Action Plan: approving "
        "the 2027 One-Year Action Plan; and b) authorizing SHRA to submit it to HUD"
    )
    assert plan.description.endswith("to HUD. Adopted 2026-09-01 (Resolution 2026-0273).")

    # The city replaces the file as meetings are added: the same decision keeps its id.
    replaced = f"{FILES}/newer-bundle.pdf"
    again, _ = sacramento(
        {
            f"{API}/matters": [minutes_matter(21984)],
            f"{API}/matters/21984/attachments": [attachment(replaced)],
            replaced: make_pdf(MINUTES),
        }
    )
    assert [a.id for a in again.passed(SACRAMENTO, date(2026, 8, 1), date(2026, 12, 2))] == [
        a.id for a in everything
    ]


def test_sacramento_reads_each_decision_once_across_files():
    later = make_pdf([MINUTES[5], MINUTES[6]])  # the same meeting in a newer file
    client, _ = sacramento(
        {
            f"{API}/matters": [minutes_matter(22100), minutes_matter(21984)],
            f"{API}/matters/22100/attachments": [attachment(f"{FILES}/later.pdf")],
            f"{API}/matters/21984/attachments": [attachment(NEW)],
            f"{FILES}/later.pdf": later,
            NEW: make_pdf(MINUTES),
        }
    )
    articles = client.passed(SACRAMENTO, date(2026, 9, 10), date(2026, 12, 2))
    assert len(articles) == 3
    assert all(a.url.startswith(f"{FILES}/later.pdf") for a in articles)  # the newest file


def test_sacramento_failures(caplog):
    client, _ = sacramento({f"{API}/matters": 500})
    with pytest.raises(httpx.HTTPStatusError) as e:
        client.passed(SACRAMENTO, date(2026, 10, 1), date(2026, 12, 2))
    assert str(e.value) == "Sacramento minutes: Legistar answered 500"  # never the URL

    def broken(request):
        raise httpx.ConnectError("down")

    offline = SacramentoMinutes(httpx.Client(transport=httpx.MockTransport(broken)))
    with pytest.raises(httpx.TransportError, match="Sacramento minutes: ConnectError"):
        offline.passed(SACRAMENTO, date(2026, 10, 1), date(2026, 12, 2))

    client, _ = sacramento({f"{API}/matters": b"<html>maintenance</html>"})
    with pytest.raises(httpx.DecodingError, match="Legistar answered no JSON"):
        client.passed(SACRAMENTO, date(2026, 10, 1), date(2026, 12, 2))
    client, _ = sacramento({f"{API}/matters": {"Message": "An error has occurred."}})
    with pytest.raises(UnexpectedAnswerError, match="lists no council minutes"):
        client.passed(SACRAMENTO, date(2026, 10, 1), date(2026, 12, 2))

    for bad in (b"not a pdf", 404):
        client, _ = sacramento({**LISTING, NEW: bad})
        with caplog.at_level(logging.WARNING):
            assert client.passed(SACRAMENTO, date(2026, 8, 1), date(2026, 12, 2)) == []
        assert "a minutes file was skipped" in caplog.text
        assert "legistar1.com" not in caplog.text


@pytest.mark.parametrize(
    ("matters", "attachments"),
    [
        ([], []),  # no such item
        ([minutes_matter(21984, "Approval of Council Minutes")], [attachment(NEW)]),  # renamed
        ([minutes_matter(21984)], []),
        ([minutes_matter(21984)], [attachment(NEW, name="2026-01967 MINUTES")]),
    ],
)
def test_no_minutes_at_all_is_an_unexpected_answer(matters, attachments):
    """#490: it used to look like a council with nothing new."""
    client, _ = sacramento(
        {f"{API}/matters": matters, f"{API}/matters/21984/attachments": attachments}
    )
    with pytest.raises(UnexpectedAnswerError, match=r"^Sacramento minutes: Legistar lists no"):
        client.passed(SACRAMENTO, date(2026, 10, 1), date(2026, 12, 2))


def test_minutes_older_than_the_look_back_are_a_quiet_council():
    old = {k: LISTING[k] for k in (f"{API}/matters", f"{API}/matters/21717/attachments")}
    client, _ = sacramento({**old, f"{API}/matters/21984/attachments": []})
    assert client.passed(SACRAMENTO, date(2026, 10, 1), date(2026, 12, 2)) == []


def test_councils_send_sacramento_to_its_minutes():
    client, requests = sacramento({**LISTING, NEW: make_pdf(MINUTES)})
    councils = Councils(Legistar(), minutes={"sacramento": client})
    assert councils.ready(SACRAMENTO)  # no token needed
    assert len(councils.passed(SACRAMENTO, date(2026, 9, 10), date(2026, 12, 2))) == 3
    assert len(requests) == 4  # the items, two attachment lists, one file


def test_sacramento_looks_back_90_days_once_a_day(store):
    first = Recorder()
    pipeline.fetch_city_decisions(store, first, pipeline.IngestReport(), NOW)
    assert first.asked["sacramento-council"] == (NOW - timedelta(days=90)).date()
    later = Recorder()
    pipeline.fetch_city_decisions(store, later, pipeline.IngestReport(), NOW + timedelta(hours=6))
    assert "seattle-council" in later.asked
    assert "sacramento-council" not in later.asked
    next_day = Recorder()
    pipeline.fetch_city_decisions(store, next_day, pipeline.IngestReport(), NOW + timedelta(days=1))
    assert "sacramento-council" in next_day.asked
