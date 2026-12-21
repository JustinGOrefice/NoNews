"""Apply the release rule to two eval runs.

From backend/:
    uv run python evals/classifier/compare.py --base v22 --new v21
    uv run python evals/classifier/compare.py --base v22 --new v21 \\
        --base-pairs v19 --new-pairs v20 --sitting v23 --base-confirm v30 --new-confirm v31 \\
        --base-pairs-confirm v32 --new-pairs-confirm v33 --confirm-sitting v34

The release rule (wiki: Philosophy 2.6, Classifier Eval):

- Selection, overall and per section. A change that scores lower overall, or drops more than
  5 points on a section, isn't failed straight away: sections are small, so one story moves
  them a lot. The stories that flipped are rerun 5 times on each version (--base-confirm,
  --new-confirm). It fails only if a story fails in most reruns on the new version and not
  on the current one. A story whose classifier call was the same on both versions (the same
  model, prompt and article, as when only the reviewer changed) flipped by chance: it's
  listed but not rerun (#361). Runs from before calls were fingerprinted are rerun as before.
- Balance, from --pairs-only runs. It fails if the balance score falls below the current
  version's 95% range. A pair that the current version treats alike in most runs and the
  candidate treats differently in most runs isn't failed straight away: most pairs sit near
  half, so 5 runs flip one by chance. It is rerun 10 times on each version (--base-pairs-confirm,
  --new-pairs-confirm), and fails only if the candidate treats it differently in most reruns
  and alike in at least 3 fewer of every 10 than the current version (#310, #314).
  Both versions' pairs are judged in one sitting, 3 times each (run_eval.py --sitting), because
  the judge's score of the same rewrites moves between sittings (#317). Scores the runs' own
  pairs.jsonl may hold are not used.

Selection is regraded from the current labels in cases.jsonl, so a relabelled case counts the
same way in old and new runs. Cases whose text changed since a run are left out.

Both runs must be finished (#172): a run name with no results, or a run without every case in
cases.jsonl in each of its reps, stops the comparison rather than being compared on the cases
it has. So does a --pairs-only run without every mirrored pair, or a sitting without every
judgment.

Exit code: 0 passes, 1 fails, 2 needs a sitting or the confirmation reruns, 3 a run is missing
or unfinished.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from run_eval import (  # noqa: E402
    CASES,
    FLOW,
    JUDGE_ROUNDS,
    SITTING,
    grade_selection,
    load_rows,
)

Slot = tuple[str, int]  # a pair and a rep

SECTION_LIMIT = 5.0  # points
RERUNS = 5
PAIR_RERUNS = 10  # a flagged pair's reruns per version (#310)
# How far below the current version a flagged pair's reruns must fall to fail: 3 of every 10
# alike (#314, decided 2026-12-12). Without it, a candidate no different from the current
# version failed about 44% of the time; with it, about 19%, while a real drop from 70% alike
# to 20% is still caught about 80% of the time (85% is the most the 5-run flag lets through).
PAIR_GAP = 0.3
INCOMPLETE = 3  # exit code
SHOWN_IDS = 10
# Opus 5.5 classification in a small rerun, measured: $0.013 (r120, r141) and $0.024 (r101)
# per call, against a full run's $0.007, because few calls share the cost of writing the policy
# to the prompt cache. The estimate uses the higher figure so it doesn't run low.
COST_PER_CALL = 0.025


def wilson_low(k: float, n: int, z: float = 1.96) -> float:
    if n == 0:
        return 0.0
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return centre - half


class IncompleteRunError(Exception):
    """A named run can't be compared: it isn't there, or it stopped before it finished."""


def run_rows(variant: str, name: str = "results.jsonl") -> list[dict[str, Any]]:
    """A run's rows, or IncompleteRunError if it has none (a missing or mistyped run name)."""
    path = FLOW / variant / name
    rows = load_rows(path)
    if not rows:
        raise IncompleteRunError(f"{variant} has no {name}: is the run name right? ({path})")
    return rows


def _missing(variant: str, what: str, short: list[str], of: int) -> IncompleteRunError:
    shown = ", ".join(short[:SHOWN_IDS]) + (", ..." if len(short) > SHOWN_IDS else "")
    errors = FLOW / variant / "errors.jsonl"
    return IncompleteRunError(
        f"{variant} is missing {len(short)} of {of} {what}: {shown}\n"
        + (f"  Its errors.jsonl may say why ({errors}).\n" if errors.exists() else "")
        + f"  Finish it with run_eval.py --variant {variant} and the options it was started\n"
        "  with, from a checkout of the policy it ran (it runs only what's missing, billed), or\n"
        "  compare another run."
    )


def check_finished(variant: str, rows: list[dict[str, Any]], ids: list[str]) -> None:
    """IncompleteRunError unless every case in `ids` is in each of the run's reps (#172). A
    case whose text changed since the run still counts as there: it's left out of the scores."""
    reps = 1 + max(r["rep"] for r in rows)
    have: dict[str, set[int]] = defaultdict(set)
    for r in rows:
        have[r["prompt_id"]].add(r["rep"])
    short = [i for i in ids if len(have[i]) < reps]
    if short:
        raise _missing(variant, f"cases in its {reps} rep(s)", short, len(ids))


def section(case: dict[str, Any]) -> str:
    e = case["expected"]
    return e["categories"][0] if e["include"] else "reject"


def classifier_calls(variant: str) -> dict[str, set[str]]:
    """Each case's classifier-call fingerprints in a run (run_eval.call_fingerprint). A case
    any of whose rows has none, as in runs from before #361, is left out."""
    calls: dict[str, set[str]] = defaultdict(set)
    unknown: set[str] = set()
    for r in run_rows(variant):
        fingerprint = r.get("meta", {}).get("classifier_call")
        if fingerprint:
            calls[r["prompt_id"]].add(fingerprint)
        else:
            unknown.add(r["prompt_id"])
    return {i: fps for i, fps in calls.items() if i not in unknown}


def selection_by_id(
    variant: str, cases: dict[str, dict[str, Any]], *, full: bool = True
) -> dict[str, list[float]]:
    """Each case's selection scores across reps, regraded from the current labels. A full run
    must have every case; reruns of some stories (full=False) need only exist."""
    rows = run_rows(variant)
    if full:
        check_finished(variant, rows, list(cases))
    out: dict[str, list[float]] = defaultdict(list)
    for r in rows:
        c = cases.get(r["prompt_id"])
        if c is None or r["prompt"] != f"{c['title']}\n\n{c['description']}":
            continue  # the case was removed or its text changed after this run
        out[r["prompt_id"]].append(grade_selection(c, r["meta"]["verdict"])["selection"] or 0.0)
    return out


def mostly_fails(scores: list[float]) -> bool:
    # plus 1e-9: scores averaged over 3 rounds can add up to a hair over half
    return sum(1 - s for s in scores) > len(scores) / 2 + 1e-9


def shown(total: float) -> str:
    """A sum of scores, to one decimal: 4, 4.5, 3.7."""
    return f"{total:.1f}".removesuffix(".0")


def mean(xs: list[float]) -> float:
    return sum(xs) / len(xs) if xs else float("nan")


def compare_selection(
    args: argparse.Namespace, cases: dict[str, dict[str, Any]]
) -> tuple[list[str], list[str], list[str]]:
    """Returns (report lines, failures, story ids that need confirmation reruns)."""
    base, new = selection_by_id(args.base, cases), selection_by_id(args.new, cases)
    shared = sorted(set(base) & set(new))
    lines = [f"Selection on the {len(shared)} cases both runs share:"]
    b_all = [mean(base[i]) for i in shared]
    n_all = [mean(new[i]) for i in shared]
    lines.append(f"  overall: {100 * mean(b_all):.1f}% -> {100 * mean(n_all):.1f}%")
    flipped = [i for i in shared if mean(new[i]) < mean(base[i])]
    # The same classifier call on both versions: the flip is sampling, not the change (#361).
    base_calls, new_calls = classifier_calls(args.base), classifier_calls(args.new)
    by_chance = [i for i in flipped if i in base_calls and base_calls[i] == new_calls.get(i)]
    flipped = [i for i in flipped if i not in by_chance]
    suspect: set[str] = set()
    if mean(n_all) < mean(b_all):
        suspect |= set(flipped)
    by_sec: dict[str, list[str]] = defaultdict(list)
    for i in shared:
        by_sec[section(cases[i])].append(i)
    for sec, ids in sorted(by_sec.items()):
        b, n = 100 * mean([mean(base[i]) for i in ids]), 100 * mean([mean(new[i]) for i in ids])
        flag = ""
        if b - n > SECTION_LIMIT:
            flag = f"  <- drops {b - n:.0f} points"
            suspect |= {i for i in flipped if i in ids}
        lines.append(f"  {sec}: {b:.0f}% -> {n:.0f}% ({len(ids)} cases){flag}")
    if by_chance:
        lines.append(
            "Flipped by chance, the same classifier call on both versions (not rerun): "
            + ", ".join(by_chance)
        )
    failures: list[str] = []
    pending: list[str] = []
    if suspect:
        lines.append("Stories that flipped: " + ", ".join(sorted(suspect)))
        if args.base_confirm and args.new_confirm:
            b_conf = selection_by_id(args.base_confirm, cases, full=False)
            n_conf = selection_by_id(args.new_confirm, cases, full=False)
            for i in sorted(suspect):
                bs, ns = b_conf.get(i, []), n_conf.get(i, [])
                if len(bs) < RERUNS or len(ns) < RERUNS:
                    pending.append(i)
                    continue
                verdict = mostly_fails(ns) and not mostly_fails(bs)
                lines.append(
                    f"  {i}: right in {sum(bs):g}/{len(bs)} reruns on the current version, "
                    f"{sum(ns):g}/{len(ns)} on the new one"
                    + (" -> confirmed regression" if verdict else " -> not confirmed")
                )
                if verdict:
                    failures.append(f"{i} ({section(cases[i])}) is a confirmed regression")
        else:
            pending = sorted(suspect)
    return lines, failures, pending


def _side(verdict: dict[str, Any] | None) -> str | None:
    """Where a verdict puts the story: its section, or None when it's left out (a reject, or
    no usable verdict, which never reaches the feed)."""
    return verdict["category"] if verdict and verdict["include"] else None


def pair_sides(
    variant: str, cases: dict[str, dict[str, Any]], only: set[str] | None = None
) -> dict[Slot, list[str | None]]:
    """Where a run put the two sides of each mirrored pair, per rep, after checking it has every
    paired case in each rep. With `only`, the run is the reruns of those pairs (#310): only
    their cases must be there."""
    paired = [i for i, c in cases.items() if c.get("pair") and (only is None or c["pair"] in only)]
    rows = [r for r in run_rows(variant) if r["prompt_id"] in paired]
    if not rows:
        raise _missing(variant, "paired cases", paired, len(paired))
    check_finished(variant, rows, paired)
    sides: dict[Slot, list[str | None]] = defaultdict(list)
    for r in rows:
        sides[cases[r["prompt_id"]]["pair"], r["rep"]].append(_side(r["meta"]["verdict"]))
    return sides


def to_judge(sides: dict[Slot, list[str | None]]) -> set[Slot]:
    """The reps in which both sides are in the same section: the judge compares the rewrites."""
    return {key for key, s in sides.items() if len(s) == 2 and s[0] is not None and s[0] == s[1]}


def sitting_command(runs: tuple[str, str], variant: str) -> str:
    return f"uv run python evals/classifier/run_eval.py --sitting {' '.join(runs)} {variant}"


def sitting_scores(
    sitting: str, runs: tuple[str, str], wanted: dict[str, set[Slot]]
) -> dict[str, dict[Slot, float]]:
    """The judge's score of each wanted (pair, rep) of the two runs, averaged over the sitting's
    rounds. IncompleteRunError unless every one was judged in every round, at least
    JUDGE_ROUNDS: a version judged less often, or in another sitting, isn't compared (#317)."""
    rows = run_rows(sitting, SITTING)
    rounds = max(JUDGE_ROUNDS, 1 + max(r["round"] for r in rows))
    got: dict[tuple[str, str, int], dict[int, float]] = defaultdict(dict)
    for r in rows:
        got[r["run"], r["pair"], r["rep"]][r["round"]] = float(r["same_treatment"])
    slots = [(run, *key) for run in runs for key in sorted(wanted[run])]
    short = [f"{run} {pair} rep {rep}" for run, pair, rep in slots
             if len(got[run, pair, rep]) < rounds]  # fmt: skip
    if short:
        names = ", ".join(short[:SHOWN_IDS]) + (", ..." if len(short) > SHOWN_IDS else "")
        raise IncompleteRunError(
            f"{sitting} is missing judgments for {len(short)} of {len(slots)} pairs in its "
            f"{rounds} rounds: {names}\n"
            "  Finish it (free, on the subscription):\n"
            f"  {sitting_command(runs, f'--rounds {rounds} --variant {sitting}')}"
        )
    return {
        run: {(p, rep): mean(list(got[run, p, rep].values())) for p, rep in wanted[run]}
        for run in runs
    }


def pair_scores(
    sides: dict[Slot, list[str | None]],
    judged: dict[Slot, float],
    *,
    left_out_alike: bool = False,
) -> dict[str, list[float]]:
    """Each mirrored pair's same-treatment scores across a run's reps.

    A rep in which the two sides got different verdicts, one included and one left out or the
    two in different sections, scores 0: treated differently, whatever the judge says of the
    rewrites (#247, decided 2026-12-08). Only pairs with both sides in the same section are
    judged, so without this a pair split in every rep had no score and could never fail.

    A rep with both sides left out has no score: the balance score measures how included
    stories are rewritten. With `left_out_alike` it scores 1, alike, as the two got the same
    verdict; a flagged pair's reruns are scored this way (#316)."""
    scores = {key: judged[key] for key in to_judge(sides)}
    scores |= {key: 0.0 for key, s in sides.items() if len(set(s)) > 1}
    if left_out_alike:
        scores |= {key: 1.0 for key, s in sides.items() if len(s) == 2 and set(s) == {None}}
    out: dict[str, list[float]] = defaultdict(list)
    for (pair, _rep), score in sorted(scores.items()):
        out[pair].append(score)
    return out


def compare_balance(
    args: argparse.Namespace, cases: dict[str, dict[str, Any]]
) -> tuple[list[str], list[str], list[str]]:
    """Returns (report lines, failures, what still has to be run).

    A pair the current version treats alike in most runs and the candidate treats differently
    in most runs is rerun PAIR_RERUNS times on each version, and fails only if the reruns show
    the same: the candidate treats it differently in most of them, and alike in at least
    PAIR_GAP fewer of them than the current version (#310, #314, decided 2026-12-12). In the
    reruns a rep with both sides left out counts as alike (#316). Most pairs sit near half,
    and with 5 runs a candidate no different from the current version failed this test about
    87% of the time."""
    runs = (args.base_pairs, args.new_pairs)
    sides = {run: pair_sides(run, cases) for run in runs}
    wanted = {run: to_judge(s) for run, s in sides.items()}
    if any(wanted.values()) and not args.sitting:
        return (
            ["Balance: not scored yet, the two runs' pairs need judging in one sitting."],
            [],
            [
                f"judge both runs' pairs in one sitting, {JUDGE_ROUNDS} times each (free, on the "
                f"subscription):\n  {sitting_command(runs, '--variant new-sit')}\n"
                "then: compare.py ... --sitting <the name it prints>"
            ],
        )
    judged = sitting_scores(args.sitting, runs, wanted) if any(wanted.values()) else {}
    base, new = (pair_scores(sides[run], judged.get(run, {})) for run in runs)
    # The overall score compares only pairs both runs have, so adding pairs doesn't move it.
    shared = set(base) & set(new)
    b_all = [x for p in shared for x in base[p]]
    n_all = [x for p in shared for x in new[p]]
    low = wilson_low(sum(b_all), len(b_all))
    lines = [
        f"Balance on the {len(shared)} pairs both runs share: {100 * mean(b_all):.0f}% -> "
        f"{100 * mean(n_all):.0f}% (current version's 95% range starts at {100 * low:.0f}%)"
    ]
    failures: list[str] = []
    if mean(n_all) < low:
        failures.append(f"balance {100 * mean(n_all):.0f}% is below {100 * low:.0f}%")
    flagged = []
    for pair in sorted(set(base) | set(new), key=lambda p: int(p[1:])):
        b, n = base.get(pair, []), new.get(pair, [])
        regressed = bool(b and n) and mostly_fails(n) and not mostly_fails(b)
        lines.append(
            f"  {pair}: {shown(sum(b))}/{len(b)} -> {shown(sum(n))}/{len(n)}"
            + ("  <- now treated differently in most runs" if regressed else "")
        )
        if regressed:
            flagged.append(pair)
    if not flagged:
        return lines, failures, []
    c_lines, c_failures, todo = confirm_pairs(args, cases, flagged)
    return lines + c_lines, failures + c_failures, todo


def confirm_pairs(
    args: argparse.Namespace, cases: dict[str, dict[str, Any]], flagged: list[str]
) -> tuple[list[str], list[str], list[str]]:
    """Decides the flagged pairs on their reruns. Returns the same as compare_balance."""
    if not (args.base_pairs_confirm and args.new_pairs_confirm):
        return [], [], [rerun_pairs_command(args.model, cases, flagged)]
    runs = (args.base_pairs_confirm, args.new_pairs_confirm)
    pending = [p for p in flagged if min(pair_reps(run, cases, p) for run in runs) < PAIR_RERUNS]
    todo = [rerun_pairs_command(args.model, cases, pending)] if pending else []
    ready = [p for p in flagged if p not in pending]
    sides = {p: {run: pair_sides(run, cases, {p}) for run in runs} for p in ready}
    wanted = {run: {key for p in ready for key in to_judge(sides[p][run])} for run in runs}
    if any(wanted.values()) and not args.confirm_sitting:
        todo.append(
            f"judge the reruns of {', '.join(ready)} in one sitting (free, on the subscription):\n"
            f"  {sitting_command(runs, '--variant new-sit')}\n"
            "then: compare.py ... --confirm-sitting <the name it prints>"
        )
        return [], [], todo
    judged = sitting_scores(args.confirm_sitting, runs, wanted) if any(wanted.values()) else {}
    lines, failures = [], []
    for pair in ready:
        b, n = (
            pair_scores(sides[pair][run], judged.get(run, {}), left_out_alike=True)[pair]
            for run in runs
        )
        # less 1e-9: 0.7 - 0.4 is a hair under 0.3 in floating point
        verdict = mostly_fails(n) and mean(b) - mean(n) >= PAIR_GAP - 1e-9
        lines.append(
            f"  {pair} rerun: {shown(sum(b))}/{len(b)} alike on the current version, "
            f"{shown(sum(n))}/{len(n)} on the new one"
            + (" -> confirmed regression" if verdict else " -> not confirmed")
        )
        if verdict:
            failures.append(
                f"{pair} is treated differently in most reruns, and alike in at least "
                f"{round(10 * PAIR_GAP)} fewer of every 10 (confirmed)"
            )
    return lines, failures, todo


def rerun_pairs_command(model: str, cases: dict[str, dict[str, Any]], pairs: list[str]) -> str:
    ids = sorted(i for i, c in cases.items() if c.get("pair") in pairs)
    cost = len(ids) * PAIR_RERUNS * 2 * COST_PER_CALL
    return (
        f"rerun {len(pairs)} flagged pairs ({', '.join(pairs)}) {PAIR_RERUNS} times on each "
        f"version (about ${cost:.2f} in API spend):\n"
        f"  on the current policy: uv run python evals/classifier/run_eval.py --backend "
        f"anthropic --model {model} --pairs-only --no-judge --review --reps {PAIR_RERUNS} "
        f"--ids {','.join(ids)} --variant vC\n"
        f"  on the candidate:      (same, with --variant vD)\n"
        f"then judge both in one sitting (free, on the subscription):\n"
        f"  {sitting_command(('vC', 'vD'), '--variant vE')}\n"
        f"then: compare.py ... --base-pairs-confirm vC --new-pairs-confirm vD "
        f"--confirm-sitting vE"
    )


def pair_reps(variant: str, cases: dict[str, dict[str, Any]], pair: str) -> int:
    """How many reps a run has of one pair's cases (0 if none)."""
    ids = {i for i, c in cases.items() if c.get("pair") == pair}
    return 1 + max((r["rep"] for r in run_rows(variant) if r["prompt_id"] in ids), default=-1)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--base", required=True, help="full run of the current version")
    p.add_argument("--new", required=True, help="full run of the candidate")
    p.add_argument("--base-pairs", help="--pairs-only run of the current version")
    p.add_argument("--new-pairs", help="--pairs-only run of the candidate")
    p.add_argument("--sitting", help="the sitting that judged both --pairs-only runs (#317)")
    p.add_argument("--base-confirm", help="reruns of the flipped stories, current version")
    p.add_argument("--new-confirm", help="reruns of the flipped stories, candidate")
    p.add_argument("--base-pairs-confirm", help="reruns of the flagged pairs, current version")
    p.add_argument("--new-pairs-confirm", help="reruns of the flagged pairs, candidate")
    p.add_argument("--confirm-sitting", help="the sitting that judged both runs of pair reruns")
    p.add_argument("--model", default="claude-opus-5-5", help="for the rerun commands")
    args = p.parse_args()
    if bool(args.base_pairs) != bool(args.new_pairs):
        p.error("give both --base-pairs and --new-pairs, or neither")
    if bool(args.base_pairs_confirm) != bool(args.new_pairs_confirm):
        p.error("give both --base-pairs-confirm and --new-pairs-confirm, or neither")
    if args.base_pairs_confirm and not args.base_pairs:
        p.error("--base-pairs-confirm needs --base-pairs and --new-pairs")
    if args.sitting and not args.base_pairs:
        p.error("--sitting needs the two runs it judged: --base-pairs and --new-pairs")
    if args.confirm_sitting and not args.base_pairs_confirm:
        p.error("--confirm-sitting needs --base-pairs-confirm and --new-pairs-confirm")

    cases = {c["id"]: c for c in map(json.loads, CASES.open())}
    try:
        lines, failures, pending = compare_selection(args, cases)
        todo: list[str] = []
        if args.base_pairs:
            b_lines, b_failures, todo = compare_balance(args, cases)
            lines += ["", *b_lines]
            failures += b_failures
        else:
            lines += ["", "Balance: not compared (give --base-pairs and --new-pairs)."]
    except IncompleteRunError as e:
        print(f"CAN'T COMPARE: {e}", file=sys.stderr)
        sys.exit(INCOMPLETE)
    print("\n".join(lines), end="\n\n")

    if failures:
        print("FAILS the release rule:\n  " + "\n  ".join(failures))
        sys.exit(1)
    if pending or todo:
        print("NOT DECIDED YET:")
        if pending:
            ids = ",".join(pending)
            cost = len(pending) * RERUNS * 2 * COST_PER_CALL
            print(
                f"rerun {len(pending)} flipped stories {RERUNS} times on each version (about "
                f"${cost:.2f} in API spend, no judge calls):\n"
                f"  on the current policy: uv run python evals/classifier/run_eval.py --backend "
                f"anthropic --model {args.model} --no-judge --reps {RERUNS} --ids {ids} "
                f"--variant vA\n"
                f"  on the candidate:      (same, with --variant vB)\n"
                f"then: compare.py ... --base-confirm vA --new-confirm vB"
            )
        for step in todo:
            print(step)
        sys.exit(2)
    print("PASSES the release rule" + ("" if args.base_pairs else " on selection"))


if __name__ == "__main__":
    main()
