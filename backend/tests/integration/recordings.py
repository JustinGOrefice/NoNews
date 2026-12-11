"""Recorded HTTP traffic: saved by record.py from the live services, replayed by the tests.

Each HTTP exchange is stored as its request (method, URL, query, JSON body) and its response
(status and body). Request headers, where the API keys go, are never stored.
"""

from __future__ import annotations

import gzip
import io
import json
from dataclasses import dataclass, field
from email.message import Message
from pathlib import Path
from typing import Any
from urllib.response import addinfourl

import httpx

DIR = Path(__file__).parent.parent / "fixtures" / "recorded"


def request_key(request: httpx.Request) -> str:
    """What identifies a request, whatever the order of its query or body fields."""
    body: Any = None
    if request.content:
        body = json.loads(request.content)
    url = request.url
    return json.dumps(
        [
            request.method,
            f"{url.scheme}://{url.host}{url.path}",
            sorted(url.params.multi_items()),
            body,
        ],
        sort_keys=True,
    )


def respond(saved: dict[str, Any], request: httpx.Request) -> httpx.Response:
    """The response a saved exchange replays as: its status and body, nothing else."""
    if saved["json"] is not None:
        return httpx.Response(saved["status"], json=saved["json"], request=request)
    return httpx.Response(saved["status"], text=saved["text"], request=request)


@dataclass
class Recordings:
    now: str = ""
    http: dict[str, dict[str, Any]] = field(default_factory=dict)
    feeds: dict[str, str] = field(default_factory=dict)  # feed URL: file name under feeds/

    @classmethod
    def load(cls) -> Recordings:
        meta = json.loads((DIR / "meta.json").read_text())
        return cls(
            now=meta["now"],
            http=json.loads(gzip.decompress((DIR / "http.json.gz").read_bytes())),
            feeds=meta["feeds"],
        )

    # --- replay -------------------------------------------------------------------------------

    def transport(self) -> httpx.MockTransport:
        def handle(request: httpx.Request) -> httpx.Response:
            key = request_key(request)
            if key not in self.http:
                raise AssertionError(
                    f"no recording for {key}: the pipeline made a request the recording didn't. "
                    "Re-record: uv run python -m tests.integration.record"
                )
            return respond(self.http[key], request)

        return httpx.MockTransport(handle)

    def urlopen(self, req: Any, timeout: float | None = None) -> addinfourl:
        url = req.full_url if hasattr(req, "full_url") else str(req)
        if url not in self.feeds:
            raise AssertionError(f"no recorded feed for {url}")
        payload = (DIR / "feeds" / self.feeds[url]).read_bytes()
        return addinfourl(io.BytesIO(payload), Message(), url, 200)  # only 200s are recorded
