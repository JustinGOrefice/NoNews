"""Balance counts and silent-gap checks for the editor (Philosophy 2.1 and 2.3): `nonews balance`.

The tagger (tagger.py) tags each published Decisions and Good News story with the side of
whoever decided (decided_by) and whose cause the outcome advances (advances). Over a rolling 30-day
window, a split past 60/40 calls for a review of the sources first, then of ranking. Never by
letting in stories that would otherwise be rejected. Below 20 tagged stories the split is only
reported: small samples swing too much. Branches, levels of government and countries are
counted as coverage spread, not balance targets.

A topic may have a silent gap when its reject rate is 25 points or more above the overall rate,
or when it has no published stories while its articles are still coming in.

For the editor only until the counts have been checked on live data; nothing here is public yet.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Protocol

WINDOW = timedelta(days=30)
MIN_TAGGED = 20  # fewer stories with a side than this: report, don't act
MAX_SHARE = 0.6  # one side's share past this triggers a review
GAP_POINTS = 0.25  # a topic's reject rate this far above the overall rate


class BalanceStore(Protocol):
    """What the report needs from the store."""

    def balance_rows(self, since: datetime) -> list[dict[str, Any]]:
        """Published Decisions and Good News since a date, with their hidden tags."""

    def topic_rows(self, since: datetime) -> list[tuple[bool, list[str]] | None]:
        """(included, tagger topics) for judged articles since a date; None if not tagged yet."""


@dataclass
class Split:
    """Left against right, for one of the two side tags."""

    counts: Counter[str]

    @property
    def sided(self) -> int:
        return self.counts["left"] + self.counts["right"]

    @property
    def left_share(self) -> float | None:
        return self.counts["left"] / self.sided if self.sided else None

    @property
    def status(self) -> str:
        share = self.left_share
        if share is None or self.sided < MIN_TAGGED:
            return f"reported only: fewer than {MIN_TAGGED} stories with a side"
        if max(share, 1 - share) > MAX_SHARE:
            return "REVIEW: past 60/40. Check the sources first, then ranking"
        return "within 60/40"


@dataclass
class TopicGap:
    topic: str
    judged: int
    included: int
    reject_rate: float
    reason: str


@dataclass
class Report:
    since: datetime
    stories: int
    untagged: int  # of those, waiting for the tagger: not in the side counts yet
    decided_by: Split
    advances: Split
    bodies: Counter[str]
    levels: Counter[str]
    countries: Counter[str]
    overall_reject_rate: float | None
    untagged_judged: int  # judged articles waiting for the tagger: not in the gap check yet
    gaps: list[TopicGap] = field(default_factory=list)


def level(regions: list[str]) -> str:
    """Where a story's decision applies: a state or province, a country, or several."""
    if any("-" in r for r in regions):
        return "state or province"
    if "eu" in regions or len(regions) > 1:
        return "international"
    return "national" if regions else "not stated"


def report(store: BalanceStore, now: datetime, window: timedelta = WINDOW) -> Report:
    since = now - window
    rows = store.balance_rows(since)
    countries: Counter[str] = Counter()
    for r in rows:
        countries.update({c.split("-")[0] for c in r["regions"]})
    decisions = [r for r in rows if r["category"] == "decisions"]
    tagged = [r for r in rows if r["tagged"]]
    topic_rows = store.topic_rows(since)
    judged = [t for t in topic_rows if t is not None]
    overall = sum(not inc for inc, _ in judged) / len(judged) if judged else None
    return Report(
        since=since,
        stories=len(rows),
        untagged=len(rows) - len(tagged),
        decided_by=Split(Counter(r["decided_by"] for r in tagged)),
        advances=Split(Counter(r["advances"] for r in tagged)),
        bodies=Counter(r["body"] for r in decisions if r["tagged"]),
        levels=Counter(level(r["regions"]) for r in decisions),
        countries=countries,
        overall_reject_rate=overall,
        untagged_judged=len(topic_rows) - len(judged),
        gaps=topic_gaps(judged, overall),
    )


def topic_gaps(judged: list[tuple[bool, list[str]]], overall: float | None) -> list[TopicGap]:
    seen: Counter[str] = Counter()
    kept: Counter[str] = Counter()
    for included, topics in judged:
        for t in set(topics):
            seen[t] += 1
            kept[t] += included
    gaps = []
    for topic, n in seen.items():
        rate = 1 - kept[topic] / n
        if kept[topic] == 0:
            reason = "no published stories while its articles keep coming in"
        elif overall is not None and rate - overall >= GAP_POINTS:
            reason = f"rejected {rate - overall:.0%} more often than overall"
        else:
            continue
        gaps.append(TopicGap(topic, n, kept[topic], rate, reason))
    return sorted(gaps, key=lambda g: (-g.reject_rate, -g.judged, g.topic))


def format_report(r: Report) -> str:
    def split_line(name: str, s: Split) -> str:
        c = s.counts
        share = s.left_share
        pct = (
            f"{share:.0%} left / {1 - share:.0%} right" if share is not None else "no sided stories"
        )
        others = ", ".join(f"{k} {v}" for k, v in sorted(c.items()) if k not in ("left", "right"))
        return (
            f"{name}: left {c['left']}, right {c['right']} ({pct}); {others or 'no others'}\n"
            f"  {s.status}"
        )

    def counts(c: Counter[str]) -> str:
        return ", ".join(f"{k} {v}" for k, v in c.most_common()) or "none"

    waiting = f" ({r.untagged} not tagged yet, left out below)" if r.untagged else ""
    lines = [
        f"Balance since {r.since:%Y-%m-%d}: {r.stories} published Decisions and Good News "
        f"stories{waiting}",
        split_line("Who decided", r.decided_by),
        split_line("Whose cause it advances", r.advances),
        "",
        "Spread of Decisions (not balance targets)",
        f"  bodies: {counts(r.bodies)}",
        f"  levels: {counts(r.levels)}",
        f"  countries: {counts(r.countries)}",
        "",
    ]
    waiting = f"; {r.untagged_judged} not tagged yet, left out" if r.untagged_judged else ""
    if r.overall_reject_rate is None:
        lines.append(f"Silent gaps: no tagged articles in the window{waiting}")
    else:
        lines.append(f"Silent gaps (overall reject rate {r.overall_reject_rate:.0%}{waiting})")
        lines += [
            f"  {g.topic}: {g.reject_rate:.0%} rejected of {g.judged}, {g.included} published: "
            f"{g.reason}"
            for g in r.gaps
        ] or ["  none"]
    return "\n".join(lines)
