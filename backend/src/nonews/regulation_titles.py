"""A sample of Australia's regulation titles, for the editor: `nonews regulation-titles` (#289).

Regulations aren't a source. Australia's Federal Register of Legislation registers about seven
legislative instruments a day, about half of them routine by their titles alone (#223's source
check). Before they could be a source, a list of routine titles has to come from a few months
of real titles, as Chicago's did (sources.CHICAGO_ROUTINE). This command reads those titles
from the register's API, the one national_laws.py reads Acts from, and counts how many each
candidate rule would reject. Then it lists the titles no rule matches: what the classifier
would be sent, to judge whether they're worth a source and to find rules still missing.

It calls no classifier, reads no database and stores nothing. The candidate rules (CANDIDATES)
are the titles #223's source check found routine among the 60 instruments registered since
1 December 2026. They are applied to nothing else.

Canada's regulations (Canada Gazette Part II) aren't read: its feed has one item per issue, so
they need a reader of each issue's index page and each regulation's page (#222).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

import httpx

from .fetch import clean_text, http_client
from .national_laws import AUSTRALIA_TITLES, HTTP_TIMEOUT_S, UnexpectedAnswerError, get_json

PAGE = 100  # titles asked for in a request
MAX_PAGES = 100  # requests: two years of instruments, if the register caps a page at 50

# A title can match more than one. Names are for the report.
CANDIDATES: dict[str, re.Pattern[str]] = {
    name: re.compile(pattern, re.IGNORECASE)
    for name, pattern in {
        "reporting standard determinations": r"\(reporting standard\) determination",
        "prudential standard determinations": r"\(prudential standard\) determination",
        "Financial Framework (Supplementary Powers)": (
            r"^Financial Framework \(Supplementary Powers\) Amendment"
        ),
        "charges, levies and fees": r"\(Charges\)|\bLevy\b|\bFees\b",
        "Defence Determinations": r"^Defence Determination\b",
        "repeals": r"\bRepeals? (Instrument|Determination)\b",
        "sunsetting": r"\bSunsetting\b",
        "notices under a section": r"^Notice under section\b",
    }.items()
}


@dataclass(frozen=True)
class Instrument:
    id: str  # the register's, e.g. F2026L01502
    name: str
    registered: date


@dataclass
class Sample:
    since: date
    today: date
    instruments: list[Instrument]  # newest first
    complete: bool  # False: the register had more than could be read
    counted: int | None  # how many the register says there are, when it says

    @property
    def days(self) -> int:
        return (self.today - self.since).days

    def matching(self, rule: str) -> list[Instrument]:
        return [i for i in self.instruments if CANDIDATES[rule].search(i.name)]

    @property
    def unmatched(self) -> list[Instrument]:
        return [i for i in self.instruments if not rules_matching(i.name)]


def rules_matching(name: str) -> list[str]:
    return [rule for rule, pattern in CANDIDATES.items() if pattern.search(name)]


def read(since: date, today: date, http: httpx.Client | None = None) -> Sample:
    """The legislative instruments registered since `since`, a page at a time. Raises
    httpx.HTTPError when the register fails, and UnexpectedAnswerError for an answer it can't
    read.

    A page shorter than was asked for isn't taken as the last: a service may cap its pages
    below $top. The sample is whole when the register's own count has been received, or, where
    it gives no count, when a page comes back empty."""
    http = http or http_client(HTTP_TIMEOUT_S)
    # The register keeps Canberra times with no offset, and answers 400 to a time with one.
    start = f"{since.isoformat()}T00:00:00"
    instruments: dict[str, Instrument] = {}
    received: set[str] = set()  # every record's id, readable or not
    rows = 0
    counted: int | None = None
    complete = False
    for _ in range(MAX_PAGES):
        body = get_json(
            http,
            AUSTRALIA_TITLES,
            {
                "$filter": (
                    f"collection eq 'LegislativeInstrument' and asMadeRegisteredAt ge {start}"
                ),
                "$select": "id,name,asMadeRegisteredAt,collection",
                "$orderby": "asMadeRegisteredAt desc",
                "$count": "true",
                "$top": str(PAGE),
                "$skip": str(rows),
            },
        )
        titles = body.get("value") if isinstance(body, dict) else None
        if not isinstance(titles, list):
            raise UnexpectedAnswerError(
                "The Federal Register of Legislation answered the wrong shape"
            )
        if isinstance(body.get("@odata.count"), int):
            counted = body["@odata.count"]
        ids = {str(t.get("id")) if isinstance(t, dict) else repr(t) for t in titles}
        fresh = ids - received
        received |= ids
        rows += len(titles)
        for t in titles:
            if (i := _instrument(t)) and i.id not in instruments:
                instruments[i.id] = i
        if not titles or (counted is not None and len(received) >= counted):
            complete = counted is None or len(received) >= counted
            break
        if not fresh:  # the same page again: the register ignored $skip
            break
    return Sample(since, today, list(instruments.values()), complete, counted)


def _instrument(title: object) -> Instrument | None:
    if not isinstance(title, dict) or title.get("collection") != "LegislativeInstrument":
        return None
    name = clean_text(title.get("name"))
    try:
        registered = date.fromisoformat(str(title.get("asMadeRegisteredAt") or "")[:10])
    except ValueError:
        return None
    if not title.get("id") or not name:
        return None
    return Instrument(str(title["id"]), name, registered)


def format_sample(s: Sample, *, matched: bool = False) -> str:
    """The counts, then the titles no rule matches; with `matched`, the titles each rule
    matches instead, to see whether a rule catches anything that matters."""
    total = len(s.instruments)
    if not total:
        return (
            f"No legislative instruments registered since {s.since.isoformat()}, "
            "by the Federal Register of Legislation's API."
        )
    left = s.unmatched
    per_day = total / s.days if s.days else 0.0
    left_per_day = len(left) / s.days if s.days else 0.0
    lines = [
        f"Australia's legislative instruments registered since {s.since.isoformat()} "
        f"({s.days} days): {total}, about {per_day:.1f} a day",
        "",
        "Candidate title rules (#289; a title can match more than one):",
    ]
    width = max(len(rule) for rule in CANDIDATES)
    lines += [f"  {rule:<{width}}  {len(s.matching(rule)):>5}" for rule in CANDIDATES]
    lines += [
        f"  {'any of them':<{width}}  {total - len(left):>5}  ({(total - len(left)) / total:.0%})",
        f"  {'none: left for the classifier':<{width}}  {len(left):>5}  "
        f"(about {left_per_day:.1f} a day)",
    ]
    if not s.complete:
        more = f" of the {s.counted} it counts" if s.counted else ""
        lines += [
            "",
            f"! Not the whole window: the register gave only these {total}{more}. Try fewer days.",
        ]
    if matched:
        for rule in CANDIDATES:
            hits = s.matching(rule)
            if hits:
                lines += ["", f"Matched by {rule} ({len(hits)}):", *_listed(hits)]
    else:
        lines += ["", f"Matched by no rule ({len(left)}), newest first:", *_listed(left)]
    return "\n".join(lines)


def _listed(instruments: list[Instrument]) -> list[str]:
    return [f"  {i.registered.isoformat()}  {i.name}  [{i.id}]" for i in instruments]
