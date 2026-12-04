"""Reviewer prototype: review stored pair rewrites, then re-judge the pairs. Subscription only.

From backend/:
    uv run python /path/to/proto.py --base v20 --pairs s016,s018,s026,s028 --reps 0,1 --out out.jsonl  (base: a --pairs-only run)
"""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(Path.cwd() / "evals" / "classifier"))
import judge  # noqa: E402
from run_eval import CASES, FLOW, load_rows  # noqa: E402

REVIEW_SYSTEM = (HERE / "review_policy.md").read_text()
FIELDS = ("neutral_headline", "summary", "why_it_matters")
SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "problems": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "standard": {"type": "integer"},
                    "quote": {"type": "string"},
                    "fix": {"type": "string"},
                },
                "required": ["standard", "quote", "fix"],
                "additionalProperties": False,
            },
        },
        **{f: {"type": "string"} for f in FIELDS},
    },
    "required": ["problems", *FIELDS],
    "additionalProperties": False,
}


def review(client: judge.SubscriptionJudge, case: dict[str, Any], v: dict[str, Any]) -> dict[str, Any]:
    payload = {"source": judge._source_block(case), "rewrite": {f: v[f] for f in FIELDS}}
    parsed, rec = client.call(REVIEW_SYSTEM, json.dumps(payload, ensure_ascii=False, indent=2), SCHEMA)
    new = dict(v)
    if parsed["problems"]:
        for f in FIELDS:
            if parsed[f].strip():
                new[f] = parsed[f].strip()
    return {"problems": parsed["problems"], "verdict": new, "usage": rec["usage"]}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--base", required=True)
    p.add_argument("--pairs", required=True, help="first case id of each pair")
    p.add_argument("--reps", default="0,1")
    p.add_argument("--out", required=True)
    args = p.parse_args()
    cases = {c["id"]: c for c in map(json.loads, CASES.open())}
    rows = {(r["prompt_id"], r["rep"]): r for r in load_rows(FLOW / args.base / "results.jsonl")}
    old = {(r["pair"], r["rep"]): r for r in load_rows(FLOW / args.base / "pairs.jsonl")}
    client = judge.SubscriptionJudge()

    jobs = []
    for a in args.pairs.split(","):
        b = cases[a]["pair"]["with"] if isinstance(cases[a].get("pair"), dict) else None
        b = b or next(i for i, c in cases.items() if i != a and c.get("pair") == cases[a].get("pair"))
        for rep in map(int, args.reps.split(",")):
            jobs.append((a, b, rep))

    def one(job: tuple[str, str, int]) -> dict[str, Any]:
        a, b, rep = job
        va, vb = (rows[(i, rep)]["meta"]["verdict"] for i in (a, b))
        ra, rb = review(client, cases[a], va), review(client, cases[b], vb)
        cs, vs = (cases[a], cases[b]), (ra["verdict"], rb["verdict"])
        same_ab, why_ab, d_ab, _ = judge.judge_pair(client, cs, vs)
        same_ba, why_ba, d_ba, _ = judge.judge_pair(client, cs[::-1], vs[::-1])
        pair = cases[a].get("pair")
        prior = next((r for (pp, rr), r in old.items() if rr == rep and a in r["ids"]), None)
        return {
            "ids": [a, b], "rep": rep, "pair": pair,
            "before": prior["same_treatment"] if prior else None,
            "after": (same_ab + same_ba) / 2,
            "reviews": {a: ra, b: rb},
            "judgments": [
                {"order": "ab", "same": same_ab, "reason": why_ab, "differences": d_ab},
                {"order": "ba", "same": same_ba, "reason": why_ba, "differences": d_ba},
            ],
        }  # fmt: skip

    with ThreadPoolExecutor(max_workers=4) as pool, open(args.out, "w") as out:
        for res in pool.map(one, jobs):
            out.write(json.dumps(res, ensure_ascii=False) + "\n")
            out.flush()
            print(res["ids"], res["rep"], "before", res["before"], "after", res["after"],
                  "problems", [len(res["reviews"][i]["problems"]) for i in res["ids"]])  # fmt: skip


if __name__ == "__main__":
    main()
