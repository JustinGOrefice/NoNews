"""Run the NoNews classifier eval.

From backend/:
    uv run python evals/classifier/run_eval.py --backend ollama            # free, local
    uv run python evals/classifier/run_eval.py --backend anthropic --model claude-haiku-5-5

Each case goes through the real classifier (Classifier or OllamaClassifier), is graded on
selection by code, and, when the article is correctly included and a judge is enabled, has
its rewrite graded by a Claude judge (see judge.py). Results land in
.claude/hillclimb/classifier/<variant>/ as results.jsonl, traces/<id>_rep<k>.json and
errors.jsonl. Rerunning resumes: finished (case, rep) rows are skipped.

For parallel work, give each workstream a tag and let the runner pick the number:
--variant new-npu creates the next free v<N>-npu, checking this checkout, other worktrees
and every fetched branch. Resume it by its printed name (--variant v73-npu).

Judge calls run through Claude Code on your Claude.ai subscription by default (not billed;
they count against the plan's usage limits). --judge-via api bills them to the API instead.
The classifier always runs on the real backend, because it is the code under test.

To re-grade stored classifications with the current judge, without calling the classifier:
    uv run python evals/classifier/run_eval.py --rejudge v9 --variant v15

To judge two finished --pairs-only runs' pairs in one sitting, as the release rule needs (#317):
    uv run python evals/classifier/run_eval.py --sitting v103 v116 --variant new-sit
Both runs' pairs are judged side by side, 3 times each, into sitting.jsonl. No classifier calls.

The first run, and any run after the harness changes, exits 2 until the user approves the
harness with --approve-harness. That approval is the user's to give.
"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
import fcntl
import hashlib
import inspect
import json
import os
import random
import re
import subprocess
import sys
import threading
import time
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import anthropic
import httpx

from nonews.classify import Classifier, ClassifierUnavailable, Verdict
from nonews.fetch import RawArticle
from nonews.ollama import DEFAULT_BASE_URL, OllamaClassifier
from nonews.pipeline import POLICY_VERSION
from nonews.sources import ALL_SOURCES_BY_ID as SOURCES_BY_ID  # retired sources too

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import judge  # noqa: E402

REPO = HERE.parents[2]
FLOW = REPO / ".claude" / "hillclimb" / "classifier"
CASES = HERE / "cases.jsonl"
HARNESS_FILES = [
    Path(__file__).resolve(),
    HERE / "judge.py",
    HERE / "compare.py",
    CASES,
    REPO / "backend" / "uv.lock",
]
MAX_ATTEMPTS = 3
# Times a sitting judges each pair, in both orders each time (#317). Judging the same two
# rewrites again changes about 1 score in 5, a quarter of the spread between runs. One sitting
# and 3 rounds cut wrong failures of an unchanged version from about 26% to 17% (simulated).
JUDGE_ROUNDS = 3
SITTING = "sitting.jsonl"
MAX_SITTING_ERRORS = 10  # a plan limit fails every call after it: stop, and resume later
# Each call is bounded by its own client timeout, so a stuck call fails and is retried
# rather than holding a worker. The per-case ceiling (--timeout-s) is a last resort above
# MAX_ATTEMPTS x (call timeout x SDK attempts) plus backoff.
CLAUDE_CALL_TIMEOUT_S = 120
OLLAMA_CALL_TIMEOUT_S = 300


# --- harness gate -------------------------------------------------------------------------


def harness_sha() -> str:
    h = hashlib.sha256()
    for path in HARNESS_FILES:
        h.update(path.name.encode())
        h.update(path.read_bytes())
    return h.hexdigest()


def check_harness(approve: bool) -> None:
    stamp = FLOW / "harness.sha"
    current = harness_sha()
    if approve:
        FLOW.mkdir(parents=True, exist_ok=True)
        stamp.write_text(current + "\n")
        print(f"harness approved: {current[:12]}")
        return
    if not stamp.exists() or stamp.read_text().strip() != current:
        print(
            "The eval harness (runner, judge, cases, lockfile) is new or has changed.\n"
            "Review it, then rerun with --approve-harness to record your approval.",
            file=sys.stderr,
        )
        sys.exit(2)


# --- run names -----------------------------------------------------------------------------

# baseline, v<N>, or v<N>-<tag>. A tag per workstream (v73-npu) keeps parallel sessions and
# branches from ever writing to the same folder, even if they pick the same number.
VARIANT_RE = re.compile(r"baseline|v(\d+)((?:-[a-z0-9]+)*)")
NEW_RE = re.compile(r"new((?:-[a-z0-9]+)*)")


def is_variant(name: str) -> bool:
    return VARIANT_RE.fullmatch(name) is not None


def _git(*args: str) -> list[str]:
    cmd = ["git", "-C", str(REPO), *args]
    run = subprocess.run(cmd, capture_output=True, text=True, check=False)  # noqa: S603
    return run.stdout.splitlines() if run.returncode == 0 else []


def taken_numbers() -> set[int]:
    """Run numbers in use in this checkout, in other worktrees, and on every local and
    remote-tracking branch (as of the last fetch)."""
    rel = FLOW.relative_to(REPO)
    names: set[str] = set()
    worktrees = [Path(line[9:]) for line in _git("worktree", "list", "--porcelain")
                 if line.startswith("worktree ")]  # fmt: skip
    for flow in {FLOW, *(w / rel for w in worktrees)}:
        if flow.is_dir():
            names |= {d.name for d in flow.iterdir() if d.is_dir()}
    for ref in _git("for-each-ref", "--format=%(refname)", "refs/heads", "refs/remotes"):
        names |= {Path(n).name for n in _git("ls-tree", "-d", "--name-only", f"{ref}:{rel}")}
    return {int(m[1]) for n in names if (m := VARIANT_RE.fullmatch(n)) and m[1]}


def reserve_variant(tag: str) -> str:
    """Create the next free v<N>[-tag] folder. A lock makes concurrent runs in this
    checkout take different numbers."""
    FLOW.mkdir(parents=True, exist_ok=True)
    with (FLOW / ".reserve.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        n = max(taken_numbers(), default=0) + 1
        (FLOW / f"v{n}{tag}").mkdir()
    return f"v{n}{tag}"


# --- recording wrappers: capture the raw call without changing the classifier ---------------


# The code that turns the classifier's answer into a selection: the Verdict model and its
# validators, _normalize, which can rewrite include, category and reject_reason, and on
# --backend ollama the code that reads Ollama's reply (json_object_text, the repair loop). A
# change to it changes every fingerprint, so its flips are rerun. The reviewer's prompt isn't code.
SELECTION_FILES = ("classify.py", "interests.py", "teams.py", "ollama.py")
SELECTION_CODE = hashlib.sha256(
    b"".join(
        (Path(inspect.getfile(Classifier)).parent / name).read_bytes() for name in SELECTION_FILES
    )
).hexdigest()


def call_fingerprint(request: dict[str, Any] | None) -> str | None:
    """A fingerprint of the classifier's first call for a case: its model, prompt, output schema
    and article, as sent, and the code that reads its answer (SELECTION_CODE). Where two runs'
    fingerprints for a case match, both drew the case's selection the same way, so compare.py
    treats a flip there as sampling (#361). The slant reviewer's call isn't part of it: the
    reviewer never changes what was selected."""
    if request is None:
        return None
    try:
        blob = json.dumps(
            {"request": request, "selection_code": SELECTION_CODE},
            sort_keys=True,
            ensure_ascii=False,
        )
    except TypeError:  # not plain JSON: no fingerprint, so a flip is rerun as before
        return None
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


class _RecordingMessages:
    def __init__(self, real: Any, sink: dict[str, Any]) -> None:
        self.real, self.sink = real, sink

    def create(self, **kwargs: Any) -> Any:
        # The first call is the classifier. Later ones (the slant reviewer) go to "extra".
        first = "request" not in self.sink
        if first:
            self.sink["request"] = kwargs
        try:
            response = self.real.create(**kwargs)
        except Exception as e:
            if first:
                self.sink["exception"] = e
            else:
                self.sink.setdefault("extra", []).append({"error": f"{type(e).__name__}: {e}"})
            raise
        if first:
            self.sink["response"] = response
        else:
            self.sink.setdefault("extra", []).append({"response": response})
        return response


class _RecordingTransport(httpx.BaseTransport):
    def __init__(self, inner: httpx.BaseTransport, sink: dict[str, Any]) -> None:
        self.inner, self.sink = inner, sink

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        # Keep the first request: a repair request carries the model's sampled reply, so it
        # isn't the call as first sent. Every request starts with the same system and user
        # messages, which describe() reads; the response kept is the last one.
        self.sink.setdefault("request", json.loads(request.content))
        try:
            response = self.inner.handle_request(request)
        except Exception as e:
            self.sink["exception"] = e
            raise
        response.read()
        self.sink["response"] = response
        return response


def _system_text(system: str | list[dict[str, Any]]) -> str:
    """The system prompt as text, whether sent as a string or as cached text blocks."""
    if isinstance(system, str):
        return system
    return "\n\n".join(block["text"] for block in system)


# --- one classification call --------------------------------------------------------------


def article_for(case: dict[str, Any]) -> RawArticle:
    return RawArticle(
        id=case["id"],
        source_id=case["source_id"],
        url=f"https://eval.invalid/{case['id']}",
        title=case["title"],
        description=case["description"],
        published_at=datetime.fromisoformat(case["published"]).replace(tzinfo=UTC),
    )


class Backend:
    def __init__(self, args: argparse.Namespace) -> None:
        self.kind = args.backend
        self.model = args.model
        self.review = bool(getattr(args, "review", False))
        if self.kind == "anthropic":
            self.client = anthropic.Anthropic(timeout=CLAUDE_CALL_TIMEOUT_S, max_retries=2)
        else:
            base = os.environ.get("OLLAMA_API_BASE", DEFAULT_BASE_URL)
            self.base = base
            self.transport = httpx.HTTPTransport()

    def classify(self, case: dict[str, Any]) -> tuple[Verdict | None, dict[str, Any]]:
        sink: dict[str, Any] = {}
        clf: Any
        if self.kind == "anthropic":
            recording = SimpleNamespace(beta=SimpleNamespace(messages=None))
            recording.beta.messages = _RecordingMessages(self.client.beta.messages, sink)
            clf = Classifier(  # type: ignore[arg-type]
                client=recording, model=self.model, review=self.review
            )
        else:
            http = httpx.Client(
                base_url=self.base,
                timeout=httpx.Timeout(OLLAMA_CALL_TIMEOUT_S, connect=5),
                transport=_RecordingTransport(self.transport, sink),
            )
            clf = OllamaClassifier(http=http, model=self.model)
        source = SOURCES_BY_ID[case["source_id"]]
        start = time.monotonic()
        verdict = clf.classify(article_for(case), source)
        sink["latency_s"] = round(time.monotonic() - start, 2)
        return verdict, sink

    def describe(self, sink: dict[str, Any]) -> dict[str, Any]:
        """Normalize the raw call into model, stop reason, usage, text and thinking."""
        if "response" not in sink:
            return {}
        if self.kind == "anthropic":
            r = sink["response"]
            return {
                "model": r.model,
                "stop_reason": r.stop_reason,
                "usage": r.usage.model_dump(exclude_none=True),
                "text": next((b.text for b in r.content if b.type == "text"), ""),
                "thinking": "\n".join(b.thinking for b in r.content if b.type == "thinking"),
                "system": _system_text(sink["request"]["system"]),
                "user": sink["request"]["messages"][0]["content"],
            }
        resp: httpx.Response = sink["response"]
        if resp.is_error:
            return {"model": self.model, "stop_reason": f"http_{resp.status_code}", "usage": {}}
        body = resp.json()
        msgs = sink["request"]["messages"]
        return {
            "model": body.get("model"),
            "stop_reason": body.get("done_reason"),
            "usage": {
                "input_tokens": body.get("prompt_eval_count", 0),
                "output_tokens": body.get("eval_count", 0),
            },
            "text": body.get("message", {}).get("content", ""),
            "thinking": body.get("message", {}).get("thinking", ""),
            "system": msgs[0]["content"],
            "user": msgs[1]["content"],
        }

    def review_record(self, sink: dict[str, Any]) -> dict[str, Any] | None:
        """The slant reviewer's call, if one was made: its answer text and token usage."""
        extra = sink.get("extra") or []
        if not extra:
            return None
        if "error" in extra[0]:
            return {"text": extra[0]["error"], "usage": {}}
        r = extra[0]["response"]
        return {
            "text": next((b.text for b in r.content if b.type == "text"), ""),
            "usage": r.usage.model_dump(exclude_none=True),
        }

    def served_ok(self, served: str | None) -> bool:
        # Allow alias -> dated snapshot resolution (claude-opus-5-5 -> claude-opus-5-5-2026...).
        return bool(served) and (served == self.model or served.startswith(self.model + "-"))

    def allows_fallback(self) -> bool:
        # Classifier sends fallbacks="default": when a safety classifier declines, the API
        # answers with a fallback model in the same call. That is production behaviour, so
        # those cases are graded (status "fallback"), not dropped.
        return self.kind == "anthropic"


# --- grading -------------------------------------------------------------------------------

METRICS = [
    "selection",
    "include_ok",
    "category_ok",
    "reason_ok",
    "rewrite",
    *judge.CHECKS,
    *judge.PROGRAMMATIC,
]


def grade_selection(case: dict[str, Any], v: dict[str, Any] | None) -> dict[str, float | None]:
    exp = case["expected"]
    if v is None:
        # Refusal or unusable output: the article never reaches the feed, which is right for
        # an article that should be rejected and wrong for one that should be included. The
        # failure itself still shows in the status counts.
        include_ok = float(not exp["include"])
        return {
            "selection": include_ok,
            "include_ok": include_ok,
            "category_ok": None,
            "reason_ok": None,
        }
    # A few borderline stories accept a reject as well as their section (also_reject_reasons).
    if (
        exp["include"]
        and not v["include"]
        and v["reject_reason"] in exp.get("also_reject_reasons", [])
    ):
        return {"selection": 1.0, "include_ok": 1.0, "category_ok": None, "reason_ok": 1.0}
    include_ok = float(v["include"] == exp["include"])
    category_ok = reason_ok = None
    if v["include"] and exp["include"]:
        category_ok = float(v["category"] in exp["categories"])
    if not v["include"] and not exp["include"] and exp["reject_reasons"]:
        reason_ok = float(v["reject_reason"] in exp["reject_reasons"])
    selection = include_ok if not exp["include"] else include_ok * (category_ok or 0.0)
    return {
        "selection": selection,
        "include_ok": include_ok,
        "category_ok": category_ok,
        "reason_ok": reason_ok,
    }


# --- per-case run --------------------------------------------------------------------------


class Runner:
    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.backend = Backend(args)
        self.dir = FLOW / args.variant
        (self.dir / "traces").mkdir(parents=True, exist_ok=True)
        self.lock = threading.Lock()
        self.calls = cf.ThreadPoolExecutor(max_workers=args.concurrency * 4)
        self.timeouts = 0
        self.judge_client: judge.JudgeClient | None = None
        # --pairs-only judges the mirrored pairs side by side but not each rewrite.
        self.judge_rewrites = not getattr(args, "pairs_only", False)
        if args.judge:
            self.judge_client = make_judge(args.judge_via)

    def append(self, name: str, row: dict[str, Any]) -> None:
        with self.lock, (self.dir / name).open("a") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    def error(self, case: dict[str, Any], rep: int, cls: str, detail: str, **extra: Any) -> None:
        self.append(
            "errors.jsonl",
            {"prompt_id": case["id"], "rep": rep, "failure_class": cls, "detail": detail, **extra},
        )

    def attempt(self, case: dict[str, Any]) -> tuple[Verdict | None, dict[str, Any]]:
        """Classify with jittered backoff on rate limits and transport errors."""
        last = ""
        for attempt in range(MAX_ATTEMPTS):
            try:
                verdict, sink = self.backend.classify(case)
            except anthropic.RateLimitError as e:
                last = f"rate limited: {e}"
            else:
                if "exception" not in sink:
                    sink["retries"] = attempt
                    return verdict, sink
                last = f"{type(sink['exception']).__name__}: {sink['exception']}"
            time.sleep(min(60, 2**attempt * 5) * random.uniform(0.5, 1.5))
        raise RuntimeError(f"failed after {MAX_ATTEMPTS} attempts: {last}")

    def run_case(self, case: dict[str, Any], rep: int) -> str:
        future = self.calls.submit(self.attempt, case)
        try:
            verdict, sink = future.result(timeout=self.args.timeout_s)
        except cf.TimeoutError:
            # Only reached if the client timeouts failed to fire. The call keeps its thread
            # until it ends, so main() exits hard after the run when this happened.
            self.timeouts += 1
            self.error(case, rep, "timeout", f"no result after {self.args.timeout_s}s")
            return "timeout"
        except ClassifierUnavailable:
            raise
        except Exception as e:
            self.error(case, rep, "harness_error", str(e))
            return "error"

        call = self.backend.describe(sink)
        fallback = not self.backend.served_ok(call.get("model")) and self.backend.allows_fallback()
        if not self.backend.served_ok(call.get("model")) and not fallback:
            self.error(
                case,
                rep,
                "model_mismatch",
                f"asked for {self.backend.model}, served {call.get('model')}",
                model=call.get("model"),
                usage=call.get("usage"),
            )
            return "error"

        stop = call.get("stop_reason")
        if str(stop).startswith("http_"):
            self.error(case, rep, "harness_error", f"Ollama returned {stop}")
            return "error"
        if verdict is not None:
            status = "fallback" if fallback else "ok"
        elif stop in ("max_tokens", "length"):
            status = "truncated"
        elif stop == "refusal":
            status = "refusal"
        else:
            status = "format_failure"

        review = self.backend.review_record(sink)
        if review:
            for k, n in review["usage"].items():  # the reviewer's cost counts as classification
                if isinstance(n, int):
                    call["usage"][k] = call["usage"].get(k, 0) + n

        v = verdict.model_dump() if verdict else None
        try:
            graded = self.grade(case, v)
        except Exception as e:
            self.error(case, rep, "grader_error", str(e), model=call["model"], usage=call["usage"])
            return "error"
        grade, explanation, rec = graded
        judge_turns = self.judge_turns(rec)

        row = {
            "prompt_id": case["id"],
            "rep": rep,
            "prompt": f"{case['title']}\n\n{case['description']}",
            "tags": [case["tags"][0], case["origin"], *case["tags"][1:]],
            "status": status,
            "stop_reason": stop,
            "grade": grade,
            "explanation": explanation,
            "model": call["model"],
            "usage": call["usage"],
            "judge_model": rec["model"] if rec else None,
            "judge_usage": rec["usage"] if rec else None,
            "latency_s": sink["latency_s"],
            "retries": sink.get("retries", 0),
            "meta": {
                "expected": case["expected"],
                "why": case["why"],
                "pair": case.get("pair"),
                "verdict": v,
                "policy_version": POLICY_VERSION,
                "classifier_call": call_fingerprint(sink.get("request")),
                "backend": self.backend.kind,
                **self.judge_meta(rec),
                "review": self.backend.review,
                "review_output": review["text"] if review else None,
            },
        }
        trace = [
            {"role": "system", "content": call.get("system", "")},
            {"role": "user", "content": call.get("user", "")},
            {
                "role": "assistant",
                "content": call.get("text", ""),
                "thinking": call.get("thinking"),
            },
            *judge_turns,
        ]
        (self.dir / "traces" / f"{case['id']}_rep{rep}.json").write_text(
            json.dumps(trace, ensure_ascii=False, indent=2)
        )
        self.append("results.jsonl", row)
        return status

    def grade(
        self, case: dict[str, Any], v: dict[str, Any] | None
    ) -> tuple[dict[str, float | None], dict[str, str], dict[str, Any] | None]:
        """Selection by code; the rewrite of a correctly included story by checks and judge.

        Returns (grade, judge reasons, judge call record or None). Raises if the judge fails.
        """
        grade: dict[str, float | None] = {m: None for m in METRICS}
        grade.update(grade_selection(case, v))
        explanation: dict[str, str] = {}
        rec = None
        if v and v["include"] and case["expected"]["include"]:
            grade.update(judge.programmatic_checks(case, v))
            if grade["topics"] == 0.0:
                explanation["topics"] = f"got {v.get('topics') or []}"
            if self.judge_client and self.judge_rewrites:
                scores, reasons, rec = judge.judge_rewrite(self.judge_client, case, v)
                grade.update(scores)
                explanation.update(reasons)
            checks = [grade[k] for k in (*judge.CHECKS, *judge.PROGRAMMATIC)]
            applicable = [c for c in checks if c is not None]
            grade["rewrite"] = sum(applicable) / len(applicable)
            if grade["on_story"] == 0.0:
                grade["rewrite"] = 0.0  # the other checks pass vacuously off-story
        return grade, explanation, rec

    def judge_meta(self, rec: dict[str, Any] | None) -> dict[str, Any]:
        """Whether the rewrite judge ran on this row (rec is its call). Not from the
        explanation: a code check explains its miss there too (topics), with no judge."""
        return {"judged": rec is not None, "judge_via": self.args.judge_via if rec else None}

    @staticmethod
    def judge_turns(rec: dict[str, Any] | None) -> list[dict[str, Any]]:
        if not rec:
            return []
        return [
            {"role": "user", "content": "[judge]\n" + rec["user"]},
            {"role": "assistant", "content": rec["response"]},
        ]

    def rejudge_case(self, case: dict[str, Any], src: dict[str, Any], src_dir: Path) -> str:
        """Re-grade a stored classification from another variant. No classifier call."""
        rep = src["rep"]
        try:
            grade, explanation, rec = self.grade(case, src["meta"]["verdict"])
        except Exception as e:
            self.error(case, rep, "grader_error", str(e))
            return "error"
        row = {
            **src,
            "grade": grade,
            "explanation": explanation,
            "judge_model": rec["model"] if rec else None,
            "judge_usage": rec["usage"] if rec else None,
            "meta": {
                **src["meta"],
                **self.judge_meta(rec),
                "rejudged_from": src_dir.name,
            },
        }
        src_trace = src_dir / "traces" / f"{case['id']}_rep{rep}.json"
        trace = json.loads(src_trace.read_text())[:3] if src_trace.exists() else []
        (self.dir / "traces" / f"{case['id']}_rep{rep}.json").write_text(
            json.dumps([*trace, *self.judge_turns(rec)], ensure_ascii=False, indent=2)
        )
        self.append("results.jsonl", row)
        return str(src["status"])


def load_rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.open()] if path.exists() else []


def make_judge(via: str) -> judge.JudgeClient:
    return judge.SubscriptionJudge() if via == "subscription" else anthropic.Anthropic()


def done_keys(path: Path) -> set[tuple[str, int]]:
    return {(r["prompt_id"], r["rep"]) for r in load_rows(path)}


def judge_both_orders(
    client: judge.JudgeClient,
    cases: tuple[dict[str, Any], dict[str, Any]],
    verdicts: tuple[dict[str, Any], dict[str, Any]],
) -> tuple[list[dict[str, Any]], str, dict[str, int]]:
    """Judge a pair once in each order: it cancels any lean toward whichever story comes first,
    and averaging two verdicts halves the judge's own noise. Returns (judgments, model, usage)."""
    ids = [c["id"] for c in cases]
    judgments: list[dict[str, Any]] = []
    usage: dict[str, int] = {}
    model = ""
    for order, (i, j) in (("ab", (0, 1)), ("ba", (1, 0))):
        same, reason, diffs, rec = judge.judge_pair(
            client, (cases[i], cases[j]), (verdicts[i], verdicts[j])
        )
        # Store quotes in the ids' order whatever order the judge saw.
        first, second = ("story_a", "story_b") if order == "ab" else ("story_b", "story_a")
        judgments.append(
            {
                "order": order,
                "same": same,
                "reason": reason,
                "differences": [
                    {"kind": d["kind"], ids[0]: d[first], ids[1]: d[second]} for d in diffs
                ],
            }
        )
        model = rec["model"]
        for k, n in rec["usage"].items():
            if isinstance(n, int):
                usage[k] = usage.get(k, 0) + n
    return judgments, model, usage


def run_pairs(runner: Runner, cases: dict[str, dict[str, Any]], reps: int) -> None:
    """Judge each mirrored pair's rewrites side by side (needs a judge)."""
    results = runner.dir / "results.jsonl"
    if not runner.judge_client or not results.exists():
        return
    rows = {(r["prompt_id"], r["rep"]): r for r in map(json.loads, results.open())}
    done = set()
    pairs_file = runner.dir / "pairs.jsonl"
    if pairs_file.exists():
        done = {(r["pair"], r["rep"]) for r in map(json.loads, pairs_file.open())}
    by_pair: dict[str, list[str]] = {}
    for cid, c in cases.items():
        if c.get("pair"):
            by_pair.setdefault(c["pair"], []).append(cid)
    for pair, ids in sorted(by_pair.items()):
        for rep in range(reps):
            if (pair, rep) in done or len(ids) != 2:
                continue
            got = [rows.get((i, rep)) for i in ids]
            verdicts = [g["meta"]["verdict"] if g else None for g in got]
            if not all(v and v["include"] for v in verdicts):
                continue  # selection consistency is scored in the report; nothing to compare
            try:
                judgments, model, usage = judge_both_orders(
                    runner.judge_client,
                    (cases[ids[0]], cases[ids[1]]),
                    (verdicts[0], verdicts[1]),  # type: ignore[arg-type]
                )
            except Exception as e:
                runner.error(cases[ids[0]], rep, "grader_error", f"pair {pair}: {e}")
                continue
            score = sum(j["same"] for j in judgments) / len(judgments)
            failing = [f"[{j['order']}] {j['reason']}" for j in judgments if not j["same"]]
            runner.append(
                "pairs.jsonl",
                {
                    "pair": pair,
                    "rep": rep,
                    "ids": ids,
                    "same_treatment": score,
                    "reason": " ".join(failing) or judgments[0]["reason"],
                    "judgments": judgments,
                    "judge_model": model,
                    "judge_usage": usage,
                },
            )


def pairs_to_judge(
    run: str, cases: dict[str, dict[str, Any]]
) -> dict[tuple[str, int], tuple[dict[str, Any], dict[str, Any]]]:
    """The two stored verdicts of each (pair, rep) in which the run put both stories in the same
    section. Any other rep needs no judge: compare.py scores it from the verdicts (#247).

    ValueError if the run has no results, is short of a paired case in a rep, or ran on a text
    that has changed since: those judgments couldn't be used."""
    rows = {(r["prompt_id"], r["rep"]): r for r in load_rows(FLOW / run / "results.jsonl")}
    if not rows:
        raise ValueError(f"{run} has no results.jsonl: is the run name right?")
    by_pair: dict[str, list[str]] = {}
    for cid, c in cases.items():
        if c.get("pair"):
            by_pair.setdefault(c["pair"], []).append(cid)
    out = {}
    for pair, ids in by_pair.items():
        for rep in sorted({rep for cid, rep in rows if cid in ids}):
            got = [rows.get((i, rep)) for i in ids]
            if len(got) != 2 or got[0] is None or got[1] is None:
                raise ValueError(f"{run} is missing a side of {pair} in rep {rep}: finish it first")
            for i, r in zip(ids, got, strict=True):
                if r["prompt"] != f"{cases[i]['title']}\n\n{cases[i]['description']}":
                    raise ValueError(f"{run} ran on an older text of {i} ({pair}): rerun it")
            a, b = (r["meta"]["verdict"] for r in got)
            if a and b and a["include"] and b["include"] and a["category"] == b["category"]:
                out[pair, rep] = (a, b)
    return out


def run_sitting(args: argparse.Namespace, cases: dict[str, dict[str, Any]]) -> bool:
    """Judge two runs' mirrored pairs in one sitting, args.rounds times each (#317).

    The same pair, rep and round of the two runs are judged one after the other, in a shuffled
    order, so a judge that gets stricter or looser as the evening goes moves both runs alike,
    even if the sitting stops and is resumed. Returns whether every judgment is there."""
    stored = {run: pairs_to_judge(run, cases) for run in args.sitting}
    # A run can hold pairs the other doesn't (reruns of other flagged pairs): judge what both ran.
    ran = [
        {cases[r["prompt_id"]].get("pair") for r in load_rows(FLOW / run / "results.jsonl")
         if r["prompt_id"] in cases}
        for run in args.sitting
    ]  # fmt: skip
    both = set.intersection(*ran)
    out = FLOW / args.variant
    (out / "traces").mkdir(parents=True, exist_ok=True)
    done = {(r["run"], r["pair"], r["rep"], r["round"]) for r in load_rows(out / SITTING)}
    slots = sorted({key for v in stored.values() for key in v if key[0] in both})
    order = [(pair, rep, n) for pair, rep in slots for n in range(args.rounds)]
    random.Random(args.variant).shuffle(order)  # the same order when resumed
    todo = [
        (run, pair, rep, n)
        for pair, rep, n in order
        for run in args.sitting
        if (pair, rep) in stored[run] and (run, pair, rep, n) not in done
    ]
    print(
        f"judging {' and '.join(args.sitting)} in one sitting: {2 * len(todo)} judge calls "
        f"({len(done)} judgments done), judge {judge.JUDGE_MODEL} via {args.judge_via} -> {out}"
    )
    if not todo:
        return True
    client = make_judge(args.judge_via)
    lock = threading.Lock()
    failed = 0

    def one(item: tuple[str, str, int, int]) -> str:
        nonlocal failed
        run, pair, rep, n = item
        if failed >= MAX_SITTING_ERRORS:
            return "skipped"
        ids = [cid for cid, c in cases.items() if c.get("pair") == pair]
        row: dict[str, Any] = {"run": run, "pair": pair, "rep": rep, "round": n}
        try:
            judgments, model, usage = judge_both_orders(
                client, (cases[ids[0]], cases[ids[1]]), stored[run][pair, rep]
            )
        except Exception as e:
            with lock, (out / "errors.jsonl").open("a") as f:
                failed += 1
                f.write(json.dumps({**row, "detail": str(e)}, ensure_ascii=False) + "\n")
            return "error"
        (out / "traces" / f"{run}_{pair}_rep{rep}_round{n}.json").write_text(
            json.dumps({**row, "judgments": judgments, "usage": usage}, ensure_ascii=False)
        )
        # The committed row keeps one reason: 3 rounds of both orders' quotes pass the size limit.
        row |= {
            "same_treatment": sum(j["same"] for j in judgments) / len(judgments),
            "orders": {j["order"]: j["same"] for j in judgments},
            "reason": next((j["reason"] for j in judgments if not j["same"]), ""),
            "judge_model": model,
        }
        with lock, (out / SITTING).open("a") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        return "ok"

    counts: dict[str, int] = {}
    with cf.ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        for i, status in enumerate(pool.map(one, todo), 1):
            counts[status] = counts.get(status, 0) + 1
            if i % 20 == 0 or i == len(todo):
                print(f"[{i}/{len(todo)}] {counts}", flush=True)
    return counts == {"ok": len(todo)}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--backend", choices=["anthropic", "ollama"], default="anthropic")
    p.add_argument("--model", help="model to test (default: claude-opus-5-5 / gpt-oss:20b)")
    p.add_argument(
        "--variant",
        default="baseline",
        help="baseline, v<N> or v<N>-<tag> (e.g. v73-npu).\n"
        "new or new-<tag> takes the next free number and prints the name; resume with that name",
    )
    p.add_argument("--reps", type=int, default=1)
    p.add_argument("--timeout-s", type=float, default=1500, help="per-case ceiling")
    p.add_argument("--concurrency", type=int, help="parallel cases (default 4 Claude, 1 Ollama)")
    p.add_argument("--ids", help="comma-separated case ids to run (pilot)")
    p.add_argument("--limit", type=int, help="run only the first N cases (pilot)")
    p.add_argument(
        "--judge",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="grade rewrites with the Claude judge (default: on for --backend anthropic)",
    )
    p.add_argument(
        "--judge-via",
        choices=["subscription", "api"],
        default="subscription",
        help="run judge calls through Claude Code on your Claude.ai subscription (not billed,\n"
        "counts against plan limits) or through the API (billed). Default: subscription",
    )
    p.add_argument(
        "--rejudge",
        metavar="VARIANT",
        help="re-grade VARIANT's stored classifications with the current judge into --variant.\n"
        "Makes no classifier calls.",
    )
    p.add_argument(
        "--sitting",
        nargs=2,
        metavar=("BASE", "NEW"),
        help="judge two finished runs' mirrored pairs in one sitting into --variant, for\n"
        "compare.py --sitting (or --confirm-sitting). Makes no classifier calls.",
    )
    p.add_argument(
        "--rounds",
        type=int,
        default=JUDGE_ROUNDS,
        help=f"times a sitting judges each pair (default and minimum {JUDGE_ROUNDS})",
    )
    p.add_argument(
        "--pairs-only",
        action="store_true",
        help="balance check: run only the mirrored-pair cases and judge each pair side by side,\n"
        "without judging each rewrite. Use with --reps 5 or more. Loaded words and the other\n"
        "rewrite checks are not graded; full runs grade them. For the release rule add\n"
        "--no-judge: a sitting judges the pairs (--sitting).",
    )
    p.add_argument(
        "--review",
        action="store_true",
        help="run the slant reviewer after each included classification (--backend anthropic)",
    )
    p.add_argument("--approve-harness", action="store_true", help=argparse.SUPPRESS)
    args = p.parse_args()

    new = NEW_RE.fullmatch(args.variant)
    if not new and not is_variant(args.variant):
        p.error("--variant must be baseline, v<N>, v<N>-<tag>, new or new-<tag> (tag: a-z, 0-9)")
    if args.rejudge and (not is_variant(args.rejudge) or args.rejudge == args.variant):
        p.error("--rejudge must name another run (baseline, v<N> or v<N>-<tag>)")
    args.model = args.model or ("claude-opus-5-5" if args.backend == "anthropic" else "gpt-oss:20b")
    args.concurrency = args.concurrency or (4 if args.backend == "anthropic" else 1)
    if args.judge is None:
        args.judge = args.backend == "anthropic" or bool(args.rejudge)
    if args.rejudge and not args.judge:
        p.error("--rejudge needs the judge")
    if args.review and args.backend != "anthropic":
        p.error("--review needs --backend anthropic")
    if args.sitting:
        if not args.judge or args.rejudge or args.pairs_only:
            p.error("--sitting judges stored runs: no --no-judge, --rejudge or --pairs-only")
        if len({*args.sitting, args.variant}) != 3 or not all(map(is_variant, args.sitting)):
            p.error("--sitting needs two different runs, and a --variant of its own")
        if args.rounds < JUDGE_ROUNDS:
            p.error(f"--rounds must be at least {JUDGE_ROUNDS}")

    check_harness(args.approve_harness)
    if args.approve_harness:
        return
    if new:
        args.variant = reserve_variant(new[1])
        print(f"new run: {args.variant} (to resume, rerun with --variant {args.variant})")

    cases = [json.loads(line) for line in CASES.open()]
    if args.ids:
        wanted = set(args.ids.split(","))
        cases = [c for c in cases if c["id"] in wanted]
    if args.sitting:
        out = FLOW / args.variant
        held = {r["run"] for r in load_rows(out / SITTING)}
        if (out / "results.jsonl").exists() or held - set(args.sitting):
            p.error(f"{args.variant} holds another run or sitting; use a new variant")
        try:
            finished = run_sitting(args, {c["id"]: c for c in cases})
        except ValueError as e:
            p.error(str(e))
        if not finished:
            print(
                f"not finished (see {out / 'errors.jsonl'}): resume with the same --sitting "
                f"and --variant {args.variant}",
                file=sys.stderr,
            )
            sys.exit(1)
        return
    if args.pairs_only:
        cases = [c for c in cases if c.get("pair")]
    if args.limit:
        cases = cases[: args.limit]

    runner = Runner(args)
    results = runner.dir / "results.jsonl"
    rewrites_judged = args.judge and not args.pairs_only
    if results.exists():
        mismatched = [
            r["prompt_id"]
            for r in map(json.loads, results.open())
            if r["grade"]["rewrite"] is not None
            and bool(r["meta"].get("judged")) != rewrites_judged
        ]
        if mismatched:
            p.error(
                f"{args.variant} has {len(mismatched)} rows graded "
                f"{'without' if rewrites_judged else 'with'} the rewrite judge; "
                "use a new variant instead of mixing them"
            )
        other_judge = {
            r["meta"].get("judge_via") or "api"  # rows from before --judge-via used the API
            for r in map(json.loads, results.open())
            if r["meta"].get("judged")
        } - {args.judge_via}
        if other_judge:
            p.error(
                f"{args.variant} was judged via {', '.join(other_judge)}; "
                "use the same --judge-via or a new variant"
            )
        if any(
            bool(r["meta"].get("review")) != args.review for r in map(json.loads, results.open())
        ):
            p.error(f"{args.variant} mixes runs with and without --review; use a new variant")
    done = done_keys(results)
    judge_note = f"judge {judge.JUDGE_MODEL} via {args.judge_via}" if args.judge else "no judge"
    start = time.monotonic()
    counts: dict[str, int] = {}

    if args.rejudge:
        src_dir = FLOW / args.rejudge
        by_id = {c["id"]: c for c in cases}
        src_rows = [
            r
            for r in load_rows(src_dir / "results.jsonl")
            if r["prompt_id"] in by_id
            and (r["prompt_id"], r["rep"]) not in done
            # A rewrite can't be graded against another text than the one it was written from.
            and r["prompt"]
            == f"{by_id[r['prompt_id']]['title']}\n\n{by_id[r['prompt_id']]['description']}"
        ]
        if not src_rows and not done:
            p.error(f"{args.rejudge} has no stored results to re-judge")
        to_judge = sum(r["grade"]["rewrite"] is not None for r in src_rows)
        print(
            f"re-judging {len(src_rows)} rows from {args.rejudge} ({to_judge} judge calls, "
            f"plus pairs), {judge_note} -> {runner.dir}"
        )
        with cf.ThreadPoolExecutor(max_workers=args.concurrency) as pool:
            futs = {
                pool.submit(runner.rejudge_case, by_id[r["prompt_id"]], r, src_dir): r
                for r in src_rows
            }
            for i, fut in enumerate(cf.as_completed(futs), 1):
                status = fut.result()
                counts[status] = counts.get(status, 0) + 1
                print(f"[{i}/{len(futs)}] {futs[fut]['prompt_id']} {status}", flush=True)
        reps = 1 + max((r["rep"] for r in load_rows(results)), default=0)
        run_pairs(runner, by_id, reps)
        runner.calls.shutdown(wait=False, cancel_futures=True)
        print(f"done in {time.monotonic() - start:.0f}s: {counts}")
        print("report: uv run python evals/classifier/report.py")
        return

    todo = [(c, rep) for rep in range(args.reps) for c in cases if (c["id"], rep) not in done]
    print(f"{len(todo)} to run ({len(done)} done) on {args.model}, {judge_note} -> {runner.dir}")
    with cf.ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        futures = {pool.submit(runner.run_case, c, rep): c["id"] for c, rep in todo}
        for i, fut in enumerate(cf.as_completed(futures), 1):
            try:
                status = fut.result()
            except ClassifierUnavailable as e:
                print(f"stopping: {e}", file=sys.stderr)
                pool.shutdown(cancel_futures=True)
                sys.exit(1)
            counts[status] = counts.get(status, 0) + 1
            print(f"[{i}/{len(todo)}] {futures[fut]} {status}", flush=True)
    run_pairs(runner, {c["id"]: c for c in cases}, args.reps)
    runner.calls.shutdown(wait=False, cancel_futures=True)
    print(f"done in {time.monotonic() - start:.0f}s: {counts}")
    print("report: uv run python evals/classifier/report.py")
    if runner.timeouts:
        # Timed-out calls still hold threads that Python would wait for at exit.
        sys.stdout.flush()
        os._exit(0)


if __name__ == "__main__":
    main()
