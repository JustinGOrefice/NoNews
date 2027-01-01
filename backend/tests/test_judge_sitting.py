"""The eval runner's one-sitting judging of two runs (evals/classifier/run_eval.py --sitting),
which isn't a package: #317, both versions' pairs judged side by side, several times each."""

import importlib.util
import json
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "evals" / "classifier" / "run_eval.py"
_spec = importlib.util.spec_from_file_location("run_eval", SCRIPT)
assert _spec is not None
assert _spec.loader is not None
run_eval = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(run_eval)

CASES = [
    {"id": "c1", "title": "One", "description": "1", "pair": None},
    {"id": "m1", "title": "Left", "description": "l", "pair": "P1"},
    {"id": "m2", "title": "Right", "description": "r", "pair": "P1"},
    {"id": "n1", "title": "Up", "description": "u", "pair": "P2"},
    {"id": "n2", "title": "Down", "description": "d", "pair": "P2"},
]
PAIRED = ["m1", "m2", "n1", "n2"]
YES = {"include": True, "category": "decisions", "reject_reason": "none"}
NO = {"include": False, "category": "none", "reject_reason": "trivial"}
UNGRADED = {"grade": {"rewrite": None}, "meta": {"verdict": NO}}


@pytest.fixture
def flow(tmp_path, monkeypatch):
    cases = tmp_path / "cases.jsonl"
    cases.write_text("".join(json.dumps(c) + "\n" for c in CASES))
    monkeypatch.setattr(run_eval, "CASES", cases)
    monkeypatch.setattr(run_eval, "FLOW", tmp_path / "runs")
    monkeypatch.setattr(run_eval, "check_harness", lambda approve: None)
    return tmp_path / "runs"


class Judge:
    """Stands in for judge.judge_pair: every pair alike in order ab only, and records the calls.
    The verdict carries the run it came from."""

    def __init__(self, monkeypatch, fail=lambda n: False):
        self.calls, self.fail = [], fail
        monkeypatch.setattr(run_eval, "make_judge", lambda via: self)
        monkeypatch.setattr(run_eval.judge, "judge_pair", self.judge_pair)

    def judge_pair(self, client, cases, verdicts):
        assert client is self
        self.calls.append((verdicts[0]["run"], cases[0]["id"], cases[1]["id"]))
        if self.fail(len(self.calls)):
            raise RuntimeError("You've hit your weekly limit")
        same = cases[0]["id"] < cases[1]["id"]
        diffs = [] if same else [{"kind": "detail", "story_a": "a", "story_b": "b"}]
        return same, "alike" if same else "differs", diffs, {"model": "j", "usage": {"n": 1}}


def write_run(flow, run, ids=PAIRED, *, reps=2, verdict=lambda i, rep: YES, text=None):  # noqa: PLR0913
    by_id = {c["id"]: c for c in CASES}
    rows = [
        {
            "prompt_id": i,
            "rep": rep,
            "prompt": text or f"{by_id[i]['title']}\n\n{by_id[i]['description']}",
            "meta": {"verdict": {**verdict(i, rep), "run": run}},
        }
        for rep in range(reps)
        for i in ids
    ]
    (flow / run).mkdir(parents=True, exist_ok=True)
    (flow / run / "results.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))


def sit(monkeypatch, *args):
    """Exit code of `run_eval.py --sitting v1 v2 --variant v3 ...`, 0 when it returns."""
    argv = ["run_eval.py", "--sitting", "v1", "v2", "--variant", "v3", "--concurrency", "1"]
    monkeypatch.setattr(sys, "argv", [*argv, *args])
    try:
        run_eval.main()
    except SystemExit as stop:
        return stop.code
    return 0


def sitting(flow):
    return [json.loads(line) for line in (flow / "v3" / "sitting.jsonl").open()]


def test_both_runs_are_judged_side_by_side_three_times(flow, monkeypatch):
    write_run(flow, "v1")
    write_run(flow, "v2")
    judge = Judge(monkeypatch)
    assert sit(monkeypatch) == 0
    rows = sitting(flow)
    keys = {(r["run"], r["pair"], r["rep"], r["round"]) for r in rows}
    assert len(rows) == len(keys) == 2 * 2 * 2 * 3  # runs, pairs, reps, rounds
    assert len(judge.calls) == 2 * len(rows)  # both orders
    # The two runs' turns at the same pair, rep and round are next to each other.
    for a, b in zip(rows[::2], rows[1::2], strict=True):
        assert (a["run"], b["run"]) == ("v1", "v2")
        assert [a[k] for k in ("pair", "rep", "round")] == [b[k] for k in ("pair", "rep", "round")]
    assert rows[0]["same_treatment"] == 0.5
    assert rows[0]["orders"] == {"ab": True, "ba": False}
    assert rows[0]["reason"] == "differs"
    trace = json.loads(next((flow / "v3" / "traces").glob("v1_P1_rep0_round0.json")).read_text())
    assert trace["judgments"][1]["differences"] == [{"kind": "detail", "m1": "b", "m2": "a"}]


def test_only_pairs_put_in_the_same_section_are_judged(flow, monkeypatch):
    # P1: left out on one side in rep 0, in two sections in rep 1. Both score 0 without a judge.
    def verdict(i, rep):
        if i != "m2":
            return YES
        return NO if rep == 0 else {**YES, "category": "good_news"}

    write_run(flow, "v1")
    write_run(flow, "v2", verdict=verdict)
    Judge(monkeypatch)
    assert sit(monkeypatch) == 0
    assert {(r["pair"], r["rep"]) for r in sitting(flow) if r["run"] == "v2"} == {
        ("P2", 0),
        ("P2", 1),
    }


def test_a_plan_limit_stops_the_sitting_and_a_rerun_finishes_it(flow, monkeypatch):
    write_run(flow, "v1")
    write_run(flow, "v2")
    judge = Judge(monkeypatch, fail=lambda n: n > 10)
    assert sit(monkeypatch) == 1
    assert len(sitting(flow)) == 5
    assert len(judge.calls) == 10 + run_eval.MAX_SITTING_ERRORS  # then it stops asking
    errors = (flow / "v3" / "errors.jsonl").read_text()
    assert "weekly limit" in errors
    Judge(monkeypatch)
    assert sit(monkeypatch) == 0
    rows = sitting(flow)
    assert len({(r["run"], r["pair"], r["rep"], r["round"]) for r in rows}) == len(rows) == 24


def test_only_the_pairs_both_runs_hold_are_judged(flow, monkeypatch):
    write_run(flow, "v1")
    write_run(flow, "v2", ["m1", "m2"])
    Judge(monkeypatch)
    assert sit(monkeypatch) == 0
    assert {(r["run"], r["pair"]) for r in sitting(flow)} == {("v1", "P1"), ("v2", "P1")}


@pytest.mark.parametrize(
    ("second", "message"),
    [
        (None, "v2 has no results.jsonl"),
        ({"ids": ["m1", "n1", "n2"]}, "v2 is missing a side of P1 in rep 0"),
        ({"text": "Older\n\ntext"}, "v2 ran on an older text of m1 (P1)"),
    ],
)
def test_a_run_that_cannot_be_compared_is_not_judged(flow, monkeypatch, capsys, second, message):
    write_run(flow, "v1")
    if second:
        write_run(flow, "v2", **second)
    judge = Judge(monkeypatch)
    assert sit(monkeypatch) == 2
    assert message in capsys.readouterr().err
    assert judge.calls == []


@pytest.mark.parametrize(
    "args", [["--rounds", "2"], ["--no-judge"], ["--pairs-only"], ["--variant", "v1"]]
)
def test_options_that_do_not_fit_a_sitting(flow, monkeypatch, args):
    write_run(flow, "v1")
    write_run(flow, "v2")
    judge = Judge(monkeypatch)
    assert sit(monkeypatch, *args) == 2
    assert judge.calls == []


def test_a_sitting_does_not_write_into_another_run(flow, monkeypatch, capsys):
    write_run(flow, "v1")
    write_run(flow, "v2")
    write_run(flow, "v3")
    Judge(monkeypatch)
    assert sit(monkeypatch) == 2
    assert "v3 holds another run or sitting" in capsys.readouterr().err


def test_a_rejudge_leaves_out_a_case_whose_text_changed_since(flow, monkeypatch):
    # Its stored rewrite was written from the older text, so grading it against the new one
    # would fail it for nothing (#404 replaced the text of 129 cases).
    write_run(flow, "v1", ids=["c1"], text="Older\n\ntext")
    with (flow / "v1" / "results.jsonl").open("a") as f:
        f.write(json.dumps({"prompt_id": "m1", "rep": 0, "prompt": "Left\n\nl"} | UNGRADED) + "\n")
    Judge(monkeypatch)
    judged = []
    monkeypatch.setattr(run_eval, "Backend", lambda args: None)
    monkeypatch.setattr(
        run_eval.Runner, "rejudge_case", lambda self, case, *_: judged.append(case["id"]) or "ok"
    )
    monkeypatch.setattr(sys, "argv", ["run_eval.py", "--rejudge", "v1", "--variant", "v3"])
    run_eval.main()
    assert judged == ["m1"]
