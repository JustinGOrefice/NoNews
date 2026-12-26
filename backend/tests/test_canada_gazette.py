"""`nonews regulation-titles --country ca`: a sample of Canada's regulation titles (#289).

The feed, the index page of the issue of 2 December 2026 and the site's not-found page are the
Gazette's own, saved on 17 December 2026 (fixtures/recorded/gazette/). So is the page of the
one regulation in the extra edition of 7 December 2026, saved on 20 December 2026, and the page
of 2026's issues, saved on 21 December 2026. The index page, the regulation's page and the
year's page aren't exact copies: the site's inline search-box script was taken out of each,
because the code scan reads a saved page's scripts as this repository's code (a comment in each
file marks the place). The other feeds, index pages and regulations' pages here are written in
their shape. No index page with an erratum has been saved: those here put the mark where the
saved one has "new". Only one regulation's page has been saved, so the reader is also tested
against pages it can't read, which must show in the report."""

import re
import sys
from datetime import date
from pathlib import Path

import httpx
import pytest

from nonews import canada_gazette, cli
from nonews.canada_gazette import FEED, ROUTINE, read
from nonews.fetch import USER_AGENT
from nonews.national_laws import UnexpectedAnswerError
from nonews.regulation_titles import format_sample, rules_matching

RECORDED = Path(__file__).parent / "fixtures" / "recorded" / "gazette"
# Bytes: the index page isn't all UTF-8, though it says it is.
REAL_FEED = (RECORDED / "p2-feed.xml").read_bytes()
REAL_INDEX = (RECORDED / "index-2026-12-02.html").read_bytes()
NOT_FOUND = (RECORDED / "not-found.html").read_bytes()
REAL_REGULATION = (RECORDED / "regulation-2026-12-07-x2.html").read_bytes()
REAL_YEAR = (RECORDED / "year-2026.html").read_bytes()

SINCE, TODAY = date(2026, 11, 10), date(2026, 12, 10)
P2 = "https://gazette.gc.ca/rp-pr/p2/"
DEC_7 = P2 + "2026/2026-12-07-x2/html/sor-dors242-eng.html"
DEC_7_IN_THE_FEED = P2 + "2026/2026-12-07-x2/html/sor-dor242-eng.html"
DEC_16 = P2 + "2026/2026-12-16/html/index-eng.html"
DEC_2 = P2 + "2026/2026-12-02/html/index-eng.html"
NOV_20_SI_99 = P2 + "2026/2026-11-20-x4/html/si-tr99-eng.html"
NOV_20_SOR_232 = P2 + "2026/2026-11-20-x4/html/sor-dors232-eng.html"
NOV_18 = P2 + "2026/2026-11-18/html/index-eng.html"
NOV_4 = P2 + "2026/2026-11-04/html/index-eng.html"
YEAR_2026 = P2 + "2026/index-eng.html"
YEAR_PAGE = re.compile(re.escape(P2) + r"\d{4}/index-eng\.html")


def feed_of(*links):
    """A feed with an item for each link, as the Gazette's has."""
    items = "".join(
        f"<item><title>Canada Gazette - Part II</title><link>{link}</link><guid>{link}</guid>"
        "</item>"
        for link in links
    )
    return f'<?xml version="1.0"?><rss version="2.0"><channel>{items}</channel></rss>'


def listed(*entries):
    """An index page that lists (file, number, title in the index's order, statute) entries the
    way the Gazette's does. An entry can end with the index's comment, such as "new"."""
    items = "".join(
        f'<li> <a href="{file}"> {title} <br>\n {statute} </a> <br>\n {number} <br>\n 20/11/26'
        f"{''.join(f' <br>\n {words}' for words in comment)} </li>"
        for file, number, title, statute, *comment in entries
    )
    return f'<html><body><main><ul class="lst-spcd">{items}</ul></main></body></html>'


def regulation_page(heading):
    """The page of a regulation in an extra edition, by its main heading: written in the
    shape of the real one (REAL_REGULATION)."""
    return (
        f'<html><body><main><h1 id="wb-cont">{heading}</h1><p>Registration</p></main></body></html>'
    )


FEED_OF_FOUR = feed_of(NOV_20_SI_99, DEC_2, NOV_20_SOR_232, NOV_18, NOV_4)
NOV = listed(
    (
        "sor-dors230-eng.html",
        "SOR/2026-230",
        "Food and Drug Regulations&nbsp;&mdash;&nbsp;Regulations Amending the",
        "Food and Drugs Act",
    ),
    (
        "sor-dors231-eng.html",
        "SOR/2026-231",
        "Import Control List&nbsp;&mdash;&nbsp;Order Amending the",
        "Export and Import Permits Act",
    ),
)
PAGES = {
    FEED: FEED_OF_FOUR,
    DEC_2: REAL_INDEX,
    NOV_20_SI_99: regulation_page("Proclamation Summoning Parliament to Meet: SI/2026-99"),
    NOV_20_SOR_232: regulation_page("Canned Fruit Surtax Order: SOR/2026-232"),
    NOV_18: NOV,
}


def year_of(*links):
    """A page of a year's issues that links each of `links`, the way the Gazette's does."""
    items = "".join(f'<li><a href="{link}">Part II</a></li>' for link in links)
    return f"<html><body><main><ul>{items}</ul></main></body></html>"


def gazette(pages=PAGES, *, follow_redirects=True):
    """A client whose Gazette holds `pages` (an address to a page, to a status, or to the
    address it has moved to), and the addresses it was asked for. Unless `pages` gives one,
    the page of a year's issues lists what the feed does, as the Gazette's did until its feed
    fell behind."""
    asked = []
    feed = pages.get(FEED)
    while isinstance(feed, str) and feed.startswith("https://"):  # moved
        feed = pages.get(feed)
    if isinstance(feed, bytes):
        feed = feed.decode()
    agrees = year_of(*re.findall(r"<link>(.*?)</link>", feed)) if isinstance(feed, str) else 404

    def handler(request):
        asked.append(str(request.url))
        page = pages.get(str(request.url), agrees if YEAR_PAGE.fullmatch(str(request.url)) else 404)
        if isinstance(page, int):
            return httpx.Response(page)
        if isinstance(page, bytes):
            return httpx.Response(200, content=page, headers={"Content-Type": "text/html"})
        if page.startswith("https://"):
            return httpx.Response(301, headers={"Location": page})
        return httpx.Response(200, text=page)

    http = httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=follow_redirects)
    return http, asked


def one_issue(page):
    """The sample from a Gazette whose issue of December 2 has this index page."""
    return read(date(2026, 12, 1), TODAY, gazette({FEED: feed_of(DEC_2, NOV_4), DEC_2: page})[0])


def test_the_real_index_page_gives_each_regulation_its_number_and_its_title_alone():
    sample = one_issue(REAL_INDEX)
    assert (sample.complete, sample.gaps) == (True, ())
    assert {i.registered for i in sample.instruments} == {date(2026, 12, 2)}
    # No statute, registration date or "new" after a title. SOR/2026-242 is on the page too,
    # commented out: it came out in an extra edition.
    assert [(i.id, i.name) for i in sample.instruments] == [
        (
            "SOR/2026-245",
            "Regulations Repealing the C.N.R. Company Exemption Order (Miscellaneous Program)",
        ),
        (
            "SOR/2026-252",
            "By-law Amending the Canada Deposit Insurance Corporation Deposit Insurance "
            "Information By-law",
        ),
        (
            "SOR/2026-236",
            "Regulations Amending the Canadian Egg Marketing Agency Quota Regulations, 1986",
        ),
        (
            "SOR/2026-248",
            "Regulations Amending the Canadian Turkey Marketing Quota Regulations, 1990",
        ),
        ("SOR/2026-238", "Order Amending the Certain Canned Vegetable Goods Surtax Order"),
        ("SOR/2026-239", "Certain Canned Vegetable Goods Surtax Refund Order"),
        ("SOR/2026-246", "Order 2026-87-14-01 Amending the Domestic Substances List"),
        ("SOR/2026-247", "Order 2026-112-14-01 Amending the Domestic Substances List"),
        ("SOR/2026-241", "Regulations Amending the Employment Equity Regulations"),
        ("SOR/2026-251", "Regulations Amending the Employment Insurance (Fishing) Regulations"),
        ("SOR/2026-250", "Regulations Amending the Employment Insurance Regulations"),
        ("SOR/2026-253", "Regulations Amending the Firearms Licences Regulations"),
        (
            "SOR/2026-237",
            "Order Amending General Import Permit No. 100 \u2014 Eligible Agriculture Goods",
        ),
        ("SOR/2026-240", "Order Amending the Import Control List (2026-4)"),
        ("SOR/2026-249", "Regulations Amending the Regulations Establishing a List of Entities"),
        (
            "SI/2026-75",
            "Order Fixing December 13, 2026 as the Day on Which Division 12 of Part 5 of the "
            "Fall Economic Statement Implementation Act, 2023 Comes into Force",
        ),
        (
            "SI/2026-76",
            "Order Fixing June 3, 2027 as the Day on Which Certain Provisions of An Act to "
            "amend certain Acts and to make certain consequential amendments (firearms) Come "
            "into Force",
        ),
        (
            "SI/2026-74",
            "Order Fixing the Day on Which this Order Is Made as the Day on Which Section 41 "
            "of the Build Canada Homes Act Comes into Force",
        ),
        (
            "SOR/2026-243",
            "Regulations Amending the Restraint Systems and Booster Seats for Motor Vehicles "
            "Regulations",
        ),
        ("SOR/2026-244", "Order Amending Schedule IV to the Weights and Measures Act"),
    ]


def test_the_real_page_of_an_extra_edition_s_regulation_gives_its_number_and_its_title_alone():
    # Its main heading is the title, a colon, a no-break space, then the number. The title is
    # there again in a second heading with no number, and its footnotes write the numbers of
    # other regulations (SOR/2018-126).
    http, asked = gazette({FEED: feed_of(DEC_7, NOV_4), DEC_7: REAL_REGULATION})
    sample = read(date(2026, 12, 1), TODAY, http)
    assert asked == [FEED, YEAR_2026, DEC_7]
    assert (sample.complete, sample.gaps) == (True, ())
    # The day is the extra edition's: the page gives the day it was registered, November 20.
    assert [(i.id, i.name, i.registered) for i in sample.instruments] == [
        (
            "SOR/2026-242",
            "Regulations Amending the Marine Mammal Regulations (Southern Resident Killer "
            "Whale Approach Distance)",
            date(2026, 12, 7),
        )
    ]


def test_the_real_feed_gives_the_extra_edition_by_its_regulation_and_no_index_page():
    # The feed misspells the page's name (sor-dor242), and the site answers its not-found
    # page for that with no error status: the reader then asks for the page by its usual name.
    # Every page here is the Gazette's own.
    pages = {
        FEED: REAL_FEED,
        DEC_7_IN_THE_FEED: NOT_FOUND,
        DEC_7: REAL_REGULATION,
        DEC_2: REAL_INDEX,
    }
    http, asked = gazette(pages)
    sample = read(date(2026, 11, 25), TODAY, http)
    assert asked == [FEED, YEAR_2026, DEC_7_IN_THE_FEED, DEC_7, DEC_2]
    assert (len(sample.instruments), sample.complete, sample.gaps) == (21, True, ())
    first = sample.instruments[0]
    assert (first.id, first.registered) == ("SOR/2026-242", date(2026, 12, 7))
    assert first.name == (
        "Regulations Amending the Marine Mammal Regulations (Southern Resident Killer Whale "
        "Approach Distance)"
    )


def test_the_real_feed_lists_each_regulation_of_an_extra_edition_and_no_consolidated_index():
    # March 2025: a regular issue on the 12th, an extra of two regulations on the 15th (its
    # folder written 2025-03-15x2), one of three on the 24th, a regular issue on the 26th, and
    # the consolidated index to March 31, which isn't an issue.
    http, asked = gazette({FEED: REAL_FEED})
    sample = read(date(2025, 3, 10), date(2025, 3, 31), http)
    assert asked == [
        FEED,
        P2 + "2025/index-eng.html",
        P2 + "2025/2025-03-26/html/index-eng.html",
        P2 + "2025/2025-03-24-x3/html/si-tr57-eng.html",
        P2 + "2025/2025-03-24-x3/html/si-tr58-eng.html",
        P2 + "2025/2025-03-24-x3/html/si-tr59-eng.html",
        P2 + "2025/2025-03-15x2/html/sor-dors107-eng.html",
        P2 + "2025/2025-03-15x2/html/sor-dors108-eng.html",
        P2 + "2025/2025-03-12/html/index-eng.html",
    ]
    # Nothing is there to read in this test: each is a gap, and none is a consolidated index.
    assert len(sample.gaps) == 7
    assert not any("-c" in gap for gap in sample.gaps)


def test_the_real_page_of_the_year_s_issues_gives_an_issue_the_real_feed_does_not_have():
    # The feed's newest issue is 2 December's, and the year's page also has 16 December's. Every
    # page here is the Gazette's own, but the index of December 16 (its shape, not its entries).
    pages = {
        FEED: REAL_FEED,
        YEAR_2026: REAL_YEAR,
        DEC_16: NOV,
        DEC_7_IN_THE_FEED: NOT_FOUND,
        DEC_7: REAL_REGULATION,
        DEC_2: REAL_INDEX,
    }
    http, asked = gazette(pages)
    sample = read(date(2026, 11, 25), date(2026, 12, 21), http)
    # The extra edition and the issue of December 2 aren't asked for twice, and the year's
    # consolidated indexes aren't issues. The regulation of December 7 is asked for at the
    # year's page's address, not at the one the feed misspells (sor-dor242).
    assert asked == [FEED, YEAR_2026, DEC_16, DEC_7, DEC_2]
    assert (len(sample.instruments), sample.complete, sample.gaps) == (23, True, ())
    assert [(i.id, i.registered) for i in sample.instruments[:3]] == [
        ("SOR/2026-230", date(2026, 12, 16)),
        ("SOR/2026-231", date(2026, 12, 16)),
        ("SOR/2026-242", date(2026, 12, 7)),
    ]


def test_the_real_page_of_the_year_s_issues_alone_gives_each_edition_of_the_window():
    # A feed that has none of them: the year's page links each by its own address.
    http, asked = gazette({FEED: feed_of(NOV_4), YEAR_2026: REAL_YEAR})
    read(date(2026, 11, 25), date(2026, 12, 21), http)
    assert asked == [FEED, YEAR_2026, DEC_16, DEC_7, DEC_2]


def test_an_edition_whose_folder_the_feed_and_the_year_s_page_spell_apart_is_read_once():
    # The feed has written an extra edition's folder 2025-03-15x2; the site's pages write
    # 2025-03-15-x2.
    in_the_feed = P2 + "2026/2026-12-07x2/html/sor-dor242-eng.html"
    pages = {FEED: feed_of(in_the_feed, NOV_4), YEAR_2026: year_of(DEC_7), DEC_7: REAL_REGULATION}
    http, asked = gazette(pages)
    sample = read(date(2026, 12, 1), TODAY, http)
    assert asked == [FEED, YEAR_2026, DEC_7]
    assert ([i.id for i in sample.instruments], sample.gaps) == (["SOR/2026-242"], ())


@pytest.mark.parametrize("answer", [404, NOT_FOUND])
def test_a_year_s_page_that_is_not_there_is_a_gap_once_the_feed_lists_an_issue_of_that_year(
    answer,
):
    sample = read(SINCE, TODAY, gazette({**PAGES, YEAR_2026: answer})[0])
    assert len(sample.instruments) == 24  # the feed's issues are still read
    why = "404" if answer == 404 else "the site's not-found page"
    assert sample.gaps == (f"the page of 2026's issues isn't at {YEAR_2026} ({why})",)


def test_a_new_year_with_no_issue_yet_has_no_page_and_that_is_no_gap():
    # 2027's page wasn't there on 21 December 2026.
    year_2027 = P2 + "2027/index-eng.html"
    http, asked = gazette({FEED: feed_of(DEC_2, NOV_4), DEC_2: REAL_INDEX})
    sample = read(date(2026, 12, 1), date(2027, 1, 5), http)
    assert asked == [FEED, YEAR_2026, year_2027, DEC_2]
    assert (len(sample.instruments), sample.complete, sample.gaps) == (20, True, ())


def test_a_year_s_page_that_lists_no_edition_is_a_gap():
    sample = read(SINCE, TODAY, gazette({**PAGES, YEAR_2026: "<p>This page has moved.</p>"})[0])
    assert len(sample.instruments) == 24
    assert sample.gaps == ("the page of 2026's issues lists no edition this reader can find",)


def test_only_this_year_s_page_and_last_year_s_are_read():
    http, asked = gazette()
    read(date(2020, 1, 1), TODAY, http)
    assert [a for a in asked if YEAR_PAGE.fullmatch(a)] == [P2 + "2025/index-eng.html", YEAR_2026]


def test_a_page_name_the_feed_misspells_is_asked_for_as_written_first():
    # December 2024: the feed links sor-dors236-eng..html.
    written = P2 + "2024/2024-12-02-x2/html/sor-dors236-eng..html"
    page = regulation_page("Order Amending the Import Control List: SOR/2024-236")
    http, asked = gazette({FEED: REAL_FEED, written: page})
    sample = read(date(2024, 12, 1), date(2024, 12, 3), http)
    assert asked == [FEED, P2 + "2024/index-eng.html", written]
    assert [(i.id, i.name) for i in sample.instruments] == [
        ("SOR/2024-236", "Order Amending the Import Control List")
    ]


def test_reads_the_feed_then_each_edition_in_the_window():
    http, asked = gazette()
    sample = read(SINCE, TODAY, http)
    # The issue of November 4 is before the window: its index isn't asked for.
    assert asked == [FEED, YEAR_2026, DEC_2, NOV_20_SI_99, NOV_20_SOR_232, NOV_18]
    assert (len(sample.instruments), sample.complete, sample.gaps) == (24, True, ())
    assert [(i.id, i.name, i.registered) for i in sample.instruments[-4:]] == [
        ("SI/2026-99", "Proclamation Summoning Parliament to Meet", date(2026, 11, 20)),
        ("SOR/2026-232", "Canned Fruit Surtax Order", date(2026, 11, 20)),
        (
            "SOR/2026-230",
            "Regulations Amending the Food and Drug Regulations",
            date(2026, 11, 18),
        ),
        ("SOR/2026-231", "Order Amending the Import Control List", date(2026, 11, 18)),
    ]


def test_names_nonews_to_the_gazette():
    assert canada_gazette.http_client(1).headers["User-Agent"] == USER_AGENT


def test_each_rule_matches_its_kind_of_title_and_leaves_the_rest():
    sample = one_issue(REAL_INDEX)
    counts = {rule: len(sample.matching(rule)) for rule in ROUTINE}
    assert {rule: n for rule, n in counts.items() if n} == {
        "Domestic Substances List orders": 2,
        "quota regulations": 2,
        "exemption orders": 1,
        "import permits and control lists": 2,
        "Weights and Measures schedule orders": 1,
        "agencies' by-laws": 1,
    }
    # Coming-into-force orders were candidates, and are left to the classifier (#289).
    assert [i.id for i in sample.unmatched] == [
        "SOR/2026-238",
        "SOR/2026-239",
        "SOR/2026-241",
        "SOR/2026-251",
        "SOR/2026-250",
        "SOR/2026-253",
        "SOR/2026-249",
        "SI/2026-75",
        "SI/2026-76",
        "SI/2026-74",
        "SOR/2026-243",
    ]


@pytest.mark.parametrize(
    ("name", "rules"),
    [
        (
            "Order 2026-87-12-01 Amending the Domestic Substances List",
            ["Domestic Substances List orders"],
        ),
        (
            "Order Amending Schedule II to the Weights and Measures Act",
            ["Weights and Measures schedule orders"],
        ),
        ("Weights and Measures Regulations", []),
        # The day a law takes effect can be news, though the Act was covered.
        ("Order Fixing the Day on Which That Act Comes into Force", []),
        ("Exemption Order for Certain Licences (Firearms)", ["exemption orders"]),
        ("Regulations Amending the Firearms Licences Regulations", []),
        # Real titles from here, from the regulations published in the 90 days to 21 December
        # 2026. Each rule has one it matches; a title a rule must leave to the classifier says
        # why.
        (
            "Order Transferring from the Minister of Transport to the Minister of Infrastructure "
            "and Communities the Powers, Duties and Functions Under the Northumberland Strait "
            "Crossing Act",
            ["ministers' and departments' duties"],
        ),
        (
            "Order Acknowledging Receipt of the Assessment Done Under Subsection 23(1) of the "
            "Species at Risk Act (Striped Bass)",
            ["species assessments received"],
        ),
        # The decision itself.
        ("List of Wildlife Species at Risk (Decision Not to Add the Striped Bass) Order", []),
        (
            "Order Amending the Indian Bands Council Elections Order (Nazko First Nation)",
            ["band council elections"],
        ),
        (
            "Order Amending the Canadian Chicken Marketing Levies Order",
            ["marketing agencies' licensing and levies"],
        ),
        (
            "By-law Amending the Canada Deposit Insurance Corporation Deposit Insurance "
            "Information By-law",
            ["agencies' by-laws"],
        ),
        ("Malek Batal Remission Order", ["a named person's remission order"]),
        # Made up, in the shape of real ones: two words, and not a person's name.
        ("Disability Benefits Remission Order", []),
        ("Certain Goods Remission Order", []),
        ("Ukraine Goods Remission Order", []),
        ("honda canada Remission Order", []),  # not capitalised as a name is
        # Remission for many people.
        ("Remission Order in Respect of Canadian Dental Care Plan Eligibility Issues", []),
        ("Proclamation Designating “Fire Prevention Week”", ["proclaimed days and weeks"]),
        (
            "Second International Conference on Returning Ukrainian Children, Detained Civilians, "
            "and Prisoners of War Privileges and Immunities Order",
            ["conference privileges and immunities"],
        ),
        (
            "Order Authorizing the Issue, Specifying the Characteristics and Determining the "
            "Design of Two Circulation Coins (New Composition)",
            ["circulation coins"],
        ),
        (
            "Order Amending Part 2 of the Schedule to the Royal Canadian Mint Act, 2026",
            ["circulation coins"],
        ),
        # Made up: naming the Mint Act doesn't make a title a coin order.
        (
            "Order Fixing the Day on Which Certain Provisions of An Act to amend the Royal "
            "Canadian Mint Act Come into Force",
            [],
        ),
        ("Regulations Amending the Royal Canadian Mint Act Regulations", []),
    ],
)
def test_rules_matching(name, rules):
    assert rules_matching(name, ROUTINE) == rules


@pytest.mark.parametrize(
    ("in_the_index", "title"),
    [
        (
            "Employment Equity Regulations &mdash; Regulations Amending the",
            "Regulations Amending the Employment Equity Regulations",
        ),
        (
            "Species at Risk Act&nbsp;&ndash;&nbsp;Order Amending Schedule 1 to the",
            "Order Amending Schedule 1 to the Species at Risk Act",
        ),
        (
            "Certain Goods Remission Order &mdash; Remission Order in Respect of",
            "Remission Order in Respect of Certain Goods Remission Order",
        ),
        (
            "General Import Permit No. 100 &mdash; Eligible Agriculture Goods &mdash; "
            "Order Amending",
            "Order Amending General Import Permit No. 100 \u2014 Eligible Agriculture Goods",
        ),
        # A title with a dash of its own, whose last part leads nowhere, is left as it is.
        (
            "General Import Permit No. 100 &mdash; Eligible Agriculture Goods",
            "General Import Permit No. 100 \u2014 Eligible Agriculture Goods",
        ),
        ("Canned Vegetables Surtax Order", "Canned Vegetables Surtax Order"),
    ],
)
def test_a_title_in_the_index_s_order_is_put_back_in_the_order_it_is_read_in(in_the_index, title):
    page = listed(("sor-dors246-eng.html", "SOR/2026-246", in_the_index, "Customs Tariff"))
    assert [i.name for i in one_issue(page).instruments] == [title]


def test_a_link_with_no_line_break_is_all_title():
    page = """<ul><li>
      <a href="/rp-pr/p2/2026/2026-12-02/html/sor-dors246-eng.html#rias">Regulations Amending
        the Firearms <em>Licences</em> Regulations</a><br> SOR/2026-246 <br/> 20/11/26</li>
      <li><a href="si-tr101-eng.html">SI/2026-101: Order Fixing a Day</a></li></ul>"""
    assert [(i.id, i.name) for i in one_issue(page).instruments] == [
        ("SOR/2026-246", "Regulations Amending the Firearms Licences Regulations"),
        ("SI/2026-101", "Order Fixing a Day"),
    ]


def test_end_tags_a_page_may_leave_out_are_allowed_for():
    page = """<ul>
      <li><a href="sor-dors246-eng.html">Firearms Licences Regulations<br>Firearms Act</a>
        <br>SOR/2026-246
      <li><a href="sor-dors247-eng.html">Marine Mammal Regulations<br>Fisheries Act</a>
        <br>SOR/2026-247
        <ul><li>a note <li>another</ul>
      <li><p><a href="sor-dors248-eng.html">Surtax Order</a> <p>SOR/2026-248
    </ul>"""
    assert [(i.id, i.name) for i in one_issue(page).instruments] == [
        ("SOR/2026-246", "Firearms Licences Regulations"),
        ("SOR/2026-247", "Marine Mammal Regulations"),
        ("SOR/2026-248", "Surtax Order"),
    ]


def test_a_regulation_linked_twice_is_counted_once():
    page = """<ul><li><a href="sor-dors246-eng.html">SOR/2026-246</a> \u2014
      <a href="sor-dors246-eng.html">Firearms Licences Regulations</a></li></ul>"""
    assert [(i.id, i.name) for i in one_issue(page).instruments] == [
        ("SOR/2026-246", "Firearms Licences Regulations")
    ]


def test_a_regulation_a_later_issue_lists_again_keeps_the_day_it_was_first_published():
    # The issue of 16 December 2026 lists SOR/2026-242 again, which the extra edition of
    # 7 December published.
    dec_16 = listed(
        (
            "sor-dors242-eng.html",
            "SOR/2026-242",
            "Marine mammal Regulations&nbsp;&mdash;&nbsp;Regulations Amending the",
            "Fisheries Act",
        ),
        ("sor-dors254-eng.html", "SOR/2026-254", "Retail Payment Activities Regulations", ""),
    )
    pages = {FEED: feed_of(DEC_16, DEC_7, NOV_4), DEC_16: dec_16, DEC_7: REAL_REGULATION}
    sample = read(date(2026, 12, 1), date(2026, 12, 21), gazette(pages)[0])
    assert [(i.id, i.registered) for i in sample.instruments] == [
        ("SOR/2026-254", date(2026, 12, 16)),
        ("SOR/2026-242", date(2026, 12, 7)),
    ]
    assert sample.instruments[1].name.startswith("Regulations Amending the Marine Mammal ")
    # A window that starts after the extra edition counts it in neither: it was published before.
    later = read(date(2026, 12, 10), date(2026, 12, 21), gazette(pages)[0])
    assert [(i.id, i.registered) for i in later.instruments] == [
        ("SOR/2026-254", date(2026, 12, 16))
    ]
    # A number a regular issue lists long after an extra edition published it is another one.
    long_after = {
        **pages,
        FEED: feed_of(DEC_16, P2 + "2025/2025-12-07-x2/html/sor-dors242-eng.html"),
    }
    assert (
        len(read(date(2026, 12, 10), date(2026, 12, 21), gazette(long_after)[0]).instruments) == 2
    )


SURTAX_REMISSION = (
    "sor-dors154-eng.html",
    "SOR/2026-154",
    "United States Surtax Remission Order (2025)&nbsp;&mdash;&nbsp;Order Amending the",
    "Customs Tariff",
)


def test_an_erratum_is_not_a_regulation_nor_a_gap():
    # The index of 23 September 2026 lists SOR/2026-154, of June, as an erratum.
    page = listed(
        ("sor-dors187-eng.html", "SOR/2026-187", "Certain Goods Surtax Order", "Customs Tariff"),
        ("sor-dors188-eng.html", "SOR/2026-188", "Erratum Notices Order", "Customs Tariff", "new"),
        (*SURTAX_REMISSION, "erratum"),
    )
    sample = one_issue(page)
    assert [(i.id, i.name) for i in sample.instruments] == [
        ("SOR/2026-187", "Certain Goods Surtax Order"),
        ("SOR/2026-188", "Erratum Notices Order"),
    ]
    assert (sample.complete, sample.gaps) == (True, ())


def test_an_erratum_is_read_where_the_real_index_page_has_its_comment():
    # No page with an erratum is saved: this is the saved one, with its "new" changed to it.
    page, changed = re.subn(
        rb"(SOR/2026-239 <br>\s+20/11/26 <br>\s+)new", rb"\1erratum", REAL_INDEX
    )
    assert changed == 1
    before, after = one_issue(REAL_INDEX), one_issue(page)
    assert after.complete
    assert after.instruments == [i for i in before.instruments if i.id != "SOR/2026-239"]
    assert len(after.instruments) == len(before.instruments) - 1


def test_a_regulation_a_later_issue_corrects_keeps_the_day_it_was_first_published():
    other = ("sor-dors231-eng.html", "SOR/2026-231", "Import Control List", "Customs Tariff")
    pages = {
        FEED: feed_of(DEC_2, NOV_18, NOV_4),
        DEC_2: listed(other, (*SURTAX_REMISSION, "erratum")),
        NOV_18: listed(SURTAX_REMISSION),
    }
    sample = read(SINCE, TODAY, gazette(pages)[0])
    assert [(i.id, i.registered) for i in sample.instruments] == [
        ("SOR/2026-231", date(2026, 12, 2)),
        ("SOR/2026-154", date(2026, 11, 18)),
    ]


def test_a_number_with_no_year_is_the_same_regulation_only_within_its_issue():
    # Two issues each link a page 246 by its title alone: nothing says they're one regulation.
    by_title = '<p><a href="sor-dors246-eng.html">{}</a></p>'
    pages = {
        **PAGES,
        DEC_2: by_title.format("Regulations Amending the Firearms Licences Regulations"),
        NOV_18: by_title.format("Regulations Amending the Food and Drug Regulations"),
    }
    sample = read(SINCE, TODAY, gazette(pages)[0])
    assert [(i.id, i.name) for i in sample.instruments] == [
        ("SOR 246", "Regulations Amending the Firearms Licences Regulations"),
        ("SI/2026-99", "Proclamation Summoning Parliament to Meet"),
        ("SOR/2026-232", "Canned Fruit Surtax Order"),
        ("SOR 246", "Regulations Amending the Food and Drug Regulations"),
    ]


def test_the_year_in_a_number_comes_from_the_page_not_the_issue():
    page = listed(
        ("sor-dors290-eng.html", "SOR/2025-290", "Last Year's Regulations", "Fisheries Act")
    )
    assert one_issue(page).instruments[0].id == "SOR/2025-290"


def test_an_entry_with_no_title_is_a_gap_not_a_regulation():
    # The first link is its number alone. The words beside a link aren't taken for its title:
    # on the Gazette's page they are the number, the date and a comment.
    page = """<ul><li><a href="sor-dors246-eng.html">SOR/2026-246</a>
        <br> Firearms Licences Regulations</li>
      <li><a href="sor-dors247-eng.html">Marine Mammal Regulations<br>Fisheries Act</a>
        <br> SOR/2026-247</li></ul>"""
    sample = one_issue(page)
    assert [i.id for i in sample.instruments] == ["SOR/2026-247"]
    assert sample.complete is False
    assert sample.gaps == (
        "1 of the 2 regulations in the issue of 2026-12-02 have no title this reader can find",
    )


def test_an_index_page_with_no_regulation_it_can_find_is_a_gap():
    sample = one_issue("<html><body><p>The layout changed.</p></body></html>")
    assert (sample.instruments, sample.complete) == ([], False)
    assert sample.gaps == ("the issue of 2026-12-02 lists no regulation this reader can find",)
    assert format_sample(sample).splitlines() == [
        (
            "No regulations published in Canada Gazette Part II since 2026-12-01, "
            "by its feed of issues."
        ),
        "! Not the whole window: the issue of 2026-12-02 lists no regulation this reader can find.",
    ]


def test_a_feed_that_does_not_reach_back_to_the_window_is_a_gap():
    sample = read(date(2026, 9, 1), TODAY, gazette({**PAGES, NOV_4: NOV})[0])
    assert sample.complete is False
    assert sample.gaps == (
        "the oldest issue found is 2026-11-04, so anything published before it isn't counted",
    )
    # A feed whose oldest issue is the window's first day does reach back.
    assert read(date(2026, 11, 4), TODAY, gazette({**PAGES, NOV_4: NOV})[0]).complete


def test_an_issue_the_feed_links_by_its_pdf_is_still_read():
    feed = feed_of(P2 + "2026/2026-12-02/pdf/g2-16025.pdf")
    http, asked = gazette({FEED: feed, DEC_2: REAL_INDEX})
    assert len(read(date(2026, 12, 1), TODAY, http).instruments) == 20
    assert asked == [FEED, YEAR_2026, DEC_2]


def test_an_extra_edition_the_feed_links_by_another_page_is_read_at_that_page():
    # In 2021 the feed linked an extra edition's own page, extra5-eng.html.
    theirs = P2 + "2026/2026-12-07-x5/html/extra5-eng.html"
    http, asked = gazette({FEED: feed_of(theirs), theirs: NOV})
    assert len(read(date(2026, 12, 1), TODAY, http).instruments) == 2
    assert asked == [FEED, YEAR_2026, theirs]


def test_a_regulation_the_feed_links_somewhere_else_is_asked_for_at_the_gazette():
    elsewhere = "https://example.org/rp-pr/p2/2026/2026-11-20-x4/html/si-tr99-eng.html"
    http, asked = gazette({**PAGES, FEED: feed_of(elsewhere, NOV_4)})
    assert [i.id for i in read(SINCE, TODAY, http).instruments] == ["SI/2026-99"]
    assert asked == [FEED, YEAR_2026, NOV_20_SI_99]


def test_a_consolidated_index_is_not_an_issue():
    feed = feed_of(P2 + "2026/2026-12-05-c4/index-eng.html", DEC_2, NOV_4)
    http, asked = gazette({FEED: feed, DEC_2: REAL_INDEX})
    assert read(date(2026, 12, 1), TODAY, http).complete
    assert asked == [FEED, YEAR_2026, DEC_2]


def test_an_item_dated_in_the_window_that_fits_no_edition_is_a_gap():
    # February 2022: the feed linked an extra edition by the year's page alone.
    sample = read(date(2022, 2, 10), date(2022, 2, 20), gazette({FEED: REAL_FEED})[0])
    assert sample.gaps[0] == (
        "1 of the feed's items dated in the window link no issue this reader can place"
    )


def test_it_reads_no_more_than_max_issues(monkeypatch):
    monkeypatch.setattr(canada_gazette, "MAX_ISSUES", 2)
    http, asked = gazette()
    sample = read(SINCE, TODAY, http)
    assert asked == [FEED, YEAR_2026, DEC_2, NOV_20_SI_99, NOV_20_SOR_232]
    assert sample.gaps == ("only the newest 2 of 3 issues were read",)


@pytest.mark.parametrize(
    "feed",
    [
        "",
        "<html>maintenance</html>",
        "<rss version='2.0'><channel><title>Part II</title></channel></rss>",
        feed_of("https://gazette.gc.ca/rp-pr/p1/2026/2026-12-05/html/index-eng.html"),
        feed_of(P2 + "2026/2026-13-45/html/index-eng.html"),
        feed_of(P2 + "2026/2026-09-30-c3/index-eng.html"),
    ],
)
def test_an_answer_that_is_not_the_feed_of_issues_is_an_error(feed):
    with pytest.raises(UnexpectedAnswerError, match="no feed of Canada Gazette Part II"):
        read(SINCE, TODAY, gazette({FEED: feed})[0])


def test_the_index_page_is_read_at_the_address_the_feed_gives_for_it():
    theirs = "https://www.gazette.gc.ca/rp-pr/p2/2026/2026-12-02/html/index-eng.html"
    http, asked = gazette({FEED: feed_of(theirs), theirs: REAL_INDEX})
    assert len(read(date(2026, 12, 1), TODAY, http).instruments) == 20
    assert asked == [FEED, YEAR_2026, theirs]


def test_an_issue_with_no_index_page_where_it_looks_is_a_gap_and_the_rest_is_read():
    sample = read(SINCE, TODAY, gazette({**PAGES, NOV_18: 404})[0])
    assert len(sample.instruments) == 22  # December 2's 20 and November 20's 2
    assert not sample.complete
    assert sample.gaps == (f"the issue of 2026-11-18 has no index page at {NOV_18} (404)",)
    assert (
        f"! Not the whole window: the issue of 2026-11-18 has no index page at {NOV_18} (404)."
        in (format_sample(sample))
    )


def test_the_site_s_not_found_page_is_no_index_page_whatever_status_it_comes_with():
    sample = read(SINCE, TODAY, gazette({**PAGES, NOV_18: NOT_FOUND})[0])
    assert len(sample.instruments) == 22
    assert sample.gaps == (
        f"the issue of 2026-11-18 has no index page at {NOV_18} (the site's not-found page)",
    )


def test_a_regulation_of_an_extra_edition_whose_page_is_not_there_is_a_gap():
    feed = feed_of(DEC_7_IN_THE_FEED, NOV_20_SI_99, NOV_20_SOR_232, NOV_4)
    http, asked = gazette(
        {FEED: feed, DEC_7_IN_THE_FEED: NOT_FOUND, NOV_20_SOR_232: PAGES[NOV_20_SOR_232]}
    )
    sample = read(SINCE, TODAY, http)
    # The misspelt page is asked for by its usual name too. A page with its usual name isn't
    # asked for twice.
    assert asked == [FEED, YEAR_2026, DEC_7_IN_THE_FEED, DEC_7, NOV_20_SI_99, NOV_20_SOR_232]
    assert [i.id for i in sample.instruments] == ["SOR/2026-232"]
    assert sample.gaps == (
        "the extra issue of 2026-12-07-x2 publishes SOR 242, and its page isn't at "
        f"{DEC_7_IN_THE_FEED} (404)",
        "the extra issue of 2026-11-20-x4 publishes SI 99, and its page isn't at "
        f"{NOV_20_SI_99} (404)",
    )


@pytest.mark.parametrize(
    "heading",
    [
        "Proclamation Summoning Parliament to Meet",  # no number: it may not be the title
        "Canada Gazette, Part II, Volume 160, Extra Number 4",
        "SI/2026-99",
        "Another Proclamation: SI/2026-98",
    ],
)
def test_a_regulation_page_whose_heading_is_not_its_title_and_number_is_a_gap(heading):
    sample = read(SINCE, TODAY, gazette({**PAGES, NOV_20_SI_99: regulation_page(heading)})[0])
    assert len(sample.instruments) == 23
    assert sample.gaps == (
        "the extra issue of 2026-11-20-x4 publishes SI 99, and its page's heading doesn't "
        "give its title and number",
    )


def test_a_regulation_page_s_title_is_read_from_the_heading_that_has_its_number():
    page = """<h1>Canada Gazette</h1>
      <h1 id="wb-cont">Proclamation Summoning<br>Parliament to <em>Meet</em>: SI/2026-99</h1>"""
    sample = read(SINCE, TODAY, gazette({**PAGES, NOV_20_SI_99: page})[0])
    assert sample.complete
    assert ("SI/2026-99", "Proclamation Summoning Parliament to Meet") in [
        (i.id, i.name) for i in sample.instruments
    ]


WWW = "https://www.gazette.gc.ca/"
MOVED = {
    FEED: WWW + "rss/p2-eng.xml",
    WWW + "rss/p2-eng.xml": feed_of(DEC_2, NOV_4),
    DEC_2: WWW + "rp-pr/p2/2026/2026-12-02/html/index-eng.html",
    WWW + "rp-pr/p2/2026/2026-12-02/html/index-eng.html": REAL_INDEX,
}


def test_the_reader_asks_for_a_client_that_follows_redirects(monkeypatch):
    asked_for = {}

    def client(_timeout, **how):
        asked_for.update(how)
        return gazette()[0]

    monkeypatch.setattr(canada_gazette, "http_client", client)
    read(SINCE, TODAY)
    assert asked_for == {"follow_redirects": True}


def test_a_feed_and_an_index_page_that_have_moved_are_followed():
    http, asked = gazette(MOVED)
    sample = read(date(2026, 12, 1), TODAY, http)
    assert len(sample.instruments) == 20
    assert sample.complete
    assert asked == [FEED, MOVED[FEED], YEAR_2026, DEC_2, MOVED[DEC_2]]


def test_a_redirect_nobody_followed_costs_that_issue_not_the_run():
    pages = {**PAGES, NOV_18: "https://www.gazette.gc.ca/somewhere-else.html"}
    sample = read(SINCE, TODAY, gazette(pages, follow_redirects=False)[0])
    assert len(sample.instruments) == 22
    assert sample.gaps == (f"the issue of 2026-11-18 has no index page at {NOV_18} (301)",)


@pytest.mark.parametrize(
    "pages",
    [
        {FEED: 503},
        {FEED: 404},
        {**PAGES, YEAR_2026: 503},
        {**PAGES, NOV_18: 503},
        {**PAGES, NOV_20_SI_99: 503},
    ],
)
def test_a_failing_gazette_is_an_error(pages):
    with pytest.raises(httpx.HTTPStatusError):
        read(SINCE, TODAY, gazette(pages)[0])


def test_the_report_counts_each_rule_and_lists_what_is_left():
    text = format_sample(read(SINCE, TODAY, gazette()[0]))
    assert text.splitlines()[0] == (
        "Canada's regulations published in Canada Gazette Part II since 2026-11-10 (30 days): "
        "24, about 0.8 a day"
    )
    assert "  import permits and control lists              3" in text
    assert "  any of them                                  10  (42%)" in text
    assert "  none: left for the classifier                14  (about 0.5 a day)" in text
    assert "Matched by no rule (14), newest first:" in text
    assert (
        "  2026-12-02  Certain Canned Vegetable Goods Surtax Refund Order  [SOR/2026-239]" in text
    )
    assert "  2026-11-20  Proclamation Summoning Parliament to Meet  [SI/2026-99]" in text
    assert "Domestic Substances List" not in text.split("Matched by no rule")[1]
    assert "Customs Tariff" not in text
    assert "Not the whole window" not in text


def test_the_report_says_what_is_missing_and_can_list_what_each_rule_matches():
    sample = read(date(2026, 9, 1), TODAY, gazette({**PAGES, NOV_4: "<p>Nothing.</p>"})[0])
    text = format_sample(sample, matched=True)
    assert (
        "! Not the whole window: the oldest issue found is 2026-11-04, so anything published "
        "before it isn't counted.\n"
        "! Not the whole window: the issue of 2026-11-04 lists no regulation this reader "
        "can find." in text
    )
    assert "Try fewer days" not in text
    assert "Matched by import permits and control lists (3):" in text
    assert "  2026-11-18  Order Amending the Import Control List  [SOR/2026-231]" in text
    assert "Matched by no rule" not in text


def test_the_command_reads_the_gazette_and_no_database(tmp_path, monkeypatch, capsys):
    http, asked = gazette({**PAGES, NOV_4: NOV})
    monkeypatch.setattr(canada_gazette, "http_client", lambda _timeout, **_: http)
    db = tmp_path / "none.db"
    argv = ["nonews", "--db", str(db), "regulation-titles", "--country", "ca", "--days", "36500"]
    monkeypatch.setattr(sys, "argv", argv)
    cli.main()
    out = capsys.readouterr().out
    assert out.startswith("Canada's regulations published in Canada Gazette Part II since ")
    assert "(36500 days): 24" in out
    assert "! Not the whole window: the oldest issue found is 2026-11-04" in out
    assert asked[0] == FEED
    assert not db.exists()


def test_the_command_says_when_the_gazette_cannot_be_read(tmp_path, monkeypatch, capsys):
    http, _ = gazette({FEED: "<html>maintenance</html>"})
    monkeypatch.setattr(canada_gazette, "http_client", lambda _timeout, **_: http)
    argv = ["nonews", "--db", str(tmp_path / "x.db"), "regulation-titles", "--country", "ca"]
    monkeypatch.setattr(sys, "argv", argv)
    with pytest.raises(SystemExit):
        cli.main()
    assert "the Canada Gazette couldn't be read" in capsys.readouterr().err


def test_the_command_refuses_a_country_it_has_no_reader_for(tmp_path, monkeypatch, capsys):
    argv = ["nonews", "--db", str(tmp_path / "x.db"), "regulation-titles", "--country", "ie"]
    monkeypatch.setattr(sys, "argv", argv)
    with pytest.raises(SystemExit):
        cli.main()
    assert "invalid choice: 'ie'" in capsys.readouterr().err
