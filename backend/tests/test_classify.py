from nonews.classify import SYSTEM_PROMPT, Classifier, build_user_message
from tests.fakes import FakeClient, verdict_json


def test_classify_parses_and_normalizes(raw_articles, source):
    client = FakeClient(verdict_json(substance=9, sensationalism=0))
    v = Classifier(client).classify(raw_articles[0], source)
    assert v.include
    assert v.category == "decisions"
    assert (v.substance, v.sensationalism) == (5, 1)  # clamped
    assert v.topics == ["local government", "water"]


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
    assert system["cache_control"] == {"type": "ephemeral"}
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
    import pytest

    from nonews.classify import _effort_from_env

    monkeypatch.setenv("NONEWS_EFFORT", "medium")
    assert _effort_from_env() == "medium"
    monkeypatch.setenv("NONEWS_EFFORT", "hgih")
    with pytest.raises(ValueError, match="NONEWS_EFFORT"):
        _effort_from_env()
