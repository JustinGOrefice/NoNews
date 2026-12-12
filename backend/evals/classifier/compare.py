"""Apply the release rule to two eval runs.

From backend/:
    uv run python evals/classifier/compare.py --base v22 --new v21
    uv run python evals/classifier/compare.py --base v22 --new v21 \\
        --base-pairs v19 --new-pairs v20 --base-confirm v30 --new-confirm v31 \\
        --base-pairs-confirm v32 --new-pairs-confirm v33

The release rule (wiki: Philosophy 2.6, Classifier Eval):

- Selection, overall and per section. A change that scores lower overall, or drops more than
  5 points on a section, isn't failed straight away: sections are small, so one story moves
  them a lot. The stories that flipped are rerun 5 times on each version (--base-confirm,
  --new-confirm). It fails only if a story fails in most reruns on the new version and not
  on the current one.
- Balance, from --pairs-only runs. It fails if the balance score falls below the current
  version's 95% range. A pair that the current version treats alike in most runs and the
  candidate treats differently in most runs isn't failed straight away: most pairs sit near
  half, so 5 runs flip one by chance. It is rerun 10 times on each version (--base-pairs-confirm,
  --new-pairs-confirm), and fails only if the candidate treats it differently in most reruns
  and alike in at least 3 fewer of every 10 than the current version (#310, #314).

Selection is regraded from the current labels in cases.jsonl, so a relabelled case counts the
same way in old and new runs. Cases whose text changed since a run are left out.

Both runs must be finished (#172): a run name with no results, or a run without every case in
cases.jsonl in each of its reps, stops the comparison rather than being compared on the cases
it has. So does a --pairs-only run without every mirrored pair.

Exit code: 0 passes, 1 fails, 2 needs the confirmation reruns, 3 a run is missing or unfinished.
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
from run_eval import CASES, FLOW, grade_selection, load_rows  # noqa: E402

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
    return sum(1 - s for s in scores) > len(scores) / 2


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


def pair_scores(
    variant: str,
    cases: dict[str, dict[str, Any]],
    only: set[str] | None = None,
    *,
    left_out_alike: bool = False,
) -> dict[str, list[float]]:
    """Each mirrored pair's same-treatment scores across reps, after checking the run has every
    paired case in each rep, and a judgment for each pair whose two stories it included alike.
    With `only`, the run is the reruns of those pairs (#310): only their cases must be there.

    A rep in which the two sides got different verdicts, one included and one left out or the
    two in different sections, scores 0: treated differently, whatever the judge says of the
    rewrites (#247, decided 2026-12-08). run_eval judges only pairs with both sides included,
    so without this a pair split in every rep had no score and could never fail.

    A rep with both sides left out has no score: the balance score measures how included
    stories are rewritten. With `left_out_alike` it scores 1, alike, as the two got the same
    verdict; a flagged pair's reruns are scored this way (#316)."""
    paired = [i for i, c in cases.items() if c.get("pair") and (only is None or c["pair"] in only)]
    rows = [r for r in run_rows(variant) if r["prompt_id"] in paired]
    if not rows:
        raise _missing(variant, "paired cases", paired, len(paired))
    check_finished(variant, rows, paired)
    # No pairs.jsonl is right when no pair had both stories included: run_pairs writes it
    # only with a judgment. A missing run was caught above, on its results.
    wanted = {cases[i]["pair"] for i in paired}
    judged = [p for p in load_rows(FLOW / variant / "pairs.jsonl") if p["pair"] in wanted]
    sides: dict[tuple[str, int], list[str | None]] = defaultdict(list)
    for r in rows:
        c = cases.get(r["prompt_id"])
        if c and c.get("pair"):
            sides[c["pair"], r["rep"]].append(_side(r["meta"]["verdict"]))
    split = {key for key, s in sides.items() if len(set(s)) > 1}
    alike = {
        key for key, s in sides.items() if len(s) == 2 and s[0] is not None and key not in split
    }
    short = sorted(alike - {(p["pair"], p["rep"]) for p in judged})
    if short:
        missing = [f"{pair} rep {rep}" for pair, rep in short]
        raise _missing(variant, "pair judgments", missing, len(alike))
    scores = {(p["pair"], p["rep"]): float(p["same_treatment"]) for p in judged}
    scores |= dict.fromkeys(split, 0.0)
    if left_out_alike:
        scores |= {key: 1.0 for key, s in sides.items() if len(s) == 2 and set(s) == {None}}
    out: dict[str, list[float]] = defaultdict(list)
    for (pair, _rep), score in sorted(scores.items()):
        out[pair].append(score)
    return out


def compare_balance(
    args: argparse.Namespace, cases: dict[str, dict[str, Any]]
) -> tuple[list[str], list[str], list[str]]:
    """Returns (report lines, failures, pairs that need confirmation reruns).

    A pair the current version treats alike in most runs and the candidate treats differently
    in most runs is rerun PAIR_RERUNS times on each version, and fails only if the reruns show
    the same: the candidate treats it differently in most of them, and alike in at least
    PAIR_GAP fewer of them than the current version (#310, #314, decided 2026-12-12). In the
    reruns a rep with both sides left out counts as alike (#316). Most pairs sit near half,
    and with 5 runs a candidate no different from the current version failed this test about
    87% of the time."""
    base, new = pair_scores(args.base_pairs, cases), pair_scores(args.new_pairs, cases)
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
            f"  {pair}: {sum(b):g}/{len(b)} -> {sum(n):g}/{len(n)}"
            + ("  <- now treated differently in most runs" if regressed else "")
        )
        if regressed:
            flagged.append(pair)
    if not flagged:
        return lines, failures, []
    if not (args.base_pairs_confirm and args.new_pairs_confirm):
        return lines, failures, flagged
    pending = []
    for pair in flagged:
        reps = [
            pair_reps(variant, cases, pair)
            for variant in (args.base_pairs_confirm, args.new_pairs_confirm)
        ]
        if min(reps) < PAIR_RERUNS:
            pending.append(pair)
            continue
        b, n = (
            pair_scores(variant, cases, {pair}, left_out_alike=True)[pair]
            for variant in (args.base_pairs_confirm, args.new_pairs_confirm)
        )
        # less 1e-9: 0.7 - 0.4 is a hair under 0.3 in floating point
        verdict = mostly_fails(n) and mean(b) - mean(n) >= PAIR_GAP - 1e-9
        lines.append(
            f"  {pair} rerun: {sum(b):g}/{len(b)} alike on the current version, "
            f"{sum(n):g}/{len(n)} on the new one"
            + (" -> confirmed regression" if verdict else " -> not confirmed")
        )
        if verdict:
            failures.append(
                f"{pair} is treated differently in most reruns, and alike in at least "
                f"{round(10 * PAIR_GAP)} fewer of every 10 (confirmed)"
            )
    return lines, failures, pending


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
    p.add_argument("--base-confirm", help="reruns of the flipped stories, current version")
    p.add_argument("--new-confirm", help="reruns of the flipped stories, candidate")
    p.add_argument("--base-pairs-confirm", help="reruns of the flagged pairs, current version")
    p.add_argument("--new-pairs-confirm", help="reruns of the flagged pairs, candidate")
    p.add_argument("--model", default="claude-opus-5-5", help="for the rerun commands")
    args = p.parse_args()
    if bool(args.base_pairs) != bool(args.new_pairs):
        p.error("give both --base-pairs and --new-pairs, or neither")
    if bool(args.base_pairs_confirm) != bool(args.new_pairs_confirm):
        p.error("give both --base-pairs-confirm and --new-pairs-confirm, or neither")
    if args.base_pairs_confirm and not args.base_pairs:
        p.error("--base-pairs-confirm needs --base-pairs and --new-pairs")

    cases = {c["id"]: c for c in map(json.loads, CASES.open())}
    try:
        lines, failures, pending = compare_selection(args, cases)
        pending_pairs: list[str] = []
        if args.base_pairs:
            b_lines, b_failures, pending_pairs = compare_balance(args, cases)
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
    if pending or pending_pairs:
        print("NEEDS CONFIRMATION:")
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
        if pending_pairs:
            pair_ids = sorted(i for i, c in cases.items() if c.get("pair") in pending_pairs)
            cost = len(pair_ids) * PAIR_RERUNS * 2 * COST_PER_CALL
            print(
                f"rerun {len(pending_pairs)} flagged pairs ({', '.join(pending_pairs)}) "
                f"{PAIR_RERUNS} times on each version (about ${cost:.2f} in API spend; the pair "
                f"judge runs on the subscription):\n"
                f"  on the current policy: uv run python evals/classifier/run_eval.py --backend "
                f"anthropic --model {args.model} --pairs-only --review --reps {PAIR_RERUNS} "
                f"--ids {','.join(pair_ids)} --variant vC\n"
                f"  on the candidate:      (same, with --variant vD)\n"
                f"then: compare.py ... --base-pairs-confirm vC --new-pairs-confirm vD"
            )
        sys.exit(2)
    print("PASSES the release rule" + ("" if args.base_pairs else " on selection"))


if __name__ == "__main__":
    main()
