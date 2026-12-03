from __future__ import annotations

import argparse
from pathlib import Path

import uvicorn

from . import __version__
from .app import create_app
from .config import load_settings
from .logging import configure_logging
from .state import StateStore, default_state


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="codeforge", description="CodeForge AI command line interface")
    parser.add_argument("--version", action="version", version=__version__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    serve = subparsers.add_parser("serve", help="serve the web application and API")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    serve.add_argument("--reload", action="store_true")

    subparsers.add_parser("init-state", help="create or verify the pipeline state file")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    settings = load_settings()
    configure_logging(settings.logging, settings.project_root / "state" / "codeforge.log")
    store = StateStore(settings.path("data_dir") / "pipeline.json")

    if args.command == "init-state":
        state = store.load()
        store.update(lambda _: state)
        print(f"State ready: {store.path} (schema {state['schema_version']})")
        return 0

    if args.command == "serve":
        app = create_app(settings, store)
        uvicorn.run(app, host=args.host, port=args.port, reload=args.reload)
        return 0

    raise ValueError(f"Unhandled command: {args.command}")


if __name__ == "__main__":
    raise SystemExit(main())
