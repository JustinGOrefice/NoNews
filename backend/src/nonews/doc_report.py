"""Where the document finder stands, for the editor only: `nonews documents` (#84).

The finder (documents.py) links a Decisions story to the official document behind it when a
database it can search holds that kind of document. It labels the rest `other` (a document
with no database here: another country's regulation, an EU regulation, a city ordinance, a
governor's order) or `none`, and skips them. This report counts the articles the finder covers
by where their lookup stands, and the `other` ones by country and by the issuer the finder
named: which databases would link the most stories if they were added.

The finder only looks up stories from the last 7 days (RETRY_FOR). An older article it never
got to, or identified while its database had no key, is counted apart: it won't be looked up.

Countries come from the classifier's regions, as in `nonews balance`. Issuers are the finder's
own words for them, so one body can appear under more than one name.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Protocol

from .documents import RETRY_FOR

WINDOW = timedelta(days=30)
MAX_ISSUERS = 20  # listed by name; the rest are counted
# Where a lookup stands, in the order listed: (doc_status, has an identification).
STATES = {
    ("found", True): "linked",
    ("not_found", True): "searched, not found",
    ("failed", True): "gave up after failed lookups",
    ("failed", False): "gave up after failed lookups",
    (None, True): "identified, waiting for a key to its database",
    (None, False): "not looked at yet",
}
# No lookup, and published too long ago for the finder to pick it up again (#180).
TOO_OLD = f"never looked up: past the {RETRY_FOR.days} days the finder tries"


class DocumentStore(Protocol):
    """What the report needs from the store."""

    def document_rows(self, since: datetime) -> list[dict[str, Any]]:
        """The finder's articles published since a date: when each was published, its status,
        identification and regions."""


@dataclass
class Report:
    since: datetime
    articles: int
    states: Counter[str]  # where each lookup stands, skipped ones by kind
    countries: Counter[str]  # of the `other` ones
    issuers: Counter[str]  # of the `other` ones


def state(row: dict[str, Any], now: datetime) -> str:
    kind = (row["ref"] or {}).get("kind")
    if row["status"] == "skipped":
        return "skipped as none" if kind == "none" else "skipped as other"
    if row["status"] is None and row["published_at"] <= now - RETRY_FOR:
        return TOO_OLD
    return STATES.get((row["status"], row["ref"] is not None), str(row["status"]))


def report(store: DocumentStore, now: datetime, window: timedelta = WINDOW) -> Report:
    since = now - window
    rows = store.document_rows(since)
    states = [state(r, now) for r in rows]
    other = [r for r, s in zip(rows, states, strict=True) if s == "skipped as other"]
    countries: Counter[str] = Counter()
    for r in other:
        countries.update({region.split("-")[0] for region in r["regions"]} or {"not stated"})
    return Report(
        since=since,
        articles=len(rows),
        states=Counter(states),
        countries=countries,
        issuers=Counter(
            ((r["ref"] or {}).get("issuer") or "").strip() or "(not named)" for r in other
        ),
    )


def format_report(r: Report) -> str:
    def counts(c: Counter[str], most: int | None = None) -> str:
        listed = ", ".join(f"{k} {v}" for k, v in c.most_common(most)) or "none"
        rest = len(c) - most if most is not None and len(c) > most else 0
        return f"{listed}, and {rest} more" if rest else listed

    lines = [
        f"Document links since {r.since:%Y-%m-%d}: {r.articles} published Decisions articles "
        "from sources that aren't primary",
    ]
    lines += [f"  {name}: {n}" for name, n in r.states.most_common()]
    other = r.states["skipped as other"]
    lines += [
        "",
        f"Skipped as other: {other} (a document with no database here)",
        f"  by country: {counts(r.countries)}",
        f"  by issuer, in the finder's words: {counts(r.issuers, MAX_ISSUERS)}",
        "A story about more than one country counts under each.",
    ]
    return "\n".join(lines)
