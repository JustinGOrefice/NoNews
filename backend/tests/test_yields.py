"""`nonews sources`: what each source yields for its classifier cost (#115)."""

import itertools
import sys
from datetime import UTC, datetime, timedelta

import pytest

from nonews import cli, pipeline, yields
from nonews.classify import Classifier, Verdict
from nonews.costs import Usage
from nonews.fetch import RawArticle
from nonews.store import MAX_ATTEMPTS
from nonews.yields import report
from tests.conftest import NOW
from tests.fakes import FakeBatchClient, verdict_json

_ids = itertools.count()


def put(store, source_id, outcome, *, n=1, fetched=NOW, why="opinion"):  # noqa: PLR0913 - keyword-only
    """Store n articles from a source as ingest would, each ending as `outcome`: included,
    rejected (for `why`), pending, failed, or the reject reason of a rule that ran first."""
    for _ in range(n):
        i = next(_ids)
        a = RawArticle(
            id=f"a{i}",
            source_id=source_id,
            url=f"https://example.org/{i}",
            title=f"Article {i}",
            description="",
            published_at=fetched,
        )
        store.add_raw([a], fetched)
        if outcome in ("included", "rejected"):
            included = outcome == "included"
            verdict = verdict_json(include=included, reject_reason="none" if included else why)
            store.save_verdict(a.id, Verdict.model_validate_json(verdict), "v1", "claude-opus-5-5")
        elif outcome == "failed":
            for _ in range(MAX_ATTEMPTS):
                store.mark_attempt_failed(a.id)
        elif outcome != "pending":
            store.reject_without_llm(a.id, outcome)


def spend(store, task, dollars, when=NOW, *, calls=1):
    """Record `calls` calls of a task at `dollars` each (None: no price)."""
    for _ in range(calls):
        store.add_usage(task, "claude-opus-5-5", Usage(input=1), dollars, when)


@pytest.fixture
def archive(store):
    # ESPN: one story in 25 verdicts, some rejected for the reasons the prefilter also gives.
    put(store, "espn", "included")
    put(store, "espn", "rejected", n=20)
    put(store, "espn", "rejected", n=4, why="drama_conflict")
    put(store, "espn", "drama_conflict", n=5)  # the prefilter: no call
    put(store, "espn", "included", fetched=NOW - timedelta(days=40))  # before the window
    put(store, "example-news", "included", n=5)
    put(store, "example-news", "rejected", n=5)
    put(store, "example-news", "celebrity", n=2)
    put(store, "example-news", "pending")
    put(store, "example-news", "failed")
    put(store, "oh-legislature", "routine_law", n=3)
    put(store, "oh-legislature", "screened_out", n=4)
    put(store, "oh-legislature", "included", n=2)
    put(store, "oh-legislature", "rejected", n=2)
    put(store, "columbus-council", "routine_law", n=2)
    put(store, "columbus-council", "rejected", n=2)
    put(store, "old-feed", "source_removed")  # no longer on the allowlist
    store.add_results(
        [
            (
                RawArticle("g1", "results-nba", "https://example.org/g1", "Game", "", NOW),
                Verdict.model_validate_json(verdict_json(category="sports")),
            )
        ],
        NOW,
        "balldontlie",
    )
    # 41 verdicts at $0.003 and 8 reviews at $0.004, in the window; the rest outside it.
    spend(store, "classify", 0.003, calls=41)
    spend(store, "review", 0.004, calls=8)
    spend(store, "classify", 10.0, when=NOW - timedelta(days=40))
    spend(store, "tag", 1.0)  # Haiku tasks aren't the classifier's cost
    return store


def test_each_source_is_counted_from_fetch_to_story(archive):
    r = report(archive, NOW + timedelta(hours=1))
    rows = {s.source_id: s for s in r.sources}
    assert "results-nba" not in rows  # final scores are never classified
    espn = rows["espn"]
    # The classifier's own drama_conflict rejections are verdicts, not the prefilter's.
    assert (espn.fetched, espn.prefiltered, espn.classified, espn.included) == (30, 5, 25, 1)
    npr = rows["example-news"]  # the failed one is fetched, nothing more
    assert (npr.fetched, npr.prefiltered, npr.classified, npr.included) == (14, 2, 10, 5)
    assert npr.waiting == 1  # the pending one
    assert espn.waiting == 0
    oh = rows["oh-legislature"]
    assert (oh.fetched, oh.title_rules, oh.screened_out, oh.classified, oh.included) == (
        11,
        3,
        4,
        4,
        2,
    )
    assert (rows["old-feed"].fetched, rows["old-feed"].classified) == (1, 0)


def test_stories_accepted_in_a_batch_wait_for_their_review(store):
    """Mid-run, rejections are stored and accepted stories aren't: the report says how many
    wait, so an include rate of 0.0% doesn't read as a source with nothing to publish."""
    put(store, "example-news", "pending", n=5)
    rejected = [a.id for a in store.pending(50)][:3]
    no = verdict_json(include=False, category="none", reject_reason="trivial")
    answers = {i: ("succeeded", "end_turn", no) for i in rejected}
    client = FakeBatchClient(answers=[answers], polls=2)
    classifier = Classifier(client, batch=True, review=True)
    seen = []

    def look(_):  # called while a batch is awaited; the second is the review's
        if len(client.batches) == 2:
            seen.append(report(store, NOW + timedelta(hours=1)))

    classifier.sleep = look
    pipeline.classify_pending(store, classifier, 50, pipeline.IngestReport())

    [mid] = seen[0].sources
    assert (mid.fetched, mid.waiting, mid.classified, mid.included) == (5, 2, 3, 0)
    out = yields.format_report(seen[0])
    assert row(out, "example-news") == ["5", "0", "-", "-", "2", "3", "0", "0.0%", "-", "-"]
    assert "accepts counts only after its review" in out
    [done] = report(store, NOW + timedelta(hours=1)).sources
    assert (done.fetched, done.waiting, done.classified, done.included) == (5, 0, 5, 2)


def test_local_items_wait_only_while_a_reader_wants_their_region(store):
    put(store, "oh-legislature", "pending", n=3)
    put(store, "columbus-council", "pending", n=2)
    put(store, "example-news", "pending")
    now = NOW + timedelta(hours=1)

    def waiting():
        r = report(store, now)
        assert sum(s.waiting for s in r.sources) == len(store.pending(50, now))  # one rule
        return {s.source_id: (s.fetched, s.waiting) for s in r.sources}

    assert waiting() == {
        "oh-legislature": (3, 0),
        "columbus-council": (2, 0),
        "example-news": (1, 1),
    }
    store.want({"us-oh"}, NOW)
    assert waiting()["oh-legislature"] == (3, 3)
    assert waiting()["columbus-council"] == (2, 0)  # an Ohio reader outside Columbus
    totals = {label: s.waiting for label, s in report(store, now).totals()}
    assert totals == {"national": 1, "state": 3, "city": 0, "all": 4}


def test_costs_share_out_the_windows_real_spend(archive):
    r = report(archive, NOW + timedelta(hours=1))
    assert r.classify_each == pytest.approx(0.003)
    assert r.review_each == pytest.approx(0.004)
    rows = {s.source_id: s for s in r.sources}
    assert rows["espn"].cost == pytest.approx(25 * 0.003 + 0.004)
    assert rows["espn"].per_story == pytest.approx(0.079)
    assert rows["example-news"].per_story == pytest.approx(0.01)
    assert rows["columbus-council"].per_story is None  # nothing published
    assert rows["old-feed"].cost == 0
    # With one call per verdict and per review, the costs add up to what the calls cost.
    assert sum(s.cost for s in r.sources) == pytest.approx(0.155)


def test_calls_for_other_articles_dont_raise_a_short_windows_costs(store):
    """A day's calls also cover articles fetched before it and stories still waiting: divided
    by the few it counts, they made each look dearer than it was (#411)."""
    put(store, "example-news", "rejected", n=20, fetched=NOW - timedelta(days=2))
    put(store, "example-news", "rejected", n=5)
    put(store, "example-news", "included")
    put(store, "example-news", "pending", n=4)
    spend(store, "classify", 0.004, calls=30)  # all 30 were classified today
    spend(store, "review", 0.006, calls=3)
    spend(store, "classify", None)  # an unpriced call doesn't lower the average
    r = report(store, NOW + timedelta(hours=1), timedelta(days=1))
    assert (r.classify_each, r.review_each) == (pytest.approx(0.004), pytest.approx(0.006))
    [s] = r.sources
    assert (s.classified, s.waiting) == (6, 4)
    assert s.cost == pytest.approx(6 * 0.004 + 0.006)


def test_worst_first_and_low_sources_marked(archive):
    r = report(archive, NOW + timedelta(hours=1))
    # Include rate up, the same as cost per story down; equals by verdicts; nothing judged last.
    order = [s.source_id for s in r.sources]
    assert order == ["columbus-council", "espn", "example-news", "oh-legislature", "old-feed"]
    assert [s.source_id for s in r.sources if s.low] == ["espn"]  # columbus: too few verdicts


def row(out, label):
    """The columns of the report's row for `label`: fetched, prefilter, titles, screen,
    waiting, classified, included, rate, cost, per story, and the mark if any."""
    line = next(line for line in out.splitlines() if line.startswith(f"{label} "))
    return line[len(label) :].split()


def test_the_report_reads_as_a_table_with_group_totals(archive):
    out = yields.format_report(report(archive, NOW + timedelta(hours=1)))
    assert out.splitlines()[0] == (
        "Sources since 2026-11-02 (articles fetched in the last 30 days), "
        "highest cost per published story first"
    )
    # National sources have no title rules or screen: "-".
    espn = ["30", "5", "-", "-", "0", "25", "1", "4.0%", "$0.08", "$0.0790", "*"]
    assert row(out, "espn") == espn
    oh = ["11", "0", "3", "4", "0", "4", "2", "50.0%", "$0.02", "$0.0100"]
    assert row(out, "oh-legislature") == oh
    assert row(out, "columbus-council") == ["4", "0", "2", "0", "0", "2", "0", "0.0%", "$0.01", "-"]
    assert sum(line.endswith(" *") for line in out.splitlines()) == 1  # totals are never marked
    national = ["45", "7", "-", "-", "1", "35", "6", "17.1%", "$0.13", "$0.0215"]
    assert row(out, "all national") == national
    assert row(out, "all state legislatures")[:8] == ["11", "0", "3", "4", "0", "4", "2", "50.0%"]
    assert row(out, "all city councils")[:8] == ["4", "0", "2", "0", "0", "2", "0", "0.0%"]
    everything = row(out, "all sources")
    assert everything[:8] == ["60", "7", "5", "4", "1", "41", "8", "19.5%"]
    assert everything[9] == "$0.0194"  # $0.155 over 8 stories
    assert "Nothing fetched: 17 national (doc-nz, ecdc, eu-commission, eu-court, " in out
    assert (
        "; 50 state legislatures; 23 city councils; 6 other countries (au-instruments, "
        "au-legislation, ca-gazette, "
    ) in out
    assert "$0.0030 per classified article and $0.0040 per included story" in out
    assert "* 1 under 5% on at least 20 verdicts." in out


def test_without_recorded_calls_there_is_no_cost_but_the_same_order(store):
    put(store, "espn", "rejected", n=3)
    put(store, "example-news", "included")
    r = report(store, NOW + timedelta(hours=1))
    assert [s.source_id for s in r.sources] == ["espn", "example-news"]
    assert all(s.cost is None for s in r.sources)
    out = yields.format_report(r)
    assert row(out, "example-news") == ["1", "0", "-", "-", "0", "1", "1", "100.0%", "-", "-"]
    assert "no classify calls recorded in the window" in out


def test_nothing_fetched(store):
    assert yields.format_report(report(store, NOW)) == "No articles fetched in the last 30 days."


def test_the_command(store, monkeypatch, capsys):
    now = datetime.now(UTC)
    put(store, "espn", "rejected", fetched=now - timedelta(days=2))
    put(store, "example-news", "included", fetched=now - timedelta(days=10))
    monkeypatch.setattr(sys, "argv", ["nonews", "--db", store.path, "sources", "--days", "7"])
    cli.main()
    out = capsys.readouterr().out
    assert "articles fetched in the last 7 days" in out
    assert "\nespn " in out
    assert "\nexample-news " not in out  # fetched before the window


def test_a_failing_source_keeps_the_day_it_started_failing(store):
    day = timedelta(days=1)
    store.fetch_ok("example-news", NOW - 3 * day)
    store.fetch_failed("example-news", "HTTPError: HTTP Error 403: Forbidden", NOW - 2 * day)
    store.fetch_failed("example-news", "URLError: timed out", NOW - day)
    assert store.failing_sources() == [
        {
            "source_id": "example-news",
            "last_ok": NOW - 3 * day,
            "failing_since": NOW - 2 * day,  # the first failure
            "last_failed": NOW - day,  # and the latest
            "last_error": "URLError: timed out",
        }
    ]
    store.fetch_ok("example-news", NOW)
    assert store.failing_sources() == []
    store.fetch_failed("example-news", "x" * 1000, NOW)
    assert len(store.failing_sources()[0]["last_error"]) == 500


def test_failing_sources_are_listed_and_two_weeks_marked(store):
    store.fetch_failed(
        "example-herald", "HTTPError: HTTP Error 403: Forbidden", NOW - timedelta(days=2)
    )
    store.fetch_ok("nyc-council", NOW - timedelta(days=20))
    for days_ago in (15, 1):  # still asked, and still failing
        store.fetch_failed(
            "nyc-council",
            "LegistarError: Legistar nyc answered 500",
            NOW - timedelta(days=days_ago),
        )
    store.fetch_failed(
        "espn", "FeedError: HTTP 202", NOW - timedelta(days=30)
    )  # retired: not fetched
    r = report(store, NOW)
    assert [(f.source_id, f.broken) for f in r.failing] == [
        ("nyc-council", True),
        ("example-herald", False),
    ]
    assert yields.format_report(r).splitlines() == [
        "No articles fetched in the last 30 days.",
        "",
        "Failing now (2), longest first:",
        (
            "  nyc-council     since 2026-11-17, last worked 2026-11-12: "
            "LegistarError: Legistar nyc answered 500 !"
        ),
        (
            "  example-herald  since 2026-11-30, no success recorded: "
            "HTTPError: HTTP Error 403: Forbidden"
        ),
        (
            "! 1 failing for 14 days or more. The source criteria (wiki: Editorial Policy Review) "
            "drop a feed broken this long with no fix in sight."
        ),
    ]


def test_a_source_no_longer_asked_is_not_failing_now(store):
    # Seattle failed 20 days ago, then its token was removed: NoNews stopped asking.
    store.fetch_ok("seattle-council", NOW - timedelta(days=25))
    store.fetch_failed("seattle-council", "LegistarError: answered 401", NOW - timedelta(days=20))
    store.fetch_failed("example-herald", "TimeoutError: feed timed out", NOW - timedelta(days=1))
    r = report(store, NOW)
    assert [f.source_id for f in r.failing] == ["example-herald"]
    assert [(f.source_id, f.broken) for f in r.unasked] == [("seattle-council", False)]
    assert yields.format_report(r).splitlines()[-2:] == [
        "",
        (
            "Not asked since failing (1): seattle-council (last tried 2026-11-12). NoNews "
            "stopped asking: a token or API key may no longer be set."
        ),
    ]


def test_a_citys_failing_check_is_listed_by_itself(store):
    store.fetch_ok("denver-council", NOW)
    for days_ago in (20, 1):
        store.fetch_failed("veto:denver-council", "KeyError: 'x'", NOW - timedelta(days=days_ago))
    # Not asked for days: Boston's decisions fail too, and the city is listed for those.
    store.fetch_failed("override:boston-council", "HTTPError: 403", NOW - timedelta(days=5))
    store.fetch_failed("boston-council", "HTTPError: 403", NOW)
    # Nor this one, of a city that has worked again since.
    store.fetch_failed("override:denver-council", "HTTPError: 403", NOW - timedelta(days=5))
    r = report(store, NOW)
    assert [(f.source_id, f.check, f.broken) for f in r.failing] == [
        ("denver-council", "veto", False),  # the source itself isn't broken
        ("boston-council", "", False),
    ]
    assert r.unasked == []
    assert yields.format_report(r).splitlines()[-3:] == [
        "Failing now (2), longest first:",
        "  denver-council veto check  since 2026-11-12: KeyError: 'x'",
        "  boston-council             since 2026-12-02, no success recorded: HTTPError: 403",
    ]


def test_failing_sources_follow_the_table(archive):
    archive.fetch_failed("example-herald", "TimeoutError: feed timed out", NOW)
    lines = yields.format_report(report(archive, NOW)).splitlines()
    at = lines.index("Failing now (1), longest first:")
    assert (
        lines[at + 1]
        == "  example-herald  since 2026-12-02, no success recorded: TimeoutError: feed timed out"
    )
    assert lines[at + 2] == ""  # then the notes
    assert lines[at + 3].startswith("Prefilter:")


def act(store, n, title, outcome, *, description="Received Royal Assent on 2 December 2026.", **kw):
    """One Act from Australia's register, stored as ingest would, ending as `outcome`."""
    day = kw.pop("day", NOW - timedelta(days=n))
    a = RawArticle(
        f"act{n}", "au-legislation", f"https://example.org/act{n}", title, description, day
    )
    store.add_raw([a], kw.pop("fetched", NOW))
    if outcome in ("included", "rejected"):
        answer = verdict_json(
            include=outcome == "included",
            category="decisions" if outcome == "included" else "none",
            reject_reason=kw.pop("why", "none"),
            substance=kw.pop("substance", 4),
        )
        store.save_verdict(a.id, Verdict.model_validate_json(answer), "v1", "claude-opus-5-5")
    elif outcome == "failed":
        for _ in range(MAX_ATTEMPTS):
            store.mark_attempt_failed(a.id)
    elif outcome != "pending":
        store.reject_without_llm(a.id, outcome)


@pytest.fixture
def acts(store):
    act(store, 1, "Domestic Gas Reservation Act 2026", "included")
    act(
        store,
        2,
        "Treasury Laws Amendment (Technical Changes No. 2) Act 2026",
        "rejected",
        why="trivial",
    )
    act(store, 3, "Aged Care Amendment Act 2026", "rejected", why="trivial", description=" ")
    act(store, 4, "Fair Work Amendment Act 2026", "rejected", why="opinion")
    act(store, 5, "Domestic Gas Reservation Act 2026", "duplicate")  # a free rule: no call
    act(store, 6, "Migration Amendment Act 2026", "pending")
    act(store, 7, "Biosecurity Amendment Act 2026", "failed")
    act(store, 8, "Old Act 2026", "included", fetched=NOW - timedelta(days=40))  # before
    put(store, "example-news", "included")  # another source's
    return store


def test_one_sources_verdicts_newest_first_with_what_became_of_each(acts):
    v = yields.verdicts(acts, "au-legislation", NOW)
    assert [a.id for a in v.articles] == [f"act{n}" for n in range(1, 8)]
    assert [(a.outcome, a.detail) for a in v.articles] == [
        ("included", "decisions, substance 4"),
        ("rejected", "trivial"),
        ("rejected", "trivial"),
        ("rejected", "opinion"),
        ("unclassified", "duplicate"),
        ("waiting", ""),
        ("failed", ""),
    ]
    assert v.reasons("rejected") == "trivial 2, opinion 1"


def test_the_verdict_list_shows_what_the_classifier_read(acts):
    text = yields.format_verdicts(yields.verdicts(acts, "au-legislation", NOW))
    since = NOW - timedelta(days=30)
    assert text.splitlines()[:5] == [
        f"Verdicts for au-legislation since {since:%Y-%m-%d}: 7 fetched in the last 30 days, "
        "newest first",
        "  classified 4: included 1, rejected 3 (trivial 2, opinion 1)",
        "  rejected before the classifier 1 (duplicate 1)",
        "  waiting 1",
        "  failed 1",
    ]
    assert "(1 of 7 have none)" in text
    day = NOW - timedelta(days=2)
    assert (
        f"{day:%Y-%m-%d}  rejected: trivial  [act2]\n"
        "  Treasury Laws Amendment (Technical Changes No. 2) Act 2026\n"
        "  Received Royal Assent on 2 December 2026."
    ) in text
    assert "  Aged Care Amendment Act 2026\n  (no description)" in text
    assert "rejected before the classifier: duplicate  [act5]" in text
    assert "waiting for the classifier  [act6]" in text
    assert "failed: the classifier gave no usable answer  [act7]" in text
    assert "Old Act" not in text


def test_a_withdrawn_story_says_so(acts):
    acts.retract("act1", "Withdrawn.", NOW)
    [first, *_] = yields.verdicts(acts, "au-legislation", NOW).articles
    assert first.detail == "decisions, substance 4, since withdrawn"


def test_verdicts_for_a_source_with_nothing_fetched(acts):
    quiet = yields.format_verdicts(yields.verdicts(acts, "ie-oireachtas", NOW, timedelta(days=7)))
    assert quiet == "No articles fetched from ie-oireachtas in the last 7 days."
    unknown = yields.format_verdicts(yields.verdicts(acts, "au-legislaton", NOW))
    assert unknown.endswith("in the last 30 days. It is not a source id NoNews reads.")


def test_the_verdicts_command(store, monkeypatch, capsys):
    now = datetime.now(UTC)
    act(store, 1, "Domestic Gas Reservation Act 2026", "included", day=now, fetched=now)
    act(store, 2, "Old Act 2026", "included", fetched=now - timedelta(days=10))
    argv = ["nonews", "--db", store.path, "sources", "--verdicts", "au-legislation", "--days", "7"]
    monkeypatch.setattr(sys, "argv", argv)
    cli.main()
    out = capsys.readouterr().out
    assert out.startswith("Verdicts for au-legislation since ")
    assert "1 fetched in the last 7 days" in out
    assert "Old Act" not in out  # fetched before the window
    assert "highest cost per published story" not in out
