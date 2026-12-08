import pytest

from nonews.classify import SYSTEM_PROMPT, Classifier, build_user_message
from nonews.env import flag
from tests.fakes import FakeClient, review_json, verdict_json


def test_classify_parses_and_normalizes(raw_articles, source):
    client = FakeClient(verdict_json(substance=9, sensationalism=0))
    v = Classifier(client).classify(raw_articles[0], source)
    assert v.include
    assert v.category == "decisions"
    assert (v.substance, v.sensationalism) == (5, 1)  # clamped
    assert v.topics == ["government", "environment"]  # duplicates dropped
    assert (v.leagues, v.teams) == ([], [])  # sports stories only
    assert v.regions == ["us-oh", "us"]  # valid codes, lowercased, unique


def test_request_shape(raw_articles, source):
    client = FakeClient()
    Classifier(client).classify(raw_articles[0], source)
    req = client.requests[0]
    assert req["model"] == "claude-opus-5-5"
    assert req["fallbacks"] == "default"
    assert req["output_config"]["format"]["type"] == "json_schema"
    assert req["output_config"]["format"]["schema"]["additionalProperties"] is False
    assert "thinking" not in req  # always on for this model; effort controls depth
    assert "cache_control" not in req  # a request-level breakpoint would follow the article
    [system] = req["system"]
    assert "editorial filter for NoNews" in system["text"]
    assert system["cache_control"] == {"type": "ephemeral", "ttl": "1h"}
    assert "<!--" not in SYSTEM_PROMPT  # reviewer notes stay out of the prompt


def test_inconsistent_verdict_is_forced_to_reject(raw_articles, source):
    client = FakeClient(verdict_json(include=True, reject_reason="opinion"))
    v = Classifier(client).classify(raw_articles[0], source)
    assert not v.include
    assert v.category == "none"


def test_refusal_and_bad_json_return_none(raw_articles, source):
    assert Classifier(FakeClient(stop_reason="refusal")).classify(raw_articles[0], source) is None
    assert Classifier(FakeClient(text="not json")).classify(raw_articles[0], source) is None


def test_user_message_contains_only_article_fields(raw_articles, source):
    msg = build_user_message(raw_articles[0], source)
    assert '"source": "NPR Politics"' in msg
    assert '"published": "2026-12-01"' in msg


def test_effort_env_var_is_validated(monkeypatch):

    from nonews.classify import _effort_from_env

    monkeypatch.setenv("NONEWS_EFFORT", "medium")
    assert _effort_from_env() == "medium"
    monkeypatch.setenv("NONEWS_EFFORT", "hgih")
    with pytest.raises(ValueError, match="NONEWS_EFFORT"):
        _effort_from_env()


def test_review_and_batch_are_on_unless_turned_off(monkeypatch):
    monkeypatch.delenv("NONEWS_REVIEW", raising=False)
    assert flag("NONEWS_REVIEW", default=True)
    monkeypatch.setenv("NONEWS_REVIEW", "")  # compose passes unset values as empty
    assert flag("NONEWS_REVIEW", default=True)
    monkeypatch.setenv("NONEWS_BATCH", "0")
    assert not flag("NONEWS_BATCH", default=True)
    monkeypatch.setenv("NONEWS_BATCH", " 1 ")
    assert flag("NONEWS_BATCH", default=False)


@pytest.mark.parametrize("value", ["true", "yes", "on", "off", "2", "false"])
def test_a_flag_other_than_0_or_1_is_an_error(monkeypatch, value):
    """#176: "true" used to read as off, quietly dropping the reviewer or the batch discount."""
    monkeypatch.setenv("NONEWS_REVIEW", value)
    with pytest.raises(ValueError, match="NONEWS_REVIEW must be 0 or 1"):
        flag("NONEWS_REVIEW", default=True)


def test_review_off_makes_one_call(raw_articles, source):
    client = FakeClient()
    Classifier(client, review=False).classify(raw_articles[0], source)
    assert len(client.requests) == 1


def test_review_corrects_an_included_rewrite(raw_articles, source):
    fixed = review_json([1], why_it_matters="Water rates rise 4% for all residents.")
    client = FakeClient(texts=[verdict_json(), fixed])
    v = Classifier(client, review=True).classify(raw_articles[0], source)
    assert len(client.requests) == 2
    [system] = client.requests[1]["system"]
    assert "Plain effect" in system["text"]
    assert system["cache_control"] == {"type": "ephemeral", "ttl": "1h"}
    assert v.why_it_matters == "Water rates rise 4% for all residents."
    assert v.neutral_headline == "City council adopts 2027 water budget"  # empty field: unchanged


def test_review_without_problems_keeps_the_rewrite(raw_articles, source):
    client = FakeClient(texts=[verdict_json(), review_json(neutral_headline="Ignored")])
    v = Classifier(client, review=True).classify(raw_articles[0], source)
    assert v.neutral_headline == "City council adopts 2027 water budget"


def test_rejected_stories_are_not_reviewed(raw_articles, source):
    rejected = verdict_json(include=False, category="none", reject_reason="trivial")
    client = FakeClient(texts=[rejected])
    Classifier(client, review=True).classify(raw_articles[0], source)
    assert len(client.requests) == 1


def test_a_failed_or_overlong_review_keeps_the_rewrite(raw_articles, source):
    client = FakeClient(texts=[verdict_json(), "not json"])
    v = Classifier(client, review=True).classify(raw_articles[0], source)
    assert v.summary == "The council voted 7-2 to adopt the budget."
    long = review_json([4], neutral_headline="x" * 95, summary="The council voted 7-2.")
    client = FakeClient(texts=[verdict_json(), long])
    v = Classifier(client, review=True).classify(raw_articles[0], source)
    assert v.neutral_headline == "City council adopts 2027 water budget"
    assert v.summary == "The council voted 7-2."


def test_sports_story_keeps_leagues_and_teams(raw_articles, source):
    reply = verdict_json(
        category="sports",
        topics=[],
        leagues=["nba", "nba"],
        teams=["  Boston   Celtics ", "boston celtics", "Miami Heat", "A", "B", "C"],
    )
    v = Classifier(FakeClient(reply)).classify(raw_articles[0], source)
    assert v.leagues == ["nba"]
    assert v.teams == ["Boston Celtics", "Miami Heat", "A", "B"]


def test_topics_outside_the_list_are_unusable(raw_articles, source):
    reply = verdict_json(topics=["local government"])
    assert Classifier(FakeClient(reply)).classify(raw_articles[0], source) is None


def test_interest_labels_cover_the_lists():
    from typing import get_args

    from nonews.interests import LEAGUE_LABELS, TOPIC_LABELS, League, Topic

    assert list(TOPIC_LABELS) == list(get_args(Topic))
    assert list(LEAGUE_LABELS) == list(get_args(League))
