"""The hidden balance tagger (tagger.py) and its pipeline step."""

import json
from datetime import timedelta

import anthropic
import httpx
import pytest

from nonews import pipeline
from nonews.costs import Meter
from nonews.fetch import RawArticle
from nonews.sources import SOURCES_BY_ID
from nonews.tagger import (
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

ARTICLE = RawArticle("a1", "npr-politics", "https://x.org/a1", "Senate passes farm bill", "", NOW)
NPR = SOURCES_BY_ID["npr-politics"]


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
    message = json.loads(build_tag_message(ARTICLE, NPR, "decisions"))
    assert message["headline"] == "Senate passes farm bill"
    assert message["summary"] == "(no summary provided)"
    assert message["section"] == "decisions"
    assert message["source"] == NPR.name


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
    tags, served = tagger.tag(ARTICLE, NPR, section)
    assert client.requests[0]["model"] == model
    assert served == model  # the fake doesn't name the model that answered
    assert tags.decided_by == ("left" if section == "decisions" else "none")


@pytest.mark.parametrize(("text", "stop"), [("nope", "end_turn"), (tags_json(), "max_tokens")])
def test_unusable_answers_give_nothing(text, stop):
    assert Tagger(FakeMessagesClient(text, stop)).tag(ARTICLE, NPR, "decisions") is None


class ErrorClient(FakeMessagesClient):
    def __init__(self, error):
        super().__init__("")
        self.error = error

    def _create(self, **kwargs):
        raise self.error


def _response(status):
    request = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
    return httpx.Response(status, request=request)


def test_api_errors_give_nothing_but_rate_limits_stop_the_run():
    error = anthropic.InternalServerError("boom", response=_response(500), body=None)
    assert Tagger(ErrorClient(error)).tag(ARTICLE, NPR, "decisions") is None
    limited = anthropic.RateLimitError("slow down", response=_response(429), body=None)
    with pytest.raises(TaggerUnavailable):
        Tagger(ErrorClient(limited)).tag(ARTICLE, NPR, "decisions")


class FakeTagger:
    workers = 2

    def __init__(self, fail=(), limited=()):
        self.fail, self.limited, self.seen = set(fail), set(limited), []

    def tag(self, article, source, section):
        self.seen.append((article.id, section))
        if article.id in self.limited:
            raise TaggerUnavailable("429")
        if article.id in self.fail:
            return None
        return Tags(topics=["courts"], decided_by="right", advances="neither", body="court"), "m"


def test_tag_pending_tags_only_judged_articles_in_the_window(store):
    save(store, "d1", verdict(), tagged=False)
    save(store, "r1", verdict(include=False), tagged=False)
    save(store, "f1", verdict(), tagged=False)
    save(store, "old", verdict(), days_ago=40, tagged=False)  # outside the window
    save(store, "done", verdict())  # already tagged
    store.add_raw([RawArticle("p1", "npr-politics", "https://x.org/p1", "p1", "", NOW)], NOW)
    store.reject_without_llm("p1", "trivial")  # never judged
    tagger = FakeTagger(fail={"f1"})
    report = pipeline.IngestReport()
    pipeline.tag_pending(store, tagger, NOW, report)
    assert sorted(tagger.seen) == [("d1", "decisions"), ("f1", "decisions"), ("r1", "rejected")]
    assert (report.tagged, report.tag_failed) == (2, 1)
    left = store.untagged(NOW - timedelta(days=30), 10)
    assert [a.id for a, _, _ in left] == ["f1"]  # retried next run


def test_tag_pending_stops_when_rate_limited(store):
    save(store, "d1", verdict(), tagged=False)
    report = pipeline.IngestReport()
    pipeline.tag_pending(store, FakeTagger(limited={"d1"}), NOW, report)
    assert report.tagged == 0
    assert len(store.untagged(NOW - timedelta(days=30), 10)) == 1
