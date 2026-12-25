"""Record the scenario's traffic from the live services into tests/fixtures/recorded/.

    cd backend && VIRTUAL_ENV= uv run python -m tests.integration.record

Needs OPENSTATES_API_KEY, CONGRESS_API_KEY and COURTLISTENER_TOKEN in backend/.env. Makes no
Claude calls (they're scripted). Takes a few minutes: Open States requests are spaced out.
Recording replaces http.json.gz, meta.json and feeds/, and leaves the rest of the folder alone
(gazette/ holds pages saved by hand). The news outlet's feed isn't recorded: it's made up, in
scenario.py, so no outlet's text is kept (#440). Its stories' document lookups are recorded.
The tests' expectations may then need updating.
"""

from __future__ import annotations

import gzip
import hashlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.response import addinfourl

import httpx

from nonews import fetch
from nonews.cli import load_env_file
from nonews.store import Store
from tests.integration import scenario
from tests.integration.recordings import DIR, request_key, respond

KEYS = ("OPENSTATES_API_KEY", "CONGRESS_API_KEY", "COURTLISTENER_TOKEN")
# Documents can quote a private person's address (an AG opinion's requester, say): the
# fixtures are public, so no email address is saved. Not image names like logo@2x.png.
EMAIL = r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.(?!(?i:png|jpe?g|gif|svg|webp)\b)[A-Za-z]{2,}"
REMOVED = "[email removed]"


def scrub(value: Any) -> Any:
    """The value with every email address in its strings replaced."""
    if isinstance(value, str):
        return re.sub(EMAIL, REMOVED, value)
    if isinstance(value, bytes):
        return re.sub(EMAIL.encode(), REMOVED.encode(), value)
    if isinstance(value, list):
        return [scrub(v) for v in value]
    if isinstance(value, dict):
        return {k: scrub(v) for k, v in value.items()}
    return value


class Recorder(httpx.BaseTransport):
    def __init__(self) -> None:
        self.live = httpx.HTTPTransport()
        self.saved: dict[str, dict[str, Any]] = {}

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        response = self.live.handle_request(request)
        content = response.read()
        try:
            body, text = json.loads(content), None
        except ValueError:
            body, text = None, content.decode(errors="replace")
        saved = {"status": response.status_code, "json": scrub(body), "text": scrub(text)}
        self.saved[request_key(request)] = saved
        # The pipeline sees what will be replayed, so a request it builds from a response
        # (from a scrubbed field, say) is one the recording has.
        return respond(saved, request)


def save(
    folder: Path, http: dict[str, dict[str, Any]], feeds: dict[str, bytes], now: datetime
) -> None:
    """Replace the recording in folder: http.json.gz, meta.json and feeds/. Nothing else there
    is touched: recorded/ also holds pages saved by hand (the Canada Gazette's, in gazette/)."""
    shutil.rmtree(folder / "feeds", ignore_errors=True)  # its file names come from the URLs
    (folder / "feeds").mkdir(parents=True)
    names = {}
    for url, payload in feeds.items():
        name = hashlib.sha256(url.encode()).hexdigest()[:12] + ".xml"
        (folder / "feeds" / name).write_bytes(payload)
        names[url] = name
    text = json.dumps(http, indent=1, sort_keys=True) + "\n"
    # Compressed: Open States answers are large. Read it with zcat.
    (folder / "http.json.gz").write_bytes(gzip.compress(text.encode(), mtime=0))
    meta = {"now": now.isoformat(), "feeds": names}
    (folder / "meta.json").write_text(json.dumps(meta, indent=1, sort_keys=True) + "\n")


def main() -> int:
    load_env_file()
    missing = [k for k in KEYS if not os.environ.get(k)]
    if missing:
        sys.stderr.write(f"missing in backend/.env: {', '.join(missing)}\n")
        return 1
    keys = {k: os.environ[k] for k in KEYS}
    real_urlopen = fetch._OPENER.open
    feeds: dict[str, bytes] = {}

    def urlopen(req: Any, timeout: float | None = None) -> addinfourl:
        with real_urlopen(req, timeout=timeout) as resp:
            payload: bytes = scrub(resp.read())  # as it will be replayed
        if resp.status == 200:  # anything else is a source error, and nothing is saved
            feeds[req.full_url] = payload
        return addinfourl(io.BytesIO(payload), resp.headers, req.full_url, resp.status)

    recorder = Recorder()
    now = datetime.now(UTC).replace(microsecond=0)
    with tempfile.TemporaryDirectory() as tmp:
        report, _ = scenario.run(
            Store(Path(tmp) / "record.db"),
            now=now,
            # Generous: a slow search (GovInfo, CourtListener) shouldn't cost a whole recording.
            http=httpx.Client(transport=recorder, timeout=120),
            urlopen=urlopen,
            keys=keys,
            gap_s=12.0,
            sleep=time.sleep,
        )

    if report.source_errors or report.documents_failed:
        sys.stderr.write(f"not saved: a service failed: {report.source_errors}\n")
        return 1

    # Never keep a key: they only go in headers, but check every byte before saving.
    blobs = [json.dumps(recorder.saved).encode(), *feeds.values()]
    if any(keys[k].encode() in blob for k in KEYS for blob in blobs):
        sys.stderr.write("a key appeared in a response; nothing was saved\n")
        return 1

    save(DIR, recorder.saved, feeds, now)
    sys.stdout.write(f"recorded {len(recorder.saved)} requests, {len(feeds)} feeds at {now}\n")
    sys.stdout.write(f"{ {k: v for k, v in vars(report).items() if v} }\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
