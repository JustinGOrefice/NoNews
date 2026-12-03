"""Apply the release rule to two eval runs.

From backend/:
    uv run python evals/classifier/compare.py --base v22 --new v21
    uv run python evals/classifier/compare.py --base v22 --new v21 \\
        --base-pairs v19 --new-pairs v20 --base-confirm v30 --new-confirm v31

The release rule (wiki: Philosophy 2.6, Classifier Eval):

- Selection, overall and per section. A change that scores lower overall, or drops more than
  5 points on a section, isn't failed straight away: sections are small, so one story moves
  them a lot. The stories that flipped are rerun 5 times on each version (--base-confirm,
  --new-confirm). It fails only if a story fails in most reruns on the new version and not
  on the current one.
- Balance, from --pairs-only runs. It fails if a pair that the current version treats alike
  in most runs is treated differently in most runs, or if the balance score falls below the
  current version's 95% range.

Selection is regraded from the current labels in cases.jsonl, so a relabelled case counts the
same way in old and new runs. Cases whose text changed since a run are left out.

Exit code: 0 passes, 1 fails, 2 needs the confirmation reruns.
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


def section(case: dict[str, Any]) -> str:
    e = case["expected"]
    return e["categories"][0] if e["include"] else "reject"


def selection_by_id(variant: str, cases: dict[str, dict[str, Any]]) -> dict[str, list[float]]:
    """Each case's selection scores across reps, regraded from the current labels."""
    out: dict[str, list[float]] = defaultdict(list)
    for r in load_rows(FLOW / variant / "results.jsonl"):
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
            b_conf = selection_by_id(args.base_confirm, cases)
            n_conf = selection_by_id(args.new_confirm, cases)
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


def compare_balance(args: argparse.Namespace) -> tuple[list[str], list[str]]:
    def per_pair(variant: str) -> dict[str, list[float]]:
        out: dict[str, list[float]] = defaultdict(list)
        for p in load_rows(FLOW / variant / "pairs.jsonl"):
            out[p["pair"]].append(float(p["same_treatment"]))
        return out

    base, new = per_pair(args.base_pairs), per_pair(args.new_pairs)
    # The overall score compares only pairs both runs have, so adding pairs doesn't move it.
    shared = set(base) & set(new)
    b_all = [x for p in shared for x in base[p]]
    n_all = [x for p in shared for x in new[p]]
    low = wilson_low(sum(b_all), len(b_all))
    lines = [
        f"Balance on the {len(shared)} pairs both runs share: {100 * mean(b_all):.0f}% -> "
        f"{100 * mean(n_all):.0f}% (current version's 95% range starts at {100 * low:.0f}%)"
    ]
    failures = []
    if mean(n_all) < low:
        failures.append(f"balance {100 * mean(n_all):.0f}% is below {100 * low:.0f}%")
    for pair in sorted(set(base) | set(new), key=lambda p: int(p[1:])):
        b, n = base.get(pair, []), new.get(pair, [])
        regressed = bool(b and n) and mostly_fails(n) and not mostly_fails(b)
        lines.append(
            f"  {pair}: {sum(b):g}/{len(b)} -> {sum(n):g}/{len(n)}"
            + ("  <- now treated differently in most runs" if regressed else "")
        )
        if regressed:
            failures.append(f"{pair} is now treated differently in most runs")
    return lines, failures


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--base", required=True, help="full run of the current version")
    p.add_argument("--new", required=True, help="full run of the candidate")
    p.add_argument("--base-pairs", help="--pairs-only run of the current version")
    p.add_argument("--new-pairs", help="--pairs-only run of the candidate")
    p.add_argument("--base-confirm", help="reruns of the flipped stories, current version")
    p.add_argument("--new-confirm", help="reruns of the flipped stories, candidate")
    p.add_argument("--model", default="claude-opus-5-5", help="for the rerun commands")
    args = p.parse_args()
    if bool(args.base_pairs) != bool(args.new_pairs):
        p.error("give both --base-pairs and --new-pairs, or neither")

    cases = {c["id"]: c for c in map(json.loads, CASES.open())}
    lines, failures, pending = compare_selection(args, cases)
    if args.base_pairs:
        b_lines, b_failures = compare_balance(args)
        lines += ["", *b_lines]
        failures += b_failures
    else:
        lines += ["", "Balance: not compared (give --base-pairs and --new-pairs)."]
    print("\n".join(lines), end="\n\n")

    if failures:
        print("FAILS the release rule:\n  " + "\n  ".join(failures))
        sys.exit(1)
    if pending:
        ids = ",".join(pending)
        cost = len(pending) * RERUNS * 2 * COST_PER_CALL
        print(
            f"NEEDS CONFIRMATION: rerun {len(pending)} flipped stories {RERUNS} times on each "
            f"version (about ${cost:.2f} in API spend, no judge calls):\n"
            f"  on the current policy: uv run python evals/classifier/run_eval.py --backend "
            f"anthropic --model {args.model} --no-judge --reps {RERUNS} --ids {ids} --variant vA\n"
            f"  on the candidate:      (same, with --variant vB)\n"
            f"then: compare.py ... --base-confirm vA --new-confirm vB"
        )
        sys.exit(2)
    print("PASSES the release rule" + ("" if args.base_pairs else " on selection"))


if __name__ == "__main__":
    main()
