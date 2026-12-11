"""A sample of Canada's regulation titles: `nonews regulation-titles --country ca` (#289).

Canada's regulations are published in Canada Gazette Part II, about one a day. Its feed has one
item per issue, not per regulation (#222's source check), so this reads the feed for the issues
in the window, then each issue's index page for the regulations in it. It takes their titles
only: the report (regulation_titles.format_sample) counts how many each candidate title rule
would reject and lists the rest. It doesn't open a regulation's own page, calls no classifier,
reads no database and stores nothing. Regulations aren't a source.

Not checked against the real Gazette: gazette.gc.ca couldn't be reached from where this was
written. What it rests on:

- #222's source check, which did read the site: the feed's address, one item per issue, and an
  issue's index page at /rp-pr/p2/<year>/<date>/html/index-eng.html.
- Not seen: how the index page is marked up. So the reader assumes little. It takes every link
  to a page named sor-dors<number>-eng.html or si-tr<number>-eng.html (the Gazette's names for a
  regulation's and a statutory instrument's page, from memory) as one regulation, and its title
  from the words around the link: the paragraph, list item or table row that holds that link
  and no other regulation's, or else the link's own words.

A wrong guess must show and never pass as a quiet fortnight, and must cost one issue, not the
run. Redirects are followed. An issue whose index page isn't there, an index with no such link,
and an entry with no title each go in the report as a gap by the issue's date. An answer that
isn't the feed raises, and so does a Gazette that fails (a server error, or no answer).

The candidate rules (CANDIDATES) are the titles #222's source check found routine among the 21
regulations in the issue of 2 December 2026. They are applied to nothing else.
"""

from __future__ import annotations

import io
import re
from dataclasses import dataclass, field
from datetime import date
from html.parser import HTMLParser

import feedparser
import httpx

from .fetch import http_client
from .national_laws import HTTP_TIMEOUT_S, UnexpectedAnswerError
from .regulation_titles import Instrument, Register, Sample

FEED = "https://gazette.gc.ca/rss/p2-eng.xml"
INDEX = "https://gazette.gc.ca/rp-pr/p2/{year}/{issue}/html/index-eng.html"
MAX_ISSUES = 60  # index pages read in one run: two years of fortnightly issues and extras

# An issue's folder in any address the feed gives for it (its index page, or its PDF). An extra
# edition's folder is taken to be the date with a suffix.
ISSUE = re.compile(r"/rp-pr/p2/(\d{4})/((\d{4}-\d{2}-\d{2})(?:-[A-Za-z0-9]+)?)/")
REGULATION_PAGE = re.compile(r"(?:^|/)(sor-dors|si-tr)(\d+)-eng\.html?$", re.IGNORECASE)
# The address the feed itself gives for an issue's index page, used before one is built.
INDEX_ADDRESS = re.compile(r"https://(?:www\.)?gazette\.gc\.ca/[^\s?#]*/index-eng\.html")
NUMBER = re.compile(r"\b(SOR|SI)/(\d{4})-(\d+)\b")
KINDS = {"sor-dors": "SOR", "si-tr": "SI"}

# A title can match more than one. Names are for the report.
CANDIDATES: dict[str, re.Pattern[str]] = {
    name: re.compile(pattern, re.IGNORECASE)
    for name, pattern in {
        "Domestic Substances List orders": r"\bDomestic Substances List\b",
        "quota regulations": r"\bQuota Regulations\b",
        "exemption orders": r"\bExemption Order\b",
        "import permits and control lists": r"\bGeneral Import Permit\b|\bImport Control List\b",
        "Weights and Measures schedule orders": (
            r"^(?=.*\bWeights and Measures\b)(?=.*\bOrder Amending (?:the )?Schedule\b)"
        ),
        "coming-into-force orders": r"^Order Fixing\b.*\bComes? into Force\b",
    }.items()
}

CANADA = Register(
    "Canada's regulations published in Canada Gazette Part II",
    "No regulations published in Canada Gazette Part II since {since}, by its feed of issues.",
    CANDIDATES,
)


def read(since: date, today: date, http: httpx.Client | None = None) -> Sample:
    """The regulations in the issues of Part II dated from `since` to `today`, newest issue
    first. Raises httpx.HTTPError when the Gazette fails (its feed, a server error, no answer),
    and UnexpectedAnswerError when its feed isn't one of Part II's issues. What it knows it
    couldn't read, an issue with no index page where it looked among them, is in the sample's
    gaps."""
    # The addresses are guesses, so a move (to www, to a renamed page) is followed.
    http = http or http_client(HTTP_TIMEOUT_S, follow_redirects=True)
    issues = _issues(http)
    gaps = []
    oldest = min(day for day, _ in issues.values())
    if oldest > since:
        gaps.append(
            f"the feed's oldest issue is {oldest.isoformat()}, "
            "so anything published before it isn't counted"
        )
    wanted = sorted(
        ((day, issue, index) for issue, (day, index) in issues.items() if since <= day <= today),
        reverse=True,
    )
    if len(wanted) > MAX_ISSUES:
        gaps.append(f"only the newest {MAX_ISSUES} of {len(wanted)} issues were read")
        wanted = wanted[:MAX_ISSUES]
    regulations: dict[str, Instrument] = {}
    for day, issue, index in wanted:
        resp = http.get(index)
        # A wrong guess at one issue's address isn't a failing Gazette. Nor is a redirect that
        # is left over: one a client didn't follow, or one that led nowhere.
        if resp.is_client_error or resp.is_redirect:
            gaps.append(f"the issue of {issue} has no index page at {index} ({resp.status_code})")
            continue
        resp.raise_for_status()
        found, untitled = _regulations(resp.text, day)
        if not found and not untitled:
            gaps.append(f"the issue of {issue} lists no regulation this reader can find")
        elif untitled:
            gaps.append(
                f"{untitled} of the {len(found) + untitled} regulations in the issue of {issue} "
                "have no title this reader can find"
            )
        for regulation in found:
            # A number with no year on the page ("SOR 246") is the same regulation only
            # within its issue: next year's SOR 246 is another one.
            known = regulation.id if "/" in regulation.id else f"{regulation.id} in {issue}"
            regulations.setdefault(known, regulation)
    return Sample(since, today, list(regulations.values()), not gaps, None, CANADA, tuple(gaps))


def _issues(http: httpx.Client) -> dict[str, tuple[date, str]]:
    """Each issue the feed lists: its folder, with its date and its index page's address. The
    address is the feed's own when the feed links the index page, and built from the folder
    when it links something else (the issue's PDF, say)."""
    resp = http.get(FEED)
    resp.raise_for_status()
    # As a stream: feedparser takes a bare string for an address or a file name.
    feed = feedparser.parse(io.BytesIO(resp.content)) if resp.content.strip() else None
    entries = list(feed.entries) if feed is not None and feed.get("version") else []
    issues: dict[str, tuple[date, str]] = {}
    for entry in entries:
        for address in (entry.get("link"), entry.get("id")):
            m = ISSUE.search(str(address or ""))
            try:
                day = date.fromisoformat(m[3]) if m else None
            except ValueError:
                day = None
            if m and day:
                given = INDEX_ADDRESS.fullmatch(str(address).strip())
                index = given[0] if given else INDEX.format(year=m[1], issue=m[2])
                issues.setdefault(m[2], (day, index))
                break
    if not issues:
        raise UnexpectedAnswerError("gazette.gc.ca answered no feed of Canada Gazette Part II")
    return issues


def _regulations(page: str, published: date) -> tuple[list[Instrument], int]:
    """The regulations an issue's index page links to, in its order, and how many more it
    links to with no title to be found."""
    index = _Index()
    index.feed(page)
    index.close()
    titled: dict[tuple[str, str], Instrument] = {}
    seen: set[tuple[str, str]] = set()
    for link in index.links:
        key = (link.kind, link.number)
        seen.add(key)
        if key in titled:
            continue
        # The blocks around the link that hold no other regulation's, smallest first, then
        # the link's own words.
        texts = []
        block = link.block
        while block is not None and len(block.regulations) == 1:
            texts.append(_words(block.text))
            block = block.parent
        for text in [*texts, _words(link.text)]:
            name, number = _title(text, *key)
            if name:
                titled[key] = Instrument(number, name, published)
                break
    return list(titled.values()), len(seen) - len(titled)


def _words(parts: list[str]) -> str:
    return " ".join("".join(parts).split())


def _title(text: str, kind: str, number: str) -> tuple[str, str]:
    """A regulation's title and registration number from the words around its link. The year in
    the number comes from the page: an issue in January publishes December's regulations."""
    own = [m for m in NUMBER.finditer(text) if m[1] == KINDS[kind] and int(m[3]) == int(number)]
    for m in reversed(own):
        text = text[: m.start()] + " " + text[m.end() :]
    name = " ".join(text.split()).strip(" -\u2013\u2014:\u00b7|,;")
    return name, own[0][0] if own else f"{KINDS[kind]} {int(number)}"


@dataclass(eq=False)
class _Block:
    parent: _Block | None
    text: list[str] = field(default_factory=list)
    regulations: set[tuple[str, str]] = field(default_factory=set)


@dataclass(eq=False)
class _Link:
    kind: str
    number: str
    block: _Block | None
    text: list[str] = field(default_factory=list)


_BLOCKS = {"p", "li", "tr"}
_CONTAINERS = {"ul", "ol", "table"}
# A start tag that ends an open paragraph, and a tag that parts two words.
_ENDS_P = _BLOCKS | _CONTAINERS | {"div", "section", "dl", "dt", "dd", "h1", "h2", "h3", "h4"}
_PARTS_WORDS = _ENDS_P | {"td", "th", "br"}


class _Index(HTMLParser):
    """The links to regulations on an index page, each with the blocks it sits in. End tags
    HTML lets a page leave out (</p>, </li>, </tr>) are allowed for."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[_Link] = []
        self._open: list[tuple[str, _Block | None]] = []
        self._link: _Link | None = None

    def _innermost(self) -> _Block | None:
        return next((block for _, block in reversed(self._open) if block is not None), None)

    def _close(self, tag: str, within: set[str]) -> None:
        """Close the nearest open `tag`, unless a `within` container was opened after it."""
        for at in range(len(self._open) - 1, -1, -1):
            if self._open[at][0] in within:
                return
            if self._open[at][0] == tag:
                del self._open[at:]
                return

    def _space(self) -> None:
        self.handle_data(" ")

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _PARTS_WORDS:
            self._space()
        if tag in _ENDS_P:
            self._close("p", {"li", "tr"} | _CONTAINERS)
        if tag == "li":
            self._close("li", {"ul", "ol"})
        elif tag == "tr":
            self._close("tr", {"table"})
        if tag in _BLOCKS:
            self._open.append((tag, _Block(self._innermost())))
        elif tag in _CONTAINERS:
            self._open.append((tag, None))
        elif tag == "a":
            href = (dict(attrs).get("href") or "").split("#")[0].split("?")[0]
            m = REGULATION_PAGE.search(href)
            if m:
                self._link = _Link(m[1].lower(), m[2], self._innermost())
                self.links.append(self._link)
                block = self._link.block
                while block is not None:
                    block.regulations.add((self._link.kind, self._link.number))
                    block = block.parent

    def handle_endtag(self, tag: str) -> None:
        if tag in _PARTS_WORDS:
            self._space()
        if tag == "a":
            self._link = None
        elif tag in _BLOCKS | _CONTAINERS:
            self._close(tag, set())

    def handle_data(self, data: str) -> None:
        if self._link is not None:
            self._link.text.append(data)
        for _, block in self._open:
            if block is not None:
                block.text.append(data)
