"""Readers' "report a problem": the API, its limits, and the editor's commands."""

import sys

import pytest
from fastapi.testclient import TestClient

from nonews import api as api_module
from nonews import cli
from nonews.api import create_app
from tests.conftest import NOW
from tests.test_merge import add


@pytest.fixture
def client(store):
    add(store, "a1", "npr-politics", "Council adopts water budget")
    return TestClient(create_app(store))


def report(client, article="a1", **body):
    return client.post(f"/v1/articles/{article}/reports", json={"reason": "slanted", **body})


def test_report_is_stored_without_reader_data(client, store):
    assert report(client, note="  The headline takes a side. ").status_code == 201
    [r] = store.reports()
    assert (r["article_id"], r["reason"], r["note"]) == (
        "a1",
        "slanted",
        "The headline takes a side.",
    )
    assert set(r) == {"id", "article_id", "at", "reason", "note", "resolved_at", "resolution",
                      "headline", "source_id", "url"}  # fmt: skip


@pytest.mark.parametrize(
    ("article", "body", "status"),
    [
        ("nope", {}, 404),
        ("a1", {"reason": "boring"}, 422),
        ("a1", {"note": "x" * 1001}, 422),
        ("a1", {"email": "a@b.c"}, 422),
    ],
)
def test_bad_reports_are_refused(client, article, body, status):
    assert report(client, article, **body).status_code == status


def test_reports_are_rate_limited_per_address(client, monkeypatch):
    for _ in range(api_module.REPORTS_PER_HOUR):
        assert report(client).status_code == 201
    assert report(client).status_code == 429


def test_rate_limit_window_slides(monkeypatch):
    clock = [0.0]
    monkeypatch.setattr(api_module.time, "monotonic", lambda: clock[0])
    limit = api_module.RateLimit(2)
    assert [limit.allow("x") for _ in range(3)] == [True, True, False]
    assert limit.allow("y")
    clock[0] = 3601
    assert limit.allow("x")


def test_editor_lists_and_resolves_reports(client, store, monkeypatch, capsys):
    report(client, note="Wrong vote count")
    run = ["nonews", "--db", store.path]
    monkeypatch.setattr(sys, "argv", [*run, "reports"])
    cli.main()
    out = capsys.readouterr().out
    assert "#1" in out
    assert "slanted [open]" in out
    assert "note: Wrong vote count" in out
    assert "last 7 days: 1 reports on" in out

    monkeypatch.setattr(sys, "argv", [*run, "resolve", "1", "--note", "corrected"])
    cli.main()
    assert store.reports() == []
    assert store.reports(include_resolved=True)[0]["resolution"] == "corrected"
    with pytest.raises(SystemExit):
        cli.main()  # already resolved
    assert "no open report 1" in capsys.readouterr().err


def test_report_rate_counts_stories_published_since(client, store):
    report(client)
    assert store.report_rate(NOW) == (1, 1)
