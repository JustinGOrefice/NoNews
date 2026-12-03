"""A stand-in for anthropic.Anthropic that returns canned JSON, recording requests."""

import json
from types import SimpleNamespace


def verdict_json(**overrides):
    v = {
        "include": True,
        "category": "decisions",
        "reject_reason": "none",
        "neutral_headline": "City council adopts 2027 water budget",
        "summary": "The council voted 7-2 to adopt the budget.",
        "why_it_matters": "Residents' water rates are set by the budget.",
        "substance": 4,
        "sensationalism": 1,
        "topics": ["Local Government", " water "],
    }
    v.update(overrides)
    return json.dumps(v)


def review_json(problems=(), **fields):
    return json.dumps(
        {
            "problems": [{"standard": n, "quote": "q", "fix": "f"} for n in problems],
            "neutral_headline": fields.get("neutral_headline", ""),
            "summary": fields.get("summary", ""),
            "why_it_matters": fields.get("why_it_matters", ""),
        }
    )


class FakeClient:
    """Answers each call with the next of `texts` (the last one repeats)."""

    def __init__(self, text=None, stop_reason="end_turn", texts=None):
        self.texts = list(texts) if texts else [text if text is not None else verdict_json()]
        self.stop_reason = stop_reason
        self.requests = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.requests.append(kwargs)
        text = self.texts[min(len(self.requests), len(self.texts)) - 1]
        return SimpleNamespace(
            stop_reason=self.stop_reason,
            content=[
                SimpleNamespace(type="thinking", thinking=""),
                SimpleNamespace(type="text", text=text),
            ],
        )
