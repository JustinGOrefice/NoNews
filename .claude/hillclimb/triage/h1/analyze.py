"""Summarize the held-out check and write disagreements to review.md. Args: holdout_dir"""
import json, sys
from collections import Counter
from pathlib import Path
d = Path(sys.argv[1])
fresh = {a["id"]: a for a in map(json.loads, (d / "fresh.jsonl").open())}
npu = [json.loads(l) for l in (d / "npu.jsonl").open()]
cl = {r["id"]: r for r in map(json.loads, (d / "claude.jsonl").open())}
drops = [r for r in npu if not r["keep"]]
keeps = [r for r in npu if r["keep"]]
errs = sum(1 for r in npu if r["error"])
lat = sorted(r["latency_s"] for r in npu)
unl = [r for r in drops if (cl.get(r["id"]) or {}).get("verdict") is None]
lost = [r for r in drops if (v := cl.get(r["id"], {}).get("verdict")) and v["include"]]
caught = [r for r in drops if (v := cl.get(r["id"], {}).get("verdict")) and not v["include"]]
samp = [r for r in cl.values() if r["sampled_keep"] and r["verdict"]]
samp_rej = [r for r in samp if not r["verdict"]["include"]]
est_missed = len(samp_rej) / len(samp) * len(keeps) if samp else float("nan")
print(f"articles {len(npu)}, NPU drops {len(drops)}, keeps {len(keeps)}, errors {errs}, median {lat[len(lat)//2]}s")
print(f"drops Claude includes (lost good stories): {len(lost)}; drops Claude rejects: {len(caught)}; unlabelled drops: {len(unl)}")
print(f"sampled keeps: {len(samp)}, of which Claude rejects {len(samp_rej)} ({len(samp_rej)/max(len(samp),1):.0%})")
print(f"estimated rejects among all keeps: {est_missed:.0f}; est. catch rate {len(caught)/(len(caught)+est_missed):.0%}")
print("NPU drop reasons:", Counter(r["reason"] for r in drops).most_common())
print("Claude reasons on NPU drops:", Counter(cl[r["id"]]["verdict"]["reject_reason"] for r in caught).most_common())
def block(r):
    a, v = fresh[r["id"]], cl[r["id"]]["verdict"]
    return (f"### {a['title']}\n`{r['id']}` · {a['source_id']} · {a['url']}\n\n{a['description']}\n\n"
            f"- NPU: {'keep' if r['keep'] else 'drop'} ({r['reason']})\n"
            f"- Claude: {'include' if v['include'] else 'reject'} · {v['category']} · {v['reject_reason']}"
            + (f" · \"{v['neutral_headline']}\"" if v['include'] else "") + "\n")
md = ["# Held-out check of t9: disagreements\n",
      "## NPU dropped, Claude included (possible lost good stories)\n", *map(block, lost),
      "## Sampled NPU keeps that Claude rejected (missed rejects; context only)\n", *map(block, [r for r in npu if r["id"] in {x['id'] for x in samp_rej}])]
(d / "review.md").write_text("\n".join(md))
