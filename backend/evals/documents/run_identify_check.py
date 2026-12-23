"""Live check of the document finder's identify call (src/nonews/documents.py), for #84.

The identify prompt reads every Decisions story, so a change to it gets a check on real answers
before it ships (#48, #84). This runs the production call (the same prompt, article and answer
format, through DocumentFinder.identify) on the stories in evals/documents/cases.jsonl and
compares each answer with the story's owner-approved `expect`:

- kind: the kinds accepted for the story.
- parliament: for an Act of a national parliament, the source the answer's issuer must lead to
  ("ca-parliament"), because the link is looked up in that source's stored Acts.
- bill: the Canadian bill number the answer must carry ("C-42"), when the story gives one.
- no_number: true when the story gives no number, so the answer must not make one up.

A case is a story of its own (title, description, source_id, published), or `story`: the id of a
case in the classifier's or the tagger's set, to reuse its text.

From backend/:
  uv run python evals/documents/run_identify_check.py --variant d1-national-act

`--prompt-ref origin/main` runs the same stories on the finder as it stands at that git ref (its
prompt and its answer format), to tell whether a miss came with this checkout's change or was
there before. Give such a run a variant of its own.

It runs `claude -p` on a Claude.ai subscription, with API keys stripped: no API billing, and no
request to any official database (only the identify call runs). A rerun of the same variant
resumes it. Writes .claude/hillclimb/documents/<variant>/ at the repo root.
"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

from nonews import documents
from nonews.documents import DOC_MODEL, DocRef, canadian_bill, parliament_source
from nonews.merge import Item
from nonews.sources import ALL_SOURCES_BY_ID as SOURCES_BY_ID  # paused and retired too

HERE = Path(__file__).resolve().parent
CASES = HERE / "cases.jsonl"
STORY_FILES = (HERE.parent / "classifier" / "cases.jsonl", HERE.parent / "tagger" / "cases.jsonl")
FLOW = (
    Path(os.environ.get("NONEWS_EVAL_DIR", HERE.parents[2] / ".claude" / "hillclimb")) / "documents"
)
KINDS = frozenset(DocRef.model_json_schema()["properties"]["kind"]["enum"])

# The subscription runner is the tagger eval's: one place strips the API keys and checks the
# sign-in. That script isn't a package, so it is loaded by path.
_spec = importlib.util.spec_from_file_location(
    "run_tagger_eval", HERE.parent / "tagger" / "run_tagger_eval.py"
)
assert _spec is not None  # noqa: S101 - the file is in the repo
assert _spec.loader is not None  # noqa: S101
tagger_eval = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tagger_eval)


class SubscriptionClient(tagger_eval.Subscription):  # type: ignore[misc, name-defined]
    """Stands in for anthropic.Anthropic in DocumentFinder: each messages.create call runs
    `claude -p` on the subscription, with the system prompt, article and answer format
    DocumentFinder built for the API."""

    @property
    def messages(self) -> SubscriptionClient:
        return self

    def create(
        self,
        *,
        model: str,
        system: str,
        output_config: dict[str, Any],
        messages: list[dict[str, str]],
        **_: Any,
    ) -> Any:
        cmd = [
            self.cli,
            "-p",
            "--model", model,
            "--effort", output_config["effort"],
            "--system-prompt", system,
            "--json-schema", json.dumps(output_config["format"]["schema"]),
            "--output-format", "json",
            "--tools", "",
            "--setting-sources", "",
            "--strict-mcp-config",
            "--no-session-persistence",
        ]  # fmt: skip
        out = json.loads(self._run(cmd, stdin=messages[0]["content"]))
        if out.get("is_error") or out.get("subtype") != "success":
            raise RuntimeError(f"claude -p failed: {str(out.get('result'))[:300]}")
        if model not in out.get("modelUsage", {}):
            raise RuntimeError(f"not served by {model}: {list(out.get('modelUsage', {}))}")
        parsed = out.get("structured_output")
        if not isinstance(parsed, dict):
            raise RuntimeError("claude -p returned no structured output")
        return SimpleNamespace(
            content=[SimpleNamespace(type="text", text=json.dumps(parsed))],
            stop_reason="end_turn",
            usage=out.get("usage", {}),
        )


def finder_from(source: str) -> Any:
    """The finder's module built from another version of documents.py, beside the checked-out
    one: it sits in the nonews package, so its imports are this checkout's."""
    name = "nonews.documents_at_ref"
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "documents_at_ref.py"
        path.write_text(source)
        spec = importlib.util.spec_from_file_location(name, path)
        assert spec is not None  # noqa: S101 - a .py path always gets a spec
        assert spec.loader is not None  # noqa: S101
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module  # the answer format's classes look their module up by name
        spec.loader.exec_module(module)
    return module


def finder_at(ref: str) -> Any:
    """The finder's module as it stands at a git ref ("origin/main")."""
    shown = subprocess.run(  # noqa: S603 - fixed argv, no shell
        ["git", "show", f"{ref}:backend/src/nonews/documents.py"],  # noqa: S607 - git from PATH
        cwd=HERE,
        capture_output=True,
        text=True,
        check=False,
    )
    if shown.returncode:
        raise SystemExit(f"no documents.py at {ref}: {shown.stderr.strip()[:300]}")
    return finder_from(shown.stdout)


def prompt_sha(code: Any) -> str:
    return hashlib.sha256(code.IDENTIFY_PROMPT.encode()).hexdigest()[:12]


def _read(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def load_cases(
    path: Path = CASES, story_files: tuple[Path, ...] = STORY_FILES
) -> list[dict[str, Any]]:
    """The check's cases, each with its story's text filled in. Stops on a mistake in the file:
    a repeated id, a story that isn't in the other sets, a source the app doesn't have, or an
    `expect` that no answer could meet."""
    stories = {c["id"]: c for f in story_files for c in _read(f)}
    cases = _read(path)
    seen: set[str] = set()
    for case in cases:
        name = case["id"]
        if name in seen:
            raise SystemExit(f"{name}: id used twice")
        seen.add(name)
        if "story" in case:
            if case["story"] not in stories:
                raise SystemExit(f"{name}: no story {case['story']} in the other sets")
            story = stories[case["story"]]
            case.update({k: story[k] for k in ("source_id", "title", "description", "published")})
        if case["source_id"] not in SOURCES_BY_ID:
            raise SystemExit(f"{name}: unknown source {case['source_id']}")
        expect = case["expect"]
        if not expect["kind"] or not set(expect["kind"]) <= KINDS:
            raise SystemExit(f"{name}: expect.kind must be kinds of document, got {expect['kind']}")
        if "parliament" in expect and expect["kind"] != ["national_act"]:
            raise SystemExit(f"{name}: expect.parliament needs kind national_act alone")
        if expect.get("bill") and expect.get("no_number"):
            raise SystemExit(f"{name}: expect has both bill and no_number")
    return cases


def item_of(case: dict[str, Any]) -> Item:
    """The story as the finder gets it in production: its original title and description."""
    return Item(
        id=case["id"],
        source_id=case["source_id"],
        category="decisions",
        published_at=datetime.fromisoformat(case["published"]),
        original_title=case["title"],
        description=case["description"],
        headline=case["title"],
        summary=case["description"],
        story_id=None,
    )


def misses(expect: dict[str, Any], ref: DocRef) -> list[str]:
    """What in the answer differs from the case's `expect`; empty when the answer is right."""
    wrong = []
    if ref.kind not in expect["kind"]:
        wrong.append(f"kind {ref.kind} (want {' or '.join(expect['kind'])})")
    if ref.kind == "national_act":
        # The country and the bill are only read for an Act of a national parliament.
        if "parliament" in expect and parliament_source(ref) != expect["parliament"]:
            wrong.append(
                f"issuer {ref.issuer!r} leads to {parliament_source(ref) or 'no parliament'} "
                f"(want {expect['parliament']})"
            )
        if (bill := expect.get("bill")) and canadian_bill(ref.number) != bill:
            wrong.append(f"number {ref.number!r} (want {bill})")
    if expect.get("no_number") and ref.number:
        wrong.append(f"number {ref.number!r} (the story gives none)")
    return wrong


def summarize(rows: list[dict[str, Any]], cases: dict[str, dict[str, Any]]) -> str:
    """Every answer on one line, wrong ones marked, then the counts."""
    lines, wrong_cases, flipped = [], set(), []
    by_case: dict[str, list[dict[str, Any]]] = {}
    for row in sorted(rows, key=lambda r: (r["id"], r["rep"])):
        by_case.setdefault(row["id"], []).append(row)
    for case_id, answers in by_case.items():
        case = cases[case_id]
        lines.append(f"{case_id} [{case['source_id']}] {case['title']}")
        for row in answers:
            ref = DocRef.model_validate(row["ref"])
            wrong = misses(case["expect"], ref)
            if wrong:
                wrong_cases.add(case_id)
            parts = [ref.kind]
            parts += [f"{k}={v!r}" for k in ("issuer", "number", "name") if (v := getattr(ref, k))]
            if ref.search_queries:
                parts.append(f"queries={ref.search_queries}")
            mark = "WRONG" if wrong else "ok"
            lines.append(f"  rep{row['rep']} {mark}: {', '.join(parts)}")
            lines.extend(f"    {w}" for w in wrong)
        if len({json.dumps(r["ref"]["kind"]) for r in answers}) > 1:
            flipped.append(case_id)
    right = len(by_case) - len(wrong_cases)
    lines.append("")
    lines.append(f"Stories: {len(by_case)}; right in every run: {right}")
    lines.append(f"Wrong: {', '.join(sorted(wrong_cases)) or 'none'}")
    lines.append(f"Kind differs between runs: {', '.join(flipped) or 'none'}")
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", required=True, help="a name for this run's folder")
    ap.add_argument("--model", default=DOC_MODEL)
    ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--ids", default="", help="comma-separated case ids; default: every case")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument(
        "--prompt-ref",
        default="",
        help="run the finder as it stands at this git ref (origin/main), not the checked-out one",
    )
    args = ap.parse_args()

    cases = {c["id"]: c for c in load_cases()}
    ids = args.ids.split(",") if args.ids else list(cases)
    if unknown := [i for i in ids if i not in cases]:
        raise SystemExit(f"no such case: {', '.join(unknown)}")
    out = FLOW / args.variant
    out.mkdir(parents=True, exist_ok=True)
    results = out / "results.jsonl"
    rows = _read(results) if results.exists() else []
    code = finder_at(args.prompt_ref) if args.prompt_ref else documents
    sha = prompt_sha(code)
    if any(r["prompt_sha"] != sha or r["model"] != args.model for r in rows):
        raise SystemExit(f"{args.variant} was run with another prompt or model: use a new variant")
    done = {(r["id"], r["rep"]) for r in rows}
    todo = [(i, rep) for rep in range(args.reps) for i in ids if (i, rep) not in done]
    # The effort a call runs at comes from DocumentFinder, as in production.
    client = SubscriptionClient(args.model, "low")
    finder = code.DocumentFinder([], client=cast("Any", client), model=args.model)

    def work(todo_item: tuple[str, int]) -> dict[str, Any]:
        case_id, rep = todo_item
        ref = finder.identify(item_of(cases[case_id]))
        return {
            "id": case_id,
            "rep": rep,
            "model": args.model,
            "prompt_sha": sha,
            "prompt_ref": args.prompt_ref,
            "ref": ref.model_dump(),
        }

    with cf.ThreadPoolExecutor(args.workers) as pool, results.open("a") as f:
        futures = {pool.submit(work, todo_item): todo_item for todo_item in todo}
        for future in cf.as_completed(futures):
            try:
                row = future.result()
            except Exception as e:  # report and keep going; a rerun resumes
                print(f"{futures[future]}: {e}")
                continue
            rows.append(row)
            f.write(json.dumps(row) + "\n")
            f.flush()

    where = f"documents.py at {args.prompt_ref}" if args.prompt_ref else "this checkout"
    text = f"Prompt: {sha}, from {where}\n"
    text += summarize([r for r in rows if r["id"] in ids], cases)
    (out / "summary.txt").write_text(text + "\n")
    print(f"{args.variant}: {len(rows)} rows\n{text}")


if __name__ == "__main__":
    main()
