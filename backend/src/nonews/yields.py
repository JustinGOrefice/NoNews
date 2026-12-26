"""What each source yields for its classifier cost, for the editor only: `nonews sources` (#115).

Every article that reaches the classifier costs a call whether it's published or not, so what
NoNews costs follows which sources it reads and how much of each it publishes. For each source,
over the articles fetched in a window:

- fetched: articles taken in;
- rejected before the classifier: by the keyword prefilter (prefilter.py), and for local sources
  by the title rules and the Haiku screen (local_screen.py);
- waiting: no verdict stored yet, and an ingest would classify it (Store.pending). In a batch, a
  rejection is stored at once but an accepted story only after its review, so while an ingest
  runs the include rate counts mostly rejections, and the accepted stories are in this column;
- classified, and included: the classifier's verdicts. The include rate is included / classified;
- estimated cost: the window's real average cost of a classify call and of a review call (from
  api_usage), times the source's classified and included counts, and that per published story.
  The average is per call, not the window's spend per article fetched in it: the spend also
  holds calls for articles fetched before the window or still waiting, which made a short
  window's costs too high.

With one average cost per article for every source, cost per published story falls as the include
rate rises, so the worst sources, listed first, are those with the lowest include rate.

The source criteria (wiki: Editorial Policy Review) look again at a source whose include rate stays
under about 5% for a month: those are marked. Final scores aren't listed: they're never
classified.

`nonews sources --verdicts <source id>` lists one source's articles instead, newest first: what
the classifier read (the source's own title and description) and what became of each. It is how
a trial of a new source is read (#288): whether a thin description, such as an Act's date of
Royal Assent, is enough to judge it by, and which titles a rule could reject for free.

Sources whose latest fetch failed are listed apart, with the date they started failing and the
error: the criteria also drop a feed broken for two weeks with no fix in sight, marked here. A
city's daily veto or override check that fails is listed there by itself, since the city's
decisions are read all the same.
Private, like `nonews costs`: never published.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Protocol

from .local_screen import CITY_SOURCE_IDS, ROUTINE_TITLE, SCREENED_OUT
from .prefilter import REASONS as PREFILTER_REASONS
from .sources import SOURCES_BY_ID, Source, us_local

WINDOW = timedelta(days=30)
LOW_RATE = 0.05  # the source criteria's "about 5%"
MIN_CLASSIFIED = 20  # fewer verdicts than this: too few to mark a source
BROKEN_FOR = timedelta(days=14)  # the source criteria's "broken for two weeks"
# A failure older than this means the source isn't being asked any more (its token or key was
# removed), not that it's still failing: the slowest sources are asked once a day.
STILL_ASKED = timedelta(days=2)
GROUPS = ("national", "state", "city", "country")
GROUP_TITLES = {
    "national": "national",
    "state": "state legislatures",
    "city": "city councils",
    "country": "other countries",
}


class YieldStore(Protocol):
    """What the report needs from the store."""

    def source_counts(self, since: datetime, now: datetime) -> list[dict[str, Any]]:
        """Articles fetched since a date, counted by source, status, whether they wait for a
        verdict and, for those rejected without the classifier, the rule that rejected them.
        Final scores left out."""

    def cost_per_call(self, since: datetime) -> dict[str, float | None]:
        """Average dollars of a Claude call since a date, by task (None if all unpriced)."""

    def failing_sources(self) -> list[dict[str, Any]]:
        """Sources whose latest fetch failed, and cities' veto and override checks that did:
        source_id (or the check's key), last_ok (or None), failing_since, last_failed and
        last_error, longest failing first."""


class VerdictStore(Protocol):
    """What the list of one source's verdicts needs from the store."""

    def source_verdicts(self, source_id: str, since: datetime) -> list[dict[str, Any]]:
        """One source's articles fetched since a date, newest first, with what the classifier
        read and what became of each."""


def group(source_id: str) -> str:
    """national, state, city, or country: a source shown only to readers in another country.
    A source no longer on the allowlist counts as national."""
    if source_id in CITY_SOURCE_IDS:
        return "city"
    source: Source | None = SOURCES_BY_ID.get(source_id)
    if not source or not source.scope:
        return "national"
    return "state" if us_local(source.scope) else "country"


@dataclass
class SourceYield:
    source_id: str
    fetched: int = 0
    prefiltered: int = 0  # the keyword prefilter
    title_rules: int = 0  # local sources: routine by its title alone
    screened_out: int = 0  # local sources: the Haiku screen
    waiting: int = 0  # no verdict stored yet, and an ingest would classify it
    classified: int = 0
    included: int = 0
    cost: float | None = None  # estimated classifier cost; None when unknown

    @property
    def group(self) -> str:
        return group(self.source_id)

    @property
    def include_rate(self) -> float | None:
        return self.included / self.classified if self.classified else None

    @property
    def per_story(self) -> float | None:
        return self.cost / self.included if self.cost is not None and self.included else None

    @property
    def low(self) -> bool:
        """Under the source criteria's 5%, on enough verdicts to say so."""
        rate = self.include_rate
        return rate is not None and rate < LOW_RATE and self.classified >= MIN_CLASSIFIED

    def count(self, row: dict[str, Any]) -> None:
        """Take in one row of source_counts. Pending articles that aren't waiting (local items
        no reader wants) and failed ones are fetched, nothing more."""
        n = row["n"]
        self.fetched += n
        if row["waiting"]:
            self.waiting += n
        elif row["rule"] in PREFILTER_REASONS:
            self.prefiltered += n
        elif row["rule"] == ROUTINE_TITLE:
            self.title_rules += n
        elif row["rule"] == SCREENED_OUT:
            self.screened_out += n
        elif row["rule"] is None and row["status"] in ("included", "rejected"):
            self.classified += n
            self.included += n if row["status"] == "included" else 0

    def add(self, other: SourceYield) -> None:
        for name in ("fetched", "prefiltered", "title_rules", "screened_out", "waiting"):
            setattr(self, name, getattr(self, name) + getattr(other, name))
        self.classified += other.classified
        self.included += other.included
        if other.cost is not None:
            self.cost = (self.cost or 0) + other.cost


@dataclass
class Failing:
    source_id: str
    since: datetime  # the first failure after it last worked
    last_ok: datetime | None  # None: it hasn't worked since this was first recorded
    last_tried: datetime  # the latest failure
    error: str  # the latest failure's
    broken: bool  # a source still asked, and failing for BROKEN_FOR or longer
    check: str = ""  # "veto" or "override" when only that check of the city's fails

    @property
    def key(self) -> str:
        """Its row in source_health."""
        return f"{self.check}:{self.source_id}" if self.check else self.source_id

    @property
    def label(self) -> str:
        return f"{self.source_id} {self.check} check" if self.check else self.source_id

    @property
    def worked(self) -> str:
        """When it last worked, to follow the date it started failing. Not kept for a check."""
        if self.check:
            return ""
        return f", last worked {self.last_ok:%Y-%m-%d}" if self.last_ok else ", no success recorded"


@dataclass
class Report:
    since: datetime
    days: int
    sources: list[SourceYield]  # worst first
    classify_each: float | None  # average cost of a classify call; None when unknown
    review_each: float | None  # average cost of a review call; None when unknown
    idle: dict[str, list[str]] = field(default_factory=dict)  # by group: nothing fetched
    failing: list[Failing] = field(default_factory=list)  # still asked; longest failing first
    unasked: list[Failing] = field(default_factory=list)  # not asked since they failed

    def totals(self) -> list[tuple[str, SourceYield]]:
        """One row per group that fetched anything, then all sources together."""
        rows: dict[str, SourceYield] = {}
        for s in self.sources:
            rows.setdefault(s.group, SourceYield(s.group)).add(s)
        out = [(g, rows[g]) for g in GROUPS if g in rows]
        everything = SourceYield("all")
        for _, row in out:
            everything.add(row)
        return [*out, ("all", everything)]


def report(store: YieldStore, now: datetime, window: timedelta = WINDOW) -> Report:
    since = now - window
    sources: dict[str, SourceYield] = {}
    for r in store.source_counts(since, now):
        sources.setdefault(r["source_id"], SourceYield(r["source_id"])).count(r)
    each = store.cost_per_call(since)
    classify_each, review_each = each.get("classify"), each.get("review")
    for s in sources.values():
        if classify_each is not None:
            s.cost = s.classified * classify_each + s.included * (review_each or 0)
    idle: dict[str, list[str]] = {}
    for sid, src in SOURCES_BY_ID.items():
        if sid not in sources and not src.league:
            idle.setdefault(group(sid), []).append(sid)
    ranked = sorted(sources.values(), key=_worst_first)
    failing, unasked = failures(store, now)
    return Report(since, window.days, ranked, classify_each, review_each, idle, failing, unasked)


def failures(store: YieldStore, now: datetime) -> tuple[list[Failing], list[Failing]]:
    """Sources and cities' checks failing now, and the sources not asked since they failed.
    Retired sources left out: they aren't fetched any more. So is a check whose city is itself
    failing, since the city is listed instead, and one with no failure kept within STILL_ASKED:
    its city was failing since, or isn't asked any more."""
    failing: list[Failing] = []
    unasked: list[Failing] = []
    rows = store.failing_sources()
    down = {f["source_id"] for f in rows}
    for f in rows:
        check, _, source_id = f["source_id"].rpartition(":")
        if source_id not in SOURCES_BY_ID:
            continue
        asked = now - f["last_failed"] <= STILL_ASKED
        if check and (not asked or source_id in down):
            continue
        (failing if asked else unasked).append(
            Failing(
                source_id,
                f["failing_since"],
                f["last_ok"],
                f["last_failed"],
                f["last_error"],
                asked and not check and now - f["failing_since"] >= BROKEN_FOR,
                check,
            )
        )
    return failing, unasked


def _worst_first(s: SourceYield) -> tuple[int, float, int, str]:
    """Lowest include rate first (the highest cost per published story), the biggest spenders
    first among equals; sources with nothing classified, which cost nothing, last."""
    rate = s.include_rate
    return (rate is None, rate or 0.0, -s.classified, s.source_id)


def format_report(r: Report) -> str:
    if not r.sources:
        return "\n".join([f"No articles fetched in the last {r.days} days.", *_failing(r)])
    totals = [("all sources" if g == "all" else f"all {GROUP_TITLES[g]}", t) for g, t in r.totals()]
    width = max(*(len(label) for label, _ in totals), *(len(s.source_id) for s in r.sources))
    head = (
        f"{'source':<{width}} {'fetched':>7} {'prefilter':>9} {'titles':>6} {'screen':>6} "
        f"{'waiting':>7} {'classified':>10} {'included':>8} {'rate':>6} {'cost':>9} "
        f"{'per story':>9}"
    )
    lines = [
        f"Sources since {r.since:%Y-%m-%d} (articles fetched in the last {r.days} days), "
        "highest cost per published story first",
        "",
        head,
    ]
    lines += [_row(s.source_id, s, width, local=s.group != "national") for s in r.sources]
    lines.append("")
    lines += [
        _row(label, t, width, local=t.source_id != "national", total=True) for label, t in totals
    ]
    if r.idle:
        lines += ["", f"Nothing fetched: {_idle(r.idle)}."]
    lines += [*_failing(r), "", *_notes(r)]
    return "\n".join(lines)


def _failing(r: Report) -> list[str]:
    """Sources failing now, longest first; those broken for two weeks or more marked !. Then
    those not asked since they failed, which says nothing about the source itself."""
    return _failing_now(r.failing) + _unasked(r.unasked)


def _unasked(unasked: list[Failing]) -> list[str]:
    if not unasked:
        return []
    tried = ", ".join(f"{f.source_id} (last tried {f.last_tried:%Y-%m-%d})" for f in unasked)
    return [
        "",
        f"Not asked since failing ({len(unasked)}): {tried}. NoNews stopped asking: a token or "
        "API key may no longer be set.",
    ]


def _failing_now(failing: list[Failing]) -> list[str]:
    if not failing:
        return []
    width = max(len(f.label) for f in failing)
    lines = ["", f"Failing now ({len(failing)}), longest first:"]
    for f in failing:
        mark = " !" if f.broken else ""
        head = f"  {f.label:<{width}}  since {f.since:%Y-%m-%d}{f.worked}"
        lines.append(f"{head}: {f.error}{mark}")
    broken = sum(f.broken for f in failing)
    if broken:
        lines.append(
            f"! {broken} failing for {BROKEN_FOR.days} days or more. The source criteria (wiki: "
            "Editorial Policy Review) drop a feed broken this long with no fix in sight."
        )
    return lines


def _idle(idle: dict[str, list[str]]) -> str:
    """Sources that fetched nothing, by group. National ones by name: a national feed that
    stays empty is probably broken. A quiet legislature or council is often just out of session.
    Other countries' by name too: there are few of them."""
    parts = []
    for g in GROUPS:
        ids = sorted(idle.get(g, []))
        if ids:
            names = f" ({', '.join(ids)})" if g in ("national", "country") else ""
            parts.append(f"{len(ids)} {GROUP_TITLES[g]}{names}")
    return "; ".join(parts)


def _row(label: str, s: SourceYield, width: int, *, local: bool, total: bool = False) -> str:
    rate = f"{s.include_rate:.1%}" if s.include_rate is not None else "-"
    cost = f"${s.cost:,.2f}" if s.cost is not None else "-"
    per = f"${s.per_story:.4f}" if s.per_story is not None else "-"
    # The title rules and the screen apply only to local sources.
    titles, screen = (str(s.title_rules), str(s.screened_out)) if local else ("-", "-")
    mark = " *" if s.low and not total else ""
    return (
        f"{label:<{width}} {s.fetched:>7} {s.prefiltered:>9} {titles:>6} {screen:>6} "
        f"{s.waiting:>7} {s.classified:>10} {s.included:>8} {rate:>6} {cost:>9} {per:>9}{mark}"
    )


def _notes(r: Report) -> list[str]:
    if r.classify_each is None:
        cost = (
            "Cost: no classify calls recorded in the window (a local model, or none yet), so "
            "there's no cost column. The order still holds: it follows the include rate."
        )
    else:
        review = f"${r.review_each:.4f}" if r.review_each is not None else "nothing"
        cost = (
            f"Cost: ${r.classify_each:.4f} per classified article and {review} per included story "
            "for its review: the average recorded call of each kind in the window (nonews costs), "
            "times each source's counts. Calls for waiting stories and calls made again (a "
            "refusal, an unusable answer, a revised story) aren't added, nor are the Haiku calls "
            "(screen, tags, matching, documents)."
        )
    columns = (
        "Prefilter: the free keyword rules. Titles and screen: local sources only, the free "
        "title rules and the Haiku screen. Rate: included / classified."
    )
    waiting = (
        "Waiting: no verdict stored yet. A rejection counts at once, but a story the classifier "
        "accepts counts only after its review, so while an ingest runs the rate can read low, "
        "even 0.0%. State, city and country items no reader there wants yet aren't in it."
    )
    notes = [columns, waiting, cost]
    flagged = sum(s.low for s in r.sources)
    if flagged:
        notes.append(
            f"* {flagged} under {LOW_RATE:.0%} on at least {MIN_CLASSIFIED} verdicts. The source "
            "criteria (wiki: Editorial Policy Review) look again at one that stays there for a "
            "month."
        )
    return notes


@dataclass
class Judged:
    """One article of a source, and what became of it."""

    id: str
    published: str  # ISO date and time
    title: str  # the source's own, as the classifier read it
    description: str
    outcome: str  # included | rejected | unclassified | waiting | failed
    detail: str  # for included: the category and substance; for a rejection: its reason


@dataclass
class Verdicts:
    source_id: str
    since: datetime
    days: int
    articles: list[Judged]  # newest first

    def count(self, outcome: str) -> int:
        return sum(a.outcome == outcome for a in self.articles)

    def reasons(self, outcome: str) -> str:
        """ "routine 4, trivial 3": why the articles with this outcome were rejected."""
        why = Counter(a.detail for a in self.articles if a.outcome == outcome)
        return ", ".join(f"{reason} {n}" for reason, n in why.most_common())


def _judged(row: dict[str, Any]) -> Judged:
    if row["status"] == "included":
        withdrawn = ", since withdrawn" if row["retracted"] else ""
        outcome, detail = "included", f"{row['category']}, substance {row['substance']}{withdrawn}"
    elif row["status"] == "rejected":
        outcome = "unclassified" if row["unclassified"] else "rejected"
        detail = row["reject_reason"] or "no reason recorded"
    else:
        outcome, detail = ("failed" if row["status"] == "failed" else "waiting"), ""
    return Judged(row["id"], row["published_at"], row["title"], row["description"], outcome, detail)


def verdicts(
    store: VerdictStore, source_id: str, now: datetime, window: timedelta = WINDOW
) -> Verdicts:
    since = now - window
    rows = store.source_verdicts(source_id, since)
    return Verdicts(source_id, since, window.days, [_judged(r) for r in rows])


_OUTCOME = {
    "included": "included",
    "rejected": "rejected",
    "unclassified": "rejected before the classifier",
    "waiting": "waiting for the classifier",
    "failed": "failed: the classifier gave no usable answer",
}


def format_verdicts(v: Verdicts) -> str:
    if not v.articles:
        known = "" if v.source_id in SOURCES_BY_ID else " It is not a source id NoNews reads."
        return f"No articles fetched from {v.source_id} in the last {v.days} days.{known}"
    included, rejected = v.count("included"), v.count("rejected")
    summary = [f"classified {included + rejected}: included {included}, rejected {rejected}"]
    if rejected:
        summary[0] += f" ({v.reasons('rejected')})"
    if v.count("unclassified"):
        summary.append(
            f"rejected before the classifier {v.count('unclassified')} "
            f"({v.reasons('unclassified')})"
        )
    summary += [f"{name} {v.count(name)}" for name in ("waiting", "failed") if v.count(name)]
    bare = sum(not a.description.strip() for a in v.articles)
    lines = [
        f"Verdicts for {v.source_id} since {v.since:%Y-%m-%d}: {len(v.articles)} fetched in "
        f"the last {v.days} days, newest first",
        *(f"  {line}" for line in summary),
        "  Under each: the source's own title, then the description the classifier read with "
        f"it ({bare} of {len(v.articles)} have none).",
    ]
    for a in v.articles:
        detail = f": {a.detail}" if a.detail else ""
        lines += [
            "",
            f"{a.published[:10]}  {_OUTCOME[a.outcome]}{detail}  [{a.id}]",
            f"  {a.title}",
            f"  {a.description.strip() or '(no description)'}",
        ]
    return "\n".join(lines)
