"""Replay the current slant reviewer (src/nonews/review_policy.md) on a run's stored
classifications, without re-classifying. Writes a new variant for --rejudge. API-billed.

From backend/:
    uv run python ../.claude/hillclimb/classifier/reviewer-proto/replay.py --src v36 --dst v38
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import anthropic

sys.path.insert(0, str(Path.cwd() / "evals" / "classifier"))
from run_eval import CASES, FLOW, article_for, load_rows  # noqa: E402

from nonews import classify  # noqa: E402
from nonews.classify import Classifier, Verdict, _normalize  # noqa: E402
from nonews.sources import SOURCES_BY_ID  # noqa: E402

# Opus 5.5 per MTok; these are normal calls, not batched.
PRICE = {"input_tokens": 4, "cache_creation_input_tokens": 5, "cache_read_input_tokens": 0.2,
         "output_tokens": 20}  # fmt: skip


def problems_only(text: str | None) -> str | None:
    """The reviewer's problems. Its corrected fields are already in meta.verdict."""
    try:
        return json.dumps({"problems": json.loads(text or "")["problems"]}, ensure_ascii=False)
    except (ValueError, KeyError, TypeError):
        return text


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--src", required=True)
    p.add_argument("--dst", required=True)
    p.add_argument("--ids", help="comma-separated case ids (pilot)")
    p.add_argument("--prompt", help="review policy file to use instead of src/nonews/review_policy.md")
    args = p.parse_args()
    if args.prompt:
        text = Path(args.prompt).read_text()
        classify.REVIEW_PROMPT = re.sub(r"<!--.*?-->\s*", "", text, flags=re.DOTALL)  # as _prompt()
    src, dst = FLOW / args.src, FLOW / args.dst
    (dst / "traces").mkdir(parents=True, exist_ok=True)
    out_file = dst / "results.jsonl"
    done = {(r["prompt_id"], r["rep"]) for r in load_rows(out_file)}
    cases = {c["id"]: c for c in map(json.loads, CASES.open())}
    clf = Classifier(client=anthropic.Anthropic(max_retries=2), review=True)
    wanted = set(args.ids.split(",")) if args.ids else None
    rows = [
        r
        for r in load_rows(src / "results.jsonl")
        if (r["prompt_id"], r["rep"]) not in done and (wanted is None or r["prompt_id"] in wanted)
    ]

    def one(row: dict[str, Any]) -> tuple[dict[str, Any], float]:
        cid, rep = row["prompt_id"], row["rep"]
        trace_path = src / "traces" / f"{cid}_rep{rep}.json"
        shutil.copy(trace_path, dst / "traces" / trace_path.name)
        pre = _normalize(Verdict.model_validate_json(json.loads(trace_path.read_text())[2]["content"]))
        # usage is this replay's own spend (none for a rejected story), not the source run's.
        row = {**row, "usage": {k: 0 for k in row["usage"]}}
        row["meta"] = {**row["meta"], "replayed_from": args.src}
        if not pre.include:
            return row, 0.0
        case = cases[cid]
        article, source = article_for(case), SOURCES_BY_ID[case["source_id"]]
        msg = clf.client.beta.messages.create(**clf._review_params(article, source, pre))
        verdict = clf._apply_review(article, pre, msg)
        text = next((b.text for b in msg.content if b.type == "text"), None)
        usage = {k: getattr(msg.usage, k) or 0 for k in PRICE}
        row["meta"].update(
            verdict=verdict.model_dump(),
            review_output=problems_only(text),
            pre_review_verdict=pre.model_dump(),
        )
        row["usage"] = usage
        return row, sum(usage[k] * PRICE[k] for k in PRICE) / 1e6

    total = 0.0
    with ThreadPoolExecutor(max_workers=4) as pool, out_file.open("a") as out:
        for i, (row, cost) in enumerate(pool.map(one, rows), 1):
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
            out.flush()
            total += cost
            print(f"[{i}/{len(rows)}] {row['prompt_id']} ${total:.3f}", flush=True)
    print(f"done: ${total:.3f}")


if __name__ == "__main__":
    main()
