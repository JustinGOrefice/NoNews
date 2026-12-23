import pytest

from nonews.fetch import article_id, canonical_url, clean_text, parse_feed
from nonews.sources import SOURCES_BY_ID
from tests.conftest import NOW


def test_parse_feed_normalizes_entries(raw_articles):
    assert [a.title for a in raw_articles] == [
        "City council adopts & publishes 2027 water budget",
        "Pop star slams rival in red carpet feud",
    ]  # untitled entry dropped
    first = raw_articles[0]
    assert first.url == "https://example.org/water-budget?id=7"  # utm stripped
    assert first.description == "The council voted 7-2 to adopt the budget."
    assert first.published_at.isoformat() == "2026-12-01T15:00:00+00:00"


def test_canonical_url_dedupes_tracking_variants():
    a = "https://Example.org/x?utm_campaign=1&b=2#frag"
    b = "https://example.org/x?b=2&fbclid=zzz"
    assert canonical_url(a) == canonical_url(b) == "https://example.org/x?b=2"
    assert article_id(a) == article_id(b)


def test_clean_text_strips_html_and_truncates():
    assert clean_text("<b>Hi</b>&nbsp; there", 5) == "Hi th"
    assert clean_text(None) == ""


def test_fetch_refuses_non_https_urls():
    from nonews.fetch import fetch_source
    from nonews.sources import Source
    from tests.conftest import NOW

    local = Source("x", "x", "file:///etc/passwd", "https://x", "primary", "decisions")
    with pytest.raises(ValueError, match="non-HTTPS"):
        fetch_source(local, NOW)


def _answer(monkeypatch, status, body=b"", headers=()):
    import io
    import urllib.request
    from email.message import Message
    from urllib.response import addinfourl

    msg = Message()
    for name, value in headers:
        msg[name] = value

    def urlopen(req, timeout=None):
        return addinfourl(io.BytesIO(body), msg, req.full_url, status)

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)


@pytest.mark.parametrize(
    ("answer", "error"),
    [
        # ESPN's answer to servers (#75): CloudFront's firewall, a 202 and no feed.
        ((202, b"", [("x-amzn-waf-action", "challenge")]), r"HTTP 202: .*bot check \(challenge\)"),
        ((202, b"", []), "HTTP 202 instead of 200"),
        ((204, b"", []), "HTTP 204 instead of 200"),
        ((200, b"  \n", []), "empty answer"),
    ],
)
def test_an_answer_that_is_not_a_feed_is_an_error(monkeypatch, source, answer, error):
    from nonews.fetch import FeedError, fetch_source
    from tests.conftest import NOW

    _answer(monkeypatch, *answer)
    with pytest.raises(FeedError, match=error):
        fetch_source(source, NOW)


def test_a_feed_is_read(monkeypatch, source, raw_articles):
    from nonews.fetch import fetch_source
    from tests.conftest import FIXTURES, NOW

    _answer(monkeypatch, 200, (FIXTURES / "sample_feed.xml").read_bytes())
    assert fetch_source(source, NOW) == raw_articles


def test_every_api_client_names_nonews():
    from nonews import (
        cities,
        documents,
        football_data,
        houston,
        mesa,
        results,
        sacramento,
        sanjose,
        states,
    )
    from nonews.fetch import USER_AGENT

    clients = [
        cities.Legistar(),
        cities.Elms(),
        documents.FederalRegister(),
        documents.Congress("k"),
        documents.CourtListener("t"),
        football_data.FootballData("k"),
        houston.HoustonMinutes(),
        mesa.MesaMinutes(),
        results.BallDontLie("k"),
        sacramento.SacramentoMinutes(),
        sanjose.SanJoseMinutes(),
        states.OpenStates("k"),
    ]
    assert {c.http.headers["user-agent"] for c in clients} == {USER_AGENT}


def test_an_entry_without_a_date_is_marked_undated():
    """#161: its stand-in date is the fetch time, which the duplicate check mustn't trust."""
    from nonews.fetch import parse_feed
    from nonews.sources import SOURCES_BY_ID
    from tests.conftest import NOW

    feed = b"""<?xml version="1.0"?><rss version="2.0"><channel><title>t</title>
    <item><title>Dated</title><link>https://example.org/a</link>
      <pubDate>Mon, 30 Nov 2026 10:00:00 GMT</pubDate></item>
    <item><title>Undated</title><link>https://example.org/b</link></item>
    </channel></rss>"""
    dated, undated = parse_feed(SOURCES_BY_ID["example-news"], feed, NOW)
    assert dated.dated
    assert dated.published_at.isoformat() == "2026-11-30T10:00:00+00:00"
    assert not undated.dated
    assert undated.published_at == NOW


@pytest.mark.parametrize(
    ("given", "utc"),
    [
        ("Wed, 12/16/2026 - 11:00\n", "2026-12-16T16:00:00+00:00"),  # as the live feed has it
        ("Wed, 07/15/2026 - 11:00", "2026-07-15T15:00:00+00:00"),  # summer time
        ("Fri, 13/45/2026 - 11:00", None),
    ],
)
def test_nih_dates_are_read_as_bethesda_time(given, utc):
    """#340: month first, with no zone, which feedparser can't read. Without this every NIH
    release would be dated when NoNews fetched it."""
    from nonews.fetch import parse_feed
    from nonews.sources import SOURCES_BY_ID
    from tests.conftest import NOW

    feed = f"""<?xml version="1.0"?><rss version="2.0"><channel><title>NIH</title>
    <item><title>A study</title><link>https://www.nih.gov/a</link><pubDate>{given}</pubDate></item>
    </channel></rss>"""
    (article,) = parse_feed(SOURCES_BY_ID["nih"], feed.encode(), NOW)
    assert article.dated == (utc is not None)
    assert article.published_at.isoformat() == (utc or NOW.isoformat())


def feed(*items):
    """A feed of (link, title, writer, full text) entries."""
    rows = "".join(
        f"<item><link>{link}</link><title>{title}</title><description>A summary.</description>"
        f"<dc:creator>{writer}</dc:creator><content:encoded><![CDATA[{text}]]></content:encoded>"
        "<pubDate>Wed, 23 Dec 2026 08:06:07 +0000</pubDate></item>"
        for link, title, writer, text in items
    )
    return (
        '<rss version="2.0" xmlns:dc="http://purl.org/dc/elements/1.1/" '
        'xmlns:content="http://purl.org/rss/1.0/modules/content/">'
        f"<channel>{rows}</channel></rss>"
    ).encode()


def taken(source_id, *items):
    return [a.title for a in parse_feed(SOURCES_BY_ID[source_id], feed(*items), NOW)]


# As Global Voices worded them in its feed on 2026-12-23, links and all.
PARTNERS = (
    "It is republished by <a href='/'>Global Voices</a> as part of a content partnership agreement",
    "An edited version is being republished on Global Voices as part of a content partnership",
    "The following version has been edited and republished on Global Voices under a content "
    "partnership agreement.",
)


def test_global_voices_partners_articles_are_left_out():
    """Its open licence covers its own articles only (#404)."""
    own = "<p>Originally published on Global Voices</p><p>Photo used with permission.</p>"
    items = [(f"https://gv.example/{n}", f"Partner {n}", "A", t) for n, t in enumerate(PARTNERS)]
    items.append(("https://gv.example/own", "Its own", "Lina Ma", own))
    assert taken("global-voices", *items) == ["Its own"]


def test_a_notice_deep_in_the_text_is_found():
    deep = "<p>word </p>" * 2_000 + PARTNERS[0]
    assert taken("global-voices", ("https://gv.example/1", "Partner", "A", deep)) == []


@pytest.mark.parametrize(
    ("source_id", "kept", "left_out"),
    [
        (
            "scidev-net",
            ("news/water", "opinions/qa-parkinsons", "features/fistula", "explainer/malaria"),
            ("story-of-impact/podcast", "supported-content/paper-records"),
        ),
        (
            "eu-commission",
            ("en/ip_26_2854", "en/jp_26_2862", "en/statement_26_2902", "en/ac_26_2883"),
            ("en/mex_26_2873", "en/fs_26_2919"),
        ),
    ],
)
def test_what_a_publisher_marks_as_no_story_is_left_out(source_id, kept, left_out):
    links = [(f"https://site.example/{path}", path, "", "") for path in (*kept, *left_out)]
    assert taken(source_id, *links) == list(kept)


def test_the_eu_courts_advice_is_left_out_and_its_rulings_kept():
    ruling = "182/2026 : 16 December 2026 - Judgment of the General Court in Case T-15/25"
    advice = (
        "188/2026 : 17 December 2026 - Opinion of the Advocate General at the Court Dean Spielmann"
        " in Case C-751/22 P"
    )
    items = [(f"https://court.example/{t[:3]}", t, "", "") for t in (ruling, advice)]
    assert taken("eu-court", *items) == [ruling]


def test_the_writer_is_kept_only_where_the_licence_asks():
    entry = ("https://site.example/news/1", "A story", "Lina Ma", "")
    for source_id, author in (
        ("global-voices", "Lina Ma"),
        ("scidev-net", "Lina Ma"),
        ("ecdc", None),
    ):
        [article] = parse_feed(SOURCES_BY_ID[source_id], feed(entry), NOW)
        assert article.author == author
    unsigned = ("https://site.example/news/1", "A story", "", "")
    [article] = parse_feed(SOURCES_BY_ID["global-voices"], feed(unsigned), NOW)
    assert article.author is None
