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

    sync = subparsers.add_parser("sync", help="clone, pin the baseline, and analyze a catalog repository")
    sync.add_argument("repository_id", help="catalog id, for example: click")

    discover = subparsers.add_parser("discover", help="mine evidence-backed candidates from pinned history")
    discover.add_argument("repository_id", nargs="?", default="click")
    discover.add_argument("--limit", type=int, default=25)

    generate = subparsers.add_parser("generate", help="turn selected candidates into structured tasks")
    generate.add_argument("repository_id", nargs="?", default="click")
    generate.add_argument("--candidate", action="append", dest="candidates", help="candidate id; repeatable")
    generate.add_argument("--limit", type=int, default=None, help="generate at most N candidates")

    reference = subparsers.add_parser(
        "reference", help="extract the reference solution patch and test plan for generated tasks"
    )
    reference.add_argument("task_id", nargs="*", help="task ids; omit to take the first N tasks")
    reference.add_argument("--limit", type=int, default=1, help="how many tasks to take when no ids are given")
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

    if args.command == "sync":
        from .repository import RepositoryError
        from .service import RepositoryService

        service = RepositoryService(settings, store)
        try:
            entry = service.manager.entry_for_id(args.repository_id)
            record = service.register(entry.url)
        except RepositoryError as exc:
            print(f"{exc.code}: {exc}")
            return 1
        print(f"{record['name']} @ {record['baseline_commit']}")
        print(f"source: {', '.join(record['source_dirs']) or 'none'}")
        print(f"tests:  {', '.join(record['test_dirs']) or 'none'}")
        print(f"modules: {record['analysis']['module_count']}  functions: {record['analysis']['function_count']}")
        return 0

    if args.command == "discover":
        from .repository import RepositoryError
        from .service import DiscoveryNotReady, DiscoveryService

        try:
            result = DiscoveryService(settings, store).run(args.repository_id, args.limit)
        except (DiscoveryNotReady, RepositoryError) as exc:
            print(f"{getattr(exc, 'code', 'error')}: {exc}")
            return 1
        stats = result["stats"]
        print(
            f"scanned {stats['commits_scanned']} commits, accepted {stats['accepted']}, "
            f"duplicates {stats['duplicates']}"
        )
        if stats["skipped"]:
            print("skipped: " + ", ".join(f"{key}={value}" for key, value in stats["skipped"].items()))
        for item in result["items"]:
            print(f"{item['id']}  {item['difficulty']:<6}  {item['category']:<18}  {item['title']}")
        return 0

    if args.command == "generate":
        from .repository import RepositoryError
        from .service import (
            GenerationNotReady,
            NoCandidates,
            TaskGenerationService,
            UnknownCandidates,
        )

        try:
            result = TaskGenerationService(settings, store).run(
                args.repository_id, args.candidates, args.limit
            )
        except (GenerationNotReady, NoCandidates, UnknownCandidates, RepositoryError) as exc:
            print(f"{getattr(exc, 'code', 'error')}: {exc}")
            return 1
        for item in result["items"]:
            print(f"{item['id']}  {item['difficulty']:<6}  {item['category']:<18}  {item['title']}")
        print(f"generated {len(result['items'])} task(s)")
        return 0

    if args.command == "reference":
        from .repository import RepositoryError
        from .service import ReferenceService, TaskNotFound
        from .solutions import ReferenceError

        service = ReferenceService(settings, store)
        task_ids = list(args.task_id)
        if not task_ids:
            task_ids = [item["id"] for item in store.load()["tasks"][: max(args.limit, 1)]]
        if not task_ids:
            print("no generated tasks: run the generate command first")
            return 1

        failed = 0
        for task_id in task_ids:
            try:
                result = service.extract(task_id)
            except (TaskNotFound, ReferenceError, RepositoryError) as exc:
                print(f"{task_id}: {getattr(exc, 'code', 'error')}: {exc}")
                failed += 1
                continue
            tests = result["tests"]
            checks = " ".join(f"{item['name']}={'ok' if item['passed'] else 'fail'}" for item in result["checks"])
            print(
                f"{task_id}  feature={len(tests['feature'])} regression={len(tests['regression'])} "
                f"negative={len(tests['negative'])}  {checks}"
            )
        return 1 if failed else 0

    if args.command == "serve":
        app = create_app(settings, store)
        uvicorn.run(app, host=args.host, port=args.port, reload=args.reload)
        return 0

    raise ValueError(f"Unhandled command: {args.command}")


if __name__ == "__main__":
    raise SystemExit(main())
