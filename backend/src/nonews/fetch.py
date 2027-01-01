"""Fetch and normalize RSS/Atom feeds into RawArticle records."""

from __future__ import annotations

import hashlib
import html
import io
import ipaddress
import logging
import re
import socket
import urllib.request
import zlib
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, date, datetime
from http import HTTPStatus
from http.client import HTTPMessage
from time import struct_time
from typing import IO, Any, override
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from zoneinfo import ZoneInfo

import feedparser
import httpx
from pypdf import PdfReader

from .sources import Source

log = logging.getLogger(__name__)

# Sent with every request NoNews makes but Legistar's, so a site owner reading their logs can see
# who's asking.
USER_AGENT = "NoNewsBot/0.1 (+https://github.com/JustinGOrefice/NoNews; RSS reader)"
# Legistar's Web API answers 403 to names like the one above ("ExampleBot/0.1", "curl/8.5.0") and
# lets a plain one through, so it gets NoNews's bare name (#283, the owner's decision of
# 2026-12-26). If it refuses this one too, don't look for another that passes.
LEGISTAR_USER_AGENT = "NoNews"
FETCH_TIMEOUT_S = 20
_TRACKING_PARAMS = re.compile(r"^(utm_|fbclid$|gclid$|mc_cid$|mc_eid$|ref$|cmpid$)")
_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")
MAX_FULL_TEXT = 200_000  # of an entry's full text, read only by a source's leave_out rule
# NIH's dates, which feedparser can't read: "Wed, 12/16/2026 - 11:00", month first, with no zone.
# It is the time in Bethesda: the pages' own metadata gives the same times with -05:00.
_NIH_DATE = re.compile(r"\b\d\d/\d\d/\d{4} - \d\d:\d\d\b")
_NIH_ZONE = ZoneInfo("America/New_York")
# The most NoNews reads of one answer, after unzipping (#425). The biggest real ones are council
# minutes PDFs of a few MB; a feed is well under 1 MB. A source that breaks or is taken over
# could send far more, or a small gzip that unzips to gigabytes.
MAX_FEED_BYTES = 20_000_000
MAX_BODY_BYTES = 50_000_000
# Pages read of one PDF. Council minutes run to a hundred pages or so.
MAX_PDF_PAGES = 500
# Host names that are never a source's: this machine and the other containers (compose names
# them with one word, like "api"), and names kept for local networks.
_LOCAL_SUFFIXES = (".localhost", ".local", ".internal", ".home.arpa", ".lan")


class TooLargeError(httpx.HTTPError):
    """An answer was bigger than NoNews reads."""


class RedirectRefusedError(httpx.HTTPError):
    """A source's site sent NoNews somewhere it doesn't go: off HTTPS, or to a local address."""


def refused_address(url: str) -> str | None:
    """Why NoNews won't fetch this address, or None if it may. NoNews fetches only over HTTPS
    and never from this server, the other containers or a private network, wherever a redirect
    points (#425). Host names aren't looked up: the check is of the address as written."""
    parts = urlsplit(url)
    if parts.scheme != "https":
        return f"not HTTPS ({parts.scheme or 'no scheme'})"
    host = (parts.hostname or "").rstrip(".").lower()
    ip = _as_ip(host)
    if ip is None:
        if not host or "." not in host or host == "localhost" or host.endswith(_LOCAL_SUFFIXES):
            return f"a local host name ({host or 'none'})"
        return None
    return None if ip.is_global else f"not a public address ({ip})"


def _as_ip(host: str) -> ipaddress.IPv4Address | ipaddress.IPv6Address | None:
    """The IP address a host is written as, or None for a name. The C library also reads
    shorthand IPv4 (127.1, 0x7f.1, 0177.0.0.1, 169.254.43518) as an address, so the check
    must too, or a redirect written that way would get past it."""
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        try:
            return ipaddress.IPv4Address(socket.inet_aton(host))
        except OSError:
            return None
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        return ip.ipv4_mapped
    return ip


def _check_request(request: httpx.Request) -> None:
    if why := refused_address(str(request.url)):
        # The address without its query, which can carry a key, so the log says where (#449).
        where = f"{request.url.scheme}://{request.url.host}{request.url.path}"
        raise RedirectRefusedError(f"refused {where}: {why}")


def _cap_redirect(response: httpx.Response) -> None:
    """Read a redirect's own body under the cap. httpx reads each hop's body whole before it
    follows the redirect; once `_content` is set, that read uses what was read here."""
    if response.has_redirect_location:
        host = response.request.url.host
        response._content = read_capped(response.iter_bytes(), _Client.max_bytes, host)


class _Client(httpx.Client):
    """An httpx client that stops reading an answer past MAX_BODY_BYTES (after unzipping)."""

    max_bytes = MAX_BODY_BYTES

    @override
    def send(
        self, request: httpx.Request, *, stream: bool = False, **kwargs: Any
    ) -> httpx.Response:
        response = super().send(request, stream=True, **kwargs)
        if stream:
            return response
        try:
            body = read_capped(response.iter_bytes(), self.max_bytes, request.url.host)
        finally:
            response.close()
        # The body is unzipped now, so the new answer mustn't say it is zipped.
        headers = [
            (k, v)
            for k, v in response.headers.multi_items()
            if k.lower() not in {"content-encoding", "content-length", "transfer-encoding"}
        ]
        answer = httpx.Response(
            response.status_code, headers=headers, content=body, request=response.request
        )
        answer.history = response.history
        return answer


def read_capped(chunks: Iterable[bytes], limit: int, what: str) -> bytes:
    """Join the chunks, raising TooLargeError once they pass `limit` bytes."""
    body = bytearray()
    for chunk in chunks:
        body += chunk
        if len(body) > limit:
            raise TooLargeError(f"{what} sent more than {limit:,} bytes")
    return bytes(body)


def http_client(
    timeout: float,
    *,
    follow_redirects: bool = False,
    transport: httpx.BaseTransport | None = None,
    user_agent: str = USER_AGENT,
) -> httpx.Client:
    """A client for the APIs and clerk sites, naming NoNews like the feed reader does (Legistar's
    readers pass LEGISTAR_USER_AGENT). It reads at most MAX_BODY_BYTES of an answer, and one that
    follows redirects fetches only public HTTPS addresses, each hop checked (#425)."""
    return _Client(
        timeout=timeout,
        follow_redirects=follow_redirects,
        headers={"User-Agent": user_agent},
        event_hooks={
            "request": [_check_request] if follow_redirects else [],
            "response": [_cap_redirect],
        },
        transport=transport,
    )


def pdf_pages(pdf: bytes, what: str) -> list[str]:
    """The text of each page of a PDF, the first MAX_PDF_PAGES of them."""
    pages = PdfReader(io.BytesIO(pdf)).pages
    if len(pages) > MAX_PDF_PAGES:
        log.warning("%s has %d pages; reading the first %d", what, len(pages), MAX_PDF_PAGES)
    return [pages[i].extract_text() or "" for i in range(min(len(pages), MAX_PDF_PAGES))]


def https_link(url: str) -> str | None:
    """An article's link as readers get it: HTTPS, with a plain HTTP link moved to HTTPS, and
    None for any other scheme (javascript:, data:, a relative link) or an address that can't be
    read, which no reader gets."""
    try:
        parts = urlsplit(url.strip())
    except ValueError:  # "https://[example.org/"
        return None
    if parts.scheme.lower() == "http" and parts.netloc:
        return urlunsplit(("https", *parts[1:]))
    return url if parts.scheme.lower() == "https" and parts.netloc else None


def own_link(href: str, site: str) -> str | None:
    """A full link to a city's file, if it's on the city's own site: moved to HTTPS, and None for
    a link to anywhere else (#425). The whole address part has to match, not only the host name
    read from it: browsers open "https://evil.example\\@www.houstontx.gov/" at evil.example."""
    link = https_link(href)
    return link if link and urlsplit(link).netloc.lower() == urlsplit(site).netloc else None


class FeedError(Exception):
    """The feed's server answered, but not with a feed."""


class _Redirects(urllib.request.HTTPRedirectHandler):
    """Follows a feed's redirects only to public HTTPS addresses (#425)."""

    @override
    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: IO[bytes],
        code: int,
        msg: str,
        headers: HTTPMessage,
        newurl: str,
    ) -> urllib.request.Request | None:
        if why := refused_address(newurl):
            raise FeedError(
                f"HTTP {code}: refused a redirect to {urlsplit(newurl).hostname}: {why}"
            )
        # urllib reads the redirect's own body whole once this returns: read it here, capped.
        if len(fp.read(MAX_FEED_BYTES + 1)) > MAX_FEED_BYTES:
            raise FeedError(f"HTTP {code}: the redirect sent more than {MAX_FEED_BYTES:,} bytes")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _https_opener() -> urllib.request.OpenerDirector:
    """An opener for HTTPS alone. urlopen's (and build_opener's) also reads file://, ftp:// and
    data: addresses, and follows a redirect anywhere."""
    opener = urllib.request.OpenerDirector()
    for handler in (
        urllib.request.ProxyHandler(),  # a proxy set in the environment, as urlopen uses
        urllib.request.UnknownHandler(),  # any other scheme is an error
        urllib.request.HTTPSHandler(),
        urllib.request.HTTPDefaultErrorHandler(),
        _Redirects(),
        urllib.request.HTTPErrorProcessor(),
    ):
        opener.add_handler(handler)
    return opener


_OPENER = _https_opener()


def gunzip_capped(payload: bytes, limit: int) -> bytes:
    """Unzip a gzip answer, raising FeedError if it unzips past `limit` bytes or ends early. A
    gzip can be several members joined together, as gzip.decompress reads it."""
    body = bytearray()
    rest = payload
    while rest:
        unzip = zlib.decompressobj(wbits=16 + zlib.MAX_WBITS)
        try:
            body += unzip.decompress(rest, limit + 1 - len(body))
        except zlib.error as e:
            raise FeedError(f"bad gzip: {e}") from None
        if len(body) > limit:
            raise FeedError(f"unzips to more than {limit:,} bytes")
        if not unzip.eof:  # a dropped connection, or a server that stopped mid-answer
            raise FeedError("gzip ended early")
        rest = unzip.unused_data.lstrip(b"\0")  # gzip.decompress also skips zero padding
    return bytes(body)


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
    # A city decision the council passed over the mayor's veto (#285): final, though its record
    # can still say it was vetoed, so a veto is never applied to it (store.withdraw_vetoed).
    overridden: bool = False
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
        link = (entry.get("link") or "").strip()
        url = https_link(link)
        title = clean_text(entry.get("title"), 300)
        if not url or not title or left_out(source, entry):
            continue
        description = clean_text(entry.get("summary") or entry.get("description"))
        published = entry_published(entry)
        articles.append(
            RawArticle(
                # From the link as the feed wrote it, so an http:// entry keeps the id it had
                # before links moved to HTTPS, and isn't taken in again as new (#425).
                id=article_id(link, source.scope),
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
    with _OPENER.open(req, timeout=FETCH_TIMEOUT_S) as resp:
        status = resp.status
        challenge = resp.headers.get("x-amzn-waf-action")
        payload = resp.read(MAX_FEED_BYTES + 1)
    if len(payload) > MAX_FEED_BYTES:
        raise FeedError(f"more than {MAX_FEED_BYTES:,} bytes")
    # urlopen raises on 4xx and 5xx, but a 2xx that isn't 200 parses as an empty feed: a bot
    # challenge would look like a quiet day instead of a source error.
    if challenge:
        raise FeedError(f"HTTP {status}: the site's firewall sent a bot check ({challenge})")
    if status != HTTPStatus.OK:
        raise FeedError(f"HTTP {status} instead of 200")
    if not payload.strip():
        raise FeedError("empty answer")
    if payload[:2] == b"\x1f\x8b":  # some servers gzip even without Accept-Encoding
        payload = gunzip_capped(payload, MAX_FEED_BYTES)
    return parse_feed(source, payload, now)
