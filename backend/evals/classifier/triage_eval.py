"""Experiment: a local model as a fast pre-filter (triage) in front of the Claude classifier.

The triage model only answers keep or drop. Kept articles would go on to Claude, so the
cost that matters is good stories wrongly dropped; every reject it drops is a Claude call
saved. Unusable replies count as keep (fail open), as a real pre-filter would treat them.

From backend/, with a local server speaking Ollama's /api/chat (for the NPU, start
winrelay.py first and point OLLAMA_API_BASE at it):
    OLLAMA_API_BASE=http://127.0.0.1:11435 uv run python evals/classifier/triage_eval.py \\
        --model Qwen3-4B-Instruct-2507-NPU --prompt policy --variant t1

Results go to .claude/hillclimb/triage/<variant>/results.jsonl. Rerunning resumes.
Not part of the approved harness: it never changes run_eval.py's grading.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, get_args

import httpx

from nonews.classify import SYSTEM_PROMPT, RejectReason, build_user_message
from nonews.ollama import DEFAULT_BASE_URL, json_object_text

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from run_eval import CASES, SOURCES_BY_ID, article_for  # noqa: E402

OUT = HERE.parents[2] / ".claude" / "hillclimb" / "triage"
REASONS = list(get_args(RejectReason))
DROP_REASONS = set(REASONS) - {"none"}
# Reasons the first pass may give but not act on: "too thin to judge" is a call for the
# stronger editor. Qwen3.5-4B lost a deep dive with a teaser summary this way (t6, t7).
DEFER_REASONS = {"insufficient_information"}

ANSWER = (
    'Reply with only a JSON object: {"keep": true or false, "reason": "..."}. '
    f"reason is one of {json.dumps(REASONS)}: the reject reason when keep is false, "
    '"none" when keep is true.'
)

TRIAGE_TASK = f"""

## Your task here: first-pass triage only

You are the fast first pass. Do not rewrite anything and do not choose a section. Decide only
whether the article could belong in NoNews. A stronger editor reviews every article you keep,
so dropping a story that belongs is far worse than keeping one that does not. Drop it only
when it clearly falls under one of the reject reasons above. This replaces "When in doubt,
reject": here, when in doubt, keep.

{ANSWER}"""

SHORT_PROMPT = f"""You are the fast first-pass filter for NoNews, a calm, apolitical news app.
You see one article: its source, headline, and feed summary. Decide only whether it could
belong in NoNews. A stronger editor reviews everything you keep, so dropping a story that
belongs is far worse than keeping one that doesn't. When in doubt, keep.

KEEP stories in one of these sections:
- decisions: a final, enacted decision by a government, court, regulator, legislature, or
  international body that changes people's lives (a law passed, a ruling, a rule taking
  effect, a budget adopted, certified election results).
- good_news: people or communities doing something constructive with a real, specific result.
- deep_dives: explanatory or investigative pieces about science, technology, history,
  economics, or how systems work.
- sports: results of significant competitions, records, achievements, and decisions by
  leagues and governing bodies.

DROP only when the article is clearly one of these:
- celebrity: celebrities' or athletes' personal lives.
- drama_conflict: public figures attacking each other, feuds, polls, race calls, predictions.
- sensational: clickbait or outrage framing.
- opinion: op-eds, editorials, columns, advocacy.
- partisan_framing: the facts cannot be separated from one side's framing.
- unverified_claims: rumors or unconfirmed allegations.
- trivial: no lasting significance (plans and proposals not yet decided, corrections,
  internal appointments, minor deaths).
- commercial: product launches, deals, funding, company announcements.
- crime_or_tragedy_spectacle: individual crimes or disasters covered for shock.
- insufficient_information: too thin to say anything, or a roundup of unrelated stories.

{ANSWER}"""

# "When in doubt, keep" made small models keep stories the policy's own rulings settle (t8
# kept 26 trivial rejects). This names those rulings as clear drops; it adds no new rule.
RULINGS = """

These are clear drops under the rulings above, even when the source is official or the topic
is important: not yet decided (an announced plan, a proposal, a draft, a rule open for comment,
a bill passed by one chamber only, a postponement or a vote put off) -> trivial; a correction to
an earlier document -> trivial; a leadership election inside a party or chamber, an internal
appointment or retirement -> trivial; the death of a minor figure -> trivial; a roundup of
unrelated stories -> insufficient_information; in sport, anything that is not a result, record,
achievement or decision by a league or governing body (injury updates, comments on a coach's
job, interim rankings, previews, betting or fantasy advice, rumors) -> trivial."""

PROMPTS = {
    "policy": SYSTEM_PROMPT + TRIAGE_TASK,
    "rulings": SYSTEM_PROMPT + TRIAGE_TASK + RULINGS,
    "short": SHORT_PROMPT,
}


def answer_text(message: dict[str, Any]) -> str:
    """The reply's JSON text. Lemonade files a reasoning model's whole reply under "thinking"
    when the model never closes its thinking, leaving content empty; then the answer is the
    last JSON object in the thinking (earlier braces quote the prompt's format)."""
    content = message.get("content") or ""
    if "{" in content:
        return json_object_text(content)
    thinking = message.get("thinking") or ""
    start, end = thinking.rfind("{"), thinking.rfind("}")
    return thinking[start : end + 1] if 0 <= start < end else content


def triage(
    http: httpx.Client, args: argparse.Namespace, system: str, case: dict[str, Any]
) -> dict[str, Any]:
    """One triage call. keep is True unless the model clearly answered keep=false."""
    user = build_user_message(article_for(case), SOURCES_BY_ID[case["source_id"]])
    if args.no_think:
        user += " /no_think"  # Qwen3 models skip reasoning; Lemonade ignores `think`
    messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    if args.prefill_think:
        # Start the reply with an empty, closed thinking block so the model cannot reason.
        # /no_think alone did not always hold for Qwen3.5-4B (t5), and Lemonade ignores both
        # `think` and enable_thinking. Ollama's /api/chat won't continue an assistant turn,
        # so this goes to Lemonade's OpenAI-style endpoint.
        path = "/api/v1/chat/completions"
        body: dict[str, Any] = {
            "model": args.model,
            "temperature": 0,
            "messages": [*messages, {"role": "assistant", "content": "<think>\n\n</think>\n\n"}],
        }
        if args.max_tokens:
            body["max_tokens"] = args.max_tokens
    else:
        path = "/api/chat"
        options: dict[str, Any] = {"temperature": 0}
        if args.max_tokens:
            options["num_predict"] = args.max_tokens
        body = {
            "model": args.model,
            "stream": False,
            "format": "json",
            "options": options,
            "messages": messages,
        }
    start = time.monotonic()
    error = None
    reply: dict[str, Any] = {}
    try:
        try:
            r = http.post(path, json=body)
        except httpx.TransportError as e:
            # Lost the server or relay: stop rather than record a fail-open "keep" for
            # every remaining case. Rerunning resumes from here.
            sys.exit(f"stopping at {case['id']}: {type(e).__name__}: {e}")
        r.raise_for_status()
        data = r.json()
        if args.prefill_think:
            msg = data["choices"][0]["message"]
            message = {"content": msg.get("content"), "thinking": msg.get("reasoning_content")}
            usage = {
                "input": data["usage"].get("prompt_tokens"),
                "output": data["usage"].get("completion_tokens"),
            }
        else:
            message = data["message"]
            usage = {"input": data.get("prompt_eval_count"), "output": data.get("eval_count")}
        reply = json.loads(answer_text(message))
    except (httpx.HTTPError, KeyError, TypeError, ValueError) as e:
        error, usage = f"{type(e).__name__}: {e}", {}
    # A drop must name a real reject reason. In t1 the model dropped a sports result with
    # reason "sports" (a section, not a reason); fail open on anything like that.
    dropped = (
        isinstance(reply, dict)
        and reply.get("keep") is False
        and reply.get("reason") in DROP_REASONS
        and not (args.defer_thin and reply.get("reason") in DEFER_REASONS)
    )
    if not error and not isinstance(reply.get("keep"), bool):
        error = f"no boolean keep in {reply!r}"[:200]
    return {
        "keep": not dropped,
        "reason": reply.get("reason") if isinstance(reply, dict) else None,
        "error": error,
        "latency_s": round(time.monotonic() - start, 2),
        "usage": usage,
    }


def summarize(rows: list[dict[str, Any]]) -> None:
    good = [r for r in rows if r["expected_include"]]
    bad = [r for r in rows if not r["expected_include"]]
    lost = [r for r in good if not r["keep"] and not r["drop_ok"]]
    caught = [r for r in bad if not r["keep"]]
    lat = sorted(r["latency_s"] for r in rows)
    print(f"cases {len(rows)}: {len(good)} should be kept, {len(bad)} should be dropped")
    print(f"good stories wrongly dropped: {len(lost)}/{len(good)}")
    for r in lost:
        print(f"    {r['id']}: dropped as {r['reason']}; expected {r['expected_categories']}")
    print(f"rejects dropped (Claude calls saved): {len(caught)}/{len(bad)}")
    print(f"errors (kept by default): {sum(1 for r in rows if r['error'])}")
    print(f"latency median {lat[len(lat) // 2]} s, p90 {lat[int(len(lat) * 0.9)]} s")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--model", required=True)
    p.add_argument("--prompt", choices=sorted(PROMPTS), default="policy")
    p.add_argument("--variant", required=True, help="t<N>")
    p.add_argument("--limit", type=int)
    p.add_argument("--no-think", action="store_true", help="append /no_think (Qwen3 models)")
    p.add_argument("--max-tokens", type=int, help="output budget (num_predict)")
    p.add_argument(
        "--prefill-think",
        action="store_true",
        help="pre-fill an empty <think></think> so reasoning models answer directly",
    )
    p.add_argument(
        "--defer-thin",
        action="store_true",
        help="keep articles dropped as insufficient_information (left to the classifier)",
    )
    args = p.parse_args()

    out = OUT / args.variant
    out.mkdir(parents=True, exist_ok=True)
    results = out / "results.jsonl"
    done = {json.loads(line)["id"] for line in results.open()} if results.exists() else set()
    cases = [json.loads(line) for line in CASES.open()][: args.limit]
    base = os.environ.get("OLLAMA_API_BASE", DEFAULT_BASE_URL)
    http = httpx.Client(base_url=base, timeout=httpx.Timeout(1800, connect=5))
    with results.open("a") as f:
        for i, case in enumerate(cases, 1):
            if case["id"] in done:
                continue
            exp = case["expected"]
            row = {
                "id": case["id"],
                "model": args.model,
                "prompt": args.prompt,
                "no_think": args.no_think,
                "max_tokens": args.max_tokens,
                "prefill_think": args.prefill_think,
                "defer_thin": args.defer_thin,
                "expected_include": exp["include"],
                "expected_categories": exp["categories"],
                # Borderline stories where a reject is also an accepted answer.
                "drop_ok": bool(exp.get("also_reject_reasons")),
                **triage(http, args, PROMPTS[args.prompt], case),
            }
            f.write(json.dumps(row) + "\n")
            f.flush()
            print(f"[{i}/{len(cases)}] {case['id']} keep={row['keep']} {row['latency_s']}s")
    summarize([json.loads(line) for line in results.open()])


if __name__ == "__main__":
    main()
