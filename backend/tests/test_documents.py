"""Primary-document links: identify, search, pick, retries, and what the API shows."""

import json
from datetime import timedelta
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
from fastapi.testclient import TestClient

from nonews.api import create_app
from nonews.documents import DocRef, DocumentFinder, FederalRegister, link_documents
from nonews.merge import group_stories
from tests.conftest import NOW
from tests.test_merge import add

RULE = {
    "title": "Child Nutrition Programs: Aligning Program Requirements",
    "html_url": "https://www.federalregister.gov/d/2026-1",
    "publication_date": "2026-12-01",
    "agencies": [{"name": "Agriculture Department"}],
    "type": "Proposed Rule",
}


def ref(kind="federal_rule", queries=("child nutrition programs",), number=""):
    return json.dumps(
        {"kind": kind, "name": "", "number": number, "issuer": "", "search_queries": list(queries)}
    )


class FakeClaude:
    """Answers identify calls with `identify` and pick calls with `pick`."""

    def __init__(self, identify=None, pick=1, error=None):
        self.identify, self.pick, self.error, self.systems = identify or ref(), pick, error, []
        self.messages = SimpleNamespace(create=self._create)

    def _create(self, system, **kwargs):
        self.systems.append(system)
        if self.error:
            raise self.error
        text = json.dumps({"result": self.pick}) if "search results" in system else self.identify
        return SimpleNamespace(
            stop_reason="end_turn", content=[SimpleNamespace(type="text", text=text)]
        )


def register(results=(RULE,), status=200):
    """A Federal Register client whose API answers every search with `results`."""
    seen = []

    def handler(request):
        seen.append(parse_qs(urlsplit(str(request.url)).query))
        return httpx.Response(status, json={"results": list(results)})

    resolver = FederalRegister(httpx.Client(transport=httpx.MockTransport(handler)))
    return resolver, seen


def finder(claude, resolver=None):
    return DocumentFinder([resolver or register()[0]], client=claude)


def doc_status(store, aid):
    import sqlite3
    from contextlib import closing

    with closing(sqlite3.connect(store.path)) as conn:
        return conn.execute("SELECT doc_status FROM articles WHERE id = ?", (aid,)).fetchone()[0]


def test_federal_register_runs_each_query_and_merges_results():
    resolver, seen = register()
    found = resolver.search(
        DocRef.model_validate_json(
            ref(queries=["school meals", "child nutrition"], number="2026-1")
        ),
        NOW.date(),
    )
    assert [q["conditions[term]"] for q in seen] == [
        ["2026-1"],
        ["school meals"],
        ["child nutrition"],
    ]
    assert seen[0]["conditions[type][]"] == ["RULE", "PRORULE"]
    assert seen[0]["conditions[publication_date][gte]"] == ["2026-10-03"]
    assert [c.url for c in found] == [RULE["html_url"]]  # the same document once


def test_story_gets_its_rule(store):
    add(store, "a1", "npr-politics", "USDA proposes school lunch rules")
    claude = FakeClaude(pick=1)
    report = link_documents(store, finder(claude), NOW)
    assert (report.linked, report.not_found, report.failed) == (1, 0, 0)
    doc = TestClient(create_app(store)).get("/v1/articles/a1").json()["document"]
    assert doc == {
        "kind": "federal_rule",
        "title": RULE["title"],
        "url": RULE["html_url"],
        "database": "the Federal Register",
    }
    assert link_documents(store, finder(FakeClaude()), NOW).linked == 0  # done, not repeated


def test_state_and_foreign_decisions_are_skipped_after_one_call(store):
    add(store, "a1", "bbc-world", "City council bans e-bikes")
    claude = FakeClaude(identify=ref(kind="other", queries=()))
    link_documents(store, finder(claude), NOW)
    assert len(claude.systems) == 1
    assert doc_status(store, "a1") == "skipped"
    assert link_documents(store, finder(claude), NOW).linked == 0
    assert len(claude.systems) == 1


def test_kind_without_a_database_waits_for_one(store):
    add(store, "a1", "npr-politics", "Senate passes farm bill")
    claude = FakeClaude(identify=ref(kind="us_bill"))
    link_documents(store, finder(claude), NOW)
    assert doc_status(store, "a1") is None  # identification kept; no lookup yet
    link_documents(store, finder(claude), NOW)
    assert len(claude.systems) == 1  # not identified again


def test_no_match_is_searched_again_for_a_week(store):
    add(store, "a1", "npr-politics", "USDA proposes school lunch rules")
    assert link_documents(store, finder(FakeClaude(pick=0)), NOW).not_found == 1
    assert link_documents(store, finder(FakeClaude(pick=1)), NOW + timedelta(hours=2)).linked == 0
    assert link_documents(store, finder(FakeClaude(pick=1)), NOW + timedelta(days=2)).linked == 1


def test_old_story_not_found_is_left_alone(store):
    add(store, "a1", "npr-politics", "USDA proposes school lunch rules")
    link_documents(store, finder(FakeClaude(pick=0)), NOW)
    assert link_documents(store, finder(FakeClaude(pick=1)), NOW + timedelta(days=9)).linked == 0


def test_empty_search_needs_no_pick_call(store):
    add(store, "a1", "npr-politics", "USDA proposes school lunch rules")
    claude = FakeClaude()
    assert link_documents(store, finder(claude, register(results=())[0]), NOW).not_found == 1
    assert len(claude.systems) == 1


@pytest.mark.parametrize("failure", ["claude", "register"])
def test_failures_are_retried_next_run(store, failure):
    add(store, "a1", "npr-politics", "USDA proposes school lunch rules")
    claude = FakeClaude(error=ValueError("bad answer") if failure == "claude" else None)
    resolver = register(status=503)[0] if failure == "register" else None
    assert link_documents(store, finder(claude, resolver), NOW).failed == 1
    assert link_documents(store, finder(FakeClaude()), NOW).linked == 1


def test_only_decisions_from_non_primary_sources(store):
    add(store, "fr", "federal-register-significant", "Child nutrition programs rule")
    add(store, "gn", "npr-politics", "Town opens library", category="good_news")
    claude = FakeClaude()
    link_documents(store, finder(claude), NOW)
    assert claude.systems == []


def test_story_shares_a_document_found_by_another_version(store):
    add(store, "a1", "npr-politics", "USDA proposes school lunch rules for ultraprocessed food")
    add(store, "a2", "bbc-world", "USDA proposes school lunch rules on ultraprocessed food", 1)
    group_stories(store, None)
    store.save_document(
        "a2", {"kind": "federal_rule", "title": "T", "url": "U", "database": "D"}, NOW
    )
    item = TestClient(create_app(store)).get("/v1/feed/decisions").json()["items"][0]
    assert item["id"] == "a1"
    assert item["document"]["url"] == "U"
    assert "document" not in item["also"][0]


@pytest.mark.parametrize(("text", "stop"), [("nope", "end_turn"), ('{"result": 1}', "max_tokens")])
def test_unusable_answers_raise(store, text, stop):
    add(store, "a1", "npr-politics", "USDA proposes school lunch rules")
    item = store.needing_documents(NOW)[0].item
    client = SimpleNamespace(
        messages=SimpleNamespace(
            create=lambda **_: SimpleNamespace(
                stop_reason=stop, content=[SimpleNamespace(type="text", text=text)]
            )
        )
    )
    with pytest.raises(ValueError, match="document"):
        DocumentFinder([], client=client).identify(item)
