"""Relay from WSL2 to a model server on Windows localhost, for running evals on the NPU.

WSL2 cannot see an AMD Ryzen AI NPU, so the model runs in Windows under AMD Lemonade
Server (https://lemonade-server.ai). Lemonade listens on Windows localhost:13305, which
WSL2 cannot reach, and Windows Firewall blocks the WSL adapter if Lemonade binds to it.
This relay listens in WSL and replays each request with Windows' own curl.exe, which can
reach Windows localhost. No firewall or Lemonade setting changes. It handles the
non-streaming JSON calls the classifier makes, nothing more.

Lemonade speaks Ollama's /api/chat, so OllamaClassifier works with it unchanged.

Setup (Windows side, once):
    winget install AMD.LemonadeServer
    lemonade backends install ryzenai-llm:npu
    lemonade pull Qwen3-4B-Instruct-2507-NPU

Run (from backend/):
    python3 evals/classifier/winrelay.py &          # listens on 127.0.0.1:11435
    OLLAMA_API_BASE=http://127.0.0.1:11435 uv run python evals/classifier/run_eval.py \\
        --backend ollama --model Qwen3-4B-Instruct-2507-NPU --variant v<N> --no-judge

On a 32 GB Ryzen AI 9 365, gpt-oss-20b-NPU and Phi-4-NPU fail to load ("Not enough video
memory"); Qwen3-4B-Instruct-2507-NPU runs. See .claude/hillclimb/classifier/v53/change.md.
"""

from __future__ import annotations

import argparse
import errno
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

CURL = "/mnt/c/Windows/system32/curl.exe"


def make_handler(target: str) -> type[BaseHTTPRequestHandler]:
    class Relay(BaseHTTPRequestHandler):
        def _forward(self) -> None:
            body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            cmd = [CURL, "-s", "-X", self.command, "-H", "Content-Type: application/json"]
            cmd += ["-w", "\n%{http_code}", "--max-time", "1800", target + self.path]
            if body:
                cmd += ["--data-binary", "@-"]
            # Fixed executable and arguments; only the request path and body come from the
            # caller, and the relay listens on loopback only.
            result = subprocess.run(cmd, input=body, capture_output=True, check=False)  # noqa: S603
            out, _, code = result.stdout.rpartition(b"\n")
            status = int(code) if code.strip().isdigit() and int(code) else 502
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)

        do_GET = do_POST = _forward  # noqa: N815  (http.server's handler names)

        def log_message(self, format: str, *args: object) -> None:
            """Stay quiet: the eval runner prints its own progress."""

    return Relay


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--port", type=int, default=11435, help="port to listen on in WSL")
    p.add_argument("--target", default="http://127.0.0.1:13305", help="server on Windows")
    args = p.parse_args()
    try:
        server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(args.target))
    except OSError as e:
        if e.errno != errno.EADDRINUSE:
            raise
        sys.exit(
            f"Port {args.port} is already in use, probably by a relay that is already running.\n"
            f"Use it as is, or stop it first (`pkill -f winrelay.py`), or pick another --port."
        )
    print(f"relay: http://127.0.0.1:{args.port} -> {args.target} (Ctrl+C to stop)", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
