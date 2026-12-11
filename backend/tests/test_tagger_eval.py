"""The tagger eval's summary (evals/tagger/run_tagger_eval.py), which isn't a package."""

import importlib.util
import json
from pathlib import Path

import pytest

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


def test_cases_from_both_files_load_once(tmp_path):
    """The tagger's own cases (#219) join the classifier's; an id in both would be scored
    twice, so it stops the run."""
    cases = eval_script.load_cases()
    ids = {c["id"] for c in cases}
    assert {"s001", "e001"} <= ids
    assert len(ids) == len(cases)
    one = tmp_path / "a.jsonl"
    one.write_text('{"id": "x1"}\n\n')
    other = tmp_path / "b.jsonl"
    other.write_text('{"id": "x1"}\n')
    with pytest.raises(SystemExit, match="x1"):
        eval_script.load_cases((one, other))


def test_the_taggers_own_cases_use_known_sources_and_tags():
    """A label outside the tag schema could never be met, and an unknown source fails the run."""
    schema = eval_script.tag_schema()["properties"]
    allowed = {f: set(schema[f]["enum"]) for f in eval_script.FIELDS}
    own = [json.loads(line) for line in (SCRIPT.parent / "cases.jsonl").read_text().splitlines()]
    assert own
    for case in own:
        assert case["source_id"] in eval_script.SOURCES_BY_ID
        assert eval_script.section_of(case) == "decisions"
        for field, accepted in case["expected"]["tags"].items():
            assert set(accepted) <= allowed[field], (case["id"], field)
