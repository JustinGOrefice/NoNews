"""Baseline: tagging policy v1.3 (origin/main) and its schema (no "voters" body) on the
tagger's election cases, through the eval's subscription path. Scratch only.

argv: backend dir, old policy file, output file, reps
"""

import concurrent.futures as cf
import importlib.util
import json
import re
import sys
from pathlib import Path

backend, old_policy, out, reps = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), int(sys.argv[4])
sys.path.insert(0, str(backend / "src"))
spec = importlib.util.spec_from_file_location("ev", backend / "evals/tagger/run_tagger_eval.py")
ev = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ev)

ev.TAG_PROMPT = re.sub(r"<!--.*?-->\s*", "", old_policy.read_text(), flags=re.DOTALL)
schema = ev.tag_schema()
body = schema["properties"]["body"]
body["enum"] = [b for b in body["enum"] if b != "voters"]
ev.tag_schema = lambda: schema

own = [json.loads(line) for line in (backend / "evals/tagger/cases.jsonl").read_text().splitlines()]
client = ev.Subscription("claude-haiku-5-5", "low")


def work(item):
    case, rep = item
    tags, _ = client.tag(ev.article_of(case), "decisions")
    return {"id": case["id"], "rep": rep, "tags": tags.model_dump()}


rows = []
with cf.ThreadPoolExecutor(4) as pool:
    for r in pool.map(work, [(c, rep) for rep in range(reps) for c in own]):
        rows.append(r)
out.write_text("".join(json.dumps(r) + "\n" for r in rows))
cases = {c["id"]: c for c in own}
print(ev.summarize(rows, cases, ""))
