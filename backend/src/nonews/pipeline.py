"""Ingest pipeline: fetch feeds, state laws, city council decisions, other countries' new Acts
and final scores -> dedupe
-> prefilter (and the local screen) -> classify -> store -> merge -> link primary documents ->
hidden balance tags. Final scores are stored written up, with no classifier call."""

from __future__ import annotations

import hashlib
import logging
from collections.abc import Callable, Iterator, Sequence
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass, field, replace
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Protocol

import anthropic
import httpx

from .act_texts import NotPublishedError
from .alerts import SOURCE_FAILING_FOR
from .cities import OVERRIDE_LOOKBACK_DAYS, VETO_LOOKBACK_DAYS, Councils, city_of
from .classify import (
    BatchClassifier,
    BatchUnreadable,
    ClassifierUnavailable,
    Verdict,
    VerdictClassifier,
)
from .costs import ACCOUNT_ERRORS, account_problem
from .documents import DocumentFinder, link_documents
from .fetch import RawArticle, fetch_source
from .local_screen import (
    CITY_SOURCE_IDS,
    ROUTINE_TITLE,
    SCREENED_OUT,
    LocalScreen,
    routine_title,
)
from .merge import Matcher, group_stories
from .national_laws import NationalLaws
from .prefilter import prefilter_reason
from .regulations import Regulations, routine_regulation
from .results import ResultsReader
from .sources import (
    ALL_SOURCES_BY_ID,
    CITY_SOURCES,
    NATIONAL_LAW_SOURCES,
    POSTSEASON_SOURCES,
    REGULATION_SOURCES,
    RESULTS_SOURCES,
    SOURCES,
    SOURCES_BY_ID,
    STATE_SOURCES,
    Source,
    us_local,
)
from .states import TOO_MANY, OpenStates, Updates, daily_limit
from .store import Store
from .tagger import Format, Tagger, TaggerUnavailable, Tags, section_of

log = logging.getLogger(__name__)

# Both prompts count: a change to either is a new policy version.
POLICY_VERSION = hashlib.sha256(
    (Path(__file__).parent / "editorial_policy.md").read_bytes()
    + (Path(__file__).parent / "review_policy.md").read_bytes()
).hexdigest()[:12]


@dataclass
class IngestReport:
    fetched: int = 0
    new: int = 0
    results: int = 0  # final scores stored (no classifier call)
    revised: int = 0  # stored articles whose source text changed
    prefiltered: int = 0
    screened_out: int = 0  # local laws the screen judged routine
    included: int = 0
    rejected: int = 0
    failed: int = 0
    vetoed: int = 0  # city decisions a mayor vetoed after the vote: retracted or never judged
    restored: int = 0  # vetoed city decisions back after the council overrode the veto
    merged: int = 0  # included versions added to a story already in the feed
    merge_failed: int = 0  # matcher call failed; retried next run, up to MAX_ATTEMPTS
    documents_linked: int = 0
    documents_not_found: int = 0
    documents_failed: int = 0  # retried next run
    tagged: int = 0  # articles given hidden balance tags (tagger.py)
    tag_failed: int = 0  # retried next run, up to MAX_ATTEMPTS
    classifier_error: str | None = None
    spent_today: float | None = None  # dollars recorded for Claude calls today (UTC)
    over_budget: bool = False  # NONEWS_DAILY_BUDGET reached: Claude steps skipped, pending
    # NONEWS_LOCAL_SHARE of the budget reached: wanted local scopes' new articles wait (#424)
    local_over_budget: bool = False
    revised_meanwhile: int = 0  # the source text changed while its answer was awaited: pending
    busy: list[str] = field(default_factory=list)  # parts another ingest was running: skipped
    source_errors: dict[str, str] = field(default_factory=dict)
    # The cities' services (City.service) that answered 429: not asked again this run.
    limited: list[str] = field(default_factory=list)


def failed(  # noqa: PLR0913
    store: Store,
    report: IngestReport,
    source_id: str,
    e: Exception,
    now: datetime,
    *,
    check: str | None = None,
) -> None:
    """A source's fetch failed: in this run's report, and kept until it next works. A rate
    limit is in the report only: NoNews used up its own quota, and the source isn't broken. A
    city's is kept, though, as a feed's is: the cities' services publish no quota, so one that
    answers 429 is turning NoNews away, and nothing more is asked of it this run (#489).

    `check` is the key of a city's veto or override check, when that is what failed. It's kept
    apart from the city's decisions: each good read of those would clear it. While the decisions
    fail too it isn't kept, since the city is what's failing: a city that refuses NoNews is
    still asked for its vetoes between two polls of its decisions."""
    error = f"{type(e).__name__}: {e}"
    if isinstance(e, httpx.LocalProtocolError):
        # Its text quotes the header it wouldn't send, so a key with a stray space would be kept
        # whole, and emailed to the editor through a mail service (alerts.py).
        error = "LocalProtocolError: the request couldn't be sent: check its API key in .env"
    report.source_errors[source_id] = error
    if rate_limited(e):
        if source_id not in CITY_SOURCE_IDS:
            return
        report.limited.append(city_of(ALL_SOURCES_BY_ID[source_id]).service)
    if check and store.failing_since(source_id) is not None:
        return
    store.fetch_failed(check or source_id, error, now)


def rate_limited(e: Exception) -> bool:
    return isinstance(e, httpx.HTTPStatusError) and e.response.status_code == TOO_MANY


def unexpected(  # noqa: PLR0913
    store: Store,
    report: IngestReport,
    source_id: str,
    e: Exception,
    now: datetime,
    *,
    key: str,
    check: str | None = None,
) -> None:
    """A state, city or scores source answered with something its reader didn't expect, such
    as a maintenance page in place of JSON or a broken minutes file (#164). It counts as that
    source failing, or as its `check` failing when one is given (see `failed`), and the run
    carries on. It is marked as asked, so it waits its usual
    interval: a bad answer seldom fixes itself by the next run, and every look-back is longer
    than its interval, so nothing is missed. (A network error is retried next run instead.)"""
    failed(store, report, source_id, e, now, check=check)
    log.warning("%s gave an unexpected answer: %s", source_id, e, exc_info=e)
    store.mark_polled(key, now)


def fetch_all(
    store: Store, sources: tuple[Source, ...], per_source: int, report: IngestReport
) -> None:
    now = datetime.now(UTC)
    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = {pool.submit(fetch_source, s, now): s for s in sources}
        for future, source in futures.items():
            try:
                articles = future.result()[:per_source]
            except Exception as e:  # noqa: BLE001 - one broken feed must not stop the others
                failed(store, report, source.id, e, now)
                log.warning("fetch failed for %s: %s", source.id, e)
                continue
            report.fetched += len(articles)
            report.revised += store.apply_source_updates(articles, now)
            report.new += store.add_raw(articles, now)
            store.fetch_ok(source.id, now)


# State laws: a state's first poll reads the bills updated in the last few days. Later polls
# start where the last one stopped (states.py). Laws seen before are skipped when stored.
STATE_LOOKBACK = timedelta(days=3)
# Each state at most once a day, however often ingest runs. Open States' free tier allows 250
# requests a day: one pass over the states is 51 requests, plus extra pages for busy states.
# A state skipped after a rate limit or a network error isn't marked, so the next run asks it,
# and so is one with more updated bills than a run reads (states.MAX_PAGES).
STATE_EVERY = timedelta(hours=24)
DAILY_LIMIT_KEY = "openstates:daily-limit"
# A revoked or mistyped key: stop at the first refusal, not after 51 requests 12 seconds apart.
# A state that answers with any other error waits its usual day, like one that answered; its
# next poll starts where the last good one stopped, so nothing is missed (#182).
KEY_REFUSED = frozenset({httpx.codes.UNAUTHORIZED, httpx.codes.FORBIDDEN})


def fetch_state_laws(
    store: Store, states: OpenStates, report: IngestReport, now: datetime | None = None
) -> None:
    now = now or datetime.now(UTC)
    hit = store.last_polled(DAILY_LIMIT_KEY)
    if hit is not None and hit.date() == now.date():
        return  # the day's requests are used up: wait for the next UTC day
    for source in STATE_SOURCES:
        key = f"openstates:{source.id}"
        last = store.last_polled(key)
        if last is not None and now - last < STATE_EVERY:
            continue  # asked today; laws are signed a few times a day at most
        # Where the state's last poll stopped: the update time of the last bill it read.
        since = store.last_polled(f"openstates-updated:{source.id}") or now - STATE_LOOKBACK
        try:
            updates = states.enacted(source, since)
        except httpx.HTTPError as e:
            failed(store, report, source.id, e, now)
            log.warning("Open States failed for %s: %s", source.id, e)
            if not isinstance(e, httpx.HTTPStatusError):
                continue  # a network error: asked again next run
            status = e.response.status_code
            if status == TOO_MANY:
                if daily_limit(e.response):
                    store.mark_polled(DAILY_LIMIT_KEY, now)
                break  # over the rate limit: the other states wait for a later run
            if status in KEY_REFUSED:
                break  # the key is refused: every other state would answer the same (#182)
            store.mark_polled(key, now)  # an error answer for this state: wait its usual day
            continue
        except Exception as e:  # noqa: BLE001 - one broken state must not stop the run
            unexpected(store, report, source.id, e, now, key=key)
            continue
        report.fetched += len(updates.laws)
        # Only a poll that answered counts: one that failed checked nothing (#168).
        report.new += store.add_raw(updates.laws, now, last_poll=store.last_ok(source.id))
        store.fetch_ok(source.id, now)
        _state_read(store, source.id, updates, since, now)


def _state_read(
    store: Store, source_id: str, updates: Updates, since: datetime, now: datetime
) -> None:
    """Save where a state's next poll starts, and mark it asked if every update was read."""
    # No bill updated since the start: the next poll starts there again, however long it waits.
    cursor = updates.cursor or since
    if not updates.done and cursor <= since:
        # Every page held bills updated at the same instant: step past it, not loop.
        log.warning("Open States: %s has a page cap of one update time", source_id)
        cursor = since + timedelta(seconds=1)
    store.mark_polled(f"openstates-updated:{source_id}", cursor)
    if updates.done:
        store.mark_polled(f"openstates:{source_id}", now)
    else:  # more updated bills than one run reads: the rest next run, not tomorrow
        log.warning("Open States: %s has more updated bills; the rest next run", source_id)


# City councils: look back further than for states. Cities often record a vote days later,
# when the minutes are approved. Items seen before are skipped when stored.
CITY_LOOKBACK = timedelta(days=10)
# The look-back counts from the city's last answer, not from now, so what a council passed while
# its service was down or refusing is read once it answers again (_city_since). Up to this long a
# gap: older decisions are hardly news, and a longer read would be many minutes files at once.
CITY_GAP_MAX = timedelta(days=90)
# Each city at most this often. Councils meet weekly at most; neither Legistar nor eLMS publishes
# limits, so stay polite: one request per city per run (Chicago's can take two or three pages
# after a meeting), about 80 a day in all. The cities read from minutes are asked once a day:
# Houston and Mesa read an archive page, then each minutes file from the last 45 days (about
# seven and four requests); San José reads its minutes approval items, their attachments and
# each minutes file (about fifteen); Sacramento its minutes items, then the one or two minutes
# files that changed in the last 90 days.
CITY_EVERY = timedelta(hours=6)
# Vetoes (#278): each Legistar and eLMS city once a day, one request, over the items passed in
# the last VETO_LOOKBACK_DAYS. The minutes cities have no mayoral veto. In the five cities whose
# statuses don't show a veto (City.veto_in_history), also one request for each story published
# from those days that the mayor could veto (#285): only a city readers chose has any. An item
# whose status says it was vetoed takes one or two more before it's taken out, once.
VETO_EVERY = timedelta(days=1)
VETO_SYSTEMS = frozenset({"legistar", "elms"})
# Shown to readers on the story's page and the Corrections page.
VETO_NOTE = (
    "The mayor vetoed this after the council passed it, so it hasn't taken effect. "
    "NoNews had published it at the council's vote."
)
# Overrides (#285): once a day, each Legistar and eLMS city is asked about the decisions NoNews
# took out for a veto in the last OVERRIDE_LOOKBACK_DAYS: one or two requests each, and none
# when there are no such decisions, which is nearly always.
OVERRIDE_EVERY = timedelta(days=1)
# Shown to readers on the story's page and the Corrections page.
OVERRIDE_NOTE = (
    "The council overrode the mayor's veto, so this decision stands. "
    "NoNews had retracted this story when the mayor vetoed it, and has restored it."
)


def refused(e: httpx.HTTPError) -> bool:
    """A city's service said no (401 or 403): a block, or a token it won't take. The city is
    then marked as asked, so it waits its usual interval and is never pushed: asked every run,
    the cities read through Legistar would send about 960 refused requests a day while it
    turns every client away (#283, #305), against about 80 on a normal day. Any other error
    answer, and a network error, is asked again next run."""
    return isinstance(e, httpx.HTTPStatusError) and e.response.status_code in KEY_REFUSED


def _city_since(store: Store, source: Source, now: datetime) -> date:
    """The first day a poll asks the city about: its usual look-back before it last answered.
    Counted from now, a decision passed early in an outage longer than the look-back would
    never be read (#283). The look-back still comes on top, because votes and minutes from
    before the outage can be posted during it. On a normal run the last answer is hours old, so
    this is at most a day more than the look-back from now.

    A city that has never answered counts from its first failure: Legistar was already refusing
    every request when the server first started. One never asked before counts from now."""
    answered = store.last_ok(source.id) or store.failing_since(source.id) or now
    lookback = city_of(source).lookback or CITY_LOOKBACK
    return (max(answered, now - CITY_GAP_MAX) - lookback).date()


def _cities_in_turn(store: Store) -> list[Source]:
    """The cities, in the order a run asks them: those that work first, then the failing ones,
    the one that failed longest ago first. A city whose veto or override check fails counts as
    failing. A rate limit ends the run's requests to that service, so in a fixed order one city
    turned away every time would keep those after it from ever being asked (#489). When the whole
    service turns NoNews away, each run asks another city, so each is listed as failing within
    about a day."""
    failed_at: dict[str, datetime] = {}
    for failing in store.failing_sources():
        city = failing["source_id"].rpartition(":")[2]  # a check's key is "veto:<source id>"
        failed_at[city] = max(failing["last_failed"], failed_at.get(city, failing["last_failed"]))
    never = datetime.min.replace(tzinfo=UTC)
    return sorted(CITY_SOURCES, key=lambda s: failed_at.get(s.id, never))


def fetch_city_decisions(
    store: Store, cities: Councils, report: IngestReport, now: datetime | None = None
) -> None:
    now = now or datetime.now(UTC)
    for source in _cities_in_turn(store):
        city = city_of(source)
        if not cities.ready(source) or city.service in report.limited:
            continue  # a city that needs a token, without one, or whose service is over its limit
        key = f"{city.system}:{source.id}"
        last = store.last_polled(key)
        if last is None or now - last >= (city.every or CITY_EVERY):
            since = _city_since(store, source, now)
            try:
                articles = cities.passed(source, since, now.date())
            except httpx.HTTPError as e:
                failed(store, report, source.id, e, now)
                log.warning("City council fetch failed for %s: %s", source.id, e)
                if refused(e):
                    store.mark_polled(key, now)
                continue  # nor its vetoes: the service is failing
            except Exception as e:  # noqa: BLE001 - one broken city must not stop the run
                unexpected(store, report, source.id, e, now, key=key)
                continue
            report.fetched += len(articles)
            last_ok = store.last_ok(source.id)
            report.new += store.add_raw(articles, now, last_poll=last_ok)
            if last_ok is not None and now - last_ok >= SOURCE_FAILING_FOR:
                # Nothing of the city's was read for days, so a check's failure from before then
                # says nothing about the check: if it fails again, that counts from now.
                store.check_ok(f"veto:{source.id}")
                store.check_ok(f"override:{source.id}")
            store.fetch_ok(source.id, now)
            store.mark_polled(key, now)
        if city.system in VETO_SYSTEMS:  # each on its own schedule
            withdraw_vetoed(store, cities, source, report, now)
            if city.service not in report.limited:
                restore_overridden(store, cities, source, report, now)


def withdraw_vetoed(
    store: Store, cities: Councils, source: Source, report: IngestReport, now: datetime
) -> None:
    """Take out the source's decisions the mayor vetoed after the vote, once a day. Not one the
    council has already passed over the veto, whose status can still say it was vetoed."""
    key = f"veto:{source.id}"
    last = store.last_polled(key)
    if last is not None and now - last < VETO_EVERY:
        return
    since = (now - timedelta(days=VETO_LOOKBACK_DAYS)).date()
    try:
        stories = store.withdrawable(cities.vetoed(source, since, now.date()))
        overridden = cities.overridden(source, stories) if stories else []
    except httpx.HTTPError as e:
        failed(store, report, source.id, e, now, check=key)
        log.warning("City veto check failed for %s: %s", source.id, e)
        if refused(e):
            store.mark_polled(key, now)
        return  # otherwise tried again next run
    except Exception as e:  # noqa: BLE001 - one broken city must not stop the run
        unexpected(store, report, source.id, e, now, key=key, check=key)
        return
    store.mark_overridden(overridden, now)
    ids = [story for story in stories if story not in overridden]
    report.vetoed += store.withdraw_vetoed(ids, VETO_NOTE, now)
    store.mark_polled(key, now)
    in_history = city_of(source).veto_in_history
    if in_history and not withdraw_vetoed_in_history(store, cities, source, report, now):
        return  # half the check failed, so it isn't working
    store.check_ok(key)


def withdraw_vetoed_in_history(
    store: Store, cities: Councils, source: Source, report: IngestReport, now: datetime
) -> bool:
    """The same, by the history of each published story. If the city's service fails part-way,
    the vetoes read before that still count, and the rest are asked about the next day: from the
    start every run, it would be many requests to a service that is failing. Returns False if
    the service failed, which an item or two whose history can't be read doesn't mean
    (Legistar.vetoed_in_history)."""
    key = f"veto:{source.id}"
    stories = store.vetoable_stories(source.id, now - timedelta(days=VETO_LOOKBACK_DAYS))
    if not stories:
        return True
    try:
        for story in cities.vetoed_in_history(source, stories):
            report.vetoed += store.withdraw_vetoed([story], VETO_NOTE, now)
    except httpx.HTTPError as e:
        failed(store, report, source.id, e, now, check=key)
        log.warning("City veto check by history failed for %s: %s", source.id, e)
        return False
    except Exception as e:  # noqa: BLE001 - one broken city must not stop the run
        unexpected(store, report, source.id, e, now, key=key, check=key)
        return False
    return True


def restore_overridden(
    store: Store, cities: Councils, source: Source, report: IngestReport, now: datetime
) -> None:
    """Bring back the source's decisions whose veto the council has overridden, once a day."""
    key = f"override:{source.id}"
    last = store.last_polled(key)
    if last is not None and now - last < OVERRIDE_EVERY:
        return
    stories = store.vetoed_stories(source.id, now - timedelta(days=OVERRIDE_LOOKBACK_DAYS))
    if stories:
        try:
            ids = cities.overridden(source, stories)
        except httpx.HTTPError as e:
            failed(store, report, source.id, e, now, check=key)
            log.warning("City override check failed for %s: %s", source.id, e)
            if refused(e):
                store.mark_polled(key, now)
            return  # otherwise tried again next run
        except Exception as e:  # noqa: BLE001 - one broken city must not stop the run
            unexpected(store, report, source.id, e, now, key=key, check=key)
            return
        report.restored += store.restore_overridden(ids, OVERRIDE_NOTE, now)
    store.mark_polled(key, now)
    store.check_ok(key)


# Other countries' new Acts and regulations: each source at most this often. A country passes a
# few Acts a month and a few regulations a day, and each read looks back national_laws.LOOKBACK
# (30 days).
NATIONAL_LAWS_EVERY = timedelta(hours=6)
# An Act whose official summary can't be had yet waits this long from its enactment, then goes
# in with its title alone (#288): the classifier sees an article once, so it's worth waiting.
SUMMARY_WAIT = timedelta(days=14)


class LawReader(Protocol):
    """Reads another country's new laws: its Acts (NationalLaws) or regulations (Regulations)."""

    def enacted(self, source: Source, today: date) -> list[RawArticle]:
        """The source's new laws in its look-back. Raises httpx.HTTPError when the service
        fails."""

    def summary(self, act: RawArticle) -> str:
        """What one law does. Raises NotPublishedError until it can be had."""


def fetch_national_laws(
    store: Store,
    laws: LawReader,
    report: IngestReport,
    now: datetime | None = None,
    sources: tuple[Source, ...] = NATIONAL_LAW_SOURCES,
) -> None:
    now = now or datetime.now(UTC)
    for source in sources:
        key = f"national-laws:{source.id}"
        last = store.last_polled(key)
        if last is not None and now - last < NATIONAL_LAWS_EVERY:
            continue
        try:
            acts = laws.enacted(source, now.date())
        except httpx.HTTPError as e:
            failed(store, report, source.id, e, now)
            log.warning("National laws fetch failed for %s: %s", source.id, e)
            if isinstance(e, httpx.HTTPStatusError):
                # An error answer, a block or a rate limit included: ask again only after the
                # usual interval, never around it. A network error is asked again next run.
                store.mark_polled(key, now)
            continue
        except Exception as e:  # noqa: BLE001 - one broken country must not stop the others
            unexpected(store, report, source.id, e, now, key=key)
            continue
        report.fetched += len(acts)
        acts = with_summaries(store, laws, acts, now)
        report.new += store.add_raw(acts, now, last_poll=store.last_ok(source.id))
        store.fetch_ok(source.id, now)
        store.mark_polled(key, now)


def with_summaries(
    store: Store, laws: LawReader, acts: list[RawArticle], now: datetime
) -> list[RawArticle]:
    """The Acts with what each does added to its description (#288), asked once per new Act.
    One whose summary isn't published yet, or can't be read, is left out until a later poll,
    up to SUMMARY_WAIT. When the service fails, the rest aren't asked for in this poll. One
    whose title alone rejects it (_routine) isn't asked about: it's never classified."""
    new = store.unseen([a.id for a in acts])
    out = []
    failed = False
    for act in acts:
        summary = None
        if act.id not in new or _routine(act):
            out.append(act)  # add_raw skips one already stored
            continue
        if not failed:
            try:
                summary = laws.summary(act)
            except NotPublishedError:
                log.info("no final text yet for %s", act.url)
            except httpx.HTTPError as e:
                failed = True
                log.warning("Act texts failed for %s: %s", act.source_id, e)
            except Exception:
                log.exception("unreadable Act text: %s", act.url)
        if summary:
            out.append(replace(act, description=f"{summary} {act.description}"))
        elif summary is not None or now - act.published_at >= SUMMARY_WAIT:
            out.append(act)
    return out


# Final scores: each source at most hourly (results.RESULTS_EVERY), for yesterday and today (UTC),
# which covers evening games in the Americas that end after midnight UTC, and after an outage for
# the days it missed too (_results_days). One request a source, up to results.MAX_PAGES, though
# two days of a league's games fit in one: to BALLDONTLIE, 4 an hour, 5 in a month with one
# league's playoffs and 6 in September and October (the WNBA's and MLB's), plus 3 for the NFL's
# schedule while one of its finished games is among those days (results.own_stadiums), and 1 to
# football-data.org, 2 from February to June (the Champions League's knockout rounds).
# College Football Data and College Basketball Data share an allowance by the month, so they're
# asked less often (college_football.py, college_basketball.py).
#
# The furthest back a scores source is asked after an outage. An older score is hardly news: the
# app's Sports shows the last three days, and only a playoff's under "Show earlier stories". Eight
# days of the busiest league's games (MLB's, 15 on a full day) fit well within results.MAX_PAGES.
RESULTS_GAP_MAX = timedelta(days=7)


def _results_days(store: Store, reader: ResultsReader, source: Source, now: datetime) -> list[date]:
    """The days (UTC) a poll asks a scores source about: the day before it last answered, to
    today. So a game that ended while the service or the worker was down is read once the source
    answers again (#487). On a normal run that's yesterday and today, and for the first poll after
    midnight UTC the day before too.

    A source that has never answered counts from its first failure (a rate limit isn't kept as
    one, see `failed`), and one never asked before from now. So does one whose reader looks back
    by itself."""
    answered = now
    if reader.catches_up:
        answered = store.last_ok(source.id) or store.failing_since(source.id) or now
    first = max(answered - timedelta(days=1), now - RESULTS_GAP_MAX).date()
    return [first + timedelta(days=n) for n in range((now.date() - first).days + 1)]


def fetch_results(
    store: Store,
    results: Sequence[ResultsReader],
    report: IngestReport,
    now: datetime | None = None,
) -> None:
    """Each scores service's leagues: BALLDONTLIE's and football-data.org's (#74), and the
    playoffs and knockout rounds everyone sees (#404, #461, #464)."""
    now = now or datetime.now(UTC)
    for reader in results:
        for source in (*RESULTS_SOURCES, *POSTSEASON_SOURCES):
            if source.league not in reader.leagues:
                continue
            key = f"{reader.name}:{source.id}"
            last = store.last_polled(key)
            if last is not None and now - last < reader.every:
                continue
            try:
                games = reader.finals(source, _results_days(store, reader, source, now))
            except httpx.HTTPError as e:
                failed(store, report, source.id, e, now)
                log.warning("%s failed for %s: %s", reader.name, source.id, e)
                if reader.failures_wait:
                    store.mark_polled(key, now)
                if rate_limited(e):
                    break  # its other leagues wait for the next run
                continue
            except Exception as e:  # noqa: BLE001 - one broken league must not stop the run
                unexpected(store, report, source.id, e, now, key=key)
                continue
            report.fetched += len(games)
            report.results += store.add_results(games, now, reader.name)
            store.fetch_ok(source.id, now)
            store.mark_polled(key, now)


def classify_pending(  # noqa: PLR0913 - optional settings are keyword-only
    store: Store,
    classifier: VerdictClassifier,
    limit: int,
    report: IngestReport,
    screen: LocalScreen | None = None,
    *,
    local: bool = True,
) -> None:
    # Local items wait for a reader in their region (#116), and with `local` false they wait
    # for the next UTC day: local work has used its share of the daily budget (#424).
    pending = store.pending(limit, datetime.now(UTC), local=local)
    to_classify = _screen(store, pending, report, screen)

    def record(article: RawArticle, verdict: Verdict | None) -> None:
        if verdict is None:
            store.mark_attempt_failed(article.id)
            report.failed += 1
            return
        if not store.save_verdict(
            article.id, verdict, POLICY_VERSION, classifier.model, judged=article
        ):
            # A fetch took in a revision while a batch was awaited (#110): the answer is for
            # text the source no longer stands by. The article stays pending for the next run.
            # (Or the mayor vetoed it meanwhile, #278: it stays out.)
            report.revised_meanwhile += 1
            return
        if verdict.include:
            report.included += 1
        else:
            report.rejected += 1

    if isinstance(classifier, BatchClassifier) and classifier.batch and to_classify:
        _classify_as_batch(store, classifier, to_classify, record, report)
    else:
        _classify_one_by_one(classifier, to_classify, record, report)


def _screen(
    store: Store, pending: list[RawArticle], report: IngestReport, screen: LocalScreen | None
) -> list[RawArticle]:
    """Reject what needs no classifier call; return the rest. Once the screen is rate limited
    or refused for the account, the local laws it would have screened wait for the next run
    rather than all going to the classifier (#173); their free title rules still apply. One that
    is already in a saved batch passed the screen, and its answer is paid for."""
    out = []
    sent = {i for batch in store.saved_batches("classify") for i in batch.custom_ids}
    screen_stopped = False
    for article in pending:
        source = SOURCES_BY_ID.get(article.source_id)
        if source is None:  # source removed from the allowlist
            store.reject_without_llm(article.id, "source_removed")
            continue
        if source.league:  # final scores are stored written up; never sent to Claude
            store.reject_without_llm(article.id, "results_not_classified")
            continue
        reason = prefilter_reason(article.title)
        # Laws and council items, from an API's records: another country's news feed is scoped
        # too. The Haiku screen is written for U.S. states and cities, and fails national Acts
        # that matter (all three of the UK's, 2026-12-17), so those get only the title rules.
        if source.scope and not source.feed_url and not reason:
            haiku = screen if us_local(source.scope) and article.id not in sent else None
            try:
                reason = _local_reason(article, None if screen_stopped else haiku)
            except anthropic.RateLimitError:
                log.warning("local screen rate limited; local laws wait for the next run")
                screen_stopped = True
                continue
            except ACCOUNT_ERRORS as e:
                log.error("local screen: %s; local laws wait for the next run", account_problem(e))
                screen_stopped = True
                continue
            if screen_stopped and haiku is not None and not reason:
                continue  # waits for the screen, next run
        if reason:
            store.reject_without_llm(article.id, reason)
            if reason == SCREENED_OUT:
                report.screened_out += 1
            else:
                report.prefiltered += 1
        else:
            out.append(article)
    return out


def _local_reason(article: RawArticle, screen: LocalScreen | None) -> str | None:
    """Local laws: free title rules, then the screen. A failed screen call lets the law through
    to the classifier, which decides anyway. A rate limit or account error is raised: every
    call after it would fail the same way."""
    if _routine(article):
        return ROUTINE_TITLE
    if screen is None:
        return None
    try:
        return None if screen.significant(article) else SCREENED_OUT
    except anthropic.RateLimitError:
        raise
    except ACCOUNT_ERRORS:
        raise
    except (ValueError, anthropic.APIError) as e:
        log.warning("local screen failed for %s: %s", article.id, e)
        return None


def _routine(article: RawArticle) -> bool:
    """Whether a local law's title alone marks it routine: the rules for state laws and city
    items, and each country's rules for its regulations (regulations.ROUTINE_BY_SOURCE)."""
    return routine_title(
        article.title, city=article.source_id in CITY_SOURCE_IDS
    ) or routine_regulation(article.source_id, article.title)


def _until_stopped[T](
    futures: list[Future[T]],
    stops: tuple[type[Exception], ...],
    on_stop: Callable[[Exception], None],
) -> Iterator[T]:
    """Each future's result, in order, until one raises one of `stops`. Then the calls not yet
    started are cancelled (#174), and the ones already running still finish: their answers are
    paid for, so they are yielded too. on_stop is called once, with the first stop."""
    stopped = False
    for future in futures:
        if future.cancelled():
            continue
        try:
            result = future.result()
        except stops as e:
            if not stopped:
                stopped = True
                # Cancel first: while on_stop runs (logging), a freed worker could otherwise
                # start, and pay for, another queued call.
                for f in futures:
                    f.cancel()  # does nothing to a call already running or done
                on_stop(e)
            continue
        yield result


def _classify_one_by_one(
    classifier: VerdictClassifier,
    articles: list[RawArticle],
    record: Callable[[RawArticle, Verdict | None], None],
    report: IngestReport,
) -> None:
    def work(article: RawArticle) -> tuple[RawArticle, Verdict | None]:
        return article, classifier.classify(article, SOURCES_BY_ID[article.source_id])

    def on_stop(e: Exception) -> None:
        if isinstance(e, ClassifierUnavailable):
            log.error("%s; leaving remaining articles for the next run", e)
            report.classifier_error = str(e)
        else:
            log.warning("rate limited; leaving remaining articles for the next run")

    stops = (anthropic.RateLimitError, ClassifierUnavailable)
    with ThreadPoolExecutor(max_workers=classifier.workers) as pool:
        futures = [pool.submit(work, a) for a in articles]
        for article, verdict in _until_stopped(futures, stops, on_stop):
            record(article, verdict)


def _classify_as_batch(
    store: Store,
    classifier: BatchClassifier,
    articles: list[RawArticle],
    record: Callable[[RawArticle, Verdict | None], None],
    report: IngestReport,
) -> None:
    """Half-price path: one batch for all pending articles. Each verdict is stored as soon
    as it is final, and the store keeps each batch's id until the last one is, so a restart
    collects the batch rather than paying again. Articles the batch didn't process (timeout,
    failed submit) stay pending for the next run."""
    by_id = {a.id: a for a in articles}
    try:
        classifier.classify_batch(
            [(a, SOURCES_BY_ID[a.source_id]) for a in articles],
            store,
            on_verdict=lambda aid, verdict: record(by_id[aid], verdict),
        )
    except anthropic.RateLimitError:
        log.warning("rate limited; leaving the remaining articles for the next run")
    except BatchUnreadable as e:
        log.warning("%s; it stays saved, and the next run collects it", e)
    except ClassifierUnavailable as e:
        log.error("%s; leaving the remaining articles for the next run", e)
        report.classifier_error = str(e)


def run_ingest(  # noqa: PLR0913 - optional settings are keyword-only
    store: Store,
    classifier: VerdictClassifier | None,
    per_source: int = 15,
    classify_limit: int = 200,
    *,
    sources: tuple[Source, ...] = SOURCES,
    matcher: Matcher | None = None,
    documents: DocumentFinder | None = None,
    states: OpenStates | None = None,
    cities: Councils | None = None,
    laws: NationalLaws | None = None,
    regulations: Regulations | None = None,
    screen: LocalScreen | None = None,
    results: Sequence[ResultsReader] = (),
    tagger: Tagger | None = None,
    budget: float | None = None,
    local_share: float = 1.0,
) -> IngestReport:
    """Both parts of an ingest, one after the other: fetch every source (fetch_new), then
    judge, group, link and tag what's new (judge_new). The command line runs the two parts
    itself, each under its own lock, so fetching carries on while another run is judging."""
    report = IngestReport()
    fetch_new(
        store,
        report,
        per_source,
        sources=sources,
        states=states,
        cities=cities,
        laws=laws,
        regulations=regulations,
        results=results,
    )
    if classifier is not None:
        judge_new(
            store,
            classifier,
            report,
            classify_limit,
            matcher=matcher,
            documents=documents,
            screen=screen,
            tagger=tagger,
            budget=budget,
            local_share=local_share,
        )
    return report


def fetch_new(  # noqa: PLR0913 - optional settings are keyword-only
    store: Store,
    report: IngestReport,
    per_source: int = 15,
    *,
    sources: tuple[Source, ...] = SOURCES,
    states: OpenStates | None = None,
    cities: Councils | None = None,
    laws: NationalLaws | None = None,
    regulations: Regulations | None = None,
    results: Sequence[ResultsReader] = (),
) -> None:
    """The fetching part: feeds, state laws, council decisions, other countries' new Acts and
    regulations, and final scores. No Claude calls. Final scores are published here, already
    written up."""
    fetch_all(store, sources, per_source, report)
    if states is not None:
        fetch_state_laws(store, states, report)
    if cities is not None:
        fetch_city_decisions(store, cities, report)
    if laws is not None:
        fetch_national_laws(store, laws, report)
    if regulations is not None:
        fetch_national_laws(store, regulations, report, sources=REGULATION_SOURCES)
    if results:
        fetch_results(store, results, report)


def judge_new(  # noqa: PLR0913 - optional settings are keyword-only
    store: Store,
    classifier: VerdictClassifier,
    report: IngestReport,
    classify_limit: int = 200,
    *,
    matcher: Matcher | None = None,
    documents: DocumentFinder | None = None,
    screen: LocalScreen | None = None,
    tagger: Tagger | None = None,
    budget: float | None = None,
    local_share: float = 1.0,
) -> None:
    """The part that calls Claude: classify what's pending, group it into stories, link
    documents and tag. In batch mode this can wait hours for a batch. With a `budget` (US
    dollars, costs.daily_budget), each step first checks today's recorded spend, and once it
    has reached the budget the rest makes no calls: articles stay pending until the next UTC
    day. Once it has reached `local_share` of the budget (costs.local_share), wanted local
    scopes' new articles wait for the next day too, and national ones go on to the whole
    budget, so readers' requests for local scopes can't stop national stories (#424)."""
    spend = DailySpend(store, budget, report, local_share)
    if spend.allows():
        classify_pending(
            store, classifier, classify_limit, report, screen, local=spend.allows_local()
        )
        if spend.allows():
            report.merged, report.merge_failed = group_stories(store, matcher)
    if documents is not None and spend.allows():
        docs = link_documents(store, documents, datetime.now(UTC))
        report.documents_linked, report.documents_not_found = docs.linked, docs.not_found
        report.documents_failed = docs.failed
    if tagger is not None and spend.allows():
        tag_pending(store, tagger, datetime.now(UTC), report)
    report.spent_today = round(spend.today(), 4)
    log.info("Claude spend today: $%.2f", report.spent_today)


class DailySpend:
    """Today's recorded Claude spend (UTC day) against the daily budget, if there is one, and
    against the part of it local scopes may use."""

    def __init__(
        self, store: Store, budget: float | None, report: IngestReport, local_share: float = 1.0
    ) -> None:
        self.store, self.budget, self.report = store, budget, report
        self.local_share = local_share

    def today(self) -> float:
        midnight = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
        return self.store.spent_since(midnight)

    def allows(self) -> bool:
        """False once today's spend has reached the budget; then for the rest of the run."""
        budget = self.budget
        if not self.report.over_budget and budget is not None and self.today() >= budget:
            log.warning("Claude spend today reached the $%.2f budget; the rest waits", budget)
            self.report.over_budget = True
        return not self.report.over_budget

    def allows_local(self) -> bool:
        """False once today's spend has reached the local share of the budget, so the rest of
        the budget is kept for national stories. All spend counts, national too: what local
        work cost isn't recorded apart, and the share only has to leave national work its
        part. Then False for the rest of the run."""
        budget = self.budget
        if budget is None or self.local_share >= 1:
            return self.allows()
        if not self.report.local_over_budget and self.today() >= budget * self.local_share:
            log.warning(
                "Claude spend today reached the local share ($%.2f of $%.2f); local scopes' "
                "new articles wait for tomorrow",
                budget * self.local_share,
                budget,
            )
            self.report.local_over_budget = True
        return self.allows() and not self.report.local_over_budget


TAG_WINDOW = timedelta(days=30)  # the balance report's window: older articles aren't counted
TAG_LIMIT = 300  # per run; the rest wait for the next run


Tagged = tuple[Tags, str, Format | None]  # tags, the model that gave them, the format


def tag_pending(store: Store, tagger: Tagger, now: datetime, report: IngestReport) -> None:
    """Give articles the classifier judged their hidden balance tags, and published stories
    their format (tagger.py). If either call fails, the article is tried again next run, up to
    MAX_ATTEMPTS failures in all (#163). A rate limit, an account problem or Claude being down
    stops tagging without counting."""
    # A retired source's judged articles are still counted, so they're tagged too. One that
    # isn't listed at all is skipped: the tagger needs to name the outlet.
    pending = [
        item
        for item in store.untagged(now - TAG_WINDOW, TAG_LIMIT)
        if item[0].source_id in ALL_SOURCES_BY_ID
    ]

    def work(item: tuple[RawArticle, str, str | None]) -> tuple[str, Tagged | None]:
        article, status, category = item
        source = ALL_SOURCES_BY_ID[article.source_id]
        section = section_of(status, category)
        tagged = tagger.tag(article, source, section)
        if tagged is None:
            return article.id, None
        if section == "rejected":
            return article.id, (*tagged, None)
        story_format = tagger.format(article, source, section)
        return article.id, None if story_format is None else (*tagged, story_format)

    def on_stop(e: Exception) -> None:
        log.warning("tagger rate limited (%s); tagging the rest next run", e)

    with ThreadPoolExecutor(max_workers=tagger.workers) as pool:
        futures = [pool.submit(work, item) for item in pending]
        for article_id, result in _until_stopped(futures, (TaggerUnavailable,), on_stop):
            if result is None:
                store.tag_failed(article_id)
                report.tag_failed += 1
                continue
            tags, model, story_format = result
            store.save_tags(article_id, tags, model, story_format)
            report.tagged += 1
