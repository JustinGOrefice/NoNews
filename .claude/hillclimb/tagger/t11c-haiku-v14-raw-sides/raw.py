"""Policy v1.4 on the tagger's election cases with normalize's "voters" rule switched off, so
the side tags are the model's own: does the prompt's side rule hold without the code?

argv: backend dir, output dir, reps
"""

import concurrent.futures as cf
import importlib.util
import json
import sys
from pathlib import Path

backend, out, reps = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3])
sys.path.insert(0, str(backend / "src"))
spec = importlib.util.spec_from_file_location("ev", backend / "evals/tagger/run_tagger_eval.py")
ev = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ev)


def raw_normalize(tags, section):
    return tags  # every case here is a Decision: keep the model's tags as given


ev.normalize = raw_normalize
own = [json.loads(line) for line in (backend / "evals/tagger/cases.jsonl").read_text().splitlines()]
client = ev.Subscription("claude-haiku-5-5", "low")


def work(item):
    case, rep = item
    tags, _ = client.tag(ev.article_of(case), "decisions")
    return {
        "id": case["id"], "rep": rep, "section": "decisions", "model": "claude-haiku-5-5",
        "via": "subscription", "effort": "low", "task": "tags", "prompt_sha": ev.PROMPT_SHA,
        "tags": tags.model_dump(), "usage": {},
    }


rows = []
with cf.ThreadPoolExecutor(4) as pool:
    rows = list(pool.map(work, [(c, rep) for rep in range(reps) for c in own]))
out.mkdir(parents=True, exist_ok=True)
(out / "results.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
text = ev.summarize(rows, {c["id"]: c for c in own}, "")
(out / "summary.txt").write_text(
    "Policy v1.4 on the 15 tagger cases with normalize's voters rule off (raw side tags), "
    f"{reps} reps, Haiku on the subscription. Run with raw.py.\n\n" + text + "\n"
)
print(text)
