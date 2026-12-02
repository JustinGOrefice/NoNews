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


class FakeClient:
    def __init__(self, text=None, stop_reason="end_turn"):
        self.text = text if text is not None else verdict_json()
        self.stop_reason = stop_reason
        self.requests = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.requests.append(kwargs)
        return SimpleNamespace(
            stop_reason=self.stop_reason,
            content=[
                SimpleNamespace(type="thinking", thinking=""),
                SimpleNamespace(type="text", text=self.text),
            ],
        )
