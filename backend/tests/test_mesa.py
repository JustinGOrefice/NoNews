"""Mesa City Council decisions, from the City Clerk's minutes PDFs."""

import io
import logging
from datetime import date, timedelta

import httpx
import pytest
from pypdf import PdfReader

from nonews import pipeline
from nonews.cities import Councils, Legistar
from nonews.mesa import MesaMinutes, decisions, minutes_links, minutes_motions
from nonews.national_laws import UnexpectedAnswerError
from nonews.sources import CITIES_BY_SLUG, SOURCES_BY_ID
from tests.conftest import NOW
from tests.test_houston import Recorder, make_pdf

MESA = SOURCES_BY_ID["mesa-council"]
FOLDER = "https://apps.mesaaz.gov/meetingarchive/ArchiveDocuments/ClerkDetailedMinutes"
AUG31 = f"{FOLDER}/August%2031,%202026%20RGL.pdf"
AUG27 = f"{FOLDER}/August%2027,%202026%20SPL.pdf"
JULY = f"{FOLDER}/July%2027,%202026%20RGL.pdf"

CONSENT_MOTION = [
    "1. Take action on all consent agenda items.",
    "All items listed on the agenda with an asterisk (*) are on the consent agenda which means",
    "It was moved by Councilmember Heredia, seconded by Councilmember Taylor, that the consent",
    "agenda items be approved.",
    "Upon tabulation of votes, it showed:",
    "AYES - Somers-Adams-Goforth-Heredia-Taylor",
    "NAYS - None",
    "Vice Mayor Somers declared the motion carried unanimously by those present.",
]

# Real wording from the 2026 minutes, shortened and rearranged so one meeting has every case.
# Residents who spoke aren't included: real minutes name them.
MINUTES = [
    [
        "OFFICE OF THE CITY CLERK",
        "COUNCIL MINUTES",
        "August 31, 2026",
        *CONSENT_MOTION,
        "*2. Approval of minutes of previous meetings as written.",
        "4. Take action on the following contracts:",
        "*4-a. Elliot Road: Eastern Maricopa Floodway to Ellsworth Road, Design-Bid-Build.",
        "5. Take action on the following resolutions:",
        "*5-a. Setting the date and time for the public hearing on the continuation of the",
        "Mesa Town Center Improvement District No. 228 to be October 26, 2026, at 5:45 P.M.",
        "(District 4) -",
    ],
    [
        "Regular Council Meeting",
        "August 31, 2026",
        "Page 2",
        "Resolution No. 12569",
        "On October 7th, 1985, the City established the Mesa Town Center Improvement District.",
        "*5-b. See: Items not on the Consent Agenda",
        "*5-c. Approving and authorizing an Intergovernmental Agreement with the Flood Control",
        "District of Maricopa County. (District 6) - Resolution No. 12582 - DELETED",
        "*5-d. See: Items not on the Consent Agenda",
        "6. Introduction of the following ordinances and setting September 14, 2026, as the date",
        "of the public hearing on these ordinances:",
        "*6-a. ANX25-00682 - Annexing 5.2 acres located at the southwest corner of East Williams",
        "Field Road and State Route 24. (District 6) - Ordinance",
        "No. 6029",
        "7. Discuss, receive public comment, and take action on the following ordinance:",
        "*7-a. Amending Sections 10-4-2 and 10-4-3 of the Mesa City Code to establish a continuous",
        "speed limit of 45 mph on Ellsworth Road, conditions of Ordinance No. 4646 apply.",
        "(District 6) - Ordinance No. 6028",
        "8. Take action on the following resolution declaring the document titled 'Chapter 74:",
        "Historic Preservation Procedures' a public record, and introduction of the following",
        "ordinance and setting November 2, 2026, as the date of the public hearing:",
        "8-a. A resolution declaring the document filed with the City Clerk titled 'Chapter 74:",
        "Historic Preservation Procedures' to be a public record. (Citywide) - Resolution No.",
        "12586",
        "8-b. Amendments to Mesa City Code Title 11 pertaining to historic preservation.",
        "(Citywide) - Ordinance No. 6036",
        "It was moved by Councilmember Taylor, seconded by Vice Mayor Somers, that Resolution",
        "No. 12586 be adopted, and introducing Ordinance No. 6036, setting the date for public",
        "hearing.",
        "Upon tabulation of votes, it showed:",
        "Vice Mayor Somers declared the motion carried unanimously by those present.",
    ],
    [
        "Regular Council Meeting",
        "August 31, 2026",
        "Page 3",
        "Items not on the Consent Agenda",
        "5-b. Adopting a notice of intent to enter into a retail development tax incentive",
        "agreement pursuant to A.R.S. 9-500.11. (District 6) - Resolution No. 12564",
        "Councilmember Goforth asked about the timeline.",
        "It was moved by Councilmember Goforth, seconded by Councilmember Heredia, that",
        "Resolution No. 12564 be adopted.",
        "Upon tabulation of votes, it showed:",
        "AYES - Freeman-Somers-Adams-Duff",
        "NAYS - Goforth-Heredia-Taylor",
        "Mayor Freeman declared the motion carried by majority vote.",
        "5-d. Approving and authorizing the City Manager to enter into a Development Agreement",
        "for the Cannon Beach Hotel. (District 6) - Resolution No. 12570",
        "It was moved by Councilmember Duff, seconded by Councilmember Adams, that Resolution No.",
        "12570 be adopted.",
        "Upon tabulation of votes, it showed:",
        "AYES - Duff-Adams",
        "NAYS - Freeman-Somers-Goforth-Heredia-Taylor",
        "Mayor Freeman declared the motion failed.",
        "9. Discuss, receive public comment, and take action on one of the following ordinances",
        "pertaining to Zoning Ordinance amendments for Fleet-Based Services:",
        "9-a. Proposed amendments to Chapters 6, 7, 8, 31, and 86 pertaining to Fleet-Based",
        "Services, Option 1. (Citywide) - Ordinance No. 6026",
        "9-b. Proposed amendments to Chapters 6, 7, 8, 31, and 86 pertaining to Fleet-Based",
        "Services, Option 2. (Citywide) - Ordinance No. 6027",
        "10.",
        "It was moved by Councilmember Duff, seconded by Councilmember Goforth, that Ordinance",
        "No. 6026 be adopted.",
        "Upon tabulation of votes, it showed:",
        "Mayor Freeman declared the motion carried by majority vote.",
        "Items from citizens present.",
        "I hereby certify that the foregoing minutes are a true and correct copy of the minutes",
    ],
    [  # an attachment: slides after the certificate
        "City Council",
        "*12-a. Presentation slide - Resolution No. 99999",
    ],
]


def test_decisions_follow_the_motions_and_headings():
    found = decisions(_pages(make_pdf(MINUTES)))
    assert [(d.kind, d.number) for d in found] == [
        ("Resolution", "12569"),  # consent agenda
        ("Ordinance", "6028"),  # consent agenda, under "take action"
        ("Resolution", "12586"),  # its own motion; the ordinance with it is only introduced
        ("Resolution", "12564"),  # removed from the consent agenda, then carried
        ("Ordinance", "6026"),  # the one of two options the motion adopted
    ]  # not the contract, the deleted item, introductions, the failed motion or the attachment
    district, speed, _, notice, fleet = found
    # Across the page break, without the page header.
    assert district.caption == (
        "Setting the date and time for the public hearing on the continuation of the Mesa Town "
        "Center Improvement District No. 228 to be October 26, 2026, at 5:45 P.M. (District 4)"
    )
    assert district.page == 1  # where the item starts
    assert district.vote == "consent agenda, carried unanimously by those present"
    # A number cited inside the caption isn't the item's number.
    assert speed.caption.endswith("conditions of Ordinance No. 4646 apply. (District 6)")
    assert notice.page == 3
    assert notice.vote == "carried by majority vote"
    assert fleet.caption.endswith("Option 1. (Citywide)")


def test_nothing_on_the_consent_agenda_counts_unless_its_motion_carried():
    failed = [line.replace("carried unanimously by those present", "failed") for line in MINUTES[0]]
    found = decisions(_pages(make_pdf([failed, *MINUTES[1:]])))
    assert [d.number for d in found] == ["12586", "12564", "6026"]
    without = [line for line in MINUTES[0] if line not in CONSENT_MOTION[2:]]
    assert [d.number for d in decisions(_pages(make_pdf([without, *MINUTES[1:]])))] == [
        "12586",
        "12564",
        "6026",
    ]


def test_what_a_motion_adopts():
    text = "\n".join(
        [
            "It was moved by Councilmember Adams, seconded by Councilmember Heredia, that the",
            "liquor license application for China City Super Buffet be approved and that",
            "Resolution Nos. 12525, 12529, 12530, and 12532, and Ordinance No. 6015 be adopted.",
            "Mayor Freeman declared the motion carried by majority vote.",
            "It was moved by Vice Mayor Somers, seconded by Councilmember Duff, that Resolution",
            "No. 12519 be adopted and Ordinance Nos. 6015 and 6018 be introduced, setting June 1.",
            "AYES - Freeman-Somers-Adams-Duff-Goforth-Heredia-Taylor",
            "Carried unanimously.",
            "It was moved by Vice Mayor Somers, seconded by Councilmember Adams, that Ordinance",
            "Nos. 6029, 6030 and 6031 and Resolution Nos. 12571 and 12572 be adopted.",
            "Mayor Freeman declared the motion carried by majority vote and Resolution No. 12571",
            "adopted.",
            "It was moved by Vice Mayor Somers, seconded by Councilmember Taylor, that the",
            "Ordinance No. 6038 be introduced, setting December 8, 2026, as the date of the public",
            "hearing.",
            "Mayor Freeman declared the motion carried unanimously.",
        ]
    )
    motions = minutes_motions(text)
    assert [sorted(m.adopted) for m in motions] == [
        [("Ordinance", "6015")] + [("Resolution", n) for n in ("12525", "12529", "12530", "12532")],
        [("Resolution", "12519")],
        [("Ordinance", n) for n in ("6029", "6030", "6031")]
        + [("Resolution", "12571"), ("Resolution", "12572")],
        [],
    ]
    assert [m.outcome for m in motions] == [
        "carried by majority vote",
        "carried unanimously",
        "carried by majority vote",
        "carried unanimously",
    ]
    assert all(m.carried and not m.consent for m in motions)


def test_a_special_meeting_without_headings():
    # Special meetings have items but no section headings, and say "Carried unanimously."
    special = [
        "COUNCIL MINUTES",
        "August 10, 2026",
        "1-a. Canvassing, declaring, and adopting the results of the Primary Election held on",
        "July 21, 2026. (Citywide). - Resolution No. 12562",
        "It was moved by Vice Mayor Somers, seconded by Councilmember Duff, that Resolution No.",
        "12562 be adopted.",
        "Upon tabulation of votes, it showed:",
        "Carried unanimously.",
    ]
    [found] = decisions(_pages(make_pdf([special])))
    assert (found.number, found.vote) == ("12562", "carried unanimously")


def test_minutes_links_come_from_the_archive_page():
    index = f"""
        <a title="View Document" href="{AUG31}" target="_blank">
        <a href="{FOLDER}/August%2031,%202026%20STY.pdf">
        <a href="ArchiveDocuments/ClerkDetailedMinutes/August%2027,%202026%20SPL.pdf">
        <a href="{FOLDER}/May%207,%202026%20CFD%20EM1.pdf">
        <a href="{FOLDER}/Smarch%2031,%202026%20RGL.pdf">
        <a href="{FOLDER}/February%2030,%202026%20RGL.pdf">
        <a href="{JULY}">
    """
    assert minutes_links(index) == [
        (AUG31, date(2026, 8, 31)),
        (AUG27, date(2026, 8, 27)),
        (JULY, date(2026, 7, 27)),
    ]  # not study sessions, committees, or names that aren't dates


INDEX = "https://apps.mesaaz.gov/meetingarchive/CCMinutes.aspx"
SEP14 = f"{FOLDER}/September%2014,%202026%20RGL.pdf"
ARCHIVE = "".join(f'<a href="{url}">' for url in (SEP14, AUG31, AUG27, JULY))


def mesa(files: dict[str, object]):
    """A Mesa client whose site answers each URL from `files`: bytes, text, or a status."""
    requests = []

    def handler(request):
        requests.append(str(request.url))
        body = files.get(str(request.url), 404)
        if isinstance(body, int):
            return httpx.Response(body, text="Page not found")
        return httpx.Response(200, content=body if isinstance(body, bytes) else body.encode())

    return MesaMinutes(httpx.Client(transport=httpx.MockTransport(handler))), requests


def test_mesa_decisions_become_articles(caplog):
    # September 14's minutes fail; August 27's aren't a PDF.
    client, requests = mesa(
        {INDEX: ARCHIVE, SEP14: 503, AUG31: make_pdf(MINUTES), AUG27: b"not a pdf"}
    )
    with caplog.at_level(logging.WARNING):
        articles = client.passed(MESA, date(2026, 8, 20), date(2026, 9, 10))
    assert SEP14 not in requests  # after today
    assert JULY not in requests  # before the look-back
    assert "minutes 2026-08-27 skipped: Pdf" in caplog.text
    assert len(articles) == 5
    district = articles[0]
    assert district.source_id == "mesa-council"
    assert district.url == f"{AUG31}#page=1"
    assert district.title == (
        "Mesa Resolution 12569: Setting the date and time for the public hearing on the "
        "continuation of the Mesa Town Center Improvement District No. 228 to be October 26, "
        "2026, at 5:45 P.M. (District 4)"
    )
    assert district.description.endswith(
        "(District 4) Adopted 2026-08-31 (Resolution No. 12569; consent agenda, carried "
        "unanimously by those present)."
    )
    assert district.published_at.date() == date(2026, 8, 31)

    caplog.clear()
    client, _ = mesa({INDEX: ARCHIVE, SEP14: 503})
    with caplog.at_level(logging.WARNING):
        assert client.passed(MESA, date(2026, 9, 1), date(2026, 9, 20)) == []
    assert "minutes 2026-09-14 skipped: HTTPStatusError" in caplog.text
    assert "apps.mesaaz.gov" not in caplog.text  # errors never echo a URL

    # The same decision in minutes posted again keeps its id.
    again, _ = mesa({INDEX: f'<a href="{SEP14}">', SEP14: make_pdf(MINUTES)})
    assert again.passed(MESA, date(2026, 9, 1), date(2026, 9, 20))[0].id == district.id


def test_mesa_failures(caplog):
    client, _ = mesa({INDEX: 503})
    with pytest.raises(httpx.HTTPStatusError, match=r"^Mesa City Clerk answered 503$"):
        client.passed(MESA, date(2026, 8, 1), date(2026, 9, 1))

    def broken(request):
        raise httpx.ConnectError("down")

    offline = MesaMinutes(httpx.Client(transport=httpx.MockTransport(broken)))
    with pytest.raises(httpx.TransportError, match=r"^Mesa City Clerk: ConnectError$"):
        offline.passed(MESA, date(2026, 8, 1), date(2026, 9, 1))

    empty = make_pdf([["COUNCIL MINUTES", "August 31, 2026", "No items."]])
    client, _ = mesa({INDEX: f'<a href="{AUG31}">', AUG31: empty})
    with caplog.at_level(logging.INFO):
        assert client.passed(MESA, date(2026, 8, 1), date(2026, 9, 1)) == []
    assert "no adopted ordinances or resolutions" in caplog.text


@pytest.mark.parametrize(
    "page",
    [
        "<html>The archive has moved.</html>",
        f'<a href="{AUG31.replace("RGL", "REG")}">',  # the files' names changed
        f'<a href="{AUG31.replace("RGL", "STY")}">',  # study sessions only
    ],
)
def test_an_archive_page_without_minutes_is_an_unexpected_answer(page):
    """#490: it used to look like a council with nothing new."""
    client, _ = mesa({INDEX: page})
    with pytest.raises(UnexpectedAnswerError, match="the archive page lists no council minutes"):
        client.passed(MESA, date(2026, 8, 1), date(2026, 9, 1))


def test_minutes_older_than_the_look_back_are_a_quiet_council():
    client, requests = mesa({INDEX: f'<a href="{AUG31}">'})
    assert client.passed(MESA, date(2026, 10, 1), date(2026, 12, 2)) == []
    assert requests == [INDEX]


def test_councils_send_mesa_to_its_minutes():
    client, requests = mesa({INDEX: f'<a href="{AUG31}">', AUG31: make_pdf(MINUTES)})
    councils = Councils(Legistar(), minutes={"mesa": client})
    assert councils.ready(MESA)  # no token needed
    assert len(councils.passed(MESA, date(2026, 8, 20), date(2026, 9, 10))) == 5
    assert requests == [INDEX, AUG31]


def test_mesa_counts_ordinances_and_resolutions():
    city = CITIES_BY_SLUG["mesa"]
    assert city.scope == "us-az-mesa"
    assert city.council == "Mesa City Council"
    assert city.types == {"Ordinance", "Resolution"}


def test_mesa_looks_back_45_days_once_a_day(store):
    first = Recorder()
    pipeline.fetch_city_decisions(store, first, pipeline.IngestReport(), NOW)
    assert first.asked["mesa-council"] == (NOW - timedelta(days=45)).date()
    later = Recorder()
    pipeline.fetch_city_decisions(store, later, pipeline.IngestReport(), NOW + timedelta(hours=6))
    assert "mesa-council" not in later.asked
    next_day = Recorder()
    pipeline.fetch_city_decisions(store, next_day, pipeline.IngestReport(), NOW + timedelta(days=1))
    assert "mesa-council" in next_day.asked
    assert store.last_polled("mesa:mesa-council") == NOW + timedelta(days=1)


def _pages(pdf: bytes) -> list[str]:
    return [p.extract_text() or "" for p in PdfReader(io.BytesIO(pdf)).pages]
