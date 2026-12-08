"""Readers' "report a problem": the API, its limits, and the editor's commands."""

import sys

import pytest
from fastapi import Request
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


def from_address(client, host):
    """The same API, called from another address."""
    return TestClient(client.app, client=(host, 50000))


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


def test_reports_have_a_ceiling_across_addresses(store, monkeypatch):
    monkeypatch.setattr(api_module, "REPORTS_PER_HOUR_IN_ALL", 3)
    add(store, "a1", "npr-politics", "Council adopts water budget")
    api = TestClient(create_app(store))
    answers = [report(from_address(api, f"203.0.113.{n}")).status_code for n in range(4)]
    assert answers == [201, 201, 201, 429]
    assert len(store.reports()) == 3


def test_ipv6_addresses_in_one_network_share_a_limit(client):
    for n in range(api_module.REPORTS_PER_HOUR):
        assert report(from_address(client, f"2001:db8:1:2::{n + 1:x}")).status_code == 201
    assert report(from_address(client, "2001:db8:1:2:a:b:c:d")).status_code == 429
    assert report(from_address(client, "2001:db8:1:3::1")).status_code == 201  # another /64


@pytest.mark.parametrize(
    ("host", "key"),
    [
        ("203.0.113.7", "203.0.113.7"),
        ("2001:db8:1:2:aaaa:bbbb:cccc:dddd", "2001:db8:1:2::/64"),
        ("2001:db8:1:2::1", "2001:db8:1:2::/64"),
        ("::ffff:203.0.113.7", "203.0.113.7"),  # an IPv4 client, written as IPv6
        ("testclient", "testclient"),
    ],
)
def test_rate_limit_key_is_the_address_or_its_ipv6_network(host, key):
    assert api_module.client_key(Request({"type": "http", "client": (host, 50000)})) == key
    assert api_module.client_key(Request({"type": "http"})) == "unknown"


def test_rate_limit_window_slides(monkeypatch):
    clock = [0.0]
    monkeypatch.setattr(api_module.time, "monotonic", lambda: clock[0])
    limit = api_module.RateLimit(2)
    assert [limit.allow("x") for _ in range(3)] == [True, True, False]
    assert limit.allow("y")
    clock[0] = 3601
    assert limit.allow("x")


def test_rate_limit_total_counts_every_key(monkeypatch):
    clock = [0.0]
    monkeypatch.setattr(api_module.time, "monotonic", lambda: clock[0])
    limit = api_module.RateLimit(2, total=3)
    assert [limit.allow(key) for key in "aabbc"] == [True, True, True, False, False]
    clock[0] = 3601
    assert [limit.allow("b") for _ in range(3)] == [True, True, False]  # refusals didn't count


def test_rate_limit_forgets_addresses_after_an_hour(monkeypatch):
    clock = [0.0]
    monkeypatch.setattr(api_module.time, "monotonic", lambda: clock[0])
    limit = api_module.RateLimit(2)
    for n in range(100):
        assert limit.allow(f"address-{n}")
    clock[0] = 3601
    assert limit.allow("x")
    assert list(limit.calls) == ["x"]


def test_rate_limit_holds_a_bounded_number_of_addresses(monkeypatch):
    monkeypatch.setattr(api_module.RateLimit, "MAX_KEYS", 3)
    limit = api_module.RateLimit(1)
    assert all(limit.allow(key) for key in "abcde")
    assert list(limit.calls) == ["c", "d", "e"]  # the oldest were forgotten
    assert not limit.allow("e")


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
