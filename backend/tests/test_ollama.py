"""The local Ollama backend, with Ollama's HTTP API replaced by httpx.MockTransport."""

import json
import sqlite3
from contextlib import closing

import httpx
import pytest

from nonews import pipeline
from nonews.backends import make_classifier
from nonews.classify import Classifier, ClassifierUnavailable
from nonews.ollama import OllamaClassifier, json_object_text
from nonews.store import SCHEMA, Store
from tests.conftest import NOW
from tests.fakes import verdict_json


def _ollama(handler, **kwargs):
    http = httpx.Client(base_url="http://ollama.test", transport=httpx.MockTransport(handler))
    return OllamaClassifier(http=http, model="gpt-oss:20b", num_ctx=8192, **kwargs)


def _reply(content, done_reason="stop", status=200):
    def handler(request):
        handler.requests.append(json.loads(request.content))
        body = {"message": {"role": "assistant", "content": content}, "done_reason": done_reason}
        return httpx.Response(status, json=body)

    handler.requests = []
    return handler


def test_classify_parses_and_normalizes(raw_articles, source):
    handler = _reply(verdict_json(substance=9, sensationalism=0))
    v = _ollama(handler).classify(raw_articles[0], source)
    assert v.include
    assert (v.substance, v.sensationalism) == (5, 1)  # clamped, same as Claude's path
    assert v.topics == ["government", "environment"]  # duplicates dropped
    assert (v.leagues, v.teams) == ([], [])  # sports stories only
    assert v.regions == ["us-oh", "us"]  # valid codes, lowercased, unique


def test_request_shape(raw_articles, source):
    handler = _reply(verdict_json())
    _ollama(handler).classify(raw_articles[0], source)
    req = handler.requests[0]
    assert req["model"] == "gpt-oss:20b"
    assert req["stream"] is False
    assert req["think"] == "low"
    assert req["format"] == "json"
    assert req["options"] == {"num_ctx": 8192, "temperature": 0}
    assert req["messages"][0]["role"] == "system"
    assert "editorial filter for NoNews" in req["messages"][0]["content"]
    assert '"neutral_headline"' in req["messages"][0]["content"]  # schema is in the prompt
    assert '"source": "NPR Politics"' in req["messages"][1]["content"]


@pytest.mark.parametrize(
    "handler",
    [
        _reply("not json"),
        _reply(verdict_json(), done_reason="length"),
        _reply("", status=500),
        lambda request: httpx.Response(200, json={"done_reason": "stop"}),
        lambda request: (_ for _ in ()).throw(httpx.ReadTimeout("slow", request=request)),
        # #179: a proxy's HTML error page with status 200, and JSON that isn't an object.
        lambda request: httpx.Response(200, text="<html>Bad gateway</html>"),
        lambda request: httpx.Response(200, json=["not", "an", "object"]),
        lambda request: httpx.Response(200, json={"done_reason": "stop", "message": "hi"}),
    ],
    ids=[
        "bad-json",
        "truncated",
        "server-error",
        "no-message",
        "read-timeout",
        "html-with-200",
        "json-list",
        "message-not-an-object",
    ],
)
def test_unusable_output_returns_none(raw_articles, source, handler):
    assert _ollama(handler).classify(raw_articles[0], source) is None


def _replies(*contents):
    """A server that answers each request with the next content in turn."""

    def handler(request):
        handler.requests.append(json.loads(request.content))
        content = contents[len(handler.requests) - 1]
        return httpx.Response(
            200, json={"message": {"role": "assistant", "content": content}, "done_reason": "stop"}
        )

    handler.requests = []
    return handler


def test_invalid_verdict_is_retried_with_the_errors(raw_articles, source):
    bad = verdict_json(include=False, category="drama_conflict", reject_reason="drama_conflict")
    handler = _replies(bad, verdict_json())
    v = _ollama(handler).classify(raw_articles[0], source)
    assert v is not None
    assert v.include
    assert len(handler.requests) == 2
    retry = handler.requests[1]["messages"]
    assert [m["role"] for m in retry] == ["system", "user", "assistant", "user"]
    assert retry[2]["content"] == bad
    assert "category" in retry[3]["content"]
    assert "'decisions'" in retry[3]["content"]  # pydantic's message lists the valid values


def test_fenced_json_reply_is_accepted(raw_articles, source):
    handler = _replies(f"\n\n```json\n{verdict_json()}\n```\n")
    v = _ollama(handler).classify(raw_articles[0], source)
    assert v is not None
    assert v.include
    assert len(handler.requests) == 1


@pytest.mark.parametrize(
    ("reply", "expected"),
    [
        ('{"a": 1}', '{"a": 1}'),
        ('```json\n{"a": {"b": 2}}\n```', '{"a": {"b": 2}}'),
        ('Sure! {"a": 1} Hope that helps.', '{"a": 1}'),
        ("no json here", "no json here"),
        ("} backwards {", "} backwards {"),
    ],
)
def test_json_object_text(reply, expected):
    assert json_object_text(reply) == expected


def test_invalid_twice_gives_up(raw_articles, source):
    handler = _replies("not json", verdict_json(category="politics"))
    assert _ollama(handler).classify(raw_articles[0], source) is None
    assert len(handler.requests) == 2


def test_ollama_down_or_model_missing_is_unavailable(raw_articles, source):
    def refused(request):
        raise httpx.ConnectError("refused", request=request)

    with pytest.raises(ClassifierUnavailable, match="ollama serve"):
        _ollama(refused).classify(raw_articles[0], source)
    with pytest.raises(ClassifierUnavailable, match="ollama pull gpt-oss:20b"):
        _ollama(_reply("", status=404)).classify(raw_articles[0], source)


def test_unavailable_stops_run_without_using_up_attempts(store, raw_articles):
    def refused(request):
        raise httpx.ConnectError("refused", request=request)

    store.add_raw(raw_articles, NOW)
    report = pipeline.IngestReport()
    pipeline.classify_pending(store, _ollama(refused), 50, report)
    assert report.failed == 0
    assert "ollama serve" in report.classifier_error
    assert len(store.pending(50)) == 1


def test_verdicts_record_which_model_made_them(store, raw_articles):
    store.add_raw(raw_articles, NOW)
    pipeline.classify_pending(store, _ollama(_reply(verdict_json())), 50, pipeline.IngestReport())
    with closing(sqlite3.connect(store.path)) as conn, conn:
        rows = conn.execute("SELECT classified_by FROM articles WHERE status = 'included'")
        assert rows.fetchall() == [("gpt-oss:20b",)]


def test_old_database_gains_classified_by_column(tmp_path):
    path = tmp_path / "old.db"
    with closing(sqlite3.connect(path)) as conn, conn:
        old_schema = "\n".join(line for line in SCHEMA.splitlines() if "classified_by" not in line)
        conn.executescript(old_schema)
    Store(path)
    with closing(sqlite3.connect(path)) as conn, conn:
        columns = {r[1] for r in conn.execute("PRAGMA table_info(articles)")}
    assert "classified_by" in columns


def test_backend_env_var_selects_classifier(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.delenv("NONEWS_BACKEND", raising=False)
    assert isinstance(make_classifier(), Classifier)
    monkeypatch.setenv("NONEWS_BACKEND", "ollama")
    monkeypatch.setenv("OLLAMA_API_BASE", "http://gpu-box:11434")
    monkeypatch.setenv("NONEWS_OLLAMA_MODEL", "qwen3:14b")
    local = make_classifier()
    assert isinstance(local, OllamaClassifier)
    assert local.model == "qwen3:14b"
    assert str(local.http.base_url) == "http://gpu-box:11434"
    assert local.workers == 1
    monkeypatch.setenv("NONEWS_BACKEND", "olama")
    with pytest.raises(ValueError, match="NONEWS_BACKEND"):
        make_classifier()


def test_a_page_that_isnt_json_fails_one_article_not_the_run(store, raw_articles):
    """#179: the JSONDecodeError used to leave classify_pending and end the ingest."""
    store.add_raw(raw_articles, NOW)
    clf = _ollama(lambda request: httpx.Response(200, text="<html>Bad gateway</html>"))
    report = pipeline.IngestReport()
    pipeline.classify_pending(store, clf, 50, report)
    assert (report.failed, report.classifier_error) == (1, None)
