"""The tagger eval's summary (evals/tagger/run_tagger_eval.py), which isn't a package."""

import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "evals" / "tagger" / "run_tagger_eval.py"
_spec = importlib.util.spec_from_file_location("run_tagger_eval", SCRIPT)
assert _spec is not None
assert _spec.loader is not None
eval_script = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(eval_script)


def test_a_field_no_chosen_case_labels_reads_n_a():
    """#191: running only Good News cases (no `body` label) divided by zero."""
    cases = {"g1": {"expected": {"tags": {"decided_by": ["none"], "advances": ["neither"]}}}}
    tags = {"decided_by": "none", "advances": "neither", "body": "none", "topics": []}
    rows = [{"id": "g1", "rep": 0, "tags": tags, "section": "good_news"}]
    summary = eval_script.summarize(rows, cases, against="")
    assert "decided_by 1/1 (100%), advances 1/1 (100%), body n/a" in summary


def test_share():
    assert eval_script.share(3, 4) == "3/4 (75%)"
    assert eval_script.share(0, 0) == "n/a"
