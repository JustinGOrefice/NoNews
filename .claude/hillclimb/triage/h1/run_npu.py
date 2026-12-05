"""t9's triage setup on fresh, unlabelled articles. Resumable. Args: fresh.jsonl out.jsonl"""
import argparse, json, os, sys
from pathlib import Path
import httpx
sys.path.insert(0, "evals/classifier")
import triage_eval as te

src, dst = Path(sys.argv[1]), Path(sys.argv[2])
args = argparse.Namespace(model="Qwen3.5-4B-NPU", prompt="rulings", no_think=False,
                          max_tokens=1500, prefill_think=True, defer_thin=True)
done = {json.loads(l)["id"] for l in dst.open()} if dst.exists() else set()
cases = [json.loads(l) for l in src.open()]
http = httpx.Client(base_url=os.environ["OLLAMA_API_BASE"], timeout=httpx.Timeout(1800, connect=5))
with dst.open("a") as f:
    for i, c in enumerate(cases, 1):
        if c["id"] in done: continue
        row = {"id": c["id"], **te.triage(http, args, te.PROMPTS[args.prompt], c)}
        f.write(json.dumps(row) + "\n"); f.flush()
        print(f"[{i}/{len(cases)}] {c['id']} keep={row['keep']} {row['reason']} {row['latency_s']}s", flush=True)
print("DONE")
