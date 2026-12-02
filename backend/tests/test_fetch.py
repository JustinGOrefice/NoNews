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
    import pytest

    from nonews.fetch import fetch_source
    from nonews.sources import Source
    from tests.conftest import NOW

    local = Source("x", "x", "file:///etc/passwd", "https://x", "primary", "decisions")
    with pytest.raises(ValueError, match="non-HTTPS"):
        fetch_source(local, NOW)
