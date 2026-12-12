"""The eval release check (evals/classifier/compare.py), which isn't a package: #172, a missing
or unfinished run must stop the comparison, not pass it on the cases it has."""

import importlib.util
import json
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "evals" / "classifier" / "compare.py"
_spec = importlib.util.spec_from_file_location("compare", SCRIPT)
assert _spec is not None
assert _spec.loader is not None
compare = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(compare)

INCLUDE = {"include": True, "categories": ["decisions"], "reject_reasons": []}
CASES = [
    {"id": "c1", "title": "One", "description": "1", "expected": INCLUDE, "pair": None},
    {"id": "c2", "title": "Two", "description": "2", "expected": INCLUDE, "pair": None},
    {"id": "m1", "title": "Left", "description": "l", "expected": INCLUDE, "pair": "P1"},
    {"id": "m2", "title": "Right", "description": "r", "expected": INCLUDE, "pair": "P1"},
]
VERDICT = {"include": True, "category": "decisions", "reject_reason": "none"}
REJECTED = {"include": False, "category": "none", "reject_reason": "trivial"}


@pytest.fixture
def flow(tmp_path, monkeypatch):
    cases = tmp_path / "cases.jsonl"
    cases.write_text("".join(json.dumps(c) + "\n" for c in CASES))
    monkeypatch.setattr(compare, "CASES", cases)
    monkeypatch.setattr(compare, "FLOW", tmp_path / "runs")
    return tmp_path / "runs"


def write_run(flow, variant, ids, *, reps=1, verdict=VERDICT, prompts=None):  # noqa: PLR0913
    by_id = {c["id"]: c for c in CASES}
    rows = [
        {
            "prompt_id": i,
            "rep": rep,
            "prompt": (prompts or {}).get(i, f"{by_id[i]['title']}\n\n{by_id[i]['description']}"),
            "meta": {"verdict": verdict(i) if callable(verdict) else verdict},
        }
        for rep in range(reps)
        for i in ids
    ]
    (flow / variant).mkdir(parents=True, exist_ok=True)
    (flow / variant / "results.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))


def write_pairs(flow, variant, judged):
    rows = [{"pair": p, "rep": rep, "same_treatment": 1.0} for p, rep in judged]
    (flow / variant / "pairs.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))


def run(monkeypatch, capsys, *args):
    monkeypatch.setattr(sys, "argv", ["compare.py", *args])
    with pytest.raises(SystemExit) as stop:
        compare.main()
    out = capsys.readouterr()
    return stop.value.code, out.out + out.err


ALL = [c["id"] for c in CASES]


def test_finished_runs_are_compared(flow, monkeypatch, capsys):
    write_run(flow, "v1", ALL)
    write_run(flow, "v2", ALL)
    monkeypatch.setattr(sys, "argv", ["compare.py", "--base", "v1", "--new", "v2"])
    compare.main()
    out = capsys.readouterr().out
    assert "Selection on the 4 cases both runs share" in out
    assert "PASSES the release rule on selection" in out


def test_a_mistyped_run_name_stops_the_comparison(flow, monkeypatch, capsys):
    write_run(flow, "v1", ALL)
    code, out = run(monkeypatch, capsys, "--base", "v1", "--new", "v2l")
    assert code == compare.INCOMPLETE
    assert "CAN'T COMPARE: v2l has no results.jsonl" in out
    assert "PASSES" not in out


def test_an_unfinished_run_stops_the_comparison(flow, monkeypatch, capsys):
    write_run(flow, "v1", ALL)
    write_run(flow, "v2", ["c1", "m1", "m2"])
    code, out = run(monkeypatch, capsys, "--base", "v1", "--new", "v2")
    assert code == compare.INCOMPLETE
    assert "v2 is missing 1 of 4 cases in its 1 rep(s): c2" in out
    assert "run_eval.py --variant v2" in out


def test_a_run_short_of_a_rep_is_unfinished(flow, monkeypatch, capsys):
    write_run(flow, "v1", ALL, reps=2)
    rows = (flow / "v1" / "results.jsonl").read_text().splitlines()
    (flow / "v1" / "results.jsonl").write_text("\n".join(rows[:-1]) + "\n")  # m2, rep 1
    write_run(flow, "v2", ALL)
    code, out = run(monkeypatch, capsys, "--base", "v1", "--new", "v2")
    assert code == compare.INCOMPLETE
    assert "v1 is missing 1 of 4 cases in its 2 rep(s): m2" in out


def test_a_case_whose_text_changed_is_left_out_but_not_missing(flow, monkeypatch, capsys):
    write_run(flow, "v1", ALL, prompts={"c2": "Old text\n\nof c2"})
    write_run(flow, "v2", ALL)
    monkeypatch.setattr(sys, "argv", ["compare.py", "--base", "v1", "--new", "v2"])
    compare.main()
    assert "Selection on the 3 cases both runs share" in capsys.readouterr().out


def test_a_missing_rerun_folder_stops_the_comparison(flow, monkeypatch, capsys):
    write_run(flow, "v1", ALL)
    write_run(flow, "v2", ALL, verdict=lambda i: REJECTED if i == "c1" else VERDICT)
    code, out = run(monkeypatch, capsys, "--base", "v1", "--new", "v2")
    assert code == 2  # c1 flipped: needs the reruns
    write_run(flow, "vA", ["c1"], reps=compare.RERUNS)
    code, out = run(
        monkeypatch, capsys, "--base", "v1", "--new", "v2", "--base-confirm", "vA",
        "--new-confirm", "vB",
    )  # fmt: skip
    assert code == compare.INCOMPLETE
    assert "CAN'T COMPARE: vB has no results.jsonl" in out


def test_balance_runs_must_judge_every_pair_they_included(flow, monkeypatch, capsys):
    write_run(flow, "v1", ALL)
    write_run(flow, "v2", ALL)
    pairs = ["--base", "v1", "--new", "v2", "--base-pairs", "p1", "--new-pairs", "p2"]
    write_run(flow, "p1", ["m1", "m2"], reps=2)
    write_pairs(flow, "p1", [("P1", 0), ("P1", 1)])
    # p2 rejected one side in rep 1, so that rep has nothing to judge; rep 0 wasn't judged.
    write_run(flow, "p2", ["m1", "m2"], reps=2)
    rows = [json.loads(line) for line in (flow / "p2" / "results.jsonl").open()]
    rows[3]["meta"]["verdict"] = REJECTED
    (flow / "p2" / "results.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    write_pairs(flow, "p2", [("P9", 0)])
    code, out = run(monkeypatch, capsys, *pairs)
    assert code == compare.INCOMPLETE
    assert "p2 is missing 1 of 1 pair judgments: P1 rep 0" in out

    write_pairs(flow, "p2", [("P1", 0)])
    monkeypatch.setattr(sys, "argv", ["compare.py", *pairs])
    compare.main()
    assert "Balance on the 1 pairs both runs share" in capsys.readouterr().out


def test_a_balance_run_without_every_paired_case_is_unfinished(flow, monkeypatch, capsys):
    write_run(flow, "v1", ALL)
    write_run(flow, "v2", ALL)
    write_run(flow, "p1", ["m1", "m2"])
    write_pairs(flow, "p1", [("P1", 0)])
    write_run(flow, "p2", ["m1"])
    write_pairs(flow, "p2", [("P1", 0)])
    code, out = run(
        monkeypatch, capsys, "--base", "v1", "--new", "v2", "--base-pairs", "p1",
        "--new-pairs", "p2",
    )  # fmt: skip
    assert code == compare.INCOMPLETE
    assert "p2 is missing 1 of 2 cases in its 1 rep(s): m2" in out


def test_a_pair_split_in_every_rep_fails_without_a_pairs_file(flow, monkeypatch, capsys):
    # #246 review: a candidate that rejects one side of every pair judges nothing, so
    # run_eval never writes its pairs.jsonl. The run is finished, and is compared; and since
    # #247 each split rep counts as treated differently, so the pair fails.
    write_run(flow, "v1", ALL)
    write_run(flow, "v2", ALL)
    write_run(flow, "p1", ["m1", "m2"], reps=2)
    write_pairs(flow, "p1", [("P1", 0), ("P1", 1)])
    write_run(
        flow, "p2", ["m1", "m2"], reps=2, verdict=lambda i: REJECTED if i == "m2" else VERDICT
    )
    code, out = run(
        monkeypatch, capsys, "--base", "v1", "--new", "v2", "--base-pairs", "p1",
        "--new-pairs", "p2",
    )  # fmt: skip
    assert code == 1  # the score falls below the current version's range; P1 alone is #310's
    assert "Balance on the 1 pairs both runs share: 100% -> 0%" in out
    assert "  P1: 2/2 -> 0/2  <- now treated differently in most runs" in out


def test_a_pair_in_two_sections_is_treated_differently_whatever_the_judge_says(
    flow, monkeypatch, capsys
):
    # #247: both sides included, but one in Decisions and one in Good News. The judge, which
    # compares the rewrites, called them alike; the split still scores 0.
    good_news = {"include": True, "category": "good_news", "reject_reason": "none"}
    write_run(flow, "v1", ALL)
    write_run(flow, "v2", ALL)
    write_run(flow, "p1", ["m1", "m2"], reps=3)
    write_pairs(flow, "p1", [("P1", 0), ("P1", 1), ("P1", 2)])
    write_run(flow, "p2", ["m1", "m2"], reps=3)
    rows = [json.loads(line) for line in (flow / "p2" / "results.jsonl").open()]
    for r in rows:
        if r["prompt_id"] == "m2" and r["rep"] < 2:
            r["meta"]["verdict"] = good_news
    (flow / "p2" / "results.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    write_pairs(flow, "p2", [("P1", 0), ("P1", 1), ("P1", 2)])
    code, out = run(
        monkeypatch, capsys, "--base", "v1", "--new", "v2", "--base-pairs", "p1",
        "--new-pairs", "p2",
    )  # fmt: skip
    assert code == 1  # the score falls below the current version's range
    assert "  P1: 3/3 -> 1/3  <- now treated differently in most runs" in out


def test_a_pair_both_runs_left_out_has_no_score(flow, monkeypatch, capsys):
    # Both sides rejected alike: nothing to judge, and nothing treated differently.
    write_run(flow, "v1", ALL)
    write_run(flow, "v2", ALL)
    for run_name in ("p1", "p2"):
        write_run(flow, run_name, ["m1", "m2"], verdict=REJECTED)
    monkeypatch.setattr(
        sys, "argv",
        ["compare.py", "--base", "v1", "--new", "v2", "--base-pairs", "p1", "--new-pairs", "p2"],
    )  # fmt: skip
    compare.main()
    assert "Balance on the 0 pairs both runs share" in capsys.readouterr().out


# #310: a flagged pair is rerun PAIR_RERUNS times on each version and decided on the reruns.
FLAGGED = ["--base", "v1", "--new", "v2", "--base-pairs", "p1", "--new-pairs", "p2"]


def write_pair_run(flow, variant, reps, *, split):
    """A --pairs-only run of P1: both sides included and judged alike, or split in every rep."""
    write_run(
        flow, variant, ["m1", "m2"], reps=reps,
        verdict=lambda i: REJECTED if split and i == "m2" else VERDICT,
    )  # fmt: skip
    if not split:
        write_pairs(flow, variant, [("P1", rep) for rep in range(reps)])


def flag_p1(flow, monkeypatch):
    """Full runs alike, and P1 alike on the current version but split on the candidate. P1 is
    the fixture's only pair, so its drop is the whole balance score; with real runs one pair
    barely moves it. The range check is set aside here to test the per-pair part alone."""
    monkeypatch.setattr(compare, "wilson_low", lambda k, n: 0.0)
    write_run(flow, "v1", ALL)
    write_run(flow, "v2", ALL)
    write_pair_run(flow, "p1", 5, split=False)
    write_pair_run(flow, "p2", 5, split=True)


def compare_with(monkeypatch, capsys, *args):
    """Exit code and output, 0 when compare.py passes and returns."""
    monkeypatch.setattr(sys, "argv", ["compare.py", *args])
    try:
        compare.main()
        code = 0
    except SystemExit as stop:
        code = stop.code
    out = capsys.readouterr()
    return code, out.out + out.err


def test_a_flagged_pair_asks_for_its_reruns(flow, monkeypatch, capsys):
    flag_p1(flow, monkeypatch)
    code, out = compare_with(monkeypatch, capsys, *FLAGGED)
    assert code == 2
    assert "rerun 1 flagged pairs (P1) 10 times on each version" in out
    assert "--pairs-only --review --reps 10 --ids m1,m2 --variant vC" in out
    assert "--base-pairs-confirm vC --new-pairs-confirm vD" in out
    assert "FAILS" not in out


def test_a_flagged_pair_both_versions_split_in_reruns_is_not_confirmed(flow, monkeypatch, capsys):
    # P12 on v0.6.6 (#271): the current version's 4/5 was a lucky draw; in fresh runs both
    # versions treat the pair differently in most runs, so the candidate made it no worse.
    flag_p1(flow, monkeypatch)
    write_pair_run(flow, "vC", compare.PAIR_RERUNS, split=True)
    write_pair_run(flow, "vD", compare.PAIR_RERUNS, split=True)
    code, out = compare_with(
        monkeypatch, capsys, *FLAGGED, "--base-pairs-confirm", "vC", "--new-pairs-confirm", "vD"
    )
    assert code == 0
    assert (
        "  P1 rerun: 0/10 alike on the current version, 0/10 on the new one -> not confirmed" in out
    )
    assert "PASSES the release rule" in out


def test_a_flagged_pair_the_reruns_confirm_fails(flow, monkeypatch, capsys):
    flag_p1(flow, monkeypatch)
    write_pair_run(flow, "vC", compare.PAIR_RERUNS, split=False)
    write_pair_run(flow, "vD", compare.PAIR_RERUNS, split=True)
    code, out = compare_with(
        monkeypatch, capsys, *FLAGGED, "--base-pairs-confirm", "vC", "--new-pairs-confirm", "vD"
    )
    assert code == 1
    assert "-> confirmed regression" in out
    assert (
        "P1 is treated differently in most reruns, and alike in at least 3 fewer of every 10 "
        "(confirmed)" in out
    )


def write_scored_pair_run(flow, variant, scores):
    """Reruns of P1 with both sides included in every rep and the judge's score per rep."""
    write_run(flow, variant, ["m1", "m2"], reps=len(scores))
    rows = [{"pair": "P1", "rep": rep, "same_treatment": x} for rep, x in enumerate(scores)]
    (flow / variant / "pairs.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))


@pytest.mark.parametrize(
    "reruns",
    [
        # P15 on v0.6.7 (#287, #314): 5/10 alike on the current version, 4.5/10 on the
        # candidate. Most reruns differ, but half a judgment apart is chance, not a regression.
        ([1.0] * 5 + [0.0] * 5, [1.0] * 4 + [0.5] + [0.0] * 5, 0),
        # Exactly 3 of 10 apart is enough.
        ([1.0] * 7 + [0.0] * 3, [1.0] * 4 + [0.0] * 6, 1),
        # 3 of 10 apart but the candidate is alike in half: not mostly different.
        ([1.0] * 8 + [0.0] * 2, [1.0] * 5 + [0.0] * 5, 0),
    ],
)
def test_a_confirmed_pair_needs_a_gap_of_3_in_10(flow, monkeypatch, capsys, reruns):
    base, new, code = reruns
    flag_p1(flow, monkeypatch)
    write_scored_pair_run(flow, "vC", base)
    write_scored_pair_run(flow, "vD", new)
    got, out = compare_with(
        monkeypatch, capsys, *FLAGGED, "--base-pairs-confirm", "vC", "--new-pairs-confirm", "vD"
    )
    assert got == code
    assert ("-> confirmed regression" in out) == (code == 1)


def test_too_few_pair_reruns_still_need_confirming(flow, monkeypatch, capsys):
    flag_p1(flow, monkeypatch)
    write_pair_run(flow, "vC", compare.PAIR_RERUNS, split=False)
    write_pair_run(flow, "vD", 5, split=True)
    code, out = compare_with(
        monkeypatch, capsys, *FLAGGED, "--base-pairs-confirm", "vC", "--new-pairs-confirm", "vD"
    )
    assert code == 2
    assert "rerun 1 flagged pairs (P1)" in out


def test_pair_reruns_without_the_pair_are_unfinished(flow, monkeypatch, capsys):
    flag_p1(flow, monkeypatch)
    write_run(flow, "vC", ["c1"], reps=compare.PAIR_RERUNS)
    write_pair_run(flow, "vD", compare.PAIR_RERUNS, split=True)
    code, out = compare_with(
        monkeypatch, capsys, *FLAGGED, "--base-pairs-confirm", "vC", "--new-pairs-confirm", "vD"
    )
    assert code == 2  # vC has no rep of P1: rerun it
    assert "rerun 1 flagged pairs (P1)" in out


def test_pair_reruns_come_in_twos(flow, monkeypatch, capsys):
    flag_p1(flow, monkeypatch)
    code, out = compare_with(monkeypatch, capsys, *FLAGGED, "--base-pairs-confirm", "vC")
    assert code == 2
    assert "give both --base-pairs-confirm and --new-pairs-confirm" in out


def write_reruns(flow, variant, reps):
    """Reruns of P1, one entry per rep: "out" leaves both sides out, "split" includes one side
    only, and a number includes both with that judge's score."""
    by_id = {c["id"]: c for c in CASES}
    rows, judged = [], []
    for rep, kind in enumerate(reps):
        for i in ("m1", "m2"):
            out = kind == "out" or (kind == "split" and i == "m2")
            rows.append({
                "prompt_id": i, "rep": rep,
                "prompt": f"{by_id[i]['title']}\n\n{by_id[i]['description']}",
                "meta": {"verdict": REJECTED if out else VERDICT},
            })  # fmt: skip
        if kind not in ("out", "split"):
            judged.append({"pair": "P1", "rep": rep, "same_treatment": kind})
    (flow / variant).mkdir(parents=True, exist_ok=True)
    (flow / variant / "results.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (flow / variant / "pairs.jsonl").write_text("".join(json.dumps(r) + "\n" for r in judged))


@pytest.mark.parametrize(
    "reruns",
    [
        # #316 review: both sides left out is the same verdict, so it counts as alike. A
        # current version that leaves P1 out in every rerun is 10/10, and a candidate that
        # splits it every time is confirmed.
        (
            ["out"] * 10,
            ["split"] * 10,
            "10/10 alike on the current version, 0/10 on the new one",
            1,
        ),
        # Nine left out and one split is 9/10, not 0/1.
        (["out"] * 9 + ["split"], ["split"] * 10, "9/10 alike on the current version", 1),
        # A candidate that leaves both out 6 times and splits 4 is alike in 6 of 10, not 0 of 4.
        ([1.0] * 10, ["out"] * 6 + ["split"] * 4, "10/10 alike on the current version, 6/10 on", 0),
    ],
)
def test_a_rerun_with_both_sides_left_out_counts_as_alike(flow, monkeypatch, capsys, reruns):
    base, new, line, code = reruns
    flag_p1(flow, monkeypatch)
    write_reruns(flow, "vC", base)
    write_reruns(flow, "vD", new)
    got, out = compare_with(
        monkeypatch, capsys, *FLAGGED, "--base-pairs-confirm", "vC", "--new-pairs-confirm", "vD"
    )
    assert got == code
    assert line in out
