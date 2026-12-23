"""Fetch and normalize RSS/Atom feeds into RawArticle records."""

from __future__ import annotations

import gzip
import hashlib
import html
import logging
import re
import urllib.request
from dataclasses import dataclass
from datetime import UTC, date, datetime
from http import HTTPStatus
from time import struct_time
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from zoneinfo import ZoneInfo

import feedparser
import httpx

from .sources import Source

log = logging.getLogger(__name__)

# Sent with every request NoNews makes, so a site owner reading their logs can see who's asking.
USER_AGENT = "NoNewsBot/0.1 (+https://github.com/JustinGOrefice/NoNews; RSS reader)"
FETCH_TIMEOUT_S = 20
_TRACKING_PARAMS = re.compile(r"^(utm_|fbclid$|gclid$|mc_cid$|mc_eid$|ref$|cmpid$)")
_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")
MAX_FULL_TEXT = 200_000  # of an entry's full text, read only by a source's leave_out rule
# NIH's dates, which feedparser can't read: "Wed, 12/16/2026 - 11:00", month first, with no zone.
# It is the time in Bethesda: the pages' own metadata gives the same times with -05:00.
_NIH_DATE = re.compile(r"\b\d\d/\d\d/\d{4} - \d\d:\d\d\b")
_NIH_ZONE = ZoneInfo("America/New_York")


def http_client(timeout: float, *, follow_redirects: bool = False) -> httpx.Client:
    """A client for the APIs and clerk sites, naming NoNews like the feed reader does."""
    return httpx.Client(
        timeout=timeout, follow_redirects=follow_redirects, headers={"User-Agent": USER_AGENT}
    )


class FeedError(Exception):
    """The feed's server answered, but not with a feed."""


@dataclass(frozen=True)
class RawArticle:
    id: str
    source_id: str
    url: str
    title: str
    description: str
    published_at: datetime
    # False for a feed entry with no date of its own: published_at is then the fetch time,
    # which moves on each fetch, so the duplicate check can't use it (#161).
    dated: bool = True
    # City decisions the mayor can still veto: the last day the story carries the "waiting for
    # the mayor" note (#273, cities.mayor_until). None for everything else.
    mayor_until: date | None = None
    # The writer, as the feed names them, for a source whose licence asks for the name (#404).
    # None for everything else: NoNews keeps no names it doesn't show.
    author: str | None = None


def canonical_url(url: str) -> str:
    """Strip tracking params and fragments so the same story dedupes across fetches."""
    parts = urlsplit(url.strip())
    query = [(k, v) for k, v in parse_qsl(parts.query) if not _TRACKING_PARAMS.match(k)]
    return urlunsplit(
        (parts.scheme.lower(), parts.netloc.lower(), parts.path, urlencode(query), "")
    )


def article_id(url: str, scope: str | None = None) -> str:
    """An article's id, from its URL. A feed scoped to another country gets its own id for a
    URL a national feed also carries (BBC News UK and BBC News World share links), so the
    national copy is never taken for a duplicate of it (store.add_raw)."""
    key = canonical_url(url) + (f"|{scope}" if scope else "")
    return hashlib.sha256(key.encode()).hexdigest()[:16]


def clean_text(raw: str | None, max_chars: int = 2000) -> str:
    text = html.unescape(_TAG_RE.sub(" ", raw or ""))
    return _WS_RE.sub(" ", text).strip()[:max_chars]


def entry_published(entry: feedparser.FeedParserDict) -> datetime | None:
    """The entry's own date, or None if it gives none."""
    for key in ("published_parsed", "updated_parsed"):
        value: struct_time | None = entry.get(key)
        if value:
            return datetime(*value[:6], tzinfo=UTC)
    if found := _NIH_DATE.search(entry.get("published") or ""):
        try:
            local = datetime.strptime(found[0], "%m/%d/%Y - %H:%M").replace(tzinfo=_NIH_ZONE)
        except ValueError:
            return None
        return local.astimezone(UTC)
    return None


def left_out(source: Source, entry: feedparser.FeedParserDict) -> bool:
    """Whether the source's own rule (Source.leave_out) says not to take the entry in."""
    if source.leave_out is None:
        return False
    text = " ".join(part.get("value") or "" for part in entry.get("content") or [])
    fields = (entry.get("link"), entry.get("title"), clean_text(text, MAX_FULL_TEXT))
    return any(re.search(source.leave_out, f or "", re.IGNORECASE) for f in fields)


def parse_feed(source: Source, payload: bytes, now: datetime) -> list[RawArticle]:
    parsed = feedparser.parse(payload)
    if parsed.bozo and not parsed.entries:
        raise ValueError(f"unparseable feed: {parsed.bozo_exception!r}")
    names_writer = source.licence is not None and source.licence.names_writer
    articles: list[RawArticle] = []
    for entry in parsed.entries:
        url = entry.get("link")
        title = clean_text(entry.get("title"), 300)
        if not url or not title or left_out(source, entry):
            continue
        description = clean_text(entry.get("summary") or entry.get("description"))
        published = entry_published(entry)
        articles.append(
            RawArticle(
                id=article_id(url, source.scope),
                source_id=source.id,
                url=canonical_url(url),
                title=title,
                description=description,
                published_at=published or now,
                dated=published is not None,
                author=clean_text(entry.get("author"), 200) or None if names_writer else None,
            )
        )
    return articles


def fetch_source(source: Source, now: datetime) -> list[RawArticle]:
    # urlopen also accepts file:// and other schemes; only ever fetch over HTTPS.
    if urlsplit(source.feed_url).scheme != "https":
        raise ValueError(f"refusing non-HTTPS feed URL: {source.feed_url}")
    req = urllib.request.Request(  # noqa: S310 - scheme checked above
        source.feed_url, headers={"User-Agent": USER_AGENT}
    )
    with urllib.request.urlopen(req, timeout=FETCH_TIMEOUT_S) as resp:  # noqa: S310
        status = resp.status
        challenge = resp.headers.get("x-amzn-waf-action")
        payload = resp.read()
    # urlopen raises on 4xx and 5xx, but a 2xx that isn't 200 parses as an empty feed: a bot
    # challenge would look like a quiet day instead of a source error.
    if challenge:
        raise FeedError(f"HTTP {status}: the site's firewall sent a bot check ({challenge})")
    if status != HTTPStatus.OK:
        raise FeedError(f"HTTP {status} instead of 200")
    if not payload.strip():
        raise FeedError("empty answer")
    if payload[:2] == b"\x1f\x8b":  # some servers gzip even without Accept-Encoding
        payload = gzip.decompress(payload)
    return parse_feed(source, payload, now)
