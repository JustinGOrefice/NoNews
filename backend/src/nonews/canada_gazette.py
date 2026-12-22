"""Canada's new regulations: the source regulations.py reads (#289), and a sample of their
titles for the editor, `nonews regulation-titles --country ca`.

Canada's regulations are published in Canada Gazette Part II, about one a day. Its feed lists
editions, not regulations, so this reads the feed and the page of each year's issues for the
editions in the window, then each regular issue's index page for the regulations in it, and
each regulation of an extra edition at its own page. It takes their titles and pages: the
report (regulation_titles.format_sample) counts how many each rule for routine titles would
reject and lists the rest, and the source (regulations.py) reads each page for what the
regulation does. The command calls no classifier, reads no database and stores nothing.

What it rests on is the Gazette's own feed and pages as they were on 17 December 2026 (the
regulation's page: 20 December; the page of the year's issues: 21 December), kept in
tests/fixtures/recorded/gazette/:

- The feed. A regular issue has one item, which links the issue's index page at
  /rp-pr/p2/<year>/<date>/html/index-eng.html. An extra edition has no index page: it has an
  item for each regulation in it, which links that regulation's own page in the folder
  <date>-x<n>. The quarterly consolidated indexes are items too (folders <date>-c<n>) and
  aren't issues. The feed is kept by hand: a folder is written 2025-03-15x2, a page
  sor-dor242-eng.html or sor-dors236-eng..html. Those are read as what they stand for.
- The page of a year's issues, /rp-pr/p2/<year>/index-eng.html. It links each edition the way
  the feed does (a regular issue's index page, an extra edition's regulations, the
  consolidated indexes), and each one's PDF. The feed falls behind: on 21 December 2026 its
  newest issue was 2 December's, though the issue of 16 December was on the year's page. So
  the reader takes the editions on both: this year's page, and last year's when the window
  reaches into it. The feed has the older issues. The page of a year with no issue yet isn't
  there (2027's on 21 December 2026).
- A regular issue's index page: a list item for each regulation. Its link holds the title,
  a line break, then the statute it is made under. After the link come the registration
  number, the registration date and a comment ("new", "erratum"). Only the title and the
  number are taken. The index writes a title in the order it is sorted by, its subject first
  ("Employment Equity Regulations — Regulations Amending the"); the reader puts the words
  back in the order they are read in. An entry marked "erratum" corrects a regulation that an
  earlier issue published (SOR/2026-154, in the index of 23 September 2026), so it isn't
  counted. No index with an erratum is saved here: the mark is looked for where the saved one
  has "new", after the number and the date.
- The page the site answers for an address it doesn't have.
- The page of a regulation in an extra edition, and only one of them: SOR/2026-242, in the
  extra edition of 7 December 2026. Its main heading is the title, a colon, then the
  regulation's own registration number ("...: SOR/2026-242"). The title is taken from the
  main heading, and only when that heading carries the number: on another page it may be the
  page's name, as the index page's is. Otherwise the regulation is a gap in the report, by
  its number.

A wrong guess must show and never pass as a quiet fortnight, and must cost one issue, not the
run. Redirects are followed. An issue whose index page isn't there, an index with no
regulation, an entry with no title, a regulation of an extra edition whose page or title
can't be read, an item of the feed that fits none of the above, and a year's page that isn't
there (once the feed lists an issue of that year) or lists no edition each go in the report as
a gap. An answer that isn't the feed raises, and so does a Gazette that fails (a server error,
or no answer).

The rules (ROUTINE) were chosen by the owner on 21 December 2026 from the 120 regulations
published in the 90 days before (#289). The source applies them (pipeline._screen): a
regulation they match is rejected with no classifier call.
"""

from __future__ import annotations

import io
import re
from dataclasses import dataclass, field
from datetime import date, timedelta
from html.parser import HTMLParser
from urllib.parse import urljoin

import feedparser
import httpx

from .fetch import http_client
from .national_laws import HTTP_TIMEOUT_S, UnexpectedAnswerError
from .regulation_titles import Instrument, Register, Sample

FEED = "https://gazette.gc.ca/rss/p2-eng.xml"
YEAR = "https://gazette.gc.ca/rp-pr/p2/{year}/index-eng.html"  # the page of a year's issues
INDEX = "https://gazette.gc.ca/rp-pr/p2/{year}/{issue}/html/index-eng.html"
REGULATION = "https://gazette.gc.ca/rp-pr/p2/{year}/{issue}/html/{kind}{number}-eng.html"
MAX_ISSUES = 60  # editions read in one run: two years of fortnightly issues and extras

# An edition's folder in any address the feed gives for it: its date, then x<n> for an extra
# edition and c<n> for a consolidated index, with or without a hyphen.
ISSUE = re.compile(r"/rp-pr/p2/+(\d{4})/((\d{4}-\d{2}-\d{2})(?:-?([A-Za-z])[A-Za-z0-9]*)?)/")
# A regulation's and a statutory instrument's page. The feed has written sor-dor and "..html".
REGULATION_PAGE = re.compile(r"(?:^|/)(sor-dors?|si-tr)(\d+)-eng\.+html?$", re.IGNORECASE)
# A page of the Gazette's that the feed itself links, read before an address is built. An
# address anywhere else isn't asked for.
PAGE_ADDRESS = re.compile(r"https://(?:www\.)?gazette\.gc\.ca/[^\s?#]*\.html")
NUMBER = re.compile(r"\b(SOR|SI)/(\d{4})-(\d+)\b")
KINDS = {"sor-dors": "SOR", "si-tr": "SI"}
# A registration number as an instrument's id is written: "SOR/2026-242", or "SOR 242" when the
# page gives no year.
ID = re.compile(r"^(SOR|SI)(?:/\d{4}-| )0*(\d+)$")
# The index's comment on an entry that corrects a regulation published before.
ERRATUM = re.compile(r"\berratum\b", re.IGNORECASE)
# How long after an extra edition a regular issue may list its regulations again. Regular issues
# are fortnightly; a number comes round again only a year later.
RELISTED_WITHIN = timedelta(days=31)
# The site's page for an address it doesn't have, whatever status it comes with.
NOT_FOUND = re.compile(r"<title>[^<]*\((?:Error|Erreur) 404\)", re.IGNORECASE)
# A title in the index's sorting order: its subject, a dash, then the words that lead to it,
# which end on a word that needs the subject after it.
SORTED_TITLE = re.compile(
    r"^(?P<subject>.+)\s[\u2014\u2013]\s"
    r"(?P<lead>[^\u2014\u2013]*(?:\b(?:the|a|an|of|to|in|for|from|under|on|by|with|that)|ing))$",
    re.IGNORECASE,
)

# A title can match more than one. Names are for the report. Left out on purpose, for the
# classifier to judge: orders fixing the day an Act comes into force (the day a law takes effect
# can be news, though the Act was covered), and remission orders for many people (dental care,
# disability benefits).
ROUTINE: dict[str, re.Pattern[str]] = {
    name: re.compile(pattern, re.IGNORECASE)
    for name, pattern in {
        "Domestic Substances List orders": r"\bDomestic Substances List\b",
        "quota regulations": r"\bQuota Regulations\b",
        "exemption orders": r"\bExemption Order\b",
        "import permits and control lists": r"\bGeneral Import Permit\b|\bImport Control List\b",
        "Weights and Measures schedule orders": (
            r"^(?=.*\bWeights and Measures\b)(?=.*\bOrder Amending (?:the )?Schedule\b)"
        ),
        "ministers' and departments' duties": (
            r"^Order (?:Transferring from|Designating the Minister|Assigning the Minister"
            r"|Terminating the Assignment of the Minister)\b"
        ),
        "species assessments received": (
            r"^Order Acknowledging Receipt of the Assessments? Done Under\b"
        ),
        "band council elections": (
            r"\bIndian Bands Council Elections Order\b"
            r"|\bSchedule to the First Nations Elections Act\b"
        ),
        "marketing agencies' licensing and levies": (
            r"^(?:Regulations|Order) Amending the Canadian (?:Chicken|Egg|Turkey|Hatching Egg)\b"
            r".*\b(?:Licensing|Levies)\b"
        ),
        "agencies' by-laws": r"^By-laws? Amending\b",
        # A given name and a family name, capitalised (the flag above ignores case, so this
        # part doesn't), and none of the words that name what is remitted instead: in the two
        # years to 21 December 2026 only two orders were a person's, and "Ukraine Goods" and
        # "China Surtax" are two words too.
        "a named person's remission order": (
            r"^(?!.*\b(?:Certain|Goods|Products?|Imports?|Steel|Aluminum|Vehicles?|Surtax|Duty"
            r"|Duties|Tax|Taxes|Fees?|Charges?|Levy|Levies|Debts?|Benefits?|Pension)\b)"
            r"(?-i:[A-Z][a-z]+ [A-Z][a-z]+) Remission Order$"
        ),
        "proclaimed days and weeks": r"^Proclamation Designating\b",
        "conference privileges and immunities": r"\bPrivileges and Immunities Order\b",
        "circulation coins": (
            r"\bCirculation Coins?\b"
            r"|^Order Amending (?:Part \d+ of )?the Schedule to the Royal Canadian Mint Act\b"
        ),
    }.items()
}

CANADA = Register(
    "Canada's regulations published in Canada Gazette Part II",
    "No regulations published in Canada Gazette Part II since {since}, by its feed of issues.",
    ROUTINE,
)


@dataclass
class _Edition:
    """A regular issue or an extra edition, as the feed lists it."""

    day: date
    page: str  # its index page, read when the feed links none of its regulations
    regulations: dict[tuple[str, str], str] = field(default_factory=dict)  # each one's page


def read(since: date, today: date, http: httpx.Client | None = None) -> Sample:
    """The regulations in the editions of Part II dated from `since` to `today`, newest edition
    first. Raises httpx.HTTPError when the Gazette fails (its feed, a server error, no answer),
    and UnexpectedAnswerError when its feed isn't one of Part II's issues. What it knows it
    couldn't read, an issue with no index page where it looked among them, is in the sample's
    gaps."""
    # A built address is a guess, so a move (to www, to a renamed page) is followed.
    http = http or http_client(HTTP_TIMEOUT_S, follow_redirects=True)
    editions, unplaced = _editions(http, since, today)
    gaps = []
    # The feed falls behind at its newest end: this year's page, and last year's for an issue
    # of late December that the feed doesn't have yet.
    for year in range(max(since.year, today.year - 1), today.year + 1):
        gaps += _year(http, year, editions)
    oldest = min(edition.day for edition in editions.values())
    if oldest > since:
        gaps.append(
            f"the oldest issue found is {oldest.isoformat()}, "
            "so anything published before it isn't counted"
        )
    if unplaced:
        gaps.append(
            f"{unplaced} of the feed's items dated in the window link no issue this reader "
            "can place"
        )
    wanted = sorted(
        ((issue, edition) for issue, edition in editions.items() if since <= edition.day <= today),
        key=lambda found: (found[1].day, found[0]),
        reverse=True,
    )
    if len(wanted) > MAX_ISSUES:
        gaps.append(f"only the newest {MAX_ISSUES} of {len(wanted)} issues were read")
        wanted = wanted[:MAX_ISSUES]
    # Each regulation an extra edition publishes, by its kind and number, with the edition's day:
    # every extra edition the feed or a year's page lists, in the window or not.
    extras = [
        (edition.day, KINDS[kind], int(number))
        for edition in editions.values()
        for kind, number in edition.regulations
    ]
    regulations: dict[str, Instrument] = {}
    for issue, edition in wanted:
        found, missing = (
            _extra(http, issue, edition) if edition.regulations else _issue(http, issue, edition)
        )
        gaps += missing
        for regulation in found:
            # A number with no year on the page ("SOR 246") is the same regulation only
            # within its issue: next year's SOR 246 is another one.
            known = regulation.id if "/" in regulation.id else f"{regulation.id} in {issue}"
            if not edition.regulations and _relisted(regulation, edition.day, extras):
                continue
            regulations.setdefault(known, regulation)
    return Sample(since, today, list(regulations.values()), not gaps, None, CANADA, tuple(gaps))


def _editions(http: httpx.Client, since: date, today: date) -> tuple[dict[str, _Edition], int]:
    """Each edition the feed lists, by its folder, and how many of the feed's items dated in
    the window fit no edition. An edition's index page is at the address the feed gives when
    the feed links a page that isn't one of its regulations, and at an address built from the
    folder when it links something else (the issue's PDF, say)."""
    resp = http.get(FEED)
    resp.raise_for_status()
    # As a stream: feedparser takes a bare string for an address or a file name.
    feed = feedparser.parse(io.BytesIO(resp.content)) if resp.content.strip() else None
    entries = list(feed.entries) if feed is not None and feed.get("version") else []
    editions: dict[str, _Edition] = {}
    unplaced = 0
    for entry in entries:
        for address in (str(entry.get("link") or "").strip(), str(entry.get("id") or "").strip()):
            m = ISSUE.search(address)
            try:
                day = date.fromisoformat(m[3]) if m else None
            except ValueError:
                day = None
            if not m or not day:
                continue
            if (m[4] or "").lower() != "c":  # a consolidated index isn't an issue
                _place(editions, address, m, day)
            break
        else:
            published = entry.get("published_parsed")
            if published and since <= date(*published[:3]) <= today:
                unplaced += 1
    if not editions:
        raise UnexpectedAnswerError("gazette.gc.ca answered no feed of Canada Gazette Part II")
    return editions, unplaced


def _relisted(regulation: Instrument, day: date, extras: list[tuple[date, str, int]]) -> bool:
    """Whether a regulation on a regular issue's index was published before, by an extra
    edition: the index lists it again (SOR/2026-242: the extra edition of 7 December 2026, then
    the issue of 16 December). It is counted from the extra edition when that is in the window,
    and not at all when it was published before the window."""
    m = ID.match(regulation.id)
    if not m:
        return False
    return any(
        kind == m[1] and number == int(m[2]) and day - RELISTED_WITHIN <= published < day
        for published, kind, number in extras
    )


def _year(http: httpx.Client, year: int, editions: dict[str, _Edition]) -> list[str]:
    """Add the editions on the page of a year's issues to those from the feed, and say what
    couldn't be read of it. A page that isn't there is a gap only once the feed lists an issue
    of that year: until a year's first issue, it has no page."""
    address = YEAR.format(year=year)
    resp = http.get(address)
    if absent := _absent(resp):
        if any(edition.day.year == year for edition in editions.values()):
            return [f"the page of {year}'s issues isn't at {address} ({absent})"]
        return []
    links = _Links()
    links.feed(resp.text)
    links.close()
    placed = False
    for href in links.hrefs:
        link = str(resp.url.join(href))
        m = ISSUE.search(link)
        try:
            day = date.fromisoformat(m[3]) if m else None
        except ValueError:
            day = None
        if m and day and (m[4] or "").lower() != "c":
            _place(editions, link, m, day, own=True)
            placed = True
    return [] if placed else [f"the page of {year}'s issues lists no edition this reader can find"]


def _place(
    editions: dict[str, _Edition],
    address: str,
    folder: re.Match[str],
    day: date,
    *,
    own: bool = False,
) -> None:
    """Add what a link of the feed's or of a year's page leads to, to its edition: the
    edition's index page, or one of an extra edition's regulations. A link on the year's page
    (`own`) is the site's own, so its address is taken over the feed's, which is kept by hand
    and has been misspelt."""
    theirs = PAGE_ADDRESS.fullmatch(address)
    regulation = REGULATION_PAGE.search(address)
    index = INDEX.format(year=folder[1], issue=folder[2])
    edition = editions.setdefault(
        _edition(folder), _Edition(day, address if theirs and not regulation else index)
    )
    if theirs and not regulation and own:
        edition.page = address
    if regulation:
        kind, number = _key(regulation)
        built = REGULATION.format(year=folder[1], issue=folder[2], kind=kind, number=number)
        if theirs and own:
            edition.regulations[(kind, number)] = address
        else:
            edition.regulations.setdefault((kind, number), address if theirs else built)


def _edition(folder: re.Match[str]) -> str:
    """An edition's folder in one spelling, whichever way a link writes it: the feed has
    written 2025-03-15x2 for the site's 2025-03-15-x2."""
    rest = folder[2][len(folder[3]) :].lstrip("-")
    return f"{folder[3]}-{rest}" if rest else folder[3]


def _key(page: re.Match[str]) -> tuple[str, str]:
    """A regulation's kind and number from its page's name."""
    return ("si-tr" if page[1].lower() == "si-tr" else "sor-dors", page[2])


def _absent(resp: httpx.Response) -> str | None:
    """Why an answer isn't the page asked for, or None when it is. A wrong guess at one
    address isn't a failing Gazette. Nor is a redirect that is left over: one a client didn't
    follow, or one that led nowhere. A failing Gazette raises."""
    if resp.is_client_error or resp.is_redirect:
        return str(resp.status_code)
    resp.raise_for_status()
    return "the site's not-found page" if NOT_FOUND.search(resp.text) else None


def _issue(http: httpx.Client, issue: str, edition: _Edition) -> tuple[list[Instrument], list[str]]:
    """The regulations on an issue's index page, and what couldn't be read of it."""
    resp = http.get(edition.page)
    if absent := _absent(resp):
        return [], [f"the issue of {issue} has no index page at {edition.page} ({absent})"]
    found, untitled = _regulations(resp.text, edition.day, str(resp.url))
    if not found and not untitled:
        return [], [f"the issue of {issue} lists no regulation this reader can find"]
    if untitled:
        return found, [
            f"{untitled} of the {len(found) + untitled} regulations in the issue of {issue} "
            "have no title this reader can find"
        ]
    return found, []


def _extra(http: httpx.Client, issue: str, edition: _Edition) -> tuple[list[Instrument], list[str]]:
    """The regulations of an extra edition, each read at its own page, and what couldn't be."""
    found, gaps = [], []
    for (kind, number), address in edition.regulations.items():
        resp = http.get(address)
        absent = _absent(resp)
        named = f"{address.rsplit('/', 1)[0]}/{kind}{number}-eng.html"
        if absent and named != address:  # the feed misspelt the page's name
            resp = http.get(named)
            absent = _absent(resp)
        which = f"the extra issue of {issue} publishes {KINDS[kind]} {int(number)}"
        if absent:
            gaps.append(f"{which}, and its page isn't at {address} ({absent})")
            continue
        if headed := _heading(resp.text, kind, number):
            found.append(Instrument(*headed, edition.day, str(resp.url)))
        else:
            gaps.append(f"{which}, and its page's heading doesn't give its title and number")
    return found, gaps


def _heading(page: str, kind: str, number: str) -> tuple[str, str] | None:
    """A regulation's number and title from its own page's main heading, when the heading
    carries both."""
    headings = _Headings()
    headings.feed(page)
    headings.close()
    for words in map(_words, headings.all):
        own = _own(words, kind, number)
        name = _title(words, kind, number)
        if own and name:
            return own[0][0], name
    return None


def _regulations(page: str, published: date, address: str) -> tuple[list[Instrument], int]:
    """The regulations an issue's index page links to, in its order, and how many more it
    links to with no title to be found. An erratum is neither: it corrects a regulation, and
    publishes none. Each one's page is its link, read from the index page's `address`."""
    index = _Index()
    index.feed(page)
    index.close()
    titled: dict[tuple[str, str], Instrument] = {}
    seen: set[tuple[str, str]] = set()
    for link in index.links:
        key = (link.kind, link.number)
        # The number is after the link: in the blocks around the link that hold no other
        # regulation's, smallest first. A link can hold it too.
        texts = [_words(link.text)]
        block = link.block
        while block is not None and len(block.regulations) == 1:
            texts.append(_words(block.text))
            block = block.parent
        numbered = [(text, own[0]) for text in texts if (own := _own(text, *key))]
        # After the number, so that a title with the word in it is still a regulation's.
        if any(ERRATUM.search(text[number.end() :]) for text, number in numbered):
            continue
        seen.add(key)
        name = _natural(_title(_words(link.title), *key))
        if key in titled or not name:
            continue
        number = numbered[0][1][0] if numbered else f"{KINDS[link.kind]} {int(link.number)}"
        titled[key] = Instrument(number, name, published, urljoin(address, link.href))
    return list(titled.values()), len(seen) - len(titled)


def _words(parts: list[str]) -> str:
    return " ".join("".join(parts).split())


def _own(text: str, kind: str, number: str) -> list[re.Match[str]]:
    """Where a regulation's registration number is written in some words. The year in the
    number comes from the page: an issue in January publishes December's regulations."""
    return [m for m in NUMBER.finditer(text) if m[1] == KINDS[kind] and int(m[3]) == int(number)]


def _title(text: str, kind: str, number: str) -> str:
    """A regulation's title from words that may hold its number too."""
    for m in reversed(_own(text, kind, number)):
        text = text[: m.start()] + " " + text[m.end() :]
    return " ".join(text.split()).strip(" -\u2013\u2014:\u00b7|,;")


def _natural(title: str) -> str:
    """A title in the order it is read in: the index writes "Employment Equity Regulations —
    Regulations Amending the" for the Regulations Amending the Employment Equity Regulations.
    A title with a dash of its own, whose last part doesn't lead anywhere, is left as it is."""
    m = SORTED_TITLE.match(title)
    return f"{m['lead']} {m['subject']}" if m else title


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
    href: str = ""  # as the page writes it
    text: list[str] = field(default_factory=list)
    title: list[str] = field(default_factory=list)  # its words before its first line break
    broken: bool = False


_BLOCKS = {"p", "li"}
_CONTAINERS = {"ul", "ol"}
# A start tag that ends an open paragraph, and a tag that parts two words.
_ENDS_P = _BLOCKS | _CONTAINERS | {"div", "section", "table", "dl", "dt", "dd", "h1", "h2", "h3"}
_PARTS_WORDS = _ENDS_P | {"tr", "td", "th", "br"}


class _Index(HTMLParser):
    """The links to regulations on an index page, each with the blocks it sits in. End tags
    HTML lets a page leave out (</p>, </li>) are allowed for. An entry the page has
    commented out isn't read."""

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
        if tag == "br" and self._link is not None:
            self._link.broken = True
        if tag in _ENDS_P:
            self._close("p", {"li"} | _CONTAINERS)
        if tag == "li":
            self._close("li", _CONTAINERS)
        if tag in _BLOCKS:
            self._open.append((tag, _Block(self._innermost())))
        elif tag in _CONTAINERS:
            self._open.append((tag, None))
        elif tag == "a":
            self._follow((dict(attrs).get("href") or "").split("#")[0].split("?")[0])

    def _follow(self, href: str) -> None:
        """Start a link, when it is one to a regulation's page."""
        m = REGULATION_PAGE.search(href)
        if m:
            self._link = _Link(*_key(m), self._innermost(), href)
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
            if not self._link.broken:
                self._link.title.append(data)
        for _, block in self._open:
            if block is not None:
                block.text.append(data)


class _Links(HTMLParser):
    """Where each link on a page leads, as written."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.hrefs: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a" and (href := dict(attrs).get("href")):
            self.hrefs.append(href.split("#")[0].split("?")[0].strip())


class _Headings(HTMLParser):
    """The words of each main heading (h1) on a page."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.all: list[list[str]] = []
        self._in = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "h1":
            self._in = True
            self.all.append([])
        elif tag == "br" and self._in:
            self.all[-1].append(" ")

    def handle_endtag(self, tag: str) -> None:
        if tag == "h1":
            self._in = False

    def handle_data(self, data: str) -> None:
        if self._in:
            self.all[-1].append(data)
