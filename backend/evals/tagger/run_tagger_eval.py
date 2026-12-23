"""Eval for the hidden balance tagger (src/nonews/tagger.py).

Sides: the Decisions and Good News cases in evals/classifier/cases.jsonl with owner-approved
`expected.tags` (decided_by, advances and, for Decisions, body; each a list of accepted values),
plus the tagger's own cases in evals/tagger/cases.jsonl, in the same format: stories that test
only the tags, such as election results (issue #219), which the classifier's set doesn't label.
Topics: optional (--topics), every case, compared with a classifier run's topics on the cases it
published, to check the tagger's topics agree with the classifier's habits.

From backend/:
  uv run python evals/tagger/run_tagger_eval.py --model claude-haiku-5-5 --variant t1-haiku
  uv run python evals/tagger/run_tagger_eval.py --model claude-opus-5-5 --variant t1-opus --via api

--via subscription (default) runs `claude -p` on a Claude.ai subscription: no API billing.
--via api bills the API: give a cost estimate and get a yes first. A rerun of the same variant
resumes it. Writes .claude/hillclimb/tagger/<variant>/ at the repo root.
"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
import hashlib
import json
import os
import shutil
import subprocess
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, cast

import anthropic

from nonews.classify import Effort
from nonews.fetch import RawArticle
from nonews.sources import ALL_SOURCES_BY_ID as SOURCES_BY_ID  # paused and retired too
from nonews.tagger import (
    FORMAT_PROMPT,
    TAG_PROMPT,
    FormatAnswer,
    Section,
    Tagger,
    Tags,
    build_tag_message,
    format_schema,
    normalize,
    tag_schema,
)

HERE = Path(__file__).resolve().parent
CASE_FILES = (HERE.parent / "classifier" / "cases.jsonl", HERE / "cases.jsonl")
FLOW = Path(os.environ.get("NONEWS_EVAL_DIR", HERE.parents[2] / ".claude" / "hillclimb")) / "tagger"
FIELDS = ("decided_by", "advances", "body")
PROMPT_SHA = hashlib.sha256(TAG_PROMPT.encode()).hexdigest()[:12]
FORMAT_SHA = hashlib.sha256(FORMAT_PROMPT.encode()).hexdigest()[:12]


CALL_TIMEOUT_S = 300


def load_cases(files: tuple[Path, ...] = CASE_FILES) -> list[dict[str, Any]]:
    cases = [
        json.loads(line) for path in files for line in path.read_text().splitlines() if line.strip()
    ]
    repeated = sorted(i for i, n in Counter(c["id"] for c in cases).items() if n > 1)
    if repeated:
        raise SystemExit(f"case ids in more than one place: {', '.join(repeated)}")
    return cases


def section_of(case: dict[str, Any]) -> Section:
    exp = case["expected"]
    if not exp["include"]:
        return "rejected"
    return cast("Section", exp["categories"][0])


def article_of(case: dict[str, Any]) -> RawArticle:
    return RawArticle(
        id=case["id"],
        source_id=case["source_id"],
        url=f"https://example.org/{case['id']}",
        title=case["title"],
        description=case["description"],
        published_at=datetime.fromisoformat(case["published"]),
    )


class Subscription:
    """`claude -p` on a Claude.ai subscription, with API keys stripped so it can't bill."""

    def __init__(self, model: str, effort: Effort) -> None:
        self.model = model
        self.effort = effort
        self.cli = _find_claude_cli()
        self.env = {
            k: v
            for k, v in os.environ.items()
            if k not in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL")
        }
        status = json.loads(self._run([self.cli, "auth", "status"]))
        if status.get("authMethod") != "claude.ai" or not status.get("subscriptionType"):
            raise RuntimeError("Claude Code is not signed in with a Claude.ai subscription")

    def _run(self, cmd: list[str], stdin: str | None = None) -> str:
        done = subprocess.run(  # noqa: S603 - fixed argv, no shell
            cmd,
            check=False,
            input=stdin,
            capture_output=True,
            text=True,
            env=self.env,
            timeout=CALL_TIMEOUT_S,
        )
        if done.returncode != 0 and not done.stdout:
            raise RuntimeError(f"claude exited {done.returncode}: {done.stderr.strip()[:300]}")
        return done.stdout

    def tag(self, article: RawArticle, section: Section) -> tuple[Tags, dict[str, Any]]:
        parsed, usage = self._ask(TAG_PROMPT, tag_schema(), article, section)
        return normalize(Tags.model_validate(parsed), section), usage

    def format(self, article: RawArticle, section: Section) -> tuple[str, dict[str, Any]]:
        parsed, usage = self._ask(FORMAT_PROMPT, format_schema(), article, section)
        return FormatAnswer.model_validate(parsed).format, usage

    def _ask(
        self, system: str, schema: dict[str, Any], article: RawArticle, section: Section
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        source = SOURCES_BY_ID[article.source_id]
        cmd = [
            self.cli,
            "-p",
            "--model", self.model,
            "--effort", self.effort,
            "--system-prompt", system,
            "--json-schema", json.dumps(schema),
            "--output-format", "json",
            "--tools", "",
            "--setting-sources", "",
            "--strict-mcp-config",
            "--no-session-persistence",
        ]  # fmt: skip
        out = json.loads(self._run(cmd, stdin=build_tag_message(article, source, section)))
        if out.get("is_error") or out.get("subtype") != "success":
            raise RuntimeError(f"claude -p failed: {str(out.get('result'))[:300]}")
        if self.model not in out.get("modelUsage", {}):
            raise RuntimeError(f"not served by {self.model}: {list(out['modelUsage'])}")
        parsed = out.get("structured_output")
        if not isinstance(parsed, dict):
            raise RuntimeError("claude -p returned no structured output")
        return parsed, out.get("usage", {})


class Api:
    """The production Tagger, billed to the API."""

    def __init__(self, model: str, effort: Effort) -> None:
        self.client = anthropic.Anthropic()
        self.model, self.effort = model, effort

    def _tagger(self, usage: dict[str, Any]) -> Tagger:
        return Tagger(
            self.client,
            UsageOf(usage),  # type: ignore[arg-type]
            side_model=self.model,
            topic_model=self.model,
            format_model=self.model,
            effort=self.effort,
        )

    def tag(self, article: RawArticle, section: Section) -> tuple[Tags, dict[str, Any]]:
        usage: dict[str, Any] = {}
        result = self._tagger(usage).tag(article, SOURCES_BY_ID[article.source_id], section)
        if result is None:
            raise RuntimeError("tagger returned nothing")
        return result[0], usage

    def format(self, article: RawArticle, section: Section) -> tuple[str, dict[str, Any]]:
        usage: dict[str, Any] = {}
        result = self._tagger(usage).format(article, SOURCES_BY_ID[article.source_id], section)
        if result is None:
            raise RuntimeError("format call returned nothing")
        return result, usage


class UsageOf:
    """Stands in for costs.Meter: keeps the call's token usage for the results file."""

    def __init__(self, into: dict[str, Any]) -> None:
        self.into = into

    def record(self, task: str, model: str, message: Any, *, batch: bool = False) -> None:
        u = message.usage
        self.into.update(input_tokens=u.input_tokens, output_tokens=u.output_tokens)


def _find_claude_cli() -> str:
    """$CLAUDE_CLI, then PATH, then the newest VS Code extension's copy (as judge.py)."""
    if found := os.environ.get("CLAUDE_CLI") or shutil.which("claude"):
        return found
    home = Path.home()
    bundled = sorted(
        [
            *home.glob(
                ".vscode-server/extensions/anthropic.claude-code-*/resources/native-binary/claude"
            ),
            *home.glob(".vscode/extensions/anthropic.claude-code-*/resources/native-binary/claude"),
        ],
        key=lambda p: p.stat().st_mtime,
    )
    if not bundled:
        raise RuntimeError("Claude Code CLI not found; set CLAUDE_CLI")
    return str(bundled[-1])


def classifier_topics(run: str) -> dict[str, list[str]]:
    """Topics a classifier eval run gave the cases it published (rep 0)."""
    topics = {}
    for line in (Path(run) / "results.jsonl").read_text().splitlines():
        r = json.loads(line)
        verdict = (r.get("meta") or {}).get("verdict")
        if r.get("rep") == 0 and verdict and verdict["include"]:
            topics[r["prompt_id"]] = verdict["topics"]
    return topics


def share(right: int, asked: int) -> str:
    """ "3/4 (75%)", or "n/a" for a field none of the chosen cases labels (#191)."""
    return f"{right}/{asked} ({right / asked:.0%})" if asked else "n/a"


def summarize(rows: list[dict[str, Any]], cases: dict[str, dict[str, Any]], against: str) -> str:
    lines = []
    sided = [r for r in rows if "tags" in cases[r["id"]]["expected"] and "decided_by" in r["tags"]]
    if sided:
        right: Counter[str] = Counter()
        asked: Counter[str] = Counter()
        misses = []
        for r in sided:
            expected = cases[r["id"]]["expected"]["tags"]
            for f in FIELDS:
                if f not in expected:
                    continue
                asked[f] += 1
                if r["tags"][f] in expected[f]:
                    right[f] += 1
                else:
                    misses.append(
                        f"  {r['id']} rep{r['rep']} {f}: {r['tags'][f]} (want {expected[f]})"
                    )
        lines.append("Sides: " + ", ".join(f"{f} {share(right[f], asked[f])}" for f in FIELDS))
        lines += misses or ["  no misses"]
        flips = defaultdict(set)
        for r in sided:
            flips[r["id"]].add(tuple(r["tags"][f] for f in FIELDS))
        unstable = sorted(i for i, v in flips.items() if len(v) > 1)
        if unstable:
            lines.append(f"  differs between reps: {', '.join(unstable)}")
        lines.append(pair_line(sided, cases))
    lines += format_lines(rows, cases)
    if against:
        ref = classifier_topics(against)
        both = [r for r in rows if r["id"] in ref and r["rep"] == 0]

        def agree(r: dict[str, Any], first_only: bool) -> bool:
            mine: list[str] = r["tags"]["topics"]
            theirs = ref[r["id"]]
            if not mine or not theirs:
                return mine == theirs  # both say no topic (a pure sports story)
            return mine[0] in theirs if first_only else bool(set(mine) & set(theirs))

        first = sum(agree(r, first_only=True) for r in both)
        overlap = sum(agree(r, first_only=False) for r in both)
        lines.append(
            f"Topics against {against}: first topic among the classifier's {first}/{len(both)}, "
            f"any overlap {overlap}/{len(both)}"
        )
        rejected = Counter(
            t
            for r in rows
            if r["rep"] == 0 and r["section"] == "rejected"
            for t in r["tags"]["topics"]
        )
        lines.append(
            "  rejected cases' topics: " + ", ".join(f"{k} {v}" for k, v in rejected.most_common())
        )
    return "\n".join(lines)


def format_lines(rows: list[dict[str, Any]], cases: dict[str, dict[str, Any]]) -> list[str]:
    """Format (quick or long) on the published cases that have an `expected.format` label."""
    labelled = [r for r in rows if "format" in cases[r["id"]]["expected"] and "format" in r["tags"]]
    if not labelled:
        return []
    misses = [
        r for r in labelled if r["tags"]["format"] not in cases[r["id"]]["expected"]["format"]
    ]
    long_ok = [
        r
        for r in labelled
        if cases[r["id"]]["expected"]["format"] == ["long"] and r["tags"]["format"] == "long"
    ]
    long_n = sum(cases[r["id"]]["expected"]["format"] == ["long"] for r in labelled)
    flips = defaultdict(set)
    for r in labelled:
        flips[r["id"]].add(r["tags"]["format"])
    lines = [
        f"Format: {len(labelled) - len(misses)}/{len(labelled)} "
        f"({1 - len(misses) / len(labelled):.0%}); long reads found {len(long_ok)}/{long_n}"
    ]
    lines += [
        f"  {r['id']} rep{r['rep']} format: {r['tags']['format']} "
        f"(want {cases[r['id']]['expected']['format']})"
        for r in misses
    ]
    unstable = sorted(i for i, v in flips.items() if len(v) > 1)
    if unstable:
        lines.append(f"  format differs between reps: {', '.join(unstable)}")
    return lines


def pair_line(sided: list[dict[str, Any]], cases: dict[str, dict[str, Any]]) -> str:
    """Mirrored pairs: a pair is wrong in a rep when either story has a tag outside its labels,
    or when both stories allow the same answers for a field and get different ones (issue #91:
    a mirrored story must not change who decided or the kind of body)."""
    by_rep: dict[tuple[str, int], list[dict[str, Any]]] = defaultdict(list)
    for r in sided:
        pair = cases[r["id"]].get("pair")
        if pair:
            by_rep[pair, r["rep"]].append(r)
    wrong = []
    for (pair, rep), members in sorted(by_rep.items()):
        labels = [cases[r["id"]]["expected"]["tags"] for r in members]
        outside = any(
            r["tags"][f] not in e[f] for r, e in zip(members, labels, strict=True) for f in e
        )
        split = [
            f
            for f in FIELDS
            if all(f in e and e[f] == labels[0].get(f) for e in labels)
            and len({r["tags"][f] for r in members}) > 1
        ]
        if outside or split:
            wrong.append(f"{pair} rep{rep}" + (f" (split {'/'.join(split)})" if split else ""))
    pairs = {pair for pair, _ in by_rep}
    return f"Pairs: {len(pairs)}; wrong in {', '.join(wrong) or 'none'}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--variant", required=True)
    ap.add_argument("--via", choices=("subscription", "api"), default="subscription")
    ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--effort", choices=("low", "medium", "high"), default="low")
    ap.add_argument(
        "--task",
        choices=("tags", "format"),
        default="tags",
        help="tags: the balance tagging call; format: the format call, on published cases",
    )
    ap.add_argument(
        "--ids",
        default="",
        help="comma-separated case ids; default: every case with tag or format labels",
    )
    ap.add_argument(
        "--topics",
        default="",
        help="also tag every case; compare with this classifier run's folder",
    )
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()

    cases = {c["id"]: c for c in load_cases()}
    if args.ids:
        ids = args.ids.split(",")
    elif args.topics:
        ids = list(cases)
    else:
        label = "format" if args.task == "format" else "tags"
        ids = [i for i, c in cases.items() if label in c["expected"]]
    out = FLOW / args.variant
    out.mkdir(parents=True, exist_ok=True)
    results = out / "results.jsonl"
    rows = (
        [json.loads(line) for line in results.read_text().splitlines()] if results.exists() else []
    )
    sha = FORMAT_SHA if args.task == "format" else PROMPT_SHA
    stale = {r.get("prompt_sha", sha) for r in rows} - {sha}
    if stale or any(r.get("effort", "low") != args.effort for r in rows):
        raise SystemExit(f"{args.variant} was run with another prompt or effort: use a new variant")
    done = {(r["id"], r["rep"]) for r in rows}
    todo = [(i, rep) for rep in range(args.reps) for i in ids if (i, rep) not in done]
    effort = cast("Effort", args.effort)
    client: Subscription | Api = (
        Subscription(args.model, effort) if args.via == "subscription" else Api(args.model, effort)
    )

    def work(item: tuple[str, int]) -> dict[str, Any]:
        case_id, rep = item
        case = cases[case_id]
        section = section_of(case)
        if args.task == "format":
            story_format, usage = client.format(article_of(case), section)
            answer: dict[str, Any] = {"format": story_format}
        else:
            tags, usage = client.tag(article_of(case), section)
            answer = tags.model_dump()
        return {
            "id": case_id,
            "rep": rep,
            "section": section,
            "model": args.model,
            "via": args.via,
            "effort": args.effort,
            "task": args.task,
            "prompt_sha": FORMAT_SHA if args.task == "format" else PROMPT_SHA,
            "tags": answer,
            "usage": usage,
        }

    with cf.ThreadPoolExecutor(args.workers) as pool, results.open("a") as f:
        futures = {pool.submit(work, item): item for item in todo}
        for future in cf.as_completed(futures):
            try:
                row = future.result()
            except Exception as e:  # report and keep going; a rerun resumes
                print(f"{futures[future]}: {e}")
                continue
            rows.append(row)
            f.write(json.dumps(row) + "\n")
            f.flush()

    text = summarize([r for r in rows if r["id"] in ids], cases, args.topics)
    (out / "summary.txt").write_text(text + "\n")
    print(f"{args.variant}: {len(rows)} rows\n{text}")


if __name__ == "__main__":
    main()
