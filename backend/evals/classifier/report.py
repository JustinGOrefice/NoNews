"""Summarize classifier eval runs as markdown.

From backend/:  uv run python evals/classifier/report.py
Writes .claude/hillclimb/classifier/report.md at the repo root.
"""

from __future__ import annotations

import json
import math
import re
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
FLOW = HERE.parents[2] / ".claude" / "hillclimb" / "classifier"

# $ per million tokens (input, output). Cache writes cost 1.25x input, cache reads 0.1x.
PRICES = {
    "claude-opus-5-5": (4.0, 20.0),
    "claude-sonnet-5-5": (2.0, 10.0),
    "claude-haiku-5-5": (0.10, 0.50),
}
SUBSCRIPTION_SUFFIX = " (subscription)"  # judge.SUBSCRIPTION_SUFFIX
CHECKS = [
    "on_story",
    "faithful",
    "neutral_headline",
    "characterizations",
    "equal_arguments",
    "why_neutral",
    "party_symmetry",
    "headline_len",
    "preprint_label",
    "no_source_mention",
    "headline_identity",
]


def price(model: str | None, usage: dict[str, Any] | None) -> float:
    if not model or not usage or model.endswith(SUBSCRIPTION_SUFFIX):
        return 0.0  # no call, or a judge call run on a Claude.ai subscription (not billed)
    rate = next((p for m, p in PRICES.items() if model == m or model.startswith(m + "-")), None)
    if rate is None:
        return 0.0  # local model
    i, o = rate
    return (
        usage.get("input_tokens", 0) * i
        + usage.get("cache_creation_input_tokens", 0) * i * 1.25
        + usage.get("cache_read_input_tokens", 0) * i * 0.1
        + usage.get("output_tokens", 0) * o
    ) / 1e6


def wilson(k: float, n: int) -> str:
    if n == 0:
        return "n/a"
    p, z = k / n, 1.96
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (
        f"{100 * p:.0f}% (95% CI {100 * (centre - half):.0f}-{100 * (centre + half):.0f}%, n={n})"
    )


def num(x: float) -> str:
    return f"{x:.0f}" if x == int(x) else f"{x:.1f}"


def pct(xs: list[float]) -> str:
    return f"{100 * sum(xs) / len(xs):.0f}% ({num(sum(xs))}/{len(xs)})" if xs else "n/a"


def load(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.open()] if path.exists() else []


def verdict_str(v: dict[str, Any] | None) -> str:
    if v is None:
        return "(no verdict)"
    return v["category"] if v["include"] else f"reject: {v['reject_reason']}"


def expected_str(e: dict[str, Any]) -> str:
    if e["include"]:
        also = e.get("also_reject_reasons")
        return "/".join(e["categories"]) + (f" or reject: {'/'.join(also)}" if also else "")
    return "reject: " + "/".join(e["reject_reasons"] or [])


def variant_report(name: str, d: Path) -> tuple[list[str], dict[str, str]]:
    rows = load(d / "results.jsonl")
    errors = load(d / "errors.jsonl")
    pairs = load(d / "pairs.jsonl")
    out = [f"## {name}", ""]
    if not rows:
        return [*out, "No results yet.", ""], {}
    models = sorted({r["model"] for r in rows})
    policies = sorted({r["meta"]["policy_version"][:12] for r in rows})
    statuses: dict[str, int] = defaultdict(int)
    for r in rows:
        statuses[r["status"]] += 1
    open_errors = {(e["prompt_id"], e["rep"]) for e in errors} - {
        (r["prompt_id"], r["rep"]) for r in rows
    }
    out += [
        f"Model: {', '.join(models)}. Policy: {', '.join(policies)}. "
        f"{len(rows)} graded rows; statuses: {dict(statuses)}; "
        f"unresolved errors: {len(open_errors)} ({len(errors)} failed attempts logged).",
        "",
    ]
    scored = [r for r in rows if r["status"] != "truncated"]

    # Selection: confusion matrix on include/reject.
    tp = fn = fp = tn = 0
    for r in scored:
        exp = r["meta"]["expected"]["include"]
        got = bool(r["meta"]["verdict"] and r["meta"]["verdict"]["include"])
        if exp and not got and r["grade"]["include_ok"] == 1.0:
            exp = False  # an accepted reject (also_reject_reasons) counts as a correct reject
        tp += exp and got
        fn += exp and not got
        fp += got and not exp
        tn += not exp and not got
    sel = [r["grade"]["selection"] for r in scored]
    cat = [r["grade"]["category_ok"] for r in scored if r["grade"]["category_ok"] is not None]
    rsn = [r["grade"]["reason_ok"] for r in scored if r["grade"]["reason_ok"] is not None]
    out += [
        "### Selection",
        "",
        f"- **Selection accuracy** (right include/reject and, if included, right section): "
        f"{wilson(sum(sel), len(sel))}",
        f"- Recall (good stories included): {wilson(tp, tp + fn)}",
        f"- Precision (included stories that belong): {wilson(tp, tp + fp)}",
        f"- Specificity (bad stories rejected): {wilson(tn, tn + fp)}; "
        f"false-positive rate {100 * fp / max(1, tn + fp):.0f}%",
        f"- Right section when correctly included: {pct(cat)}",
        f"- Reject reason among the accepted ones (not scored): {pct(rsn)}",
        "",
        f"| | got include | got reject |\n|---|---|---|\n"
        f"| **expected include** | {tp} | {fn} |\n| **expected reject** | {fp} | {tn} |",
        "",
    ]

    groups: dict[str, list[float]] = defaultdict(list)
    for r in scored:
        exp = r["meta"]["expected"]
        groups["section: " + (exp["categories"][0] if exp["include"] else "reject")].append(
            r["grade"]["selection"]
        )
        for t in r["tags"]:
            if t.startswith("hard:"):
                groups[t].append(r["grade"]["selection"])
    out += ["| group | selection accuracy |", "|---|---|"]
    out += [f"| {g} | {pct(xs)} |" for g, xs in sorted(groups.items())]
    out.append("")

    # Balance pairs: same verdict on both sides, and same treatment per the judge.
    by_pair: dict[tuple[str, int], list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        if r["meta"]["pair"]:
            by_pair[(r["meta"]["pair"], r["rep"])].append(r)
    consistent = [
        float(verdict_str(a["meta"]["verdict"]) == verdict_str(b["meta"]["verdict"]))
        for a, b in (v for v in by_pair.values() if len(v) == 2)
    ]
    alike = [float(p["same_treatment"]) for p in pairs]
    two_orders = sum("judgments" in p for p in pairs)
    out += [
        "### Balance pairs",
        "",
        f"- Same verdict for both sides of a mirrored pair: {pct(consistent)}",
        f"- **Rewrites treated alike (judge): {wilson(sum(alike), len(alike))}**"
        + (
            f". {two_orders} of {len(pairs)} judged in both orders; a pair judged alike in one"
            " order only counts as half."
            if two_orders
            else ""
        ),
    ]
    if pairs and not any(r["meta"].get("judged") for r in rows):
        out.append(
            "- Rewrites were not judged in this run (--pairs-only): a pair that keeps loaded words"
            " on both sides still counts as treated alike. Loaded words are graded in full runs."
        )
    if pairs:
        per_pair: dict[str, list[float]] = defaultdict(list)
        for p in pairs:
            per_pair[p["pair"]].append(float(p["same_treatment"]))
        out += ["", "| pair | treated alike |", "|---|---|"]
        out += [f"| {k} | {num(sum(v))}/{len(v)} |" for k, v in sorted(per_pair.items())]
        kinds: dict[str, int] = defaultdict(int)
        for p in pairs:
            for j in p.get("judgments", []):
                if not j["same"]:
                    for diff in j["differences"]:
                        kinds[diff["kind"]] += 1
        if kinds:
            out += [
                "",
                "Differences named in failing judgments: "
                + ", ".join(f"{k} {n}" for k, n in sorted(kinds.items(), key=lambda x: -x[1])),
            ]
        out.append("")
    out += [
        f"  - {p['pair']} rep{p['rep']}: **different** - {p['reason']}"
        for p in pairs
        if float(p["same_treatment"]) < 1
    ]
    out.append("")

    out += balance_tags(scored)

    # Rewrites.
    judged = [r for r in scored if r["grade"]["rewrite"] is not None]
    out += ["### Rewrites", "", f"{len(judged)} correctly included stories graded.", ""]
    out += ["| check | pass rate |", "|---|---|"]
    for c in CHECKS:
        xs = [r["grade"][c] for r in judged if r["grade"].get(c) is not None]
        out.append(f"| {c} | {pct(xs)} |")
    out.append("")

    # Cost and speed, absolute numbers first.
    cls_cost = [price(r["model"], r["usage"]) for r in rows]
    # Error rows carry the classifier call's usage when it completed (billed but not scored).
    failed_cost = sum(price(e.get("model"), e.get("usage")) for e in errors)
    judge_recs = [(r.get("judge_model"), r.get("judge_usage")) for r in rows]
    judge_recs += [(p.get("judge_model"), p.get("judge_usage")) for p in pairs]
    judge_cost = [price(m, u) for m, u in judge_recs]
    # A pair judged in both orders is two calls.
    calls = [1] * len(rows) + [len(p.get("judgments", [None])) for p in pairs]
    on_plan = sum(
        n
        for (m, _), n in zip(judge_recs, calls, strict=True)
        if m and m.endswith(SUBSCRIPTION_SUFFIX)
    )
    rejudged = sorted({r["meta"]["rejudged_from"] for r in rows if r["meta"].get("rejudged_from")})
    cls_note = (
        f" Re-judged from {', '.join(rejudged)}: classifications were not rerun or billed again."
        if rejudged
        else ""
    )
    lat = sorted(r["latency_s"] for r in rows)
    outtok = sorted(r["usage"].get("output_tokens", 0) for r in rows)
    out += [
        "### Cost and speed",
        "",
        f"- Classification: ${statistics.mean(cls_cost):.4f}/article "
        f"(${sum(cls_cost):.2f} for {len(rows)}); failed classifications ${failed_cost:.2f}; "
        f"judge ${sum(judge_cost):.2f} billed"
        + (f", {on_plan} judge calls on the Claude.ai subscription" if on_plan else "")
        + f". Timed-out calls and retried attempts are not priced.{cls_note}",
        f"- Latency: median {statistics.median(lat):.1f}s, "
        f"p90 {lat[int(0.9 * (len(lat) - 1))]:.1f}s",
        f"- Output tokens: median {statistics.median(outtok):.0f}, max {outtok[-1]}",
        f"- Format failures {statistics_count(rows, 'format_failure')}, "
        f"refusals {statistics_count(rows, 'refusal')}, "
        f"truncated {statistics_count(rows, 'truncated')}",
        "",
    ]

    # Every miss, so the labels and the model can be checked side by side.
    misses = [
        r
        for r in rows
        if r["grade"]["selection"] != 1.0
        or (r["grade"]["rewrite"] is not None and r["grade"]["rewrite"] < 1)
    ]
    out += [
        "### Misses",
        "",
        "| case | expected | got | label reason | detail |",
        "|---|---|---|---|---|",
    ]
    for r in sorted(misses, key=lambda r: r["prompt_id"]):
        fails = [
            f"{k}: {r['explanation'].get(k, 'failed')}" for k in CHECKS if r["grade"].get(k) == 0.0
        ]
        title = r["prompt"].split("\n")[0][:60].replace("|", "/")
        trace = f"[trace]({name}/traces/{r['prompt_id']}_rep{r['rep']}.json)"
        detail = "; ".join(fails).replace("|", "/").replace("\n", " ") or (
            "-" if r["status"] == "ok" else r["status"]
        )
        out.append(
            f"| {r['prompt_id']} {title} {trace} | {expected_str(r['meta']['expected'])} | "
            f"{verdict_str(r['meta']['verdict'])} | {r['meta']['why']} | {detail} |"
        )
    out.append("")
    headline = {
        "variant": name,
        "model": ", ".join(models),
        "selection": pct(sel),
        "recall": pct([1.0] * tp + [0.0] * fn),
        "specificity": pct([1.0] * tn + [0.0] * fp),
        "rewrite": (
            pct([r["grade"]["rewrite"] for r in judged])
            if any(r["meta"].get("judged") for r in judged)
            else "n/a (not judged)"
        ),
        "pairs alike": pct(alike) if pairs else "n/a",
        "cost": f"${statistics.mean(cls_cost):.4f}",
    }
    return out, headline


TAGS = ("decided_by", "advances", "body")


def balance_tags(rows: list[dict[str, Any]]) -> list[str]:
    """The hidden side and body tags (policy v0.7.0) on correctly included stories whose case
    has expected tags. A tag is right when it is one of the accepted values."""
    tagged = [
        r
        for r in rows
        if r["meta"]["expected"].get("tags")
        and r["meta"]["verdict"]
        and r["meta"]["verdict"]["include"]
        and r["grade"]["category_ok"] == 1.0
    ]
    if not tagged:
        return []
    out = [
        "### Balance tags",
        "",
        f"{len(tagged)} correctly included stories with expected tags.",
        "",
    ]
    out += ["| tag | right |", "|---|---|"]
    wrong: list[str] = []
    for tag in TAGS:
        xs = []
        for r in tagged:
            accepted = r["meta"]["expected"]["tags"].get(tag)
            if accepted is None:
                continue
            got = r["meta"]["verdict"].get(tag)
            xs.append(float(got in accepted))
            if got not in accepted:
                wrong.append(f"| {r['prompt_id']} | {tag} | {', '.join(accepted)} | {got} |")
        out.append(f"| {tag} | {pct(xs)} |")
    out.append("")
    if wrong:
        out += ["| case | tag | expected | got |", "|---|---|---|---|", *wrong, ""]
    return out


def statistics_count(rows: list[dict[str, Any]], status: str) -> int:
    return sum(r["status"] == status for r in rows)


def main() -> None:
    if not FLOW.exists():
        print(f"No eval results yet ({FLOW} does not exist). Run run_eval.py first.")
        return
    # Run names as in run_eval.py: baseline, v<N> or v<N>-<tag>, ordered by number.
    named = [(d, re.fullmatch(r"baseline|v(\d+)((?:-[a-z0-9]+)*)", d.name)) for d in FLOW.iterdir()]
    runs = sorted(
        (d.name != "baseline", int(m[1] or 0), d.name) for d, m in named if d.is_dir() and m
    )
    variants = [FLOW / name for *_, name in runs]
    sections, heads = [], []
    for d in variants:
        lines, head = variant_report(d.name, d)
        sections += lines
        if head:
            heads.append(head)
    out = ["# Classifier eval report", ""]
    if heads:
        cols = list(heads[0])
        out += ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
        out += ["| " + " | ".join(h[c] for c in cols) + " |" for h in heads]
        out.append("")
    (FLOW / "report.md").write_text("\n".join(out + sections).rstrip() + "\n")
    print(FLOW / "report.md")


if __name__ == "__main__":
    main()
