"""Command line entry point: `nonews ingest` and `nonews serve`."""

from __future__ import annotations

import argparse
import json
import logging
import os
import sqlite3
import unicodedata
from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from .store import BUSY_TIMEOUT_S, Store

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"  # backend/.env


def load_env_file(path: Path = ENV_FILE) -> None:
    """Read KEY=value lines (API keys) into the environment. Variables already set win."""
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        key, sep, value = line.strip().partition("=")
        if sep and key and not key.startswith("#"):
            os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="nonews")
    parser.add_argument("--db", default=os.environ.get("NONEWS_DB", "nonews.db"))
    parser.add_argument("-v", "--verbose", action="store_true")
    sub = parser.add_subparsers(dest="command", required=True)

    ingest = sub.add_parser("ingest", help="fetch feeds and classify new articles")
    ingest.add_argument("--per-source", type=int, default=15)
    ingest.add_argument("--classify-limit", type=int, default=200)
    ingest.add_argument(
        "--fetch-only", action="store_true", help="fetch and store without classifying"
    )

    add_editor_commands(sub)
    add_report_commands(sub)
    feedback = sub.add_parser(
        "feedback", help="readers' feedback: useful, not for me, and section length"
    )
    feedback.add_argument("--days", type=int, default=7)
    metrics = sub.add_parser(
        "metrics", help="weekly readers, returning readers, useful taps and report rate"
    )
    metrics.add_argument("--weeks", type=int, default=8)
    costs = sub.add_parser("costs", help="what the Claude calls cost, by month or day (private)")
    period = costs.add_mutually_exclusive_group()
    period.add_argument("--months", type=int, default=3)
    period.add_argument("--days", type=int, help="by UTC day instead, for the last N days")
    balance = sub.add_parser(
        "balance", help="who decided and whose cause it advances, plus silent topics (private)"
    )
    balance.add_argument("--days", type=int, default=30)
    balance.add_argument(
        "--sample",
        type=int,
        metavar="N",
        help="instead of the counts, list N tagged stories with their tags, to check them (#90)",
    )
    documents = sub.add_parser(
        "documents",
        help="where the document finder stands, and which countries it has no database for",
    )
    documents.add_argument("--days", type=int, default=30)
    sources = sub.add_parser(
        "sources", help="what each source yields for its classifier cost, worst first (private)"
    )
    sources.add_argument("--days", type=int, default=30, help="articles fetched in the last N days")
    sources.add_argument(
        "--verdicts",
        metavar="SOURCE_ID",
        help="list this source's articles instead, each with what the classifier read and decided",
    )

    titles = sub.add_parser(
        "regulation-titles",
        help="a sample of Australia's or Canada's regulation titles, with the rules for "
        "routine titles counted",
    )
    titles.add_argument(
        "--country",
        choices=("au", "ca"),
        default="au",
        help="au: Australia's Federal Register of Legislation; ca: Canada Gazette Part II",
    )
    titles.add_argument(
        "--days", type=int, default=90, help="registered or published in the last N days"
    )
    titles.add_argument(
        "--matched",
        action="store_true",
        help="list the titles each rule matches, not the ones none does",
    )

    serve = sub.add_parser("serve", help="run the HTTP API")
    serve.add_argument(
        "--host",
        default="127.0.0.1",
        help="use 0.0.0.0 to allow phones on your network to connect",
    )
    serve.add_argument("--port", type=int, default=8000)
    serve.add_argument(
        "--behind-proxy",
        action="store_true",
        help="trust the reverse proxy's X-Forwarded-For (only when the port isn't public)",
    )

    # Running on a server (wiki: Hosting).
    backup = sub.add_parser("backup", help="write a consistent snapshot of the database")
    backup.add_argument("--dir", type=Path, help="default: backups/ next to the database")
    backup.add_argument("--keep", type=int, default=7, help="days of snapshots to keep")
    worker = sub.add_parser(
        "worker",
        help="run ingest on a schedule, back up nightly, and email the editor about new reports "
        "and failing sources",
    )
    worker.add_argument("--every", type=int, default=30, help="minutes between ingest starts")
    worker.add_argument("--backup-hour", type=int, default=3, help="UTC hour for the backup")
    worker.add_argument("--backup-dir", type=Path)
    worker.add_argument("--keep", type=int, default=7, help="days of snapshots to keep")
    sub.add_parser(
        "alert-test",
        help="send one test email with the settings of the emails to the editor, to check them",
    )
    return parser


def add_editor_commands(sub: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """The NoNews editor's changes to a published story (Philosophy 2.5 and 2.6)."""
    correct = sub.add_parser(
        "correct", help="correct NoNews's rewrite of a story; the old wording stays public"
    )
    correct.add_argument("article_id")
    correct.add_argument("--note", required=True, help="what was wrong, shown to readers")
    correct.add_argument("--headline")
    correct.add_argument("--summary")
    correct.add_argument("--why", help="new why_it_matters")
    retract = sub.add_parser(
        "retract", help="take a story out of the feed; its page stays, marked retracted"
    )
    retract.add_argument("article_id")
    retract.add_argument("--note", required=True, help="why, shown to readers")
    retag = sub.add_parser(
        "retag",
        help="fix a story's topics or regions; kept privately, not a public correction",
    )
    retag.add_argument("article_id")
    retag.add_argument("--note", required=True, help="what was wrong, kept privately")
    retag.add_argument(
        "--topics", nargs="*", metavar="TOPIC", help="the story's topics; none at all clears them"
    )
    retag.add_argument(
        "--regions", nargs="*", metavar="CODE", help="region codes (gb, us-oh); none clears them"
    )


def add_report_commands(sub: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """Readers' problem reports: list, resolve, and delete one at its writer's request."""
    reports = sub.add_parser("reports", help="readers' problem reports, oldest first")
    reports.add_argument("--all", action="store_true", help="include resolved reports")
    reports.add_argument("--days", type=int, help="only reports from the last N days")
    reports.add_argument("--story", help="only reports on this article or any version of it")
    reports.add_argument("--note", help="only reports whose note contains this (any case)")
    resolve = sub.add_parser("resolve", help="close a report, saying what was done")
    resolve.add_argument("report_id", type=int)
    resolve.add_argument("--note", required=True, help="e.g. 'corrected', 'no change: accurate'")
    delete = sub.add_parser(
        "delete-report", help="delete a report at its writer's request (wiki: Privacy)"
    )
    delete.add_argument("report_id", type=int)
    delete.add_argument("--yes", action="store_true", help="don't ask for confirmation")
    compact = sub.add_parser(
        "compact", help="rewrite the database so deleted data leaves no copy (delete-report does)"
    )
    compact.add_argument(
        "--trial",
        action="store_true",
        help="time it on a copy instead, and leave the database alone (wiki: Hosting)",
    )


def main() -> None:
    load_env_file()
    parser = build_parser()
    args = parser.parse_args()
    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.WARNING,
        format="%(levelname)s %(name)s: %(message)s",
    )
    # httpx logs each request's URL at INFO; Legistar tokens travel in the URL.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    if args.command == "regulation-titles":  # reads a register, not the database
        try:
            print(_regulation_titles(args))
        except ValueError as e:
            parser.error(str(e))
        return
    if args.command == "alert-test":  # uses only the mail settings, not the database
        from .alerts import send_test

        sent, message = send_test(datetime.now(UTC))
        print(message)
        raise SystemExit(0 if sent else 1)
    store = Store(args.db)

    if args.command == "ingest":
        _ingest(store, args)
    elif args.command == "serve":
        import uvicorn

        from .api import create_app

        # Behind Caddy every request comes from the proxy: without the forwarded address, all
        # readers would share one rate limit. "*" is safe only because the port isn't public.
        # No access log: it would keep each reader's address and path (with ?region=) in the
        # container logs, and the privacy policy says the server keeps neither (wiki: Privacy).
        # Errors and warnings are still logged.
        uvicorn.run(
            create_app(store),
            host=args.host,
            port=args.port,
            proxy_headers=args.behind_proxy,
            forwarded_allow_ips="*" if args.behind_proxy else None,
            access_log=False,
        )
    elif args.command in {"backup", "worker"}:
        _server(store, args)
    else:
        try:
            _editor(store, args)
        except (LookupError, ValueError) as e:
            parser.error(str(e))


def _regulation_titles(args: argparse.Namespace) -> str:
    import httpx

    from . import canada_gazette, regulation_titles

    if args.days < 1:  # a window of no days has no rate a day
        raise ValueError("--days must be at least 1")
    today = datetime.now(UTC).date()
    since = today - timedelta(days=args.days)
    read, whose = {
        "au": (regulation_titles.read, "the Federal Register of Legislation"),
        "ca": (canada_gazette.read, "the Canada Gazette"),
    }[args.country]
    try:
        sample = read(since, today)
    except (httpx.HTTPError, ValueError) as e:
        raise ValueError(f"{whose} couldn't be read: {e}") from e
    return regulation_titles.format_sample(sample, matched=args.matched)


def _server(store: Store, args: argparse.Namespace) -> None:
    from .alerts import MailSettings, ReportAlert, SourceAlert
    from .ops import Worker, backup, backup_folder

    if args.command == "backup":
        folder = args.dir or backup_folder(store.path)
        print(f"backup written: {backup(store, folder, args.keep, datetime.now(UTC))}")
        return
    mail = MailSettings.from_env()  # None: the editor isn't emailed (wiki: Hosting)
    Worker(
        store,
        every=timedelta(minutes=args.every),
        backup_hour=args.backup_hour,
        backup_dir=args.backup_dir or backup_folder(store.path),
        keep_days=args.keep,
        ingest_args=[],
        alerts=[ReportAlert(store, mail), SourceAlert(store, mail)] if mail else [],
    ).run()


def _ingest(store: Store, args: argparse.Namespace) -> None:
    """Fetch, then judge what's new, each part unless another ingest is doing it (the report's
    `busy`). The worker runs a fetch-only ingest while a full one waits for a batch (#110)."""
    from .backends import (
        make_city_fetcher,
        make_classifier,
        make_document_finder,
        make_local_screen,
        make_matcher,
        make_national_law_fetcher,
        make_regulation_fetcher,
        make_results_fetchers,
        make_state_fetcher,
        make_tagger,
    )
    from .costs import Meter, daily_budget, local_share
    from .ops import ingest_lock
    from .pipeline import IngestReport, fetch_new, judge_new

    report = IngestReport()
    with ingest_lock(store.path, "fetch") as free:
        if free:
            fetch_new(
                store,
                report,
                args.per_source,
                states=make_state_fetcher(),
                cities=make_city_fetcher(),
                laws=make_national_law_fetcher(),
                regulations=make_regulation_fetcher(),
                results=make_results_fetchers(),
            )
        else:
            report.busy.append("fetch")
    if not args.fetch_only:
        with ingest_lock(store.path, "classify") as free:
            if free:
                meter = Meter(store)
                judge_new(
                    store,
                    make_classifier(meter),
                    report,
                    args.classify_limit,
                    matcher=make_matcher(meter),
                    documents=make_document_finder(meter, store),
                    screen=make_local_screen(meter),
                    tagger=make_tagger(meter),
                    budget=daily_budget(),
                    local_share=local_share(),
                )
            else:
                report.busy.append("classify")
    print(json.dumps(asdict(report), indent=2))


def _editor(store: Store, args: argparse.Namespace) -> None:
    now = datetime.now(UTC)
    if args.command == "correct":
        fields = {"headline": args.headline, "summary": args.summary, "why_it_matters": args.why}
        store.correct(args.article_id, args.note, fields, now)
        print(f"corrected {args.article_id}; it's listed at /v1/corrections")
    elif args.command == "retract":
        store.retract(args.article_id, args.note, now)
        print(f"retracted {args.article_id}; it's listed at /v1/corrections")
    elif args.command == "retag":
        _retag(store, args, now)
    elif args.command == "reports":
        since = now - timedelta(days=args.days) if args.days else None
        for r in store.reports(args.all, since, args.story, args.note):
            print_report(r)
        count, stories = store.report_rate(now - timedelta(days=7))
        print(f"last 7 days: {count} reports on {stories} stories published")
    elif args.command == "resolve":
        store.resolve_report(args.report_id, args.note, now)
        print(f"resolved #{args.report_id}")
    elif args.command == "delete-report":
        _delete_report(store, args.report_id, args.yes)
    elif args.command == "compact":
        if args.trial:
            _compact_trial(store)
        else:
            _compact(store)
    else:
        _report(store, args, now)


def _retag(store: Store, args: argparse.Namespace, now: datetime) -> None:
    tags = {"topics": args.topics, "regions": args.regions}
    others = store.retag(args.article_id, args.note, tags, now)
    print(f"retagged {args.article_id}; the record is private")
    for o in others:
        print(
            f"  not changed, another version of this story: {o['id']} "
            f"(topics: {', '.join(o['topics']) or 'none'}; "
            f"regions: {', '.join(o['regions']) or 'none'})"
        )


# Bidirectional overrides and isolates: they reorder the text that follows them on screen.
_BIDI = frozenset("\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069")


def printable(text: str) -> str:
    """A reader's text on one line, with no control character that could make the terminal show
    something else: escape sequences, a carriage return, a line that looks like another report."""
    return "".join(" " if unicodedata.category(c) == "Cc" or c in _BIDI else c for c in text)


def print_report(r: dict[str, Any]) -> None:
    state = f"resolved: {r['resolution']}" if r["resolved_at"] else "open"
    print(f"#{r['id']} {r['at'][:16]} {r['reason']} [{state}]")
    print(f"    {r['article_id']} {r['source_id']}: {r['headline']}")
    if r["note"]:
        print(f"    note: {printable(r['note'])}")


def _delete_report(store: Store, report_id: int, yes: bool) -> None:
    """A reader asked for their report to be deleted (wiki: Privacy): the whole row goes, then
    the database is compacted so no copy of it stays in the file. Backups still hold it until
    they age out."""
    found = store.report(report_id)
    if found is None:
        raise LookupError(f"no report {report_id}")
    print_report(found)
    if not yes:
        try:
            answer = input("Delete this report? It can't be undone. [y/N] ")
        except EOFError:
            answer = ""
        if answer.strip().lower() not in {"y", "yes"}:
            print("not deleted")
            return
    store.delete_report(report_id)
    print(f"deleted #{report_id}")
    _compact(store)


def _compact(store: Store) -> None:
    free, needed = store.compact_room()
    if free < needed:  # a VACUUM that fills the disk fails, and ingest's writes fail with it
        print(
            f"not compacted: it needs about {needed / 1e6:,.0f} MB of free disk and "
            f"{free / 1e6:,.0f} MB is free. Free some space, then run `nonews compact` again"
        )
        raise SystemExit(1)
    try:
        done = store.compact()
    except sqlite3.OperationalError as e:  # e.g. locked by a long ingest write
        print(f"couldn't compact the database ({e}): run `nonews compact` again")
        raise SystemExit(1) from e
    if done:
        print("database compacted: no copy of deleted data is left in it")
    else:
        print("database compacted, but a reader kept its log busy: run `nonews compact` again")
        raise SystemExit(1)


def _compact_trial(store: Store) -> None:
    """How long `compact` would hold off ingest's writes, measured on a copy (#277)."""
    free, needed = store.compact_room()
    size = needed // 2
    if free < 3 * size:  # the copy, and the room a compact of it needs
        print(
            f"not run: the trial needs about {3 * size / 1e6:,.0f} MB of free disk and "
            f"{free / 1e6:,.0f} MB is free"
        )
        raise SystemExit(1)
    seconds, after = store.compact_trial()
    print("Compact trial on a copy of the database. The database wasn't changed; the copy is gone.")
    print(f"    database with its log: {size / 1e6:,.1f} MB ({after / 1e6:,.1f} MB compacted)")
    print(f"    free disk: {free / 1e6:,.0f} MB (a compact needs about {needed / 1e6:,.0f} MB)")
    print(f"    time: {seconds:.1f} s")
    if seconds < BUSY_TIMEOUT_S:
        print(f"That's within the {BUSY_TIMEOUT_S} s an ingest write waits for the database.")
    else:
        print(
            f"That's longer than the {BUSY_TIMEOUT_S} s an ingest write waits for the database: "
            "a write that starts during a compact would fail. Hold ingest during one (#277)."
        )


def _report(store: Store, args: argparse.Namespace, now: datetime) -> None:
    """The editor's read-only reports."""
    if args.command == "feedback":
        print_feedback(store.feedback_summary(now - timedelta(days=args.days)), args.days)
    elif args.command == "metrics":
        print_metrics(store.weekly_metrics(now, args.weeks))
    elif args.command == "costs":
        if args.days:
            print_costs(store.daily_costs(args.days, now))
        else:
            print_costs(store.monthly_costs(args.months, now))
    elif args.command == "balance":
        from . import balance

        window = timedelta(days=args.days)
        if args.sample is None:
            print(balance.format_report(balance.report(store, now, window)))
        else:
            picked, total = balance.sample(store, now, args.sample, window)
            print(balance.format_sample(picked, total, now - window))
    elif args.command == "documents":
        from . import doc_report

        print(doc_report.format_report(doc_report.report(store, now, timedelta(days=args.days))))
    elif args.command == "sources":
        from . import yields

        window = timedelta(days=args.days)
        if args.verdicts:
            print(yields.format_verdicts(yields.verdicts(store, args.verdicts, now, window)))
        else:
            print(yields.format_report(yields.report(store, now, window)))


def print_costs(rows: list[dict[str, Any]]) -> None:
    """Private: what the Claude calls cost at list price, per month or day, task, model and
    batch or single call. The Anthropic console is the bill; this splits it by what NoNews used
    the calls for, and shows how often the prompts came from the cache (#114)."""
    if not rows:
        print("No Claude calls recorded yet.")
        return
    periods: dict[str, list[dict[str, Any]]] = {}
    for r in rows:
        periods.setdefault(r["period"], []).append(r)
    for period, items in periods.items():
        total = sum(r["cost"] or 0 for r in items)
        classified = sum(r["calls"] for r in items if r["task"] == "classify")
        print(f"{period}: ${total:,.2f}")
        for r in items:
            kind = "batch" if r["batch"] else "single"
            cached = pct(r["cache_read"], r["cache_read"] + r["cache_write"])
            unpriced = f"  ({r['unpriced']} unpriced)" if r["unpriced"] else ""
            print(
                f"    {r['task']:<9} {r['model']:<18} {kind:<6} {r['calls']:>6} calls  "
                f"{r['input']:>10,} new  {r['cache_write']:>10,} written  "
                f"{r['cache_read']:>11,} read {cached:>4} hit  {r['output']:>9,} out  "
                f"${r['cost'] or 0:>8,.2f}{unpriced}"
            )
        if classified:
            # Calls, not articles: a cache warm-up and a question asked again are calls too.
            print(f"    per classify call (all tasks): ${total / classified:.4f}")
    print(
        "Input tokens: new (not cached), written to the prompt cache (a miss: 2x the input "
        "price for 1 hour, 1.25x for 5 minutes) and read from it (5-10% of the input price). "
        "Hit: the share of cached tokens that were reads; well under 100% means cold runs (#114)."
    )


def pct(part: int, whole: int) -> str:
    return f"{100 * part / whole:.0f}%" if whole else "-"


def print_metrics(weeks: list[dict[str, Any]]) -> None:
    """Roadmap item 10: what NoNews counts instead of engagement. The current week is partial."""
    print(
        f"{'Week of':<11} {'Readers':>7} {'Returning':>9} {'Kept':>5} {'Useful':>6} "
        f"{'Not for me':>10} {'Reports':>7} {'Stories':>7} {'Report rate':>11}"
    )
    previous = 0
    for w in weeks:
        print(
            f"{w['week']:<11} {w['readers']:>7} {w['returning']:>9} "
            f"{pct(w['returning'], previous):>5} {w['useful']:>6} {w['not_for_me']:>10} "
            f"{w['reports']:>7} {w['published']:>7} {pct(w['reports'], w['published']):>11}"
        )
        previous = w["readers"]
    print(
        "Readers: apps that checked in that week. Returning: those that also did the week before."
    )
    print("Kept: returning readers as a share of the week before's readers.")


def print_feedback(s: dict[str, Any], days: int) -> None:
    """The editor's view of readers' feedback. None of it changes how stories are ranked."""
    print(f"Last {days} days")
    print("This was useful (taps / stories published):")
    for category in sorted(set(s["published"]) | set(s["useful"])):
        print(f"    {category}: {s['useful'].get(category, 0)} / {s['published'].get(category, 0)}")
    print("Not for me:")
    for reason, n in sorted(s["not_for_me"].items(), key=lambda x: -x[1]):
        print(f"    {reason}: {n}")
    for tag, n in sorted(s["see_less"].items(), key=lambda x: -x[1]):
        print(f"        {tag}: {n}")
    print("Section length (too few / about right / too many):")
    for category, a in sorted(s["sections"].items()):
        counts = " / ".join(str(a.get(k, 0)) for k in ("too_few", "about_right", "too_many"))
        print(f"    {category}: {counts}")
    for kind, title in (("useful", "Most useful"), ("not_for_me", "Most often not for me")):
        if s["top"][kind]:
            print(f"{title}:")
            for t in s["top"][kind]:
                print(f"    {t['n']}  {t['article_id']} {t['source_id']}: {t['headline']}")


if __name__ == "__main__":
    main()
