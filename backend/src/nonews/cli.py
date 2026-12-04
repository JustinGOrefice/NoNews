"""Command line entry point: `nonews ingest` and `nonews serve`."""

from __future__ import annotations

import argparse
import json
import logging
import os
from dataclasses import asdict
from pathlib import Path

from .store import Store

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"  # backend/.env


def load_env_file(path: Path = ENV_FILE) -> None:
    """Read KEY=value lines (API keys) into the environment. Variables already set win."""
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        key, sep, value = line.strip().partition("=")
        if sep and key and not key.startswith("#"):
            os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


def main() -> None:
    load_env_file()
    parser = argparse.ArgumentParser(prog="nonews")
    parser.add_argument("--db", default=os.environ.get("NONEWS_DB", "nonews.db"))
    parser.add_argument("-v", "--verbose", action="store_true")
    sub = parser.add_subparsers(dest="command", required=True)

    ingest = sub.add_parser("ingest", help="fetch feeds and classify new articles")
    ingest.add_argument("--per-source", type=int, default=15)
    ingest.add_argument("--classify-limit", type=int, default=200)
    ingest.add_argument(
        "--fetch-only", action="store_true", help="fetch and store without classifying"
    )

    serve = sub.add_parser("serve", help="run the HTTP API")
    serve.add_argument(
        "--host",
        default="127.0.0.1",
        help="use 0.0.0.0 to allow phones on your network to connect",
    )
    serve.add_argument("--port", type=int, default=8000)

    args = parser.parse_args()
    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.WARNING,
        format="%(levelname)s %(name)s: %(message)s",
    )
    store = Store(args.db)

    if args.command == "ingest":
        from .backends import make_classifier, make_document_finder, make_matcher
        from .pipeline import run_ingest

        classifier = None if args.fetch_only else make_classifier()
        matcher = None if args.fetch_only else make_matcher()
        documents = None if args.fetch_only else make_document_finder()
        report = run_ingest(
            store,
            classifier,
            args.per_source,
            args.classify_limit,
            matcher=matcher,
            documents=documents,
        )
        print(json.dumps(asdict(report), indent=2))
    elif args.command == "serve":
        import uvicorn

        from .api import create_app

        uvicorn.run(create_app(store), host=args.host, port=args.port)


if __name__ == "__main__":
    main()
