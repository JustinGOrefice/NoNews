"""San José City Council decisions, from the minutes attached in its Legistar."""

import io
import logging
from datetime import date, timedelta
from urllib.parse import parse_qs, urlparse

import httpx
import pytest
from pypdf import PdfReader

from nonews import pipeline
from nonews.cities import Councils, Legistar
from nonews.national_laws import UnexpectedAnswerError
from nonews.sanjose import SanJoseMinutes, decisions, minutes_attachments
from nonews.sources import SOURCES_BY_ID
from tests.conftest import NOW
from tests.test_houston import Recorder, make_pdf

SANJOSE = SOURCES_BY_ID["sanjose-council"]
API = "https://webapi.legistar.com/v1/sanjose"
FILES = "https://legistar.granicus.com/sanjose/attachments"
NOV10 = f"{FILES}/703842e6.pdf"
NOV10_FIRST = f"{FILES}/5d2c71aa.pdf"
NOV03 = f"{FILES}/fc3e34f0.pdf"
OCT06 = f"{FILES}/114eb060.pdf"

# Real wording from the 2026 minutes, shortened, with each page's heading. The minutes also
# name members of the public who spoke, so real files aren't committed.
MINUTES = [
    [
        "San Jose City Council                    November 10, 2026",
        "[Page 2]",
        "2.  CONSENT CALENDAR",
        "Action: Upon motion by Councilmember Bien Doan, seconded by Councilmember Rosemary",
        "Kamei, and carried unanimously, the Consent Calendar was approved as a whole. The",
        "following actions were taken as indicated. (9-0-2; Absent: Campos, Ortiz)",
        "2.1 Approval of City Council Minutes.",
        "(a) Regular City Council Meeting Minutes of October 20, 2026.",
        "Action: The City Council Minutes were approved. (9-0-2; Absent: Campos, Ortiz)",
        "2.2 Final Adoption of Ordinances.",
        "(a) Ordinance No. 31354 - An Ordinance of the City of San Jose Adding a New Chapter",
        "11.91 to Title 11 of the San Jose Municipal Code Relating to the Regulation of Personal",
        "Delivery Devices.",
        "[Passed for Publication on 10/6/2026 - Item 5.1(a) (26-1033)]",
        "Action: Ordinance No. 31354 was adopted. (9-0-2; Absent: Campos, Ortiz)",
        "2.7 Retroactive Approval of Free Use of the Janet Gray Hayes Rotunda for the",
        "Responsive Cities Network San Jose Kickoff.",
        "Adopt a resolution retroactively authorizing Free Use of the Janet Gray Hayes Rotunda.",
        "Action: Resolution No. RES2026-320 was adopted, retroactively authorizing Free Use of the",
    ],
    [
        "San Jose City Council                    November 10, 2026",
        "[Page 3]",
        "Janet Gray Hayes Rotunda for the private, invitation-only Responsive Cities Network San",
        "Jose Kickoff held on August 5, 2026. (9-0-2; Absent: Campos, Ortiz)",
        "2.8 Approval of the District 9 End-of-Term, Farewell Celebration as a City Council",
        "Sponsored Special Event.",
        "Action: The District 9 End-of-Term, Farewell Celebration was approved as a City Council",
        "sponsored special event. (9-0-2; Absent: Campos, Ortiz)",
        "2.16 Maintenance District Budget Reports for Fiscal Year 2026-2027.",
        "Action: Resolution No. RES2026-144 (Maintenance District 1); Resolution No. RES2026-145",
        "(Maintenance District 2); and Resolution No. RES2026-146 (Maintenance District 5) were",
        "adopted, approving the Annual Budget Reports for Fiscal Year 2026-2027. (11-0-0)",
        "3.3 2025-2026 City Manager Annual Report.",
        "(a) Accept the 2025-2026 City Manager Annual Report.",
        "Action: Upon motion by Councilmember Rosemary Kamei, seconded by Councilmember Bien",
        "Doan, and carried unanimously, (a) the 2025-2026 City Manager Annual Report was accepted;",
        "and (b) Ordinance No. 31356 and Resolution No. RES2026-321 were adopted, regarding",
        "Appropriation Ordinance and Funding Sources Resolution amendments in various operating",
        "and capital funds. (10-0-1; Absent: Campos)",
        "3.4 Civil Service Commission Interview. - TO BE HEARD LAST",
        "An applicant was appointed to a Member-at-Large seat on the Civil Service Commission.",
        "3.5 Actions Related to the Regulation of Personal Delivery Devices in City Sidewalks.",
        "3.5(d) WAS DROPPED PER ADMINISTRATION DURING ORDERS OF THE DAY",
        "Action: Upon motion by Vice Mayor Pam Foley, and carried unanimously, (a) Ordinance No.",
        "31362 was passed for publication, adding Chapter 11.91 to Title 11; and (b) Resolution",
        "No. RES2026-317 was adopted, amending the Administrative Citation Schedule of Fines.",
        "(9-0-2; Absent: Ortiz, Candelas)",
        "3.6 Amendments to Chapter 15.10 of Title 15.",
        "Action: Ordinance No. 31363 was approved, amending Part 1 of Chapter 15.10. (11-0-0)",
    ],
    [
        "November 10, 2026 San Jose City Council",
        "Page 4",
        "4.1 Actions Related to the Tully Road Eastridge Business Improvement District",
        "Action: (b) Resolution No. RES2026-126, a resolution of intention to levy the annual",
        "assessment for Fiscal Year 2026-2027, and set a public hearing, was adopted. (11-0-0)",
        "4.2 Annexation Area No. 3 to Convention Center Facilities District No. 2008-1.",
        "Action: (c) Resolution No. RES2026-134 was adopted, and Ordinance No. 31325 was adopted,",
        "regarding the Funding Sources Resolution and Appropriation Ordinance amendments. (11-0-0)",
        "4.3 Successor Agency Budget.",
        "Action: (a) SARA Resolution No. 7093 and (b) SARA Resolution No. 7094 were adopted;",
        "approving the administrative budget. (b) SJFA166 was adopted, authorizing bonds. (11-0-0)",
        "4.4 Temporary Moratorium Related to Detention and Custodial Facilities.",
        "Action: Ordinance No. ORD31353 was adopted, establishing a temporary moratorium. (11-0-0)",
        "4.5 Resolution Establishing Speed Limits.",
        "Action: Resolution No. RES2026-",
        "203 was adopted, repealing Resolution No. RES2025-436 and setting forth speed limits.",
        "(11-0-0)",
        "4.6 Grant Agreement with HomeFirst Services for City Programs.",
        "Action: (a) Resolution No. RES2026-330 was adopted, authorizing a grant agreement; and",
        "(b) the request for an excused absence was approved. (11-0-0)",
        "10.  LAND USE",
        "10.1  Land Use on Consent Calendar - HEARD IMMEDIATELY AFTER CONSENT",
        "10.1(b) HL26-001 - Landmark Rescission for the Southern Pacific Switching Tower",
        "Located at 725 Chestnut Street.",
        "Action: Resolution No. RES2026-241 was adopted, rescinding the landmark designation.",
        "(8-0-2-1; Recused: Mahan, Mulcahy; Absent: Ortiz)",
        "10.2 The same resolution, read again.",
        "Action: Resolution No. RES2026-241 was adopted, rescinding it once more. (11-0-0)",
    ],
]


def _pages(pdf: bytes) -> list[str]:
    return [p.extract_text() or "" for p in PdfReader(io.BytesIO(pdf)).pages]


def test_decisions_are_the_adopted_resolutions_and_ordinances():
    found = decisions(_pages(make_pdf(MINUTES)))
    assert [d.label for d in found] == [
        "Ordinance 31354",  # final adoption
        "Resolution RES2026-320",  # across the page break, without the heading
        "Resolution RES2026-144 and 2 more",  # adopted together
        "Ordinance 31356 and Resolution RES2026-321",
        "Resolution RES2026-317",  # not the ordinance passed for publication beside it
        "Resolution RES2026-126",  # its description between commas
        "Resolution RES2026-134 and Ordinance 31325",  # "was adopted, and ... was adopted"
        "Ordinance 31353",  # without "ORD"
        "Resolution RES2026-203",  # its number across a line; not the one it repeals
        "Resolution RES2026-330",
        "Resolution RES2026-241",  # once, though adopted again
    ]  # not the minutes, the special event, the appointment, "approved", SARA or SJFA
    final, free, districts, budget, fines, intent, annex, moratorium, speed, grant, landmark = found
    assert final.headline == (
        "Adding a New Chapter 11.91 to Title 11 of the San Jose Municipal Code Relating to the "
        "Regulation of Personal Delivery Devices."
    )
    assert final.detail == ""
    assert final.vote == "9-0-2; Absent: Campos, Ortiz"
    assert final.page == 1
    assert free.headline == (
        "Retroactive Approval of Free Use of the Janet Gray Hayes Rotunda for the Responsive "
        "Cities Network San Jose Kickoff."
    )
    assert free.detail == (
        "Retroactively authorizing Free Use of the Janet Gray Hayes Rotunda for the private, "
        "invitation-only Responsive Cities Network San Jose Kickoff held on August 5, 2026."
    )
    assert free.page == 1  # where the action starts
    assert districts.numbers == (
        ("Resolution", "RES2026-144"),
        ("Resolution", "RES2026-145"),
        ("Resolution", "RES2026-146"),
    )
    assert districts.detail.startswith("Approving the Annual Budget Reports")
    assert budget.headline == "2025-2026 City Manager Annual Report."
    assert budget.detail.startswith("Regarding Appropriation Ordinance")
    assert budget.vote == "10-0-1; Absent: Campos"
    assert fines.headline == (
        "Actions Related to the Regulation of Personal Delivery Devices in City Sidewalks."
    )  # the dropped part is a note, not an item
    assert fines.detail == "Amending the Administrative Citation Schedule of Fines."
    assert fines.vote == "9-0-2; Absent: Ortiz, Candelas"
    assert (
        intent.headline
        == "Actions Related to the Tully Road Eastridge Business Improvement District"
    )
    assert intent.detail == (
        "A resolution of intention to levy the annual assessment for Fiscal Year 2026-2027, and "
        "set a public hearing"
    )
    assert annex.detail.startswith("Regarding the Funding Sources Resolution")
    assert moratorium.detail == "Establishing a temporary moratorium."
    assert speed.numbers == (("Resolution", "RES2026-203"),)
    assert grant.detail == "Authorizing a grant agreement"  # not the next part of the action
    assert grant.vote == "11-0-0"
    assert landmark.headline == (
        "Landmark Rescission for the Southern Pacific Switching Tower Located at 725 Chestnut "
        "Street."
    )  # the sub-item's title, without its file number
    assert landmark.vote == "8-0-2-1; Recused: Mahan, Mulcahy; Absent: Ortiz"
    assert landmark.page == 3


def test_final_adoption_of_several_ordinances_lists_each_title():
    pdf = make_pdf(
        [
            [
                "2.2 Final Adoption of Ordinances.",
                "(a) Ordinance No. 31362 - An Ordinance of the City of San Jose Amending Parts of",
                "Chapter 9.10 of Title 9.",
                "[Passed for Publication on 10/27/2026 - Item 6.1(a) (26-1115)]",
                "(b) Ordinance No. 31363 - An Ordinance of the City of San Jose Amending Part 1 of",
                "Chapter 15.10 of Title 15.",
                "[Passed for Publication on 10/27/2026 - Item 6.2 (26-1116)]",
                "Action: (a) Ordinance No. 31362 and (b) Ordinance No. 31363 were adopted.",
                "(11-0-0)",
            ]
        ]
    )
    (d,) = decisions(_pages(pdf))
    assert d.label == "Ordinance 31362 and Ordinance 31363"
    assert d.headline == "Amending Parts of Chapter 9.10 of Title 9."
    assert d.detail == "Amending Part 1 of Chapter 15.10 of Title 15."


def attachment(name: str, url: str | None = NOV10) -> dict[str, object]:
    return {"MatterAttachmentName": name, "MatterAttachmentHyperlink": url}


def test_minutes_attachments_carry_the_meeting_date():
    assert minutes_attachments(
        [
            attachment("(a) 11/10/2026 CC Minutes - rev. 11/30/26"),
            attachment("(b) 11/03/2026 CC Minutes", NOV03),
            attachment("(e) 10/2/2026 CC SS Minutes", OCT06),
            attachment("(c) 11/05/2026 Joint Special CC/TPAC Minutes", NOV03),
            attachment("Letter from the Public", OCT06),
            attachment("(d) 10/07/2026 Rules and Open Government Committee Minutes", OCT06),
            attachment("(f) 13/45/2026 CC Minutes", OCT06),
            attachment("(g) 10/20/2026 CC Minutes", None),
        ]
    ) == [
        (NOV10, date(2026, 11, 10), True),
        (NOV03, date(2026, 11, 3), False),
        (OCT06, date(2026, 10, 2), False),
        (NOV03, date(2026, 11, 5), False),
    ]


REVISED = [
    [
        "2.7 Approval of Free Use of the Rotunda.",
        "Action: Resolution No. RES2026-320 was adopted, authorizing Free Use. (11-0-0)",
    ],
    [
        "2.8 Regulation of Personal Delivery Devices.",
        "Action: Ordinance No. 31354 was adopted, adding a chapter. (11-0-0)",
    ],
]
FIRST = [
    [
        "2.7 Approval of Free Use of the Rotunda.",
        "Action: Resolution No. RES2026-320 was adopted, a typo. (11-0-0)",
    ]
]
EMPTY = [["City Council Meeting Minutes", "No items."]]


def sanjose(files: dict[str, object]):
    """A San José client whose Legistar answers from `files`: JSON, bytes, or a status."""
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        url = str(request.url).split("?")[0]
        body = files.get(url, 404)
        if isinstance(body, int):
            return httpx.Response(body, text="Not found")
        if isinstance(body, bytes):
            return httpx.Response(200, content=body)
        return httpx.Response(200, json=body)

    return SanJoseMinutes(httpx.Client(transport=httpx.MockTransport(handler))), requests


LEGISTAR = {
    f"{API}/matters": [{"MatterId": 16539}, {"MatterId": 16491}, {"MatterId": None}],
    f"{API}/matters/16539/attachments": [
        attachment("(a) 11/10/2026 CC Minutes - rev. 11/30/26", NOV10),
    ],
    f"{API}/matters/16491/attachments": [
        attachment("(a) 11/10/2026 CC Minutes", NOV10_FIRST),
        attachment("(b) 11/03/2026 CC Minutes", NOV03),
        attachment("(c) 10/06/2026 CC Minutes", OCT06),
        attachment("Letter from the Public", f"{FILES}/letter.pdf"),
    ],
}


def test_sanjose_decisions_become_articles(caplog):
    client, requests = sanjose(
        {**LEGISTAR, NOV10: make_pdf(REVISED), NOV10_FIRST: make_pdf(FIRST), NOV03: 503}
    )
    with caplog.at_level(logging.INFO):
        articles = client.passed(SANJOSE, date(2026, 10, 20), date(2026, 12, 2))
    query = parse_qs(urlparse(str(requests[0].url)).query)
    assert query["$filter"] == [
        "substringof('City Council Minutes',MatterTitle) and "
        "MatterIntroDate ge datetime'2026-09-19'"  # a month before the look-back
    ]
    fetched = [str(r.url) for r in requests]
    assert OCT06 not in fetched  # before the look-back
    assert f"{FILES}/letter.pdf" not in fetched
    assert fetched.index(NOV10) < fetched.index(NOV10_FIRST)  # the revision first
    assert "minutes 2026-11-03 skipped: HTTPStatusError" in caplog.text
    assert [a.title for a in articles] == [
        "San José Resolution RES2026-320: Approval of Free Use of the Rotunda",
        "San José Ordinance 31354: Regulation of Personal Delivery Devices",
    ]  # the first version's RES2026-320 is the same decision
    free = articles[0]
    assert free.source_id == "sanjose-council"
    assert free.url == f"{NOV10}#page=1"
    assert free.description == (
        "Approval of Free Use of the Rotunda: Authorizing Free Use. Adopted 2026-11-10 "
        "(Resolution RES2026-320; 11-0-0)."
    )
    assert free.published_at.date() == date(2026, 11, 10)
    assert articles[1].url == f"{NOV10}#page=2"

    # The same decision in other minutes keeps its id.
    again, _ = sanjose({**LEGISTAR, NOV10: 404, NOV10_FIRST: make_pdf(FIRST), NOV03: 404})
    assert again.passed(SANJOSE, date(2026, 10, 20), date(2026, 12, 2))[0].id == free.id


@pytest.mark.parametrize(
    "url",
    [
        "https://evil.example/sanjose/attachments/fc3e34f0.pdf",
        "http://evil.example/fc3e34f0.pdf",
        "https://legistar.granicus.com.evil.example/fc3e34f0.pdf",
        "ftp://legistar.granicus.com/fc3e34f0.pdf",
    ],
)
def test_minutes_on_another_site_are_an_unexpected_answer(url):
    """#495: read, the file could be anyone's; skipped, the council would look quiet."""
    client, requests = sanjose(
        {
            f"{API}/matters": [{"MatterId": 16491}],
            f"{API}/matters/16491/attachments": [
                attachment("(a) 11/10/2026 CC Minutes", NOV10),
                attachment("(b) 11/03/2026 CC Minutes", url),
            ],
            NOV10: make_pdf(REVISED),
            url: make_pdf(REVISED),
        }
    )
    with pytest.raises(UnexpectedAnswerError, match=r"not https://legistar\.granicus\.com$"):
        client.passed(SANJOSE, date(2026, 10, 20), date(2026, 12, 2))
    assert {r.url.host for r in requests} == {"webapi.legistar.com"}  # no file was fetched


def test_only_minutes_that_would_be_read_are_checked():
    elsewhere = "https://evil.example/file.pdf"
    client, _ = sanjose(
        {
            f"{API}/matters": [{"MatterId": 16491}],
            f"{API}/matters/16491/attachments": [
                attachment("(a) 11/10/2026 CC Minutes", NOV10.replace("https://", "http://")),
                attachment("(b) 10/06/2026 CC Minutes", elsewhere),  # before the look-back
                attachment("Letter from the Public", elsewhere),
            ],
            NOV10: make_pdf(REVISED),
        }
    )
    articles = client.passed(SANJOSE, date(2026, 10, 20), date(2026, 12, 2))
    assert [a.url for a in articles] == [f"{NOV10}#page=1", f"{NOV10}#page=2"]  # over HTTPS


def test_sanjose_failures(caplog):
    client, _ = sanjose({f"{API}/matters": 500})
    with pytest.raises(httpx.HTTPStatusError, match=r"^San José Legistar answered 500$"):
        client.passed(SANJOSE, date(2026, 10, 1), date(2026, 12, 2))

    client, _ = sanjose({f"{API}/matters": [{"MatterId": 1}]})  # its attachments: 404
    with pytest.raises(httpx.HTTPStatusError, match="answered 404"):
        client.passed(SANJOSE, date(2026, 10, 1), date(2026, 12, 2))

    client, _ = sanjose({f"{API}/matters": b"<html>Service unavailable</html>"})
    with pytest.raises(httpx.DecodingError, match=r"^San José Legistar answered with no list$"):
        client.passed(SANJOSE, date(2026, 10, 1), date(2026, 12, 2))

    def broken(request):
        raise httpx.ConnectError(f"cannot reach {request.url}")

    offline = SanJoseMinutes(httpx.Client(transport=httpx.MockTransport(broken)))
    with pytest.raises(httpx.TransportError, match=r"^San José Legistar: ConnectError$"):
        offline.passed(SANJOSE, date(2026, 10, 1), date(2026, 12, 2))

    one = {
        f"{API}/matters": [{"MatterId": 16491}],
        f"{API}/matters/16491/attachments": [attachment("(b) 11/03/2026 CC Minutes", NOV03)],
    }
    client, _ = sanjose({**one, NOV03: b"not a pdf"})
    with caplog.at_level(logging.WARNING):
        assert client.passed(SANJOSE, date(2026, 10, 1), date(2026, 12, 2)) == []
    assert "minutes 2026-11-03 skipped: PdfStreamError" in caplog.text

    client, _ = sanjose({**one, NOV03: make_pdf(EMPTY)})
    with caplog.at_level(logging.INFO):
        assert client.passed(SANJOSE, date(2026, 10, 1), date(2026, 12, 2)) == []
    assert "no adopted ordinances or resolutions in the 2026-11-03 minutes" in caplog.text


@pytest.mark.parametrize(
    ("matters", "attachments"),
    [
        ([], []),  # no such item
        ([{"MatterId": 16491}], []),
        ([{"MatterId": 16491}], [attachment("Nov 10 CC Mins", NOV10)]),  # renamed
        ([{"MatterId": 16491}], [attachment("Letter from the Public", f"{FILES}/letter.pdf")]),
    ],
)
def test_no_minutes_at_all_is_an_unexpected_answer(matters, attachments):
    """#490: it used to look like a council with nothing new."""
    client, _ = sanjose(
        {f"{API}/matters": matters, f"{API}/matters/16491/attachments": attachments}
    )
    with pytest.raises(UnexpectedAnswerError, match=r"^San José Legistar lists no council"):
        client.passed(SANJOSE, date(2026, 10, 20), date(2026, 12, 2))


def test_minutes_older_than_the_look_back_are_a_quiet_council():
    client, requests = sanjose(
        {
            f"{API}/matters": [{"MatterId": 16491}],
            f"{API}/matters/16491/attachments": [attachment("(c) 10/06/2026 CC Minutes", OCT06)],
        }
    )
    assert client.passed(SANJOSE, date(2026, 10, 20), date(2026, 12, 2)) == []
    assert OCT06 not in {str(r.url) for r in requests}


def test_councils_send_sanjose_to_its_minutes():
    client, requests = sanjose({**LEGISTAR, NOV10: make_pdf(REVISED)})
    councils = Councils(Legistar(), minutes={"sanjose": client})
    assert councils.ready(SANJOSE)  # no token needed
    assert len(councils.passed(SANJOSE, date(2026, 11, 1), date(2026, 12, 2))) == 2
    assert all(r.url.host in {"webapi.legistar.com", "legistar.granicus.com"} for r in requests)


def test_sanjose_looks_back_45_days_once_a_day(store):
    first = Recorder()
    pipeline.fetch_city_decisions(store, first, pipeline.IngestReport(), NOW)
    assert first.asked["sanjose-council"] == (NOW - timedelta(days=45)).date()
    later = Recorder()
    pipeline.fetch_city_decisions(store, later, pipeline.IngestReport(), NOW + timedelta(hours=6))
    assert "seattle-council" in later.asked
    assert "sanjose-council" not in later.asked
    next_day = Recorder()
    pipeline.fetch_city_decisions(store, next_day, pipeline.IngestReport(), NOW + timedelta(days=1))
    assert "sanjose-council" in next_day.asked
