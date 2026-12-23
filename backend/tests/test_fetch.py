import pytest

from nonews.fetch import article_id, canonical_url, clean_text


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
