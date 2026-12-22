"""The eval's topics check (evals/classifier/judge.py, which isn't a package): #350, a sport's
own running filed under "economy" or "work"."""

import argparse
import hashlib
import importlib.util
import json
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "evals" / "classifier" / "run_eval.py"
_spec = importlib.util.spec_from_file_location("run_eval", SCRIPT)
assert _spec is not None
assert _spec.loader is not None
run_eval = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(run_eval)
judge = run_eval.judge


def case(**expected):
    return {"expected": {"include": True, **expected}, "checks": []}


@pytest.mark.parametrize(
    ("want", "got", "passed"),
    [
        (None, ["economy"], None),  # the case doesn't check topics
        ([], [], 1.0),
        ([], ["economy"], 0.0),  # [] means none at all
        (["economy"], ["economy", "government"], 1.0),  # others may come too
        (["economy"], ["government"], 0.0),
        (["economy", "work"], ["economy"], 0.0),
    ],
)
def test_topics_check(want, got, passed):
    expected = {} if want is None else {"topics": want}
    assert judge.topics_check(case(**expected), {"topics": got}) == passed


def test_a_topics_miss_says_what_the_story_got():
    """It shows under the report's misses, with the topics the classifier gave."""
    graded = case(categories=["sports"], reject_reasons=None, topics=[])
    verdict = {
        "include": True,
        "category": "sports",
        "reject_reason": "none",
        "neutral_headline": "Club fined",
        "summary": "A club was fined.",
        "why_it_matters": "Fans follow it.",
        "topics": ["work"],
    }
    runner = run_eval.Runner.__new__(run_eval.Runner)  # grading needs no run folder
    runner.judge_client = None
    grade, explanation, _ = runner.grade(graded, verdict)
    assert (grade["topics"], explanation["topics"]) == (0.0, "got ['work']")
    assert grade["rewrite"] < 1


def test_every_case_that_checks_topics_uses_the_vocabulary():
    from nonews.interests import Topic

    cases = [json.loads(line) for line in run_eval.CASES.read_text().splitlines()]
    for c in cases:
        for t in c["expected"].get("topics", []):
            assert t in Topic.__args__, (c["id"], t)


class FakeBackend:
    """Answers every case with one verdict, as the Anthropic backend would describe it."""

    kind, model, review = "anthropic", "claude-opus-5-5", False

    def __init__(self, verdict):
        self.verdict = verdict

    def classify(self, case):
        return self.verdict, {"latency_s": 0.1}

    def describe(self, sink):
        return {"model": self.model, "usage": {}, "stop_reason": "end_turn"}

    def served_ok(self, served):
        return True

    def allows_fallback(self):
        return False

    def review_record(self, sink):
        return None


SPORTS_CASE = {
    "id": "c1",
    "origin": "real",
    "source_id": "bbc-sport",
    "title": "Club fined",
    "description": "A club was fined for conduct breaches.",
    "published": "2026-12-18",
    "expected": {"include": True, "categories": ["sports"], "reject_reasons": None, "topics": []},
    "tags": ["sports"],
    "why": "How the sport is run.",
    "pair": None,
    "checks": [],
}


def test_a_topics_miss_without_the_judge_is_not_marked_judged(tmp_path, monkeypatch):
    """The PR review on #354: the miss's note in explanation made the row read as judged, so
    the run couldn't be resumed and its report showed a rewrite score for an unjudged run."""
    from nonews.classify import Verdict

    verdict = Verdict(
        include=True,
        category="sports",
        reject_reason="none",
        neutral_headline="Club fined for conduct breaches",
        summary="A club was fined for conduct breaches.",
        why_it_matters="The club must pay the fine.",
        substance=3,
        sensationalism=1,
        topics=["work"],
        leagues=[],
        teams=[],
        regions=[],
    )
    monkeypatch.setattr(run_eval, "FLOW", tmp_path)
    args = argparse.Namespace(judge_via="subscription", timeout_s=30, variant="v1")
    runner = run_eval.Runner.__new__(run_eval.Runner)
    runner.args, runner.backend, runner.judge_client = args, FakeBackend(verdict), None
    runner.judge_rewrites, runner.dir, runner.lock = True, tmp_path / "v1", threading.Lock()
    (runner.dir / "traces").mkdir(parents=True)
    runner.calls = ThreadPoolExecutor(max_workers=1)
    assert runner.run_case(SPORTS_CASE, 0) == "ok"
    [row] = run_eval.load_rows(runner.dir / "results.jsonl")
    assert row["explanation"] == {"topics": "got ['work']"}
    assert (row["meta"]["judged"], row["meta"]["judge_via"]) == (False, None)

    # Resuming the same run without the judge is allowed.
    cases = tmp_path / "cases.jsonl"
    cases.write_text(json.dumps(SPORTS_CASE) + "\n")
    monkeypatch.setattr(run_eval, "CASES", cases)
    monkeypatch.setattr(run_eval, "check_harness", lambda approve: None)
    monkeypatch.setattr(run_eval, "Backend", lambda args: FakeBackend(verdict))
    monkeypatch.setattr(sys, "argv", ["run_eval.py", "--no-judge", "--variant", "v1"])
    run_eval.main()


def test_a_call_fingerprint_ignores_key_order_and_changes_with_the_request():
    request = {"model": "m", "system": [{"text": "policy"}], "messages": [{"content": "a"}]}
    reordered = {"messages": [{"content": "a"}], "system": [{"text": "policy"}], "model": "m"}
    fingerprint = run_eval.call_fingerprint(request)
    assert fingerprint == run_eval.call_fingerprint(reordered)
    assert fingerprint != run_eval.call_fingerprint({**request, "system": [{"text": "other"}]})
    assert run_eval.call_fingerprint(None) is None
    assert run_eval.call_fingerprint({"model": object()}) is None  # not plain JSON


def test_the_selection_code_covers_how_ollama_replies_are_read():
    # On --backend ollama, json_object_text and the repair loop decide what a reply parses to.
    package = Path(run_eval.inspect.getfile(run_eval.Classifier)).parent
    assert "ollama.py" in run_eval.SELECTION_FILES
    files = b"".join((package / name).read_bytes() for name in run_eval.SELECTION_FILES)
    assert hashlib.sha256(files).hexdigest() == run_eval.SELECTION_CODE


def test_the_ollama_recorder_keeps_the_first_request_and_the_last_reply():
    # A repair request carries the model's sampled reply, so it isn't the call as first sent.
    replies = iter([b'{"message": {"content": "not json"}}', b'{"message": {"content": "{}"}}'])
    inner = httpx.MockTransport(lambda request: httpx.Response(200, content=next(replies)))
    sink: dict = {}
    http = httpx.Client(
        base_url="http://ollama.invalid", transport=run_eval._RecordingTransport(inner, sink)
    )
    first = {
        "messages": [{"role": "system", "content": "policy"}, {"role": "user", "content": "a"}]
    }
    repair = {"messages": [*first["messages"], {"role": "assistant", "content": "not json"}]}
    http.post("/api/chat", json=first)
    http.post("/api/chat", json=repair)
    assert sink["request"] == first
    assert sink["response"].json() == {"message": {"content": "{}"}}


def test_a_call_fingerprint_changes_with_the_code_that_reads_the_answer(monkeypatch):
    # Changing how a verdict is parsed or normalised can move selection with the same request.
    request = {"model": "m", "messages": [{"content": "a"}]}
    before = run_eval.call_fingerprint(request)
    monkeypatch.setattr(run_eval, "SELECTION_CODE", "edited _normalize")
    assert run_eval.call_fingerprint(request) != before
