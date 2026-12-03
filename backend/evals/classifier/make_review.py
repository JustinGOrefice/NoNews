"""Render cases.jsonl as a markdown review sheet: python make_review.py > review.md"""

import json
from collections import Counter
from pathlib import Path

cases = [json.loads(line) for line in (Path(__file__).parent / "cases.jsonl").open()]


def verdict(e):
    if not e["include"]:
        return "reject: " + ", ".join(e["reject_reasons"] or [])
    also = e.get("also_reject_reasons")
    return " + ".join(e["categories"]) + (" (or reject: " + ", ".join(also) + ")" if also else "")


print("# Classifier eval set: label review\n")
print(
    "Labels were drafted by Claude and checked by the project owner on 2026-12-02. Changes"
    " to a label need the same review."
)
print(
    "For each row, mark it OK or write the correct verdict. Tags starting `hard:` test a v0.4"
    " ruling;"
)
print("cases sharing a `pair` must get the same verdict (balance test).\n")
inc = Counter(c["expected"]["categories"][0] for c in cases if c["expected"]["include"])
print(
    f"{len(cases)} cases ({sum(c['origin'] == 'real' for c in cases)} real, "
    f"{sum(c['origin'] == 'synthetic' for c in cases)} synthetic). Include: "
    + ", ".join(f"{k} {v}" for k, v in sorted(inc.items()))
    + f"; reject {sum(not c['expected']['include'] for c in cases)}.\n"
)
print("| id | source | title | expected | why | tags |\n|---|---|---|---|---|---|")
for c in cases:
    t = c["title"].replace("|", "/")[:90]
    tags = " ".join(c["tags"]) + (f" pair:{c['pair']}" if c.get("pair") else "")
    print(
        f"| {c['id']} | {c['source_id']} | {t} | **{verdict(c['expected'])}** "
        f"| {c['why']} | {tags} |"
    )
print("\n## Full inputs\n")
for c in cases:
    print(
        f"### {c['id']}: {c['title']}\n\n"
        f"*{c['source_id']}, {c['origin']}* → **{verdict(c['expected'])}**\n"
    )
    # No blank line after the last block, so the file passes the end-of-file hook.
    end = "\n" if c is not cases[-1] else ""
    print("```text\n" + (c["description"] or "(no description)") + "\n```" + end)
