"""The editor's report on the document finder: `nonews documents` (#84)."""

import json
import sqlite3
import sys
from contextlib import closing
from datetime import UTC, datetime, timedelta

from nonews import cli
from nonews.doc_report import format_report, report
from nonews.documents import DocRef
from tests.conftest import NOW
from tests.test_merge import add


def ref(kind="other", issuer=""):
    return DocRef(kind=kind, name="", number="", issuer=issuer, search_queries=[])


def sql(store, statement, *values):
    with closing(sqlite3.connect(store.path)) as conn, conn:
        conn.execute(statement, values)


def decision(store, aid, regions=(), source="pbs-newshour-politics", hours=0):
    add(store, aid, source, f"Decision {aid}", hours=hours)
    sql(store, "UPDATE articles SET regions = ? WHERE id = ?", json.dumps(regions), aid)


def skipped(store, aid, regions, issuer="", kind="other"):
    decision(store, aid, regions)
    store.save_doc_ref(aid, ref(kind, issuer), "skipped")


def test_report_counts_lookups_and_the_countries_with_no_database(store):
    skipped(store, "gb1", ["gb"], "UK Parliament")
    skipped(store, "gb2", ["gb-sct"], " UK Parliament ")
    skipped(store, "eu1", ["eu", "gb"], "European Commission")
    skipped(store, "x1", [], "")
    skipped(store, "n1", ["fr"], kind="none")  # no document at all: not a missing database
    decision(store, "f1", ["us"])
    store.save_doc_ref("f1", ref("federal_rule"), None)
    store.save_document("f1", {"kind": "federal_rule", "title": "t", "url": "u"}, NOW)
    decision(store, "m1", ["us"])
    store.save_doc_ref("m1", ref("us_bill"), None)
    store.save_document("m1", None, NOW)
    decision(store, "k1", ["us"])
    store.save_doc_ref("k1", ref("federal_court_ruling"), None)  # no key for its database
    decision(store, "w1", ["us"])  # the finder hasn't run on it
    decision(store, "p1", ["us"], source="federal-register-significant")  # primary: no lookup
    decision(store, "old", ["de"], hours=-24 * 40)
    store.save_doc_ref("old", ref(), "skipped")
    add(store, "g1", "pbs-newshour-politics", "A good thing", category="good_news")

    r = report(store, NOW + timedelta(hours=1))
    assert r.articles == 9
    assert dict(r.states) == {
        "skipped as other": 4,
        "skipped as none": 1,
        "linked": 1,
        "searched, not found": 1,
        "identified, waiting for a key to its database": 1,
        "not looked at yet": 1,
    }
    assert dict(r.countries) == {"gb": 3, "eu": 1, "not stated": 1}
    assert dict(r.issuers) == {"UK Parliament": 2, "European Commission": 1, "(not named)": 1}

    text = format_report(r)
    assert "9 published Decisions articles from sources that aren't primary" in text
    assert "  skipped as other: 4\n" in text
    assert "Skipped as other: 4 (a document with no database here)" in text
    assert "  by country: gb 3, eu 1, not stated 1" in text
    assert "UK Parliament 2, European Commission 1, (not named) 1" in text


def test_a_lookup_that_gave_up_and_a_long_list_of_issuers(store):
    decision(store, "f1")
    sql(store, "UPDATE articles SET doc_status = 'failed' WHERE id = 'f1'")
    for n in range(22):
        skipped(store, f"s{n}", ["ca"], f"Body {n:02}")
    text = format_report(report(store, NOW + timedelta(hours=1)))
    assert "  gave up after failed lookups: 1\n" in text
    assert "Body 19 1, and 2 more" in text


def test_an_article_the_finder_no_longer_tries_is_not_counted_as_waiting(store):
    decision(store, "new", hours=-24 * 6)  # still within the 7 days the finder looks back
    decision(store, "late", hours=-24 * 10)  # never looked at, and it won't be
    decision(store, "nokey", hours=-24 * 10)
    store.save_doc_ref("nokey", ref("federal_court_ruling"), None)  # nor searched, with no key
    decision(store, "missed", hours=-24 * 10)
    store.save_doc_ref("missed", ref("us_bill"), None)
    store.save_document("missed", None, NOW - timedelta(days=9))  # searched: that stands
    assert [job.item.id for job in store.needing_documents(NOW)] == ["new"]

    r = report(store, NOW)
    assert dict(r.states) == {
        "not looked at yet": 1,
        "never looked up: past the 7 days the finder tries": 2,
        "searched, not found": 1,
    }


def test_documents_command(store, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["nonews", "--db", store.path, "documents", "--days", "7"])
    cli.main()
    out = capsys.readouterr().out
    assert "0 published Decisions articles" in out
    assert "  by country: none" in out

    skipped(store, "gb1", ["gb"], "UK Parliament")
    sql(store, "UPDATE articles SET published_at = ?", datetime.now(UTC).isoformat())
    cli.main()
    assert "  by country: gb 1" in capsys.readouterr().out
