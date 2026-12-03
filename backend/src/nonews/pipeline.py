"""Ingest pipeline: fetch feeds -> dedupe -> prefilter -> classify -> store."""

from __future__ import annotations

import hashlib
import logging
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

import anthropic

from .classify import ClassifierUnavailable, Verdict, VerdictClassifier
from .fetch import RawArticle, fetch_source
from .prefilter import prefilter_reason
from .sources import SOURCES, SOURCES_BY_ID, Source
from .store import Store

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
    prefiltered: int = 0
    included: int = 0
    rejected: int = 0
    failed: int = 0
    classifier_error: str | None = None
    source_errors: dict[str, str] = field(default_factory=dict)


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
                report.source_errors[source.id] = f"{type(e).__name__}: {e}"
                log.warning("fetch failed for %s: %s", source.id, e)
                continue
            report.fetched += len(articles)
            report.new += store.add_raw(articles, now)


def classify_pending(
    store: Store, classifier: VerdictClassifier, limit: int, report: IngestReport
) -> None:
    pending = store.pending(limit)
    to_classify = []
    for article in pending:
        if article.source_id not in SOURCES_BY_ID:  # source removed from the allowlist
            store.reject_without_llm(article.id, "source_removed")
            continue
        reason = prefilter_reason(article.title)
        if reason:
            store.reject_without_llm(article.id, reason)
            report.prefiltered += 1
        else:
            to_classify.append(article)

    def work(article: RawArticle) -> tuple[RawArticle, Verdict | None]:
        return article, classifier.classify(article, SOURCES_BY_ID[article.source_id])

    with ThreadPoolExecutor(max_workers=classifier.workers) as pool:
        for future in [pool.submit(work, a) for a in to_classify]:
            try:
                article, verdict = future.result()
            except anthropic.RateLimitError:
                log.warning("rate limited; leaving remaining articles for the next run")
                break
            except ClassifierUnavailable as e:
                log.error("%s; leaving remaining articles for the next run", e)
                report.classifier_error = str(e)
                break
            if verdict is None:
                store.mark_attempt_failed(article.id)
                report.failed += 1
                continue
            store.save_verdict(article.id, verdict, POLICY_VERSION, classifier.model)
            if verdict.include:
                report.included += 1
            else:
                report.rejected += 1


def run_ingest(
    store: Store,
    classifier: VerdictClassifier | None,
    per_source: int = 15,
    classify_limit: int = 200,
    sources: tuple[Source, ...] = SOURCES,
) -> IngestReport:
    report = IngestReport()
    fetch_all(store, sources, per_source, report)
    if classifier is not None:
        classify_pending(store, classifier, classify_limit, report)
    return report
