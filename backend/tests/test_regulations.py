"""Other countries' new regulations as a source (regulations.py, #289): Canada's from the Canada
Gazette, Part II, and Australia's from the Federal Register of Legislation.

The regulation's page here is the Gazette's own, saved on 20 December 2026
(fixtures/recorded/gazette/). The other pages and the explanatory statements are trimmed from
the Gazette's and the register's real ones of 21 December 2026: some paragraphs taken out, and
the name and address of each note's contact made up. The Gazette's issues and the register's
titles are those of test_canada_gazette.py and test_regulation_titles.py."""

from datetime import UTC, date, datetime, timedelta

import httpx
import pytest

from nonews import backends, pipeline, regulations, yields
from nonews.act_texts import NotPublishedError, UnreadableTextError
from nonews.fetch import RawArticle, article_id
from nonews.regulations import (
    AUSTRALIA_STATEMENT,
    CUT_NOTE,
    GAP_S,
    Regulations,
    australian_explanation,
    canadian_explanation,
    routine_regulation,
)
from nonews.sources import REGULATION_SOURCES, SOURCES_BY_ID
from nonews.store import local_scopes
from tests import test_canada_gazette as gz
from tests.test_act_texts import epub
from tests.test_regulation_titles import MADE_UP, instruments, register
from tests.test_states import FakeScreen, law

CANADA = SOURCES_BY_ID["ca-gazette"]
AUSTRALIA = SOURCES_BY_ID["au-instruments"]
TODAY = date(2026, 12, 10)
NOW = datetime(2026, 12, 10, 12, tzinfo=UTC)
NO_GAP = {"gap_s": 0, "sleep": lambda _: None}


def site(pages):
    """A client whose site holds `pages` (an address to bytes, text or a status), sent as the
    Gazette sends them, and the addresses it was asked for."""
    asked = []

    def handler(request):
        asked.append(str(request.url))
        page = pages.get(str(request.url), 404)
        if isinstance(page, int):
            return httpx.Response(page)
        if isinstance(page, str):
            page = page.encode()
        return httpx.Response(
            200, content=page, headers={"Content-Type": "text/html; charset=UTF-8"}
        )

    return httpx.Client(transport=httpx.MockTransport(handler)), asked


def regulation(source, url, title="Regulations Amending the Marine Mammal Regulations", day=21):
    return RawArticle(
        article_id(url),
        source.id,
        url,
        title,
        f"Registered on 2026-12-{day:02}.",
        datetime(2026, 12, day, tzinfo=UTC),
    )


# Reading the lists


def test_canada_s_regulations_become_articles_at_their_pages_in_the_gazette():
    http, _ = gz.gazette()
    found = Regulations(http, **NO_GAP).enacted(CANADA, TODAY)
    assert len(found) == 24  # test_canada_gazette's sample, 30 days back
    # An extra edition's regulation is read at its page; an issue's, at its index's link.
    assert [(a.title, a.url, a.published_at) for a in found[-4:]] == [
        (
            "Proclamation Summoning Parliament to Meet",
            gz.NOV_20_SI_99,
            datetime(2026, 11, 20, tzinfo=UTC),
        ),
        ("Canned Fruit Surtax Order", gz.NOV_20_SOR_232, datetime(2026, 11, 20, tzinfo=UTC)),
        (
            "Regulations Amending the Food and Drug Regulations",
            gz.P2 + "2026/2026-11-18/html/sor-dors230-eng.html",
            datetime(2026, 11, 18, tzinfo=UTC),
        ),
        (
            "Order Amending the Import Control List",
            gz.P2 + "2026/2026-11-18/html/sor-dors231-eng.html",
            datetime(2026, 11, 18, tzinfo=UTC),
        ),
    ]
    # The real index page's links are relative: each is read from the page's own address.
    from_the_real_index = [a.url for a in found if "/2026-12-02/" in a.url]
    assert from_the_real_index
    assert all(u.startswith(gz.P2 + "2026/2026-12-02/html/") for u in from_the_real_index)
    assert len({a.url for a in found}) == len(found)
    assert all(a.id == article_id(a.url) and a.source_id == "ca-gazette" for a in found)
    assert found[-1].description == (
        "SOR/2026-231, published in the Canada Gazette, Part II, on 2026-11-18."
    )


def test_australia_s_instruments_become_articles_at_their_pages_on_the_register():
    http, requests = register(MADE_UP["value"])
    found = Regulations(http, **NO_GAP).enacted(AUSTRALIA, TODAY)
    assert requests[0].url.params["$filter"].endswith("ge 2026-11-10T00:00:00")  # 30 days
    assert len(found) == 14
    first = found[0]
    assert first.title == "Migration Amendment (Bridging Visa Reform) Regulations 2026"
    assert first.url == "https://www.legislation.gov.au/F2026L01530/asmade"
    assert first.published_at == datetime(2026, 12, 9, tzinfo=UTC)
    assert (first.id, first.source_id) == (article_id(first.url), "au-instruments")
    assert first.description == "Registered on 2026-12-09."  # not F2026L01530: a code to a reader


def test_an_instrument_registered_on_a_day_after_today_waits_for_a_later_read():
    tomorrow = {
        **MADE_UP["value"][0],
        "id": "F2026L01531",
        "asMadeRegisteredAt": "2026-12-11T08:00:00.0000000",  # 21:00 on the 10th, in UTC
    }
    http, _ = register([tomorrow, *MADE_UP["value"]])
    regs = Regulations(http, **NO_GAP)
    assert len(regs.enacted(AUSTRALIA, TODAY)) == 14
    http, _ = register([tomorrow, *MADE_UP["value"]])
    assert len(Regulations(http, **NO_GAP).enacted(AUSTRALIA, TODAY + timedelta(days=1))) == 15


def test_what_a_reader_knows_it_missed_is_logged(caplog):
    http, _ = gz.gazette({**gz.PAGES, gz.NOV_18: 404})
    found = Regulations(http, **NO_GAP).enacted(CANADA, TODAY)
    assert len(found) == 22  # the issue of November 18 is missing
    assert any(
        r.levelname == "WARNING" and r.getMessage().startswith("ca-gazette: the issue of")
        for r in caplog.records
    )
    caplog.clear()
    http, _ = register(instruments(150), ignores_skip=True)
    Regulations(http, **NO_GAP).enacted(AUSTRALIA, TODAY)
    assert [r.getMessage() for r in caplog.records if r.levelname == "WARNING"] == [
        "au-instruments: more regulations than one read; the newest kept"
    ]


# Canada: a regulation's own explanation, from its page in the Gazette

# Trimmed from SOR/2026-264's page: a note with no sections.
NOTE_ALONE = """<main><h1>By-laws Amending the By-laws of the College of Patent Agents and
Trademark Agents: SOR/2026-264</h1><p>The Council of the College makes the annexed By-laws.</p>
    <h2>EXPLANATORY NOTE</h2>
    <p>(<cite>This note is not part of the By-laws.</cite>)</p>
    <p>The College of Patent Agents and Trademark Agents (the College) has authority over all
    aspects of the patent agent and trademark agent professions in Canada.</p>
    <p>Pursuant to paragraphs&nbsp;75(1)(k) to (m) of the <cite>College of Patent Agents and
    Trademark Agents Act</cite> (the Act), the College proposes the <cite>By-laws Amending the
    By-laws of the College of Patent Agents and Trademark Agents</cite>, which will update fees
    set out in Schedule&nbsp;1.</p>
    <h3 id="contact">Contact</h3>
    <p>A. Person<br>
        Registrar<br>
        Email: <a href="mailto:someone@example.org">someone@example.org</a></p>
    <aside class="wb-fnote" role="note"><h2 id="fn">Footnotes</h2><p>S.C. 2018, c. 27</p></aside>
</main>"""

# Trimmed from SI/2026-83's page: a note in sections.
NOTE_IN_SECTIONS = """<main><h1>Order Acknowledging Receipt of the Assessments Done Pursuant
to Subsection 23(1) of the Act: SI/2026-83</h1>
    <h2>EXPLANATORY NOTE</h2>
    <p>(<cite>This note is not part of the Order.</cite>)</p>
    <h3>Proposal</h3>
    <p>This Order acknowledges receipt by the Governor in Council (GIC) of the assessments of the
    status of four aquatic species.</p>
    <h3>Objective</h3>
    <p>The objective of this Order is for the GIC to acknowledge receipt of the four
    assessments.</p>
    <h3>Background</h3>
    <p>The purpose of SARA is to prevent wildlife species from being extirpated or becoming
    extinct.</p>
    <h3>Implications</h3>
    <p>Within nine months after receiving COSEWIC&#8217;s assessments, the GIC may decide whether to
    list the species.</p>
    <h3 id="contact">Contact</h3>
    <p>A. Person<br>Director</p>
</main>"""


def test_a_canadian_regulation_is_explained_by_its_impact_statement():
    http, asked = site({gz.DEC_7: gz.REAL_REGULATION})
    waits = []
    regs = Regulations(http, sleep=waits.append)
    explained = regs.summary(regulation(CANADA, gz.DEC_7))
    assert (asked, waits) == ([gz.DEC_7], [GAP_S])
    # Its Issues and Objective, named; not its Background. Too long: cut, and said so.
    assert explained.startswith(
        "Issues: The Southern Resident killer whale (SRKW) is a marine mammal population that "
        "is one of several killer whale (Orcinus orca) populations"
    )
    assert " Objective: " in explained
    assert "Background" not in explained
    assert explained.endswith(CUT_NOTE)
    assert len(explained) <= regulations.MAX_SUMMARY + len(CUT_NOTE) + 1
    assert "\ufffd" not in explained  # only a comment on the page isn't UTF-8


def test_a_note_with_no_sections_is_its_own_paragraphs_without_its_contact():
    assert canadian_explanation(NOTE_ALONE) == (
        "The College of Patent Agents and Trademark Agents (the College) has authority over all "
        "aspects of the patent agent and trademark agent professions in Canada. Pursuant to "
        "paragraphs 75(1)(k) to (m) of the College of Patent Agents and Trademark Agents Act "
        "(the Act), the College proposes the By-laws Amending the By-laws of the College of "
        "Patent Agents and Trademark Agents, which will update fees set out in Schedule 1."
    )


def test_only_the_sections_that_say_what_a_regulation_does_are_taken():
    assert canadian_explanation(NOTE_IN_SECTIONS) == (
        "Proposal: This Order acknowledges receipt by the Governor in Council (GIC) of the "
        "assessments of the status of four aquatic species. Objective: The objective of this "
        "Order is for the GIC to acknowledge receipt of the four assessments."
    )


def test_the_explanation_ends_where_the_page_s_next_part_starts():
    page = "<h2>Explanatory note</h2><p>It does this.</p><h2>Footnotes</h2><p>S.C. 2018</p>"
    assert canadian_explanation(page) == "It does this."


def test_a_page_with_no_explanation_gives_none():
    # An order assigning a minister: its page is the order alone.
    assert canadian_explanation(gz.regulation_page("Order Assigning a Minister: SI/2026-77")) == ""


def test_a_long_explanation_is_cut_at_a_paragraph_or_else_a_word(monkeypatch):
    monkeypatch.setattr(regulations, "MAX_SUMMARY", 30)
    two = "<h2>Explanatory note</h2><p>The first paragraph here.</p><p>The second one.</p>"
    assert canadian_explanation(two) == f"The first paragraph here. {CUT_NOTE}"
    one = "<h2>Explanatory note</h2><p>A single paragraph much longer than thirty.</p>"
    assert canadian_explanation(one) == f"A single paragraph much longer {CUT_NOTE}"  # 30
    within = "<h2>Explanatory note</h2><p>A single paragraph much long-winded.</p>"
    assert canadian_explanation(within) == f"A single paragraph much {CUT_NOTE}"


@pytest.mark.parametrize(("status", "error"), [(404, NotPublishedError), (500, httpx.HTTPError)])
def test_a_page_the_gazette_does_not_give_is_an_error(status, error):
    http, _ = site({gz.DEC_7: status})
    with pytest.raises(error):
        Regulations(http, **NO_GAP).summary(regulation(CANADA, gz.DEC_7))


# Australia: an instrument's explanatory statement, from the register

F2026L01787 = "https://www.legislation.gov.au/F2026L01787/asmade"

# Trimmed from F2026L01787's statement: a Purpose heading, and headings in capitals.
WITH_A_PURPOSE = epub(
    ("Title", "EXPLANATORY STATEMENT"),
    ("", "Military Rehabilitation and Compensation (Special Assistance) Amendment Instrument 2026"),
    ("Title", "EMPOWERING PROVISION"),
    (
        "LDBodytext",
        "The Repatriation Commission makes this instrument under section 424 of the Military "
        "Rehabilitation and Compensation Act 2004 (the Act).",
    ),
    ("Title", "PURPOSE"),
    (
        "Title",
        "The Military Rehabilitation and Compensation (Special Assistance) Amendment Instrument "
        "2026 (the instrument) amends the Military Rehabilitation and Compensation (Special "
        "Assistance) Instrument 2026 (the amended instrument).",
    ),
    ("Title", "BACKGROUND"),
    (
        "Title",
        "On 1 July 2026, the VETS Act closed the Veterans\u2019 Vocational Rehabilitation Scheme "
        "(the VVRS) under the VEA to new participants.",
    ),
    ("Title", "EXPLANATION OF PROVISIONS"),
    ("", "Section 1 provides the name of the instrument."),
)

# Trimmed from F2026L01785's: no Purpose heading, and the Act's provisions first.
SAYS_ITS_PURPOSE = epub(
    ("", "Competition and Consumer Act 2010"),
    (
        "",
        "Section 95AE of the Competition and Consumer Act 2010 (the Act) provides that the "
        "Minister may, by legislative instrument, make a declaration of exceptional circumstances.",
    ),
    (
        "",
        "The purpose of the Amending Instrument is to amend the Instrument so that the "
        "Instrument is extended for a further 3 months.",
    ),
    (
        "",
        "The Instrument declared the disruptions to international shipping transport through the "
        "Strait of Hormuz as exceptional circumstances.",
    ),
    (
        "Normalparatextwithnumbers",
        "Consultation was undertaken with the Australian Competition and Consumer Commission.",
    ),
    ("", "Details of the Amending Instrument are set out in Attachment A."),
)

# Trimmed from F2026L01788's: neither, so its first full paragraph.
NEITHER = epub(
    ("Title", "EXPLANATORY STATEMENT"),
    ("Subtitle", "Issued by the authority of the Minister for Education"),
    ("Subtitle", "Higher Education Support Act 2003"),
    (
        "",
        "The Higher Education Support (Needs-based Funding Grants) Guidelines 2026 (the "
        "Instrument) provides for matters required or permitted by Part 2-2B of the Act.",
    ),
    (
        "",
        "The Instrument provides for matters relevant to the administration of grants, including:",
    ),
    ("Title", "STATEMENT OF COMPATIBILITY WITH HUMAN RIGHTS"),
    (
        "",
        "Prepared in accordance with Part 3 of the Human Rights (Parliamentary Scrutiny) Act 2011",
    ),
)


def test_an_australian_instrument_is_explained_by_its_statement_from_its_purpose():
    statement = AUSTRALIA_STATEMENT.format(id="F2026L01787", day="2026-12-21")
    http, asked = site({statement: WITH_A_PURPOSE})
    explained = Regulations(http, **NO_GAP).summary(regulation(AUSTRALIA, F2026L01787))
    assert asked == [statement]  # the statement registered with it, that day
    assert explained == (
        "The Military Rehabilitation and Compensation (Special Assistance) Amendment Instrument "
        "2026 (the instrument) amends the Military Rehabilitation and Compensation (Special "
        "Assistance) Instrument 2026 (the amended instrument). On 1 July 2026, the VETS Act "
        "closed the Veterans\u2019 Vocational Rehabilitation Scheme (the VVRS) under the VEA to "
        "new participants."
    )


def test_a_statement_with_no_purpose_heading_starts_where_it_gives_its_purpose():
    assert australian_explanation(SAYS_ITS_PURPOSE) == (
        "The purpose of the Amending Instrument is to amend the Instrument so that the "
        "Instrument is extended for a further 3 months. The Instrument declared the disruptions "
        "to international shipping transport through the Strait of Hormuz as exceptional "
        "circumstances."
    )


def test_a_statement_that_names_no_purpose_starts_at_its_first_full_paragraph():
    assert australian_explanation(NEITHER) == (
        "The Higher Education Support (Needs-based Funding Grants) Guidelines 2026 (the "
        "Instrument) provides for matters required or permitted by Part 2-2B of the Act. The "
        "Instrument provides for matters relevant to the administration of grants, including:"
    )


def test_a_statement_with_no_full_paragraph_gives_none():
    assert australian_explanation(epub(("Title", "EXPLANATORY STATEMENT"), ("", "Short."))) == ""


def test_a_statement_not_registered_yet_is_not_published():
    http, _ = site({})
    with pytest.raises(NotPublishedError):
        Regulations(http, **NO_GAP).summary(regulation(AUSTRALIA, F2026L01787))


def test_an_instrument_not_at_a_page_of_the_register_is_not_asked_for():
    http, asked = site({})
    regs = Regulations(http, **NO_GAP)
    with pytest.raises(UnreadableTextError):
        regs.summary(regulation(AUSTRALIA, "https://example.org/x"))
    # Nor is anything for an article from another source: it has no explanation here.
    assert regs.summary(regulation(SOURCES_BY_ID["ca-parliament"], "https://example.org/y")) == ""
    assert asked == []


# In the pipeline


@pytest.mark.parametrize(
    ("source_id", "title", "routine"),
    [
        ("ca-gazette", "Order 2026-87-24-01 Amending the Domestic Substances List", True),
        ("ca-gazette", "Regulations Amending the Marine Mammal Regulations", False),
        ("au-instruments", "Banking (prudential standard) determination No. 3 of 2026", True),
        ("au-instruments", "Migration Amendment (Bridging Visa Reform) Regulations 2026", False),
        # Each country's rules are its own.
        ("au-instruments", "Order 2026-87-24-01 Amending the Domestic Substances List", False),
        ("ca-parliament", "Order 2026-87-24-01 Amending the Domestic Substances List", False),
    ],
)
def test_routine_regulation(source_id, title, routine):
    assert routine_regulation(source_id, title) is routine


class FakeRegulations:
    """Each source has a routine regulation and one that isn't."""

    def __init__(self):
        self.calls, self.asked = [], []

    def enacted(self, source, today):
        self.calls.append(source.id)
        titles = {
            "ca-gazette": ("Order Amending the Import Control List", "Marine Mammal Regulations"),
            "au-instruments": ("Migration (Levy) Determination 2026", "Migration Regulations"),
        }[source.id]
        return [
            regulation(source, f"https://example.org/{source.id}/{n}", title, day=9)
            for n, title in enumerate(titles)
        ]

    def summary(self, article):
        self.asked.append(article.title)
        return f"What the {article.title} do."


def descriptions(store):
    with store._conn() as conn:
        rows = conn.execute("SELECT original_title, description FROM articles")
        return {r["original_title"]: r["description"] for r in rows}


def test_a_routine_regulation_s_explanation_is_not_asked_for(store):
    regs = FakeRegulations()
    report = pipeline.IngestReport()
    pipeline.fetch_national_laws(store, regs, report, NOW, sources=REGULATION_SOURCES)
    assert regs.calls == ["ca-gazette", "au-instruments"]
    assert regs.asked == ["Marine Mammal Regulations", "Migration Regulations"]
    registered = "Registered on 2026-12-09."
    assert descriptions(store) == {
        "Marine Mammal Regulations": f"What the Marine Mammal Regulations do. {registered}",
        "Migration (Levy) Determination 2026": registered,
        "Migration Regulations": f"What the Migration Regulations do. {registered}",
        "Order Amending the Import Control List": registered,
    }
    assert (report.fetched, report.new) == (4, 4)


def test_routine_regulations_are_rejected_by_title_without_the_u_s_screen(store):
    pipeline.fetch_national_laws(
        store, FakeRegulations(), pipeline.IngestReport(), NOW, sources=REGULATION_SOURCES
    )
    store.want({"ca", "au"}, NOW)
    law(store, "oh1", "Ohio HB 96: Caps insulin copays")
    screen = FakeScreen(False)
    report = pipeline.IngestReport()
    remaining = pipeline._screen(store, store.pending(50, NOW), report, screen)
    assert screen.seen == ["oh1"]  # the screen is written for U.S. laws
    assert sorted(a.title for a in remaining) == [
        "Marine Mammal Regulations",
        "Migration Regulations",
    ]
    assert (report.prefiltered, report.screened_out) == (2, 1)


def test_fetch_new_reads_regulations_only_when_given(store, monkeypatch):
    monkeypatch.setattr(pipeline, "fetch_all", lambda *a, **k: None)
    report = pipeline.IngestReport()
    pipeline.fetch_new(store, report)
    assert report.fetched == 0
    regs = FakeRegulations()
    pipeline.fetch_new(store, report, regulations=regs)
    assert (report.new, regs.calls) == (4, ["ca-gazette", "au-instruments"])
    # Read like Acts: each source at most every NATIONAL_LAWS_EVERY.
    pipeline.fetch_new(store, report, regulations=regs)
    assert len(regs.calls) == 2


def test_a_country_s_regulations_are_classified_only_once_it_has_readers(store):
    later = NOW + timedelta(minutes=1)
    pipeline.fetch_national_laws(
        store, FakeRegulations(), pipeline.IngestReport(), NOW, sources=REGULATION_SOURCES
    )
    assert store.pending(10, later) == []
    store.want({"au"}, later)
    assert {a.source_id for a in store.pending(10, later)} == {"au-instruments"}
    assert [local_scopes(s.scope) for s in REGULATION_SOURCES] == [{"ca"}, {"au"}]


def test_each_country_s_regulations_are_a_primary_source_of_decisions_with_no_feed():
    assert [s.id for s in REGULATION_SOURCES] == ["ca-gazette", "au-instruments"]
    assert all(
        s.kind == "primary" and s.leaning_category == "decisions" and not s.feed_url
        for s in REGULATION_SOURCES
    )
    assert {yields.group(s.id) for s in REGULATION_SOURCES} == {"country"}
    assert isinstance(backends.make_regulation_fetcher(), Regulations)
