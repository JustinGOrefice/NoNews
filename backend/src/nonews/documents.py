"""Link Decisions stories to the primary document: the rule, bill, order or ruling itself.

Runs after classification and merging, on included Decisions stories from sources that
aren't primary themselves. Two small Claude calls per story:
1. identify: what kind of document the decision comes from, and words to search for it;
2. pick: which search result from an official database is that document, if any.
Only a single confident match is linked; anything else gets no link rather than a guess.
"""

from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any, Literal, Protocol

import anthropic
import httpx
from pydantic import BaseModel, ConfigDict, ValidationError

from .merge import Item

log = logging.getLogger(__name__)

DOC_MODEL = os.environ.get("NONEWS_DOC_MODEL", "claude-haiku-5-5")
RETRY_AFTER = timedelta(days=1)  # a story not found yet is searched again after this...
RETRY_FOR = timedelta(days=7)  # ...while it's this recent: rules are often published later
MAX_RESULTS = 5  # per query
MAX_QUERIES = 3
HTTP_TIMEOUT_S = 20

DocKind = Literal[
    "federal_rule", "executive_order", "us_bill", "federal_court_ruling", "other", "none"
]

IDENTIFY_PROMPT = """\
You read a news article about a decision and identify the official document the decision
comes from, so readers can be linked to it.

Kinds:
- federal_rule: a final or proposed rule from a U.S. federal agency.
- executive_order: a U.S. presidential executive order, memorandum or proclamation.
- us_bill: a bill or act of the U.S. Congress, whether pending, passed or signed into law.
- federal_court_ruling: a decision of the U.S. Supreme Court or another federal court.
- other: any other official document: state or local laws, state courts, other countries,
  international bodies.
- none: the article isn't about a decision recorded in a document, or doesn't say enough to
  tell which one.

Use only what the article says. Leave name and number empty unless the article gives them;
never guess a bill number, docket number or title.

search_queries: 2 or 3 short searches (2 to 4 words each) for an official database, where
every word must match. Use the formal words an agency, court or Congress would put in the
document's title, not news words: "child nutrition programs" or "school meals" rather than
"school lunch crackdown". Make each query a different guess. Empty for other and none."""

PICK_PROMPT = """\
You get a news article about a decision and numbered search results from {database}. Answer
with the number of the result that is the document the article's decision comes from, or 0
if none clearly is.

It must be that exact document. An earlier proposal of a final rule, a related notice, a
different bill on the same subject or another case is not it. When unsure, answer 0: no link
is better than a wrong one."""


class DocRef(BaseModel):
    """What the identify call returns."""

    model_config = ConfigDict(extra="forbid")

    kind: DocKind
    name: str
    number: str
    issuer: str
    search_queries: list[str]


class Pick(BaseModel):
    model_config = ConfigDict(extra="forbid")

    result: int


@dataclass(frozen=True)
class Candidate:
    title: str
    url: str
    published: str
    issuer: str
    doc_type: str


class Resolver(Protocol):
    """An official database that can be searched for one or more kinds of document."""

    name: str
    kinds: frozenset[str]

    def search(self, ref: DocRef, published: date) -> list[Candidate]:
        """The best matches, best first. Raises httpx.HTTPError when the service fails."""


class FederalRegister:
    """federalregister.gov: rules, proposed rules and presidential documents. No key needed."""

    name = "the Federal Register"
    kinds = frozenset({"federal_rule", "executive_order"})
    URL = "https://www.federalregister.gov/api/v1/documents.json"
    FIELDS = ("title", "html_url", "publication_date", "agencies", "type")

    def __init__(self, http: httpx.Client | None = None) -> None:
        self.http = http or httpx.Client(timeout=HTTP_TIMEOUT_S)

    def search(self, ref: DocRef, published: date) -> list[Candidate]:
        found: dict[str, Candidate] = {}
        for query in _queries(ref):
            for c in self._search(ref.kind, query, published):
                found.setdefault(c.url, c)
        return list(found.values())

    def _search(self, kind: str, query: str, published: date) -> list[Candidate]:
        types = ["PRESDOCU"] if kind == "executive_order" else ["RULE", "PRORULE"]
        params: list[tuple[str, str | int | float | bool | None]] = [
            ("conditions[term]", query),
            # Rules are often published days before or after the news covers them.
            ("conditions[publication_date][gte]", str(published - timedelta(days=60))),
            ("conditions[publication_date][lte]", str(published + timedelta(days=14))),
            ("order", "relevance"),
            ("per_page", MAX_RESULTS),
            *(("conditions[type][]", t) for t in types),
            *(("fields[]", f) for f in self.FIELDS),
        ]
        response = self.http.get(self.URL, params=params)
        response.raise_for_status()
        return [
            Candidate(
                title=r["title"],
                url=r["html_url"],
                published=r["publication_date"],
                issuer=", ".join(a.get("name") or "" for a in r.get("agencies") or []),
                doc_type=r.get("type") or "",
            )
            for r in response.json().get("results") or []
        ]


def _queries(ref: DocRef) -> list[str]:
    """The number on its own first, when the article gives one, then the model's queries."""
    queries = [ref.number] if ref.number else []
    queries += [q.strip() for q in ref.search_queries if q.strip()]
    return list(dict.fromkeys(queries))[: MAX_QUERIES + 1]


class DocumentFinder:
    """Identifies a story's document with Claude and looks it up in the resolvers."""

    def __init__(
        self,
        resolvers: list[Resolver],
        client: anthropic.Anthropic | None = None,
        model: str | None = None,
    ) -> None:
        self.resolvers = resolvers
        self.client = client or anthropic.Anthropic()
        self.model = model or DOC_MODEL

    def resolver_for(self, kind: str) -> Resolver | None:
        return next((r for r in self.resolvers if kind in r.kinds), None)

    def _ask(self, system: str, payload: dict[str, Any], schema: type[BaseModel]) -> Any:
        message = self.client.messages.create(
            model=self.model,
            max_tokens=1000,
            system=system,
            output_config={
                "effort": "low",
                "format": {"type": "json_schema", "schema": schema.model_json_schema()},
            },
            messages=[{"role": "user", "content": json.dumps(payload, ensure_ascii=False)}],
        )
        text = next((b.text for b in message.content if b.type == "text"), None)
        if message.stop_reason != "end_turn" or text is None:
            raise ValueError(f"document call stopped with {message.stop_reason}")
        try:
            return schema.model_validate_json(text)
        except ValidationError as e:
            raise ValueError(f"invalid document answer: {e}") from e

    def identify(self, item: Item) -> DocRef:
        result: DocRef = self._ask(IDENTIFY_PROMPT, _article(item), DocRef)
        return result

    def pick(self, item: Item, resolver: Resolver, found: list[Candidate]) -> Candidate | None:
        payload = {
            "article": _article(item),
            "results": {
                str(i + 1): {
                    "title": c.title,
                    "published": c.published,
                    "issuer": c.issuer,
                    "type": c.doc_type,
                }
                for i, c in enumerate(found)
            },
        }
        answer: Pick = self._ask(PICK_PROMPT.format(database=resolver.name), payload, Pick)
        return found[answer.result - 1] if 1 <= answer.result <= len(found) else None


def _article(item: Item) -> dict[str, str]:
    return {
        "source": item.source_id,
        "published": item.published_at.date().isoformat(),
        "headline": item.original_title,
        "summary": item.description or item.summary,
    }


@dataclass
class DocJob:
    item: Item
    ref: DocRef | None


class DocumentStore(Protocol):
    def needing_documents(self, now: datetime) -> list[DocJob]:
        """Decisions stories to identify, or to search again."""

    def save_doc_ref(self, article_id: str, ref: DocRef, status: str | None) -> None:
        """Keep the identification; status "skipped" when there's nothing to look up."""

    def save_document(
        self, article_id: str, document: dict[str, str] | None, now: datetime
    ) -> None:
        """Record a search: the document found, or None."""


@dataclass
class DocReport:
    linked: int = 0
    not_found: int = 0
    failed: int = 0


def link_documents(store: DocumentStore, finder: DocumentFinder, now: datetime) -> DocReport:
    """Find the primary document for each story that needs one. A failed call or search
    leaves the story as it was, to retry next run."""
    report = DocReport()
    for job in store.needing_documents(now):
        try:
            if job.ref is None:
                job.ref = finder.identify(job.item)
                unlinkable = job.ref.kind in {"other", "none"}
                store.save_doc_ref(job.item.id, job.ref, "skipped" if unlinkable else None)
                if unlinkable:
                    continue
            resolver = finder.resolver_for(job.ref.kind)
            if resolver is None:
                continue  # no key for this database yet; the identification is kept
            found = resolver.search(job.ref, job.item.published_at.date())
            match = finder.pick(job.item, resolver, found) if found else None
        except (anthropic.APIError, httpx.HTTPError, ValueError) as e:
            log.warning("document lookup failed for %s: %s", job.item.id, e)
            report.failed += 1
            continue
        document = None
        if match is not None:
            document = {
                "kind": job.ref.kind,
                "title": match.title,
                "url": match.url,
                "database": resolver.name,
            }
        store.save_document(job.item.id, document, now)
        if document:
            report.linked += 1
        else:
            report.not_found += 1
    return report
