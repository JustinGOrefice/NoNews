"""Label held-out articles with the production Claude classifier: every NPU drop plus a
random 60 NPU keeps (seed 61). Waits for the NPU pass. Resumable.
Args: holdout_dir"""
import json, random, sys, time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from nonews.cli import load_env_file
from nonews.classify import Classifier
from nonews.costs import Meter
from nonews.fetch import RawArticle
from nonews.sources import SOURCES
from nonews.store import Store

d = Path(sys.argv[1])
fresh = [json.loads(l) for l in (d / "fresh.jsonl").open()]
while sum(1 for _ in (d / "npu.jsonl").open()) < len(fresh):
    time.sleep(30)
npu = {r["id"]: r for r in map(json.loads, (d / "npu.jsonl").open())}
drops = [a for a in fresh if not npu[a["id"]]["keep"]]
keeps = [a for a in fresh if npu[a["id"]]["keep"]]
sample = random.Random(61).sample(keeps, min(60, len(keeps)))
todo = drops + sample
print(f"NPU: {len(drops)} drops, {len(keeps)} keeps; labelling {len(todo)}", flush=True)

load_env_file()
clf = Classifier(batch=False, meter=Meter(Store(str(d / "costs.db"))))
by_id = {s.id: s for s in SOURCES}
out = d / "claude.jsonl"
done = {json.loads(l)["id"] for l in out.open()} if out.exists() else set()

def one(a):
    art = RawArticle(id=a["id"], source_id=a["source_id"], url=a["url"], title=a["title"],
                     description=a["description"],
                     published_at=datetime.fromisoformat(a["published"]).replace(tzinfo=UTC))
    v = clf.classify(art, by_id[a["source_id"]])
    return {"id": a["id"], "npu_keep": npu[a["id"]]["keep"], "npu_reason": npu[a["id"]]["reason"],
            "sampled_keep": a in sample, "verdict": v.model_dump() if v else None}

with out.open("a") as f, ThreadPoolExecutor(4) as pool:
    for i, row in enumerate(pool.map(one, [a for a in todo if a["id"] not in done]), 1):
        f.write(json.dumps(row) + "\n"); f.flush()
        v = row["verdict"]
        print(i, row["id"], "npu_keep", row["npu_keep"], "claude_include", v and v["include"], flush=True)
print("DONE", flush=True)
