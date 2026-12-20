"""The eval's topics check (evals/classifier/judge.py, which isn't a package): #350, a sport's
own running filed under "economy" or "work"."""

import importlib.util
import json
from pathlib import Path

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
