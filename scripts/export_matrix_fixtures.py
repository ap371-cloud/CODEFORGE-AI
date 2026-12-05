#!/usr/bin/env python3
"""Export the stored test plan and patches so CI can run the full matrix."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

ROW_FIELDS = ("id", "name", "file", "class_name", "expected")


def planned_rows(rows: list[dict]) -> list[dict]:
    return [
        {key: row[key] for key in ROW_FIELDS if key in row}
        for row in rows
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", type=Path, default=Path("state/pipeline.json"))
    parser.add_argument("--tasks-dir", type=Path, default=Path("generated_tasks"))
    parser.add_argument("--output", type=Path, default=Path("tests/fixtures/matrix"))
    args = parser.parse_args()

    state = json.loads(args.state.read_text(encoding="utf-8"))
    tasks_by_id = {task["id"]: task for task in state["tasks"]}
    tests_by_id = state["tests"]
    references = state["references"]

    args.output.mkdir(parents=True, exist_ok=True)
    entries = []
    for task_id in sorted(tests_by_id):
        task = tasks_by_id[task_id]
        reference = references[task_id]
        task_dir = args.output / task_id
        task_dir.mkdir(parents=True, exist_ok=True)

        patches = {}
        for name in ("solution_patch", "tests_patch"):
            source = Path(reference["artifacts"][name])
            target = task_dir / source.name
            shutil.copyfile(source, target)
            patches[name] = target.name

        plan = {
            group: planned_rows(tests_by_id[task_id].get(group, []))
            for group in ("feature", "regression", "negative")
        }
        entries.append(
            {
                "task_id": task_id,
                "title": task["title"],
                "baseline_commit": task["baseline_commit"],
                "evidence_commit": task["evidence_commit"],
                "patches": patches,
                "test_plan": plan,
            }
        )

    manifest = {
        "schema_version": 1,
        "repository": {
            "id": "click",
            "url": "https://github.com/pallets/click.git",
        },
        "tasks": entries,
    }
    (args.output / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    total = sum(
        len(rows)
        for entry in entries
        for rows in entry["test_plan"].values()
    )
    print(f"Exported {len(entries)} tasks and {total} planned test rows to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
