"""Noise floor for the balance judge: judge two runs of the SAME story as if they were a pair.

From backend/:
    uv run python ../.claude/hillclimb/classifier/reviewer-proto/noise.py --runs v32:s014,... --out f
"""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path.cwd() / "evals" / "classifier"))
import judge  # noqa: E402
from run_eval import CASES, FLOW, load_rows  # noqa: E402


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--runs", required=True, help="variant:id,id;variant:id,...")
    p.add_argument("--reps", default="0,1")
    p.add_argument("--out", required=True)
    args = p.parse_args()
    cases = {c["id"]: c for c in map(json.loads, CASES.open())}
    r1, r2 = map(int, args.reps.split(","))
    jobs = []
    for spec in args.runs.split(";"):
        variant, ids = spec.split(":")
        rows = {(r["prompt_id"], r["rep"]): r for r in load_rows(FLOW / variant / "results.jsonl")}
        for i in ids.split(","):
            va, vb = rows[(i, r1)]["meta"]["verdict"], rows[(i, r2)]["meta"]["verdict"]
            if va["include"] and vb["include"]:
                jobs.append((variant, i, va, vb))
    client = judge.SubscriptionJudge()

    def one(job: tuple[str, str, dict[str, Any], dict[str, Any]]) -> dict[str, Any]:
        variant, i, va, vb = job
        c = cases[i]
        s1, w1, d1, _ = judge.judge_pair(client, (c, c), (va, vb))
        s2, w2, d2, _ = judge.judge_pair(client, (c, c), (vb, va))
        return {
            "variant": variant, "id": i, "same": (s1 + s2) / 2,
            "judgments": [
                {"order": "ab", "same": s1, "reason": w1, "differences": d1},
                {"order": "ba", "same": s2, "reason": w2, "differences": d2},
            ],
        }  # fmt: skip

    with ThreadPoolExecutor(max_workers=4) as pool, open(args.out, "w") as out:
        for res in pool.map(one, jobs):
            out.write(json.dumps(res, ensure_ascii=False) + "\n")
            out.flush()
            print(res["id"], res["same"])


if __name__ == "__main__":
    main()
