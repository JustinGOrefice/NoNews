"""Balance counts and silent-gap checks for the editor (Philosophy 2.1 and 2.3): `nonews balance`.

The tagger (tagger.py) tags each published Decisions and Good News story with the side of
whoever decided (decided_by) and whose cause the outcome advances (advances). Over a rolling 30-day
window, a split past 60/40 calls for a review of the sources first, then of ranking. Never by
letting in stories that would otherwise be rejected. Below 20 tagged stories the split is only
reported: small samples swing too much. Branches, levels of government and countries are
counted as coverage spread, not balance targets.

Only national and international stories count toward the 60/40 review. State and city decisions
are tagged the same way (a council has the side of the party that controls it) but their split
is reported only: it follows which party runs each place NoNews covers, most big cities being
run by one party, so it is not a choice NoNews makes (issue #91).

A story from a source shown only to one country's readers (another country's Acts, or its
public broadcaster: a scope like "ca") is counted with that country, apart (issue #218). Readers
elsewhere never see the story, so it must not move the split that every reader's stories are
reviewed by. Each country's split gets the same review on its own (owner decision 2026-12-10):
past 60/40 with 20 or more stories with a side, check that country's sources first, then
ranking. The split also follows who governs that country, which the review has to weigh. The
same country's decision from a source everyone reads still counts in the main reviewed split.

Election results have no side (issue #219): the voters decided them, so a wave election is not
a choice NoNews makes. The tagger gives them the body "voters" and no side tags; they show in
the spread of bodies and among the stories with no side.

A topic may have a silent gap when its reject rate is 25 points or more above the overall rate,
or when it has no published stories while its articles are still coming in.

`sample` picks tagged stories for the editor to read against the tagging policy before the
counts go public (issue #90): `nonews balance --sample 30`. It is private, like the tags.

`public` is what readers may see (issue #90): the totals, every topic's reject rate and the
rules, never a story's tags, costs or the silent-gap flags. The API serves it only once the
editor has checked a month of live counts and set NONEWS_PUBLISH_BALANCE=1.
"""

from __future__ import annotations

import hashlib
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Literal, Protocol

WINDOW = timedelta(days=30)
MIN_TAGGED = 20  # fewer stories with a side than this: report, don't act
MAX_SHARE = 0.6  # one side's share past this triggers a review
GAP_POINTS = 0.25  # a topic's reject rate this far above the overall rate
LOCAL_LEVELS = ("state or province", "city")  # sides reported only, never reviewed
CITY_SCOPE_PARTS = 3  # a city council's scope: "us-wa-seattle"
SIDES = ("left", "right")
SAMPLE_GROUPS = ("left", "right", "both sides", "no side")
COUNTRY_SOURCES = "this country's own sources"  # what a country's review looks at first


class BalanceStore(Protocol):
    """What the report needs from the store."""

    def balance_rows(self, since: datetime) -> list[dict[str, Any]]:
        """Published Decisions and Good News since a date, with their hidden tags and the
        source's local scope."""

    def topic_rows(self, since: datetime) -> list[tuple[bool, list[str]] | None]:
        """(included, tagger topics) for judged articles since a date; None if not tagged yet."""

    def tagged_stories(self, since: datetime) -> list[dict[str, Any]]:
        """The tagged stories among balance_rows', with what the tagger read and its tags."""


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
    def state(self) -> Literal["reported_only", "review", "within"]:
        share = self.left_share
        if share is None or self.sided < MIN_TAGGED:
            return "reported_only"
        return "review" if max(share, 1 - share) > MAX_SHARE else "within"

    @property
    def status(self) -> str:
        return self.status_for("the sources")

    def status_for(self, sources: str) -> str:
        """The state in words; `sources` names what a review looks at first."""
        return {
            "reported_only": f"reported only: fewer than {MIN_TAGGED} stories with a side",
            "review": f"REVIEW: past 60/40. Check {sources} first, then ranking",
            "within": "within 60/40",
        }[self.state]


@dataclass
class TopicRate:
    """How often the classifier rejected the articles the tagger gave a topic."""

    topic: str
    judged: int
    included: int

    @property
    def reject_rate(self) -> float:
        return 1 - self.included / self.judged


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
    decided_by: Split  # national and international stories: the ones reviewed past 60/40
    advances: Split
    local: dict[str, tuple[Split, Split]]  # (decided_by, advances) by level: reported only
    # The same, by country, for sources only that country's readers see: each country
    # reviewed past 60/40 on its own
    other_countries: dict[str, tuple[Split, Split]]
    bodies: Counter[str]
    levels: Counter[str]
    countries: Counter[str]
    overall_reject_rate: float | None
    judged: int  # tagged articles the classifier judged: what the overall rate is out of
    untagged_judged: int  # judged articles waiting for the tagger: not in the gap check yet
    gaps: list[TopicGap] = field(default_factory=list)
    topics: list[TopicRate] = field(default_factory=list)  # every topic, by name


def level(regions: list[str], scope: str | None = None) -> str:
    """Where a story's decision applies: a city, a state or province, a country, or several.
    A local source's scope says it first ("us-wa-seattle" is a city council, "us-oh" a state
    legislature); otherwise the classifier's regions."""
    parts = scope.split("-") if scope else []
    if len(parts) == CITY_SCOPE_PARTS:
        return "city"
    if parts[1:] or any("-" in r for r in regions):
        return "state or province"
    if "eu" in regions or len(regions) > 1:
        return "international"
    return "national" if regions else "not stated"


def country_only(scope: str | None) -> str | None:
    """The country whose readers alone see a source's stories ("ca" for Canada's Acts); None
    for a source everyone reads, and for a U.S. state's or city's, which `level` covers."""
    return scope if scope and "-" not in scope and scope != "us" else None


def _splits(rows: list[dict[str, Any]]) -> tuple[Split, Split]:
    return (
        Split(Counter(r["decided_by"] for r in rows)),
        Split(Counter(r["advances"] for r in rows)),
    )


def report(store: BalanceStore, now: datetime, window: timedelta = WINDOW) -> Report:
    since = now - window
    rows = store.balance_rows(since)
    decisions = [r for r in rows if r["category"] == "decisions"]
    # Where decisions were made, like bodies and levels: Good News isn't a decision.
    countries: Counter[str] = Counter()
    for r in decisions:
        countries.update({c.split("-")[0] for c in r["regions"]})
    tagged = [r for r in rows if r["tagged"]]
    everyone = [r for r in tagged if not country_only(r["scope"])]
    by_level = {
        lvl: [r for r in everyone if level(r["regions"], r["scope"]) == lvl] for lvl in LOCAL_LEVELS
    }
    by_country: dict[str, list[dict[str, Any]]] = {}
    for r in tagged:
        if country := country_only(r["scope"]):
            by_country.setdefault(country, []).append(r)
    reviewed = [r for r in everyone if level(r["regions"], r["scope"]) not in LOCAL_LEVELS]
    topic_rows = store.topic_rows(since)
    judged = [t for t in topic_rows if t is not None]
    overall = sum(not inc for inc, _ in judged) / len(judged) if judged else None
    decided_by, advances = _splits(reviewed)
    return Report(
        since=since,
        stories=len(rows),
        untagged=len(rows) - len(tagged),
        decided_by=decided_by,
        advances=advances,
        local={lvl: _splits(rs) for lvl, rs in by_level.items() if rs},
        other_countries={c: _splits(rs) for c, rs in sorted(by_country.items())},
        bodies=Counter(r["body"] for r in decisions if r["tagged"]),
        levels=Counter(level(r["regions"], r["scope"]) for r in decisions),
        countries=countries,
        overall_reject_rate=overall,
        judged=len(judged),
        untagged_judged=len(topic_rows) - len(judged),
        gaps=topic_gaps(judged, overall),
        topics=topic_rates(judged),
    )


def topic_rates(judged: list[tuple[bool, list[str]]]) -> list[TopicRate]:
    """Every topic the tagger gave a judged article, by name: no order that ranks them."""
    seen: Counter[str] = Counter()
    kept: Counter[str] = Counter()
    for included, topics in judged:
        for t in set(topics):
            seen[t] += 1
            kept[t] += included
    return [TopicRate(t, seen[t], kept[t]) for t in sorted(seen)]


def topic_gaps(judged: list[tuple[bool, list[str]]], overall: float | None) -> list[TopicGap]:
    gaps = []
    for t in topic_rates(judged):
        if t.included == 0:
            reason = "no published stories while its articles keep coming in"
        elif overall is not None and t.reject_rate - overall >= GAP_POINTS:
            reason = f"rejected {t.reject_rate - overall:.0%} more often than overall"
        else:
            continue
        gaps.append(TopicGap(t.topic, t.judged, t.included, t.reject_rate, reason))
    return sorted(gaps, key=lambda g: (-g.reject_rate, -g.judged, g.topic))


def sample_group(story: dict[str, Any]) -> str:
    """Which side a story's two side tags name: one, both, or neither. Both: the tagger's
    "both" for who decided (a law passed with both sides' support), or one tag for each side."""
    named = {story["decided_by"], story["advances"]}
    sides = set(SIDES) if "both" in named else named & set(SIDES)
    return "both sides" if len(sides) > 1 else next(iter(sides), "no side")


def sample(
    store: BalanceStore, now: datetime, size: int, window: timedelta = WINDOW
) -> tuple[dict[str, list[dict[str, Any]]], int]:
    """Up to `size` tagged stories from the window to read against the tagging policy, by the
    side their tags name, and how many tagged stories there were to pick from. The groups get
    equal shares, so both sides are read however lopsided the window is; a group with too few
    stories leaves its places to the others. The pick is by a hash of each story's id: no
    one's choice, and the same stories each time the command runs over the same window."""
    stories = store.tagged_stories(now - window)
    waiting = {
        group: sorted(
            (s for s in stories if sample_group(s) == group),
            key=lambda s: hashlib.sha256(s["id"].encode()).hexdigest(),
            reverse=True,  # popped from the end: lowest hash first
        )
        for group in SAMPLE_GROUPS
    }
    picked: dict[str, list[dict[str, Any]]] = {group: [] for group in SAMPLE_GROUPS}
    left = min(size, len(stories))
    while left > 0:
        for group in SAMPLE_GROUPS:
            if left > 0 and waiting[group]:
                picked[group].append(waiting[group].pop())
                left -= 1
    return picked, len(stories)


def format_sample(picked: dict[str, list[dict[str, Any]]], total: int, since: datetime) -> str:
    count = sum(len(stories) for stories in picked.values())
    shares = ", ".join(f"{len(stories)} {group}" for group, stories in picked.items())
    lines = [
        f"Sample of tagged stories since {since:%Y-%m-%d}: {count} of {total} ({shares})",
        "Check each story's tags against backend/src/nonews/tagging_policy.md and, for who governs",
        "a country, backend/src/nonews/who_governs.md. The tagger read the source's own headline",
        "and summary, shown here, not NoNews's rewrite.",
    ]
    for group, stories in picked.items():
        if not stories:
            continue
        lines += ["", f"Tagged {group}"]
        for s in stories:
            lines += [
                f"  {s['id']}  {s['published_at'][:10]}  {s['source_id']}  {s['category']}",
                f"    decided by {s['decided_by']}, advances {s['advances']}, body {s['body']}",
                f"    headline: {s['title']}",
                f"    summary: {s['description'] or '(none)'}",
            ]
    return "\n".join(lines)


def public(r: Report) -> dict[str, Any]:
    """What readers may see (#90): totals and rules only. Never a story's tags, costs, or the
    silent-gap flags, which stay with the editor (Philosophy 2.3)."""

    def split(s: Split) -> dict[str, Any]:
        return {
            "counts": dict(sorted(s.counts.items())),
            "sided": s.sided,
            "left_share": s.left_share,
            "state": s.state,
        }

    def counts(c: Counter[str]) -> dict[str, int]:
        return dict(c.most_common())

    return {
        "since": r.since.isoformat(),
        "window_days": WINDOW.days,
        "rules": {"min_sided": MIN_TAGGED, "max_share": MAX_SHARE},
        "stories": r.stories,
        "untagged": r.untagged,
        "national": {"decided_by": split(r.decided_by), "advances": split(r.advances)},
        "local": [
            {"level": lvl, "decided_by": split(decided), "advances": split(advanced)}
            for lvl, (decided, advanced) in r.local.items()
        ],
        "other_countries": [
            {"country": c, "decided_by": split(decided), "advances": split(advanced)}
            for c, (decided, advanced) in r.other_countries.items()
        ],
        "spread": {
            "bodies": counts(r.bodies),
            "levels": counts(r.levels),
            "countries": counts(r.countries),
        },
        "topics": {
            "overall_reject_rate": r.overall_reject_rate,
            "judged": r.judged,
            "items": [
                {"topic": t.topic, "judged": t.judged, "published": t.included} for t in r.topics
            ],
        },
    }


def format_report(r: Report) -> str:
    def sides(s: Split) -> str:
        c = s.counts
        share = s.left_share
        pct = (
            f"{share:.0%} left / {1 - share:.0%} right" if share is not None else "no sided stories"
        )
        others = ", ".join(f"{k} {v}" for k, v in sorted(c.items()) if k not in ("left", "right"))
        return f"left {c['left']}, right {c['right']} ({pct}); {others or 'no others'}"

    def counts(c: Counter[str]) -> str:
        return ", ".join(f"{k} {v}" for k, v in c.most_common()) or "none"

    waiting = f" ({r.untagged} not tagged yet, left out below)" if r.untagged else ""
    lines = [
        f"Balance since {r.since:%Y-%m-%d}: {r.stories} published Decisions and Good News "
        f"stories{waiting}",
        "National and international stories (reviewed past 60/40)",
        f"  Who decided: {sides(r.decided_by)}",
        f"    {r.decided_by.status}",
        f"  Whose cause it advances: {sides(r.advances)}",
        f"    {r.advances.status}",
        "",
    ]
    if r.local:
        lines.append("Local stories (reported only: the split follows which party runs each place)")
        for lvl, (decided, advanced) in r.local.items():
            lines += [
                f"  {lvl}: who decided {sides(decided)}",
                f"  {' ' * len(lvl)}  whose cause it advances {sides(advanced)}",
            ]
        lines.append("")
    if r.other_countries:
        lines.append(
            "Other countries' own sources (shown only to readers there: each country "
            "reviewed past 60/40 on its own)"
        )
        for country, (decided, advanced) in r.other_countries.items():
            pad = " " * len(country)
            lines += [
                f"  {country}: who decided {sides(decided)}",
                f"  {pad}    {decided.status_for(COUNTRY_SOURCES)}",
                f"  {pad}  whose cause it advances {sides(advanced)}",
                f"  {pad}    {advanced.status_for(COUNTRY_SOURCES)}",
            ]
        lines.append("")
    lines += [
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
