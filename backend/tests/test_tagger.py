"""The hidden balance tagger (tagger.py) and its pipeline step."""

import json
from collections import Counter
from datetime import timedelta

import anthropic
import httpx
import pytest

from nonews import balance, pipeline
from nonews.costs import Meter
from nonews.fetch import RawArticle
from nonews.sources import SOURCES_BY_ID
from nonews.store import MAX_ATTEMPTS
from nonews.tagger import (
    FORMAT_PROMPT,
    TAG_PROMPT,
    Tagger,
    TaggerUnavailable,
    Tags,
    build_tag_message,
    normalize,
    section_of,
    tag_schema,
)
from tests.conftest import NOW
from tests.test_balance import save, verdict
from tests.test_merge import FakeMessagesClient

ARTICLE = RawArticle("a1", "example-news", "https://x.org/a1", "Senate passes farm bill", "", NOW)
NEWS = SOURCES_BY_ID["example-news"]


def tags_json(**overrides):
    t = {
        "topics": ["food", "economy", "food", "government", "work"],
        "decided_by": "left",
        "advances": "right",
        "body": "court",
    }
    return json.dumps({**t, **overrides})


def test_schema_has_no_defaults_and_every_field_is_required():
    schema = tag_schema()
    assert set(schema["required"]) == set(schema["properties"])
    assert schema["properties"]["advances"]["enum"] == ["left", "right", "neither"]


def test_prompt_drops_reviewer_notes():
    assert "<!--" not in TAG_PROMPT
    assert TAG_PROMPT.startswith("You tag news articles for NoNews")


def test_message_carries_the_sources_own_text_and_the_section():
    message = json.loads(build_tag_message(ARTICLE, NEWS, "decisions"))
    assert message["headline"] == "Senate passes farm bill"
    assert message["summary"] == "(no summary provided)"
    assert message["section"] == "decisions"
    assert message["source"] == NEWS.name


@pytest.mark.parametrize(
    ("section", "expected"),
    [
        ("decisions", ("left", "right", "court")),
        ("good_news", ("left", "right", "other")),  # bodies only for Decisions
        ("deep_dives", ("none", "neither", "other")),
        ("sports", ("none", "neither", "other")),
        ("rejected", ("none", "neither", "other")),  # rejected: only topics are counted
    ],
)
def test_tags_are_kept_only_where_they_are_counted(section, expected):
    tags = normalize(Tags.model_validate_json(tags_json()), section)
    assert (tags.decided_by, tags.advances, tags.body) == expected
    assert tags.topics == ["food", "economy", "government"]  # deduped, at most 3


@pytest.mark.parametrize("section", ["decisions", "good_news", "rejected"])
def test_an_election_result_has_no_side_whatever_the_model_says(section):
    """#219: the voters decided it, so a wave election can't trigger the 60/40 review."""
    answer = tags_json(decided_by="right", advances="right", body="voters")
    tags = normalize(Tags.model_validate_json(answer), section)
    assert (tags.decided_by, tags.advances) == ("none", "neither")
    assert tags.body == ("voters" if section == "decisions" else "other")


def test_a_wave_election_does_not_trigger_the_review(store):
    """#219: 25 results all won by one side, each slipped a side by the model, stay unsided."""
    client = FakeMessagesClient(tags_json(decided_by="right", advances="right", body="voters"))
    tagger = Tagger(client)
    for i in range(25):
        save(store, f"e{i}", verdict(), tagged=False)
        tags, served = tagger.tag(ARTICLE, NEWS, "decisions")
        store.save_tags(f"e{i}", tags, served)
    r = balance.report(store, NOW)
    assert (r.decided_by.sided, r.advances.sided) == (0, 0)
    assert r.decided_by.state == "reported_only"
    assert r.bodies == Counter(voters=25)


def test_the_policy_names_the_voters_body():
    assert "voters" in tag_schema()["properties"]["body"]["enum"]
    assert '"voters" (an election result' in TAG_PROMPT


@pytest.mark.parametrize(
    ("status", "category", "section"),
    [
        ("included", "decisions", "decisions"),
        ("included", "sports", "sports"),
        ("rejected", "none", "rejected"),
        ("included", None, "rejected"),
    ],
)
def test_section_of(status, category, section):
    assert section_of(status, category) == section


@pytest.mark.parametrize(("section", "model"), [("decisions", "side"), ("rejected", "topic")])
def test_sides_and_topics_can_use_different_models(store, section, model):
    client = FakeMessagesClient(tags_json())
    tagger = Tagger(client, Meter(store), side_model="side", topic_model="topic")
    tags, served = tagger.tag(ARTICLE, NEWS, section)
    assert client.requests[0]["model"] == model
    assert served == model  # the fake doesn't name the model that answered
    assert tags.decided_by == ("left" if section == "decisions" else "none")


def test_tag_call_caches_the_policy_for_an_hour(store):
    client = FakeMessagesClient(tags_json())
    Tagger(client, Meter(store)).tag(ARTICLE, NEWS, "rejected")
    assert client.requests[0]["system"] == [
        {"type": "text", "text": TAG_PROMPT, "cache_control": {"type": "ephemeral", "ttl": "1h"}}
    ]


@pytest.mark.parametrize(("text", "stop"), [("nope", "end_turn"), (tags_json(), "max_tokens")])
def test_unusable_answers_give_nothing(text, stop):
    assert Tagger(FakeMessagesClient(text, stop)).tag(ARTICLE, NEWS, "decisions") is None


class ErrorClient(FakeMessagesClient):
    def __init__(self, error):
        super().__init__("")
        self.error = error

    def _create(self, **kwargs):
        raise self.error


def _response(status):
    request = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
    return httpx.Response(status, request=request)


def test_api_errors_give_nothing_but_rate_limits_and_outages_stop_the_run():
    error = anthropic.BadRequestError("bad", response=_response(400), body=None)
    assert Tagger(ErrorClient(error)).tag(ARTICLE, NEWS, "decisions") is None
    for stop in (
        anthropic.RateLimitError("slow down", response=_response(429), body=None),
        anthropic.InternalServerError("boom", response=_response(500), body=None),
        anthropic.APIStatusError("overloaded", response=_response(529), body=None),
        anthropic.APIConnectionError(request=_response(500).request),
    ):
        with pytest.raises(TaggerUnavailable):
            Tagger(ErrorClient(stop)).tag(ARTICLE, NEWS, "decisions")


class FakeTagger:
    workers = 2

    def __init__(self, fail=(), limited=(), no_format=()):
        self.fail, self.limited, self.seen = set(fail), set(limited), []
        self.no_format, self.formatted = set(no_format), []

    def tag(self, article, source, section):
        self.seen.append((article.id, section))
        if article.id in self.limited:
            raise TaggerUnavailable("429")
        if article.id in self.fail:
            return None
        return Tags(topics=["courts"], decided_by="right", advances="neither", body="court"), "m"

    def format(self, article, source, section):
        self.formatted.append((article.id, section))
        return None if article.id in self.no_format else "long"


def test_tag_pending_tags_only_judged_articles_in_the_window(store):
    save(store, "d1", verdict(), tagged=False)
    save(store, "r1", verdict(include=False), tagged=False)
    save(store, "f1", verdict(), tagged=False)
    save(store, "old", verdict(), days_ago=40, tagged=False)  # outside the window
    save(store, "done", verdict())  # already tagged
    store.add_raw([RawArticle("p1", "example-news", "https://x.org/p1", "p1", "", NOW)], NOW)
    store.reject_without_llm("p1", "trivial")  # never judged
    tagger = FakeTagger(fail={"f1"})
    report = pipeline.IngestReport()
    pipeline.tag_pending(store, tagger, NOW, report)
    assert sorted(tagger.seen) == [("d1", "decisions"), ("f1", "decisions"), ("r1", "rejected")]
    assert (report.tagged, report.tag_failed) == (2, 1)
    left = store.untagged(NOW - timedelta(days=30), 10)
    assert [a.id for a, _, _ in left] == ["f1"]  # retried next run


def test_tag_pending_tags_a_retired_source_and_skips_an_unknown_one(store):
    save(store, "e1", verdict(), tagged=False, source="espn")  # retired (#75)
    save(store, "x1", verdict(), tagged=False, source="gone-feed")  # not listed at all
    tagger = FakeTagger()
    report = pipeline.IngestReport()
    pipeline.tag_pending(store, tagger, NOW, report)
    assert tagger.seen == [("e1", "decisions")]
    assert (report.tagged, report.tag_failed) == (1, 0)


def test_a_published_story_from_a_retired_source_keeps_its_name(store):
    from fastapi.testclient import TestClient

    from nonews.api import create_app

    save(store, "e1", verdict(), source="espn")
    source = TestClient(create_app(store)).get("/v1/articles/e1").json()["source"]
    assert (source["name"], source["kind"]) == ("ESPN", "sports_media")


def test_tag_pending_stops_when_rate_limited(store):
    save(store, "d1", verdict(), tagged=False)
    report = pipeline.IngestReport()
    pipeline.tag_pending(store, FakeTagger(limited={"d1"}), NOW, report)
    assert report.tagged == 0
    assert len(store.untagged(NOW - timedelta(days=30), 10)) == 1


def test_format_is_public_for_published_stories_only(store):
    from fastapi.testclient import TestClient

    from nonews.api import create_app

    save(store, "d1", verdict(), story_format="long")
    save(store, "r1", verdict(include=False), story_format="long")
    save(store, "u1", verdict(), tagged=False)
    api = TestClient(create_app(store))
    items = {i["id"]: i for i in api.get("/v1/feed/decisions").json()["items"]}
    assert items["d1"]["format"] == "long"
    assert items["u1"]["format"] is None  # not tagged yet
    assert api.get("/v1/articles/d1").json()["format"] == "long"
    with store._conn() as conn:  # a rejected article never gets a format
        assert conn.execute("SELECT format FROM articles WHERE id = 'r1'").fetchone()[0] is None


def test_a_new_verdict_clears_the_format(store):
    save(store, "d1", verdict(), story_format="long")
    store.save_verdict("d1", verdict(), "test2", "test-model")
    with store._conn() as conn:
        assert conn.execute("SELECT format FROM articles WHERE id = 'd1'").fetchone()[0] is None


@pytest.mark.parametrize(("answer", "expected"), [("long", "long"), ("quick", "quick")])
def test_format_call_reads_the_answer(store, answer, expected):
    client = FakeMessagesClient(json.dumps({"format": answer}))
    tagger = Tagger(client, Meter(store), format_model="fmt")
    assert tagger.format(ARTICLE, NEWS, "deep_dives") == expected
    request = client.requests[0]
    assert request["model"] == "fmt"
    assert request["system"] == FORMAT_PROMPT
    assert list(request["output_config"]["format"]["schema"]["properties"]) == ["format"]


def test_format_call_gives_nothing_on_a_bad_answer():
    assert (
        Tagger(FakeMessagesClient('{"format": "medium"}')).format(ARTICLE, NEWS, "sports") is None
    )


def test_format_prompt_is_its_own():
    assert "<!--" not in FORMAT_PROMPT
    assert "decided_by" not in FORMAT_PROMPT
    assert "format" not in TAG_PROMPT


def test_only_published_stories_get_a_format_call_and_a_failed_one_is_retried(store):
    save(store, "d1", verdict(), tagged=False)
    save(store, "r1", verdict(include=False), tagged=False)
    save(store, "n1", verdict("good_news"), tagged=False)
    tagger = FakeTagger(no_format={"n1"})
    report = pipeline.IngestReport()
    pipeline.tag_pending(store, tagger, NOW, report)
    assert sorted(tagger.formatted) == [("d1", "decisions"), ("n1", "good_news")]
    assert (report.tagged, report.tag_failed) == (2, 1)
    left = store.untagged(NOW - timedelta(days=30), 10)
    assert [a.id for a, _, _ in left] == ["n1"]
    with store._conn() as conn:
        assert conn.execute("SELECT format FROM articles WHERE id = 'd1'").fetchone()[0] == "long"


def test_an_article_the_tagger_keeps_failing_is_left_alone(store):
    """#163: a refused tag call was asked again every run for the 30-day window."""
    save(store, "f1", verdict(), tagged=False)
    tagger = FakeTagger(fail={"f1"})
    for _ in range(MAX_ATTEMPTS):
        pipeline.tag_pending(store, tagger, NOW, pipeline.IngestReport())
    assert len(tagger.seen) == MAX_ATTEMPTS
    pipeline.tag_pending(store, tagger, NOW, pipeline.IngestReport())
    assert len(tagger.seen) == MAX_ATTEMPTS  # not asked a fourth time
    store.save_verdict("f1", verdict(), "test2", "test-model")  # a new verdict needs new tags
    assert [a.id for a, _, _ in store.untagged(NOW - timedelta(days=30), 10)] == ["f1"]


def test_a_rate_limit_does_not_count_against_the_article(store):
    save(store, "d1", verdict(), tagged=False)
    for _ in range(MAX_ATTEMPTS + 1):
        pipeline.tag_pending(store, FakeTagger(limited={"d1"}), NOW, pipeline.IngestReport())
    assert len(store.untagged(NOW - timedelta(days=30), 10)) == 1
