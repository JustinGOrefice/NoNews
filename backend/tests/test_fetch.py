import io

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
    from email.message import Message
    from urllib.response import addinfourl

    from nonews import fetch

    msg = Message()
    for name, value in headers:
        msg[name] = value

    class Opener:
        def open(self, req, timeout=None):
            return addinfourl(io.BytesIO(body), msg, req.full_url, status)

    monkeypatch.setattr(fetch, "_OPENER", Opener())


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
        college_basketball,
        college_football,
        documents,
        football_data,
        houston,
        mesa,
        results,
        sacramento,
        sanjose,
        states,
    )
    from nonews.fetch import LEGISTAR_USER_AGENT, USER_AGENT

    clients = [
        cities.Elms(),
        college_basketball.CollegeBasketball("k"),
        college_football.CollegeFootball("k"),
        documents.FederalRegister(),
        documents.Congress("k"),
        documents.CourtListener("t"),
        football_data.FootballData("k"),
        houston.HoustonMinutes(),
        mesa.MesaMinutes(),
        results.BallDontLie("k"),
        states.OpenStates("k"),
    ]
    assert {c.http.headers["user-agent"] for c in clients} == {USER_AGENT}
    # Legistar refuses names like that one, so its readers give NoNews's bare name (#283).
    legistar = [cities.Legistar(), sacramento.SacramentoMinutes(), sanjose.SanJoseMinutes()]
    assert {c.http.headers["user-agent"] for c in legistar} == {LEGISTAR_USER_AGENT} == {"NoNews"}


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


# Download caps and redirect checks (#425)


@pytest.mark.parametrize(
    ("url", "why"),
    [
        ("http://example.org/feed", "not HTTPS"),
        ("file:///etc/passwd", "not HTTPS"),
        ("https://169.254.169.254/metadata/v1/", "not a public address"),  # the droplet's metadata
        ("https://127.0.0.1:8000/v1/stories", "not a public address"),
        ("https://10.0.0.5/", "not a public address"),
        ("https://[::1]/", "not a public address"),
        ("https://[::ffff:192.168.1.1]/", "not a public address"),
        # Shorthand IPv4, which the C library reads as an address too
        ("https://127.1/", "not a public address"),
        ("https://0x7f.0.0.1/", "not a public address"),
        ("https://0177.0.0.1/", "not a public address"),
        ("https://169.254.43518/latest/meta-data/", "not a public address"),
        ("https://localhost/", "local host name"),
        ("https://api:8000/health", "local host name"),  # another container
        ("https://router.lan/", "local host name"),
        ("https://www.example.org/feed", None),
        ("https://8.8.8.8/", None),
    ],
)
def test_only_public_https_addresses_are_fetched(url, why):
    from nonews.fetch import refused_address

    found = refused_address(url)
    assert found is None if why is None else why in (found or "")


def _redirecting(location: str):
    """A site whose feed address redirects to `location`, which answers with the sample feed."""
    import httpx

    from tests.conftest import FIXTURES

    feed = (FIXTURES / "sample_feed.xml").read_bytes()
    seen: list[str] = []

    def handler(request):
        seen.append(str(request.url))
        if request.url.path == "/feed":
            return httpx.Response(301, headers={"location": location})
        return httpx.Response(200, content=feed)

    return httpx.MockTransport(handler), seen


def test_a_client_follows_a_redirect_to_another_public_https_address():
    from nonews.fetch import http_client

    transport, seen = _redirecting("https://feeds.example.org/moved")
    with http_client(5, follow_redirects=True, transport=transport) as http:
        assert http.get("https://example.org/feed").status_code == 200
    assert seen == ["https://example.org/feed", "https://feeds.example.org/moved"]


@pytest.mark.parametrize(
    "location", ["http://example.org/moved", "https://169.254.169.254/metadata/v1/"]
)
def test_a_client_refuses_a_redirect_off_https_or_to_a_private_address(location):
    import httpx

    from nonews.fetch import RedirectRefusedError, http_client

    transport, seen = _redirecting(location)
    with (
        http_client(5, follow_redirects=True, transport=transport) as http,
        pytest.raises(RedirectRefusedError),
    ):
        http.get("https://example.org/feed")
    assert seen == ["https://example.org/feed"]  # the redirect's target is never asked
    assert issubclass(RedirectRefusedError, httpx.HTTPError)  # readers skip it like any error


def test_a_client_stops_reading_a_body_past_its_cap(monkeypatch):
    import httpx

    from nonews import fetch

    monkeypatch.setattr(fetch._Client, "max_bytes", 1000)
    transport = httpx.MockTransport(lambda request: httpx.Response(200, content=b"x" * 1001))
    with fetch.http_client(5, transport=transport) as http, pytest.raises(fetch.TooLargeError):
        http.get("https://example.org/big.pdf")


def test_a_client_caps_a_zipped_body_by_its_unzipped_size(monkeypatch):
    import gzip

    import httpx

    from nonews import fetch

    monkeypatch.setattr(fetch._Client, "max_bytes", 1000)
    bomb = gzip.compress(b"\0" * 100_000)  # 100 KB of zeros zips to a few hundred bytes
    assert len(bomb) < 1000

    def handler(request):
        return httpx.Response(200, headers={"content-encoding": "gzip"}, content=bomb)

    transport = httpx.MockTransport(handler)
    with fetch.http_client(5, transport=transport) as http, pytest.raises(fetch.TooLargeError):
        http.get("https://example.org/feed")


def test_a_client_caps_the_body_of_a_redirect_too(monkeypatch):
    """httpx reads each hop's body before it follows the redirect: that read is capped too."""
    import httpx

    from nonews import fetch

    monkeypatch.setattr(fetch._Client, "max_bytes", 1000)
    seen: list[str] = []

    def handler(request):
        seen.append(request.url.path)
        if request.url.path == "/feed":
            return httpx.Response(301, headers={"location": "/moved"}, content=b"x" * 1001)
        return httpx.Response(200, content=b"<rss/>")

    transport = httpx.MockTransport(handler)
    with (
        fetch.http_client(5, follow_redirects=True, transport=transport) as http,
        pytest.raises(fetch.TooLargeError),
    ):
        http.get("https://example.org/feed")
    assert seen == ["/feed"]

    def small(request):
        if request.url.path == "/feed":
            return httpx.Response(301, headers={"location": "/moved"}, content=b"Moved")
        return httpx.Response(200, content=b"<rss/>")

    with fetch.http_client(5, follow_redirects=True, transport=httpx.MockTransport(small)) as http:
        assert http.get("https://example.org/feed").content == b"<rss/>"


def test_a_feed_redirect_with_a_huge_body_is_refused(monkeypatch):
    import urllib.request
    from http.client import HTTPMessage

    from nonews import fetch

    monkeypatch.setattr(fetch, "MAX_FEED_BYTES", 100)
    req = urllib.request.Request("https://example.org/feed")
    with pytest.raises(fetch.FeedError, match="redirect sent more than 100 bytes"):
        fetch._Redirects().redirect_request(
            req, io.BytesIO(b"x" * 101), 302, "Found", HTTPMessage(), "https://example.org/b"
        )


def test_a_capped_client_still_answers_like_httpx():
    import gzip

    import httpx

    from nonews.fetch import http_client

    def handler(request):
        body = gzip.compress("Café".encode())
        return httpx.Response(
            200,
            headers={"content-encoding": "gzip", "content-type": "text/plain; charset=utf-8"},
            content=body,
        )

    with http_client(5, transport=httpx.MockTransport(handler)) as http:
        resp = http.get("https://example.org/x", params={"q": "1"})
    assert resp.text == "Café"
    assert resp.content == "Café".encode()
    assert str(resp.url) == "https://example.org/x?q=1"
    assert not resp.is_error


def test_a_feed_past_its_cap_is_an_error(monkeypatch, source):
    from nonews import fetch
    from nonews.fetch import FeedError, fetch_source
    from tests.conftest import NOW

    monkeypatch.setattr(fetch, "MAX_FEED_BYTES", 100)
    _answer(monkeypatch, 200, b"<rss>" + b" " * 200)
    with pytest.raises(FeedError, match="more than 100 bytes"):
        fetch_source(source, NOW)


def test_a_zipped_feed_is_read_and_a_gzip_bomb_is_refused(monkeypatch, source, raw_articles):
    import gzip

    from nonews import fetch
    from nonews.fetch import FeedError, fetch_source
    from tests.conftest import FIXTURES, NOW

    feed = (FIXTURES / "sample_feed.xml").read_bytes()
    _answer(monkeypatch, 200, gzip.compress(feed))
    assert fetch_source(source, NOW) == raw_articles

    monkeypatch.setattr(fetch, "MAX_FEED_BYTES", len(feed) - 1)
    with pytest.raises(FeedError, match="unzips to more than"):
        fetch_source(source, NOW)


def test_a_cut_off_gzip_feed_is_an_error_and_joined_members_are_all_read():
    import gzip

    from nonews.fetch import FeedError, gunzip_capped

    feed = b"<rss>" + b"x" * 100_000 + b"</rss>"
    with pytest.raises(FeedError, match="gzip ended early"):
        gunzip_capped(gzip.compress(feed)[:-30], 1_000_000)
    joined = gzip.compress(b"<rss>one") + gzip.compress(b" two</rss>") + b"\0\0"
    assert gunzip_capped(joined, 1000) == b"<rss>one two</rss>"
    with pytest.raises(FeedError, match="unzips to more than"):
        gunzip_capped(joined, 10)  # the cap covers every member together


def test_a_feed_redirect_off_https_or_to_a_private_address_is_refused():
    import urllib.request
    from http.client import HTTPMessage

    from nonews.fetch import FeedError, _Redirects

    req = urllib.request.Request("https://example.org/feed")
    for target in ("http://example.org/feed", "https://10.1.2.3/feed"):
        with pytest.raises(FeedError, match="refused a redirect"):
            _Redirects().redirect_request(req, io.BytesIO(), 301, "Moved", HTTPMessage(), target)
    moved = _Redirects().redirect_request(
        req, io.BytesIO(b"Moved"), 301, "Moved", HTTPMessage(), "https://feeds.example.org/feed"
    )
    assert moved is not None
    assert moved.full_url == "https://feeds.example.org/feed"


@pytest.mark.parametrize(
    "url", ["file:///etc/passwd", "ftp://example.org/feed", "data:,hi", "http://example.org/"]
)
def test_the_feed_opener_reads_only_https(url):
    import urllib.error

    from nonews.fetch import _OPENER

    with pytest.raises(urllib.error.URLError, match="unknown url type"):
        _OPENER.open(url, timeout=1)


def test_feed_links_are_https_only():
    from nonews.fetch import parse_feed
    from nonews.sources import SOURCES_BY_ID
    from tests.conftest import NOW

    feed = b"""<?xml version="1.0"?><rss version="2.0"><channel><title>t</title>
    <item><title>Secure</title><link>https://example.org/a</link></item>
    <item><title>Plain</title><link>http://example.org/b</link></item>
    <item><title>Script</title><link>javascript:alert(1)</link></item>
    <item><title>Data</title><link>data:text/html,hi</link></item>
    </channel></rss>"""
    articles = parse_feed(SOURCES_BY_ID["example-news"], feed, NOW)
    assert [(a.title, a.url) for a in articles] == [
        ("Secure", "https://example.org/a"),
        ("Plain", "https://example.org/b"),  # moved to HTTPS
    ]
    # The id still comes from the link as written, so stored articles keep theirs.
    assert articles[1].id == article_id("http://example.org/b")


def test_city_archive_links_stay_on_the_citys_own_site():
    from nonews.fetch import own_link

    site = "https://www.houstontx.gov"
    assert own_link("https://www.houstontx.gov/a/20261110.pdf", site) == (
        "https://www.houstontx.gov/a/20261110.pdf"
    )
    assert own_link("http://www.houstontx.gov/a/20261110.pdf", site) == (
        "https://www.houstontx.gov/a/20261110.pdf"
    )
    assert own_link("https://evil.example/20261110.pdf", site) is None
    assert own_link("https://[www.houstontx.gov/a/20261110.pdf", site) is None  # unreadable
    assert own_link("https://WWW.houstontx.gov/a/20261110.pdf", site)
    # A browser reads the backslash as a slash and opens evil.example.
    assert own_link("https://evil.example\\@www.houstontx.gov/20261110.pdf", site) is None


def test_a_long_pdf_is_read_up_to_the_page_cap(monkeypatch, caplog):
    from pypdf import PdfWriter

    from nonews import fetch

    writer = PdfWriter()
    for _ in range(5):
        writer.add_blank_page(width=72, height=72)
    out = io.BytesIO()
    writer.write(out)
    monkeypatch.setattr(fetch, "MAX_PDF_PAGES", 3)
    assert fetch.pdf_pages(out.getvalue(), "minutes.pdf") == ["", "", ""]
    assert "reading the first 3" in caplog.text
