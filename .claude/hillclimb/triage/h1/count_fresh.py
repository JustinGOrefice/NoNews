"""Fetch all feeds (no model calls), prefilter titles, drop items already in cases.jsonl."""
import json, sys
from datetime import UTC, datetime
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from nonews.sources import SOURCES
from nonews.fetch import fetch_source
from nonews.prefilter import prefilter_reason

cases = Path("evals/classifier/cases.jsonl")
seen = {json.loads(l)["title"].strip().lower() for l in cases.open()}
now = datetime.now(UTC)
out, pre, dup = [], 0, 0
with ThreadPoolExecutor(6) as pool:
    for s, res in zip(SOURCES, pool.map(lambda s: (lambda: fetch_source(s, now)), SOURCES)):
        try: arts = res()
        except Exception as e: print("ERR", s.id, e, file=sys.stderr); continue
        n = 0
        for a in arts:
            if a.title.strip().lower() in seen: dup += 1; continue
            if prefilter_reason(a.title): pre += 1; continue
            out.append({"id": a.id, "source_id": a.source_id, "title": a.title,
                        "description": a.description, "published": a.published_at.date().isoformat(), "url": a.url})
            n += 1
        print(f"{s.id}: {len(arts)} fetched, {n} usable")
print(f"usable {len(out)}, prefiltered {pre}, already in test set {dup}")
Path(sys.argv[1]).write_text("".join(json.dumps(r) + "\n" for r in out))
