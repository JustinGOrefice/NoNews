"""`nonews regulation-titles --country ca`: a sample of Canada's regulation titles (#289).

The Gazette's answers here are made up: gazette.gc.ca couldn't be reached from where this was
written. #222's source check reported the feed (one item per issue) and where an issue's index
page is. Nobody recorded the index page's markup, so the reader is tested against several
layouts, and against pages it can't read, which must show in the report."""

import sys
from datetime import date
from pathlib import Path

import httpx
import pytest

from nonews import canada_gazette, cli
from nonews.canada_gazette import CANDIDATES, FEED, read
from nonews.fetch import USER_AGENT
from nonews.national_laws import UnexpectedAnswerError
from nonews.regulation_titles import format_sample, rules_matching

FIXTURE = Path(__file__).parent / "fixtures" / "national_laws"
FEED_MADE_UP = (FIXTURE / "gazette_gc_ca_p2_feed_made_up.xml").read_text()
INDEX_MADE_UP = (FIXTURE / "gazette_gc_ca_p2_index_made_up.html").read_text()
SINCE, TODAY = date(2026, 11, 10), date(2026, 12, 10)
DEC_2 = "https://gazette.gc.ca/rp-pr/p2/2026/2026-12-02/html/index-eng.html"
NOV_20 = "https://gazette.gc.ca/rp-pr/p2/2026/2026-11-20-x4/html/index-eng.html"
NOV_18 = "https://gazette.gc.ca/rp-pr/p2/2026/2026-11-18/html/index-eng.html"
NOV_4 = "https://gazette.gc.ca/rp-pr/p2/2026/2026-11-04/html/index-eng.html"


def listed(*entries):
    """An index page that lists (file, number, title) entries the way the fixture does."""
    items = "".join(f'<li><a href="{f}">{n}</a> — {t}</li>' for f, n, t in entries)
    return f"<html><body><ul>{items}</ul></body></html>"


EXTRA = listed(("si-tr99-eng.html", "SI/2026-99", "Proclamation Summoning Parliament to Meet"))
NOV = listed(
    ("sor-dors230-eng.html", "SOR/2026-230", "Regulations Amending the Food and Drug Regulations"),
    ("sor-dors231-eng.html", "SOR/2026-231", "Order Amending the Import Control List"),
)
PAGES = {FEED: FEED_MADE_UP, DEC_2: INDEX_MADE_UP, NOV_20: EXTRA, NOV_18: NOV}


def gazette(pages=PAGES, *, follow_redirects=True):
    """A client whose Gazette holds `pages` (an address to a page, to a status, or to the
    address it has moved to), and the addresses it was asked for."""
    asked = []

    def handler(request):
        asked.append(str(request.url))
        page = pages.get(str(request.url), 404)
        if isinstance(page, int):
            return httpx.Response(page)
        if page.startswith("https://"):
            return httpx.Response(301, headers={"Location": page})
        return httpx.Response(200, text=page)

    http = httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=follow_redirects)
    return http, asked


def one_issue(page):
    """The sample from a Gazette whose issue of December 2 has this index page."""
    return read(date(2026, 12, 1), TODAY, gazette({FEED: FEED_MADE_UP, DEC_2: page})[0])


def test_reads_the_feed_then_the_index_of_each_issue_in_the_window():
    http, asked = gazette()
    sample = read(SINCE, TODAY, http)
    # The issue of November 4 is before the window: its index isn't asked for.
    assert asked == [FEED, DEC_2, NOV_20, NOV_18]
    assert (len(sample.instruments), sample.complete, sample.gaps) == (18, True, ())
    first = sample.instruments[0]
    assert (
        first.name == "Regulations Amending the Employment Insurance Regulations (Seasonal Workers)"
    )
    assert (first.id, first.registered) == ("SOR/2026-241", date(2026, 12, 2))
    assert [(i.id, i.registered) for i in sample.instruments[-3:]] == [
        ("SI/2026-99", date(2026, 11, 20)),
        ("SOR/2026-230", date(2026, 11, 18)),
        ("SOR/2026-231", date(2026, 11, 18)),
    ]


def test_names_nonews_to_the_gazette():
    assert canada_gazette.http_client(1).headers["User-Agent"] == USER_AGENT


def test_each_candidate_rule_matches_its_kind_of_title_and_leaves_the_rest():
    sample = one_issue(INDEX_MADE_UP)
    assert {rule: len(sample.matching(rule)) for rule in CANDIDATES} == {
        "Domestic Substances List orders": 2,
        "quota regulations": 2,
        "exemption orders": 1,
        "import permits and control lists": 2,
        "Weights and Measures schedule orders": 1,
        "coming-into-force orders": 2,
    }
    assert [i.name for i in sample.unmatched] == [
        "Regulations Amending the Employment Insurance Regulations (Seasonal Workers)",
        "Regulations Amending the Firearms Licences Regulations",
        (
            "Regulations Amending the Marine Mammal Regulations "
            "(Southern Resident Killer Whale Approach Distance)"
        ),
        (
            "Regulations Amending the Motor Vehicle Restraint Systems and Booster Seats "
            "Safety Regulations"
        ),
        "Canned Vegetables Surtax Order",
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
        ("Order Fixing the Day on Which That Act Comes into Force", ["coming-into-force orders"]),
        ("Regulations Amending the Regulations That Come into Force on Royal Assent", []),
        ("Exemption Order for Certain Licences (Firearms)", ["exemption orders"]),
        ("Regulations Amending the Firearms Licences Regulations", []),
    ],
)
def test_rules_matching(name, rules):
    assert rules_matching(name, CANDIDATES) == rules


def test_the_title_is_read_from_a_table_row():
    page = """<table><tr><th>Number</th><th>Title</th></tr>
      <tr><td><a href="sor-dors246-eng.html">SOR/2026-246</a></td>
          <td><p>Regulations Amending the Firearms Licences Regulations</p></td></tr>
      <tr><td><a href="si-tr101-eng.html">SI/2026-101</a></td>
          <td>Order Fixing a Day</td></tr></table>"""
    assert [(i.id, i.name) for i in one_issue(page).instruments] == [
        ("SOR/2026-246", "Regulations Amending the Firearms Licences Regulations"),
        ("SI/2026-101", "Order Fixing a Day"),
    ]


def test_the_title_is_read_from_the_link_when_the_link_is_the_title():
    page = """<p>
      <a href="/rp-pr/p2/2026/2026-12-02/html/sor-dors246-eng.html#rias">Regulations Amending
        the Firearms <em>Licences</em> Regulations</a><br>
      <a href="si-tr101-eng.html">SI/2026-101: Order Fixing a Day</a></p>"""
    assert [(i.id, i.name) for i in one_issue(page).instruments] == [
        ("SOR 246", "Regulations Amending the Firearms Licences Regulations"),
        ("SI/2026-101", "Order Fixing a Day"),
    ]


def test_end_tags_a_page_may_leave_out_are_allowed_for():
    page = """<ul>
      <li><a href="sor-dors246-eng.html">SOR/2026-246</a> Firearms Licences Regulations
      <li><a href="sor-dors247-eng.html">SOR/2026-247</a> Marine Mammal Regulations
        <ul><li>a note <li>another</ul>
      <li><p><a href="sor-dors248-eng.html">SOR/2026-248</a> <p>Surtax Order
    </ul>"""
    assert [(i.id, i.name) for i in one_issue(page).instruments] == [
        ("SOR/2026-246", "Firearms Licences Regulations"),
        ("SOR/2026-247", "Marine Mammal Regulations a note another"),
        ("SOR/2026-248", "Surtax Order"),
    ]


def test_a_regulation_linked_twice_is_counted_once():
    page = """<ul><li><a href="sor-dors246-eng.html">SOR/2026-246</a> —
      <a href="sor-dors246-eng.html">Firearms Licences Regulations</a></li></ul>"""
    assert [(i.id, i.name) for i in one_issue(page).instruments] == [
        ("SOR/2026-246", "Firearms Licences Regulations")
    ]


def test_a_number_with_no_year_is_the_same_regulation_only_within_its_issue():
    # Two issues each link a page 246 by its title alone: nothing says they're one regulation.
    by_title = '<p><a href="sor-dors246-eng.html">{}</a></p>'
    pages = {
        FEED: FEED_MADE_UP,
        DEC_2: by_title.format("Regulations Amending the Firearms Licences Regulations"),
        NOV_20: EXTRA,
        NOV_18: by_title.format("Regulations Amending the Food and Drug Regulations"),
    }
    sample = read(SINCE, TODAY, gazette(pages)[0])
    assert [(i.id, i.name) for i in sample.instruments] == [
        ("SOR 246", "Regulations Amending the Firearms Licences Regulations"),
        ("SI/2026-99", "Proclamation Summoning Parliament to Meet"),
        ("SOR 246", "Regulations Amending the Food and Drug Regulations"),
    ]


def test_the_year_in_a_number_comes_from_the_page_not_the_issue():
    page = listed(("sor-dors290-eng.html", "SOR/2025-290", "Last Year's Regulations"))
    assert one_issue(page).instruments[0].id == "SOR/2025-290"


def test_an_entry_with_no_title_is_a_gap_not_a_regulation():
    page = """<dl><dt><a href="sor-dors246-eng.html">SOR/2026-246</a></dt>
      <dd>Firearms Licences Regulations</dd></dl>
      <ul><li><a href="sor-dors247-eng.html">SOR/2026-247</a> Marine Mammal Regulations</li></ul>"""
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
        "the feed's oldest issue is 2026-11-04, so anything published before it isn't counted",
    )
    # A feed whose oldest issue is the window's first day does reach back.
    assert read(date(2026, 11, 4), TODAY, gazette({**PAGES, NOV_4: NOV})[0]).complete


def test_an_issue_the_feed_links_by_its_pdf_is_still_read():
    feed = FEED_MADE_UP.replace("2026-12-02/html/index-eng.html", "2026-12-02/pdf/g2-16025.pdf")
    http, asked = gazette({**PAGES, FEED: feed})
    assert len(read(date(2026, 12, 1), TODAY, http).instruments) == 15
    assert asked == [FEED, DEC_2]


def test_it_reads_no_more_than_max_issues(monkeypatch):
    monkeypatch.setattr(canada_gazette, "MAX_ISSUES", 2)
    http, asked = gazette()
    sample = read(SINCE, TODAY, http)
    assert asked == [FEED, DEC_2, NOV_20]
    assert sample.gaps == ("only the newest 2 of 3 issues were read",)


@pytest.mark.parametrize(
    "feed",
    [
        "",
        "<html>maintenance</html>",
        "<rss version='2.0'><channel><title>Part II</title></channel></rss>",
        (
            "<rss version='2.0'><channel><item><title>An issue</title>"
            "<link>https://gazette.gc.ca/rp-pr/p1/2026/2026-12-05/html/index-eng.html</link>"
            "</item></channel></rss>"
        ),
        (
            "<rss version='2.0'><channel><item><title>An issue</title>"
            "<link>https://gazette.gc.ca/rp-pr/p2/2026/2026-13-45/html/index-eng.html</link>"
            "</item></channel></rss>"
        ),
    ],
)
def test_an_answer_that_is_not_the_feed_of_issues_is_an_error(feed):
    with pytest.raises(UnexpectedAnswerError, match="no feed of Canada Gazette Part II"):
        read(SINCE, TODAY, gazette({FEED: feed})[0])


def test_the_index_page_is_read_at_the_address_the_feed_gives_for_it():
    theirs = "https://www.gazette.gc.ca/rp-pr/p2/2026/2026-12-02/html/index-eng.html"
    feed = FEED_MADE_UP.replace(DEC_2, theirs)
    http, asked = gazette({FEED: feed, theirs: INDEX_MADE_UP})
    assert len(read(date(2026, 12, 1), TODAY, http).instruments) == 15
    assert asked == [FEED, theirs]


def test_an_issue_with_no_index_page_where_it_looks_is_a_gap_and_the_rest_is_read():
    # A wrong guess at one issue's address (an extra edition's folder, say) costs that issue.
    sample = read(SINCE, TODAY, gazette({**PAGES, NOV_20: 404})[0])
    assert len(sample.instruments) == 17  # December 2's 15 and November 18's 2
    assert not sample.complete
    assert sample.gaps == (f"the issue of 2026-11-20-x4 has no index page at {NOV_20} (404)",)
    assert (
        f"! Not the whole window: the issue of 2026-11-20-x4 has no index page at {NOV_20} (404)."
        in (format_sample(sample))
    )


WWW = "https://www.gazette.gc.ca/"
MOVED = {
    FEED: WWW + "rss/p2-eng.xml",
    WWW + "rss/p2-eng.xml": FEED_MADE_UP,
    DEC_2: WWW + "rp-pr/p2/2026/2026-12-02/html/index-eng.html",
    WWW + "rp-pr/p2/2026/2026-12-02/html/index-eng.html": INDEX_MADE_UP,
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
    assert len(sample.instruments) == 15
    assert sample.complete
    assert asked == [FEED, MOVED[FEED], DEC_2, MOVED[DEC_2]]


def test_a_redirect_nobody_followed_costs_that_issue_not_the_run():
    pages = {**PAGES, NOV_20: "https://www.gazette.gc.ca/somewhere-else.html"}
    sample = read(SINCE, TODAY, gazette(pages, follow_redirects=False)[0])
    assert len(sample.instruments) == 17
    assert sample.gaps == (f"the issue of 2026-11-20-x4 has no index page at {NOV_20} (301)",)


@pytest.mark.parametrize("pages", [{FEED: 503}, {FEED: 404}, {**PAGES, NOV_20: 503}])
def test_a_failing_gazette_is_an_error(pages):
    with pytest.raises(httpx.HTTPStatusError):
        read(SINCE, TODAY, gazette(pages)[0])


def test_the_report_counts_each_rule_and_lists_what_is_left():
    text = format_sample(read(SINCE, TODAY, gazette()[0]))
    assert text.splitlines()[0] == (
        "Canada's regulations published in Canada Gazette Part II since 2026-11-10 (30 days): "
        "18, about 0.6 a day"
    )
    assert "  import permits and control lists          3" in text
    assert "  any of them                              11  (61%)" in text
    assert "  none: left for the classifier             7  (about 0.2 a day)" in text
    assert "Matched by no rule (7), newest first:" in text
    assert "  2026-12-02  Canned Vegetables Surtax Order  [SOR/2026-253]" in text
    assert "  2026-11-20  Proclamation Summoning Parliament to Meet  [SI/2026-99]" in text
    assert "Domestic Substances List" not in text.split("Matched by no rule")[1]
    assert "Not the whole window" not in text


def test_the_report_says_what_is_missing_and_can_list_what_each_rule_matches():
    sample = read(date(2026, 9, 1), TODAY, gazette({**PAGES, NOV_4: "<p>Nothing.</p>"})[0])
    text = format_sample(sample, matched=True)
    assert (
        "! Not the whole window: the feed's oldest issue is 2026-11-04, so anything published "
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
    assert "(36500 days): 18" in out
    assert "! Not the whole window: the feed's oldest issue is 2026-11-04" in out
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
