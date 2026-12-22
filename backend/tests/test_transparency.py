"""Transparency: "Why is this here?" data, source revisions, editor corrections, retractions."""

import json
import sys
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from nonews import cli, pipeline
from nonews.api import create_app
from nonews.classify import Classifier, Verdict
from nonews.documents import RETRY_FOR, link_documents
from nonews.fetch import RawArticle
from tests.conftest import NOW
from tests.fakes import FakeClient, stopped_json, verdict_json
from tests.test_documents import RULE, FakeClaude, finder, ref
from tests.test_merge import add

LATER = NOW + timedelta(hours=5)


def revised(aid="a1", title="Council adopts water budget", desc="The council voted 7-2."):
    return RawArticle(aid, "npr-politics", f"https://example.org/{aid}", title, desc, NOW)


def published(store, aid="a1"):
    add(store, aid, "npr-politics", "Council adopts water budget", desc="The council voted 7-2.")


def reclassify(store, **verdict):
    pipeline.classify_pending(
        store, Classifier(FakeClient(verdict_json(**verdict))), 50, pipeline.IngestReport()
    )


def api(store):
    return TestClient(create_app(store))


def test_story_says_which_policy_and_model_chose_it(store):
    published(store)
    item = api(store).get("/v1/articles/a1").json()
    assert (item["policy_version"], item["classified_by"]) == ("test", "test-model")
    assert (item["state"], item["corrections"]) == ("published", [])


def test_unchanged_or_reworded_whitespace_is_not_a_revision(store):
    published(store)
    same = revised(title="  council adopts   water budget ")
    assert store.apply_source_updates([same], LATER) == 0


def test_source_correction_is_public_and_the_story_is_rewritten(store):
    published(store)
    fixed = revised(
        desc="The council voted 6-3. Correction: an earlier version gave the vote as 7-2."
    )
    assert store.apply_source_updates([fixed], LATER) == 1

    page = api(store).get("/v1/articles/a1").json()
    assert page["state"] == "updating"  # waiting for the classifier: the old wording shows
    assert page["headline"] == "Council adopts water budget"
    assert page["corrections"][0]["kind"] == "source_correction"
    assert page["corrections"][0]["note"].startswith("NPR Politics corrected its story")

    reclassify(store, neutral_headline="Council adopts water budget, 6-3")
    page = api(store).get("/v1/articles/a1").json()
    assert page["state"] == "published"
    assert page["headline"] == "Council adopts water budget, 6-3"
    assert page["corrections"][0]["before"]["headline"] == "Council adopts water budget"
    feed = api(store).get("/v1/feed/decisions").json()["items"]
    assert [(i["id"], i["corrected"]) for i in feed] == [("a1", True)]
    listed = api(store).get("/v1/corrections").json()
    assert [(c["article_id"], c["source"]["name"]) for c in listed] == [("a1", "NPR Politics")]


def test_plain_revision_is_recorded_but_not_shown_as_a_correction(store):
    published(store)
    store.apply_source_updates([revised(desc="The council voted 7-2 on Tuesday.")], LATER)
    reclassify(store)
    page = api(store).get("/v1/articles/a1").json()
    assert (page["state"], page["corrections"]) == ("published", [])
    assert api(store).get("/v1/corrections").json() == []


def test_story_rejected_after_a_revision_stays_readable(store):
    published(store)
    store.save_verdict(
        "a1",
        Verdict(
            include=True,
            category="decisions",
            reject_reason="none",
            neutral_headline="Council adopts water budget",
            summary="The council voted 7-2.",
            why_it_matters="The budget affects residents.",
            substance=4,
            sensationalism=1,
            topics=["government"],
            leagues=["nba"],
            teams=["Boston Celtics"],
            regions=["us-oh"],
        ),
        "published-policy",
        "published-model",
    )
    store.apply_source_updates([revised(desc="Correction: the vote was postponed.")], LATER)
    reclassify(
        store,
        include=False,
        category="none",
        reject_reason="insufficient_information",
        neutral_headline="Rejected rewrite headline",
        substance=1,
        sensationalism=5,
        topics=["health"],
        leagues=[],
        teams=[],
        regions=[],
    )
    page = api(store).get("/v1/articles/a1").json()
    assert page["state"] == "removed"
    assert page["headline"] == "Council adopts water budget"  # what readers last saw
    assert (page["substance"], page["sensationalism"]) == (4, 1)
    assert (page["topics"], page["leagues"], page["teams"], page["regions"]) == (
        ["government"],
        ["nba"],
        ["Boston Celtics"],
        ["us-oh"],
    )
    assert (page["policy_version"], page["classified_by"]) == (
        "published-policy",
        "published-model",
    )
    [listing] = api(store).get("/v1/corrections").json()
    assert listing["headline"] == "Council adopts water budget"
    assert api(store).get("/v1/feed/decisions").json()["items"] == []


def test_a_short_rejection_after_a_revision_keeps_what_readers_saw(store):
    published(store)
    store.apply_source_updates([revised(desc="Correction: the vote was postponed.")], LATER)
    text, stop = stopped_json("insufficient_information")
    client = FakeClient(text, stop_sequence=stop)
    pipeline.classify_pending(store, Classifier(client), 50, pipeline.IngestReport())
    page = api(store).get("/v1/articles/a1").json()
    assert page["state"] == "removed"
    assert page["headline"] == "Council adopts water budget"
    assert (page["substance"], page["sensationalism"]) == (4, 1)  # the scores they saw stay too
    [listed] = api(store).get("/v1/corrections").json()
    assert listed["headline"] == "Council adopts water budget"
    assert api(store).get("/v1/feed/decisions").json()["items"] == []


@pytest.mark.parametrize("rejected_by", ["classifier", "free rules"])
def test_removed_story_keeps_the_section_it_was_published_in(store, rejected_by):
    """A rejected article's own category is "none", which is no section the app can show."""
    published(store)
    store.apply_source_updates([revised(desc="Correction: the vote was postponed.")], LATER)
    assert api(store).get("/v1/articles/a1").json()["category"] == "decisions"  # updating
    if rejected_by == "classifier":
        reclassify(store, include=False, category="none", reject_reason="insufficient_information")
    else:
        store.reject_without_llm("a1", "trivial")
    page = api(store).get("/v1/articles/a1").json()
    assert (page["state"], page["category"]) == ("removed", "decisions")
    assert page["corrections"][0]["before"]["category"] == "decisions"


def test_removed_story_shows_the_last_section_readers_saw_it_in(store):
    published(store)
    store.apply_source_updates([revised(desc="The council voted 7-2 on Tuesday.")], LATER)
    reclassify(store, category="good_news")
    assert api(store).get("/v1/articles/a1").json()["category"] == "good_news"
    again = revised(desc="Correction: the vote was postponed.")
    store.apply_source_updates([again], LATER + timedelta(hours=1))
    reclassify(store, include=False, category="none", reject_reason="insufficient_information")
    page = api(store).get("/v1/articles/a1").json()
    assert (page["state"], page["category"]) == ("removed", "good_news")


def test_revised_rejected_article_is_not_reclassified(store, raw_articles):
    store.add_raw(raw_articles, NOW)
    reclassify(store, include=False, category="none", reject_reason="trivial")
    rejected = raw_articles[1]
    changed = RawArticle(rejected.id, rejected.source_id, rejected.url, "New title", "", NOW)
    assert store.apply_source_updates([changed], LATER) == 1
    assert store.pending(50) == []
    assert api(store).get(f"/v1/articles/{rejected.id}").status_code == 404


def test_editor_correction_keeps_the_old_wording(store):
    published(store)
    store.correct("a1", "The vote count was wrong.", {"summary": "The council voted 6-3."}, LATER)
    page = api(store).get("/v1/articles/a1").json()
    assert page["summary"] == "The council voted 6-3."
    [c] = page["corrections"]
    assert (c["kind"], c["note"]) == ("editor_correction", "The vote count was wrong.")
    assert c["before"]["summary"] == "The council voted 7-2."


@pytest.mark.parametrize("fields", [{}, {"headline": ""}, {"category": "sports"}])
def test_editor_correction_needs_a_rewrite_field(store, fields):
    published(store)
    with pytest.raises(ValueError, match="headline"):
        store.correct("a1", "note", fields, LATER)


def test_retraction_leaves_the_feed_but_not_the_record(store):
    published(store)
    store.retract("a1", "The source's report was unfounded.", LATER)
    assert api(store).get("/v1/feed/decisions").json()["items"] == []
    page = api(store).get("/v1/articles/a1").json()
    assert page["state"] == "retracted"
    assert page["corrections"][0]["note"] == "The source's report was unfounded."
    with pytest.raises(LookupError):
        store.retract("a1", "again", LATER)
    with pytest.raises(LookupError):
        store.correct("nope", "note", {"headline": "x"}, LATER)


def tagged(store, aid="a1", topics=("work",), regions=("gb",)):
    add(store, aid, "npr-politics", f"Club fined for conduct breaches ({aid})")
    with store._conn() as conn:
        conn.execute(
            "UPDATE articles SET topics = ?, regions = ? WHERE id = ?",
            (json.dumps(list(topics)), json.dumps(list(regions)), aid),
        )


def test_retag_changes_the_tags_without_a_public_correction(store):
    """#350: a sport's own discipline tagged "work". The fix isn't a correction readers see."""
    tagged(store)
    note = "A club's staff is sports."
    assert store.retag("a1", note, {"topics": [], "regions": None}, LATER) == []
    page = api(store).get("/v1/articles/a1").json()
    assert (page["topics"], page["regions"]) == ([], ["gb"])  # regions not given: unchanged
    assert (page["state"], page["corrections"]) == ("published", [])
    assert api(store).get("/v1/corrections").json() == []
    [item] = api(store).get("/v1/feed/decisions").json()["items"]
    assert (item["topics"], item["corrected"]) == ([], False)
    with store._conn() as conn:
        [record] = store._history(conn, ["a1"])
    assert (record["kind"], record["note"]) == ("editor_retag", note)
    assert (record["before"]["topics"], record["before"]["regions"]) == (["work"], ["gb"])


def test_retag_returns_the_storys_other_versions(store):
    tagged(store, "a1")
    tagged(store, "a2", topics=("economy",), regions=())
    store.set_story("a1", "a1")
    store.set_story("a2", "a1")
    others = store.retag("a1", "n", {"topics": ["courts"], "regions": ["GB", "gb"]}, LATER)
    assert others == [{"id": "a2", "topics": ["economy"], "regions": []}]
    assert store.retag("a2", "n", {"topics": []}, LATER) == [
        {"id": "a1", "topics": ["courts"], "regions": ["gb"]}  # lowercased, once
    ]


@pytest.mark.parametrize(
    ("tags", "error"),
    [
        ({"topics": None, "regions": None}, "give at least one of topics, regions"),
        ({"teams": ["Middlesex"]}, "give at least one of topics, regions"),
        ({"topics": ["sports"]}, "not a topic: sports"),
        ({"regions": ["england"]}, "not a region: england"),
        ({"topics": ["work", "economy", "health", "science", "space"]}, "at most 4 topics"),
    ],
)
def test_retag_refuses_what_the_vocabulary_doesnt_have(store, tags, error):
    tagged(store)
    with pytest.raises(ValueError, match=error):
        store.retag("a1", "n", tags, LATER)
    with store._conn() as conn:
        assert store._history(conn, ["a1"]) == []  # nothing recorded either


def test_retag_needs_a_published_story(store):
    tagged(store)
    store.retract("a1", "withdrawn", LATER)
    with pytest.raises(LookupError, match="not a published story"):
        store.retag("a1", "n", {"topics": []}, LATER)


def test_cli_retag(store, monkeypatch, capsys):
    tagged(store, "a1")
    tagged(store, "a2", topics=("economy",), regions=())
    store.set_story("a2", "a1")
    run = ["nonews", "--db", store.path, "retag", "a1", "--note", "n"]
    monkeypatch.setattr(sys, "argv", [*run, "--topics"])
    cli.main()
    out = capsys.readouterr().out
    assert "retagged a1; the record is private" in out
    assert "a2 (topics: economy; regions: none)" in out
    assert api(store).get("/v1/articles/a1").json()["topics"] == []
    monkeypatch.setattr(sys, "argv", [*run, "--topics", "sports"])
    with pytest.raises(SystemExit):
        cli.main()
    assert "not a topic: sports" in capsys.readouterr().err


def test_ingest_counts_revisions(store, raw_articles, monkeypatch):
    monkeypatch.setattr(pipeline, "fetch_source", lambda source, now: raw_articles)
    pipeline.fetch_all(
        store, (pipeline.SOURCES_BY_ID["npr-politics"],), 15, pipeline.IngestReport()
    )
    first = raw_articles[0]
    changed = [RawArticle(first.id, first.source_id, first.url, first.title + "!", "x", NOW)]
    monkeypatch.setattr(pipeline, "fetch_source", lambda source, now: changed)
    report = pipeline.IngestReport()
    pipeline.fetch_all(store, (pipeline.SOURCES_BY_ID["npr-politics"],), 15, report)
    assert (report.revised, report.new) == (1, 0)


def test_cli_correct_and_retract(store, monkeypatch, capsys):
    published(store)
    run = ["nonews", "--db", store.path]
    monkeypatch.setattr(sys, "argv", [*run, "correct", "a1", "--note", "n", "--headline", "H"])
    cli.main()
    assert "corrected a1" in capsys.readouterr().out
    monkeypatch.setattr(sys, "argv", [*run, "retract", "a1", "--note", "n"])
    cli.main()
    assert api(store).get("/v1/articles/a1").json()["state"] == "retracted"
    monkeypatch.setattr(sys, "argv", [*run, "retract", "a1", "--note", "n"])
    with pytest.raises(SystemExit):
        cli.main()
    assert "not a published story" in capsys.readouterr().err


DOC = {"kind": "federal_rule", "title": "Old", "url": "https://example.org/old", "database": "D"}


def revise_and_reclassify(store, at):
    store.apply_source_updates([revised(desc="The council passed HB 12, 7-2.")], at)
    reclassify(store)


@pytest.mark.parametrize("status", ["found", "skipped"])
def test_a_revised_story_gets_a_fresh_document_lookup(store, status):
    """#177: a revision kept the document found (or skipped) for the old text."""
    published(store)
    if status == "found":
        store.save_document("a1", DOC, NOW)
    else:
        with store._conn() as conn:
            conn.execute("UPDATE articles SET doc_status = 'skipped' WHERE id = 'a1'")
    assert store.needing_documents(NOW) == []
    revise_and_reclassify(store, LATER)
    [job] = store.needing_documents(LATER)
    assert (job.item.id, job.ref) == ("a1", None)  # identified again from the new text


def test_the_new_lookup_replaces_the_old_link(store):
    published(store)
    store.save_document("a1", DOC, NOW)
    revise_and_reclassify(store, LATER)
    assert api(store).get("/v1/articles/a1").json()["document"] == DOC  # until looked up
    link_documents(store, finder(FakeClaude(pick=1)), LATER)
    assert api(store).get("/v1/articles/a1").json()["document"]["url"] == RULE["html_url"]


def test_a_revised_story_about_nothing_to_link_drops_the_old_link(store):
    published(store)
    store.save_document("a1", DOC, NOW)
    revise_and_reclassify(store, LATER)
    link_documents(store, finder(FakeClaude(identify=ref(kind="other", queries=()))), LATER)
    assert api(store).get("/v1/articles/a1").json()["document"] is None


@pytest.mark.parametrize(
    ("revised_at", "reclassified_at"),
    [
        # Revised late in the window, reclassified (a batch) after it closed.
        (NOW + RETRY_FOR - timedelta(hours=2), NOW + RETRY_FOR + timedelta(hours=1)),
        # Revised after the window.
        (NOW + RETRY_FOR + timedelta(hours=1), NOW + RETRY_FOR + timedelta(hours=1)),
    ],
)
def test_a_story_past_the_lookup_window_keeps_its_document(store, revised_at, reclassified_at):
    """It would never be looked up again: clearing the link would lose it for good."""
    published(store)
    store.save_document("a1", DOC, NOW)
    revise_and_reclassify(store, revised_at)
    assert store.needing_documents(reclassified_at) == []
    assert api(store).get("/v1/articles/a1").json()["document"] == DOC
