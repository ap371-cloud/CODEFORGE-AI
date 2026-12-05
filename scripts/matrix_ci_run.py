#!/usr/bin/env python3
"""Run every exported feature, regression, and negative test row in CI."""

from __future__ import annotations

import argparse
import csv
import json
import os
import shutil
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from codeforge.execution import TestExecutionError, TestExecutionUnavailable, execute_reference_tests


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def task_summary(result: dict) -> dict:
    return {
        key: result.get(key)
        for key in (
            "task_id",
            "status",
            "reference_status",
            "baseline_status",
            "execution_mode",
            "security_note",
            "started_at",
            "finished_at",
            "summary",
            "baseline_summary",
            "tests",
            "baseline",
            "baseline_feature",
            "failure_reason",
        )
    }


def row_records(task_id: str, result: dict, group_by_id: dict[str, str]) -> list[dict]:
    rows = []
    for phase, buckets in (
        ("reference", result.get("tests") or {}),
        ("baseline", {"baseline": result.get("baseline") or []}),
    ):
        for bucket, items in buckets.items():
            for item in items:
                rows.append(
                    {
                        "task_id": task_id,
                        "phase": phase,
                        "group": group_by_id.get(item.get("id"), bucket),
                        **item,
                    }
                )
    return rows


def markdown_summary(tasks: list[dict], totals: dict) -> str:
    lines = [
        "# Full test matrix",
        "",
        "| Task | Reference | Baseline | Rows | Passed | Failed | Timeout | Infra |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for task in tasks:
        summary = task.get("summary") or {}
        lines.append(
            f"| `{task['task_id']}` | {task.get('reference_status')} | "
            f"{task.get('baseline_status')} | {summary.get('total', 0)} | "
            f"{summary.get('passed', 0)} | {summary.get('failed', 0)} | "
            f"{summary.get('timeout', 0)} | {summary.get('infrastructure_error', 0)} |"
        )
    lines.extend(
        [
            "",
            f"Tasks passed: **{totals['tasks_passed']}/{totals['tasks_total']}**",
            f"Reference rows passed: **{totals['rows_passed']}/{totals['rows_total']}**",
            "",
            "Baseline rows are expected to fail on feature and negative tests; they are evidence of discrimination, not task success.",
        ]
    )
    return "\n".join(lines) + "\n"


def write_rows_csv(path: Path, rows: list[dict]) -> None:
    fields = [
        "task_id",
        "phase",
        "group",
        "id",
        "name",
        "file",
        "class_name",
        "status",
        "exit_code",
        "duration_ms",
        "failure_reason",
        "log_path",
        "executed_at",
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=Path("tests/fixtures/matrix/manifest.json"))
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument("--max-total-duration", type=int, default=1800)
    parser.add_argument("--task-id", action="append", help="Run only the selected task id; repeatable")
    args = parser.parse_args()

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    tasks = manifest["tasks"]
    if args.task_id:
        selected = set(args.task_id)
        tasks = [task for task in tasks if task["task_id"] in selected]
    repository_path = args.repo.resolve()
    git_path = shutil.which("git")
    print(f"repository={repository_path} exists={repository_path.is_dir()}", flush=True)
    print(f"git={git_path} cwd={os.getcwd()}", flush=True)
    print(f"PATH={os.environ.get('PATH')}", flush=True)
    if git_path is None or not repository_path.is_dir():
        print("Preflight failed: git or repository checkout is unavailable", flush=True)
        return 1
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "logs").mkdir(parents=True, exist_ok=True)

    started_at = now()
    task_results = []
    all_rows = []
    infrastructure_failure = False

    for task in tasks:
        task_id = task["task_id"]
        task_dir = (args.manifest.parent / task_id).resolve()
        plan = task["test_plan"]
        reference = {
            "artifacts": {
                name: str(task_dir / filename)
                for name, filename in task["patches"].items()
            },
            "tests": plan,
        }
        group_by_id = {
            row["id"]: group
            for group, rows in plan.items()
            for row in rows
            if row.get("id")
        }
        print(f"Running {task_id} ({sum(len(rows) for rows in plan.values())} rows)", flush=True)
        try:
            result = execute_reference_tests(
                repository_path=repository_path,
                task={**task, "id": task_id},
                reference=reference,
                artifacts_root=args.output_dir / "artifacts",
                worktree=args.output_dir / "worktrees" / task_id,
                timeout_sec=args.timeout,
                max_total_duration_sec=args.max_total_duration,
                max_tests=200,
                capture_baseline=True,
            )
        except (TestExecutionError, TestExecutionUnavailable) as exc:
            infrastructure_failure = True
            print(f"{task_id}: {exc}", flush=True)
            result = {
                "task_id": task_id,
                "status": "infrastructure_error",
                "reference_status": "infrastructure_error",
                "baseline_status": "not_run",
                "execution_mode": "local_process",
                "security_note": "The matrix runner failed before the test rows could complete.",
                "started_at": now(),
                "finished_at": now(),
                "summary": {"total": 0},
                "baseline_summary": {"total": 0},
                "tests": {},
                "baseline": [],
                "baseline_feature": [],
                "failure_reason": str(exc),
            }
        else:
            for payload in (result.get("tests"), result.get("baseline")):
                if isinstance(payload, dict):
                    statuses = [
                        item.get("status")
                        for items in payload.values()
                        if isinstance(items, list)
                        for item in items
                        if isinstance(item, dict)
                    ]
                else:
                    statuses = [
                        item.get("status")
                        for item in payload or []
                        if isinstance(item, dict)
                    ]
                if any(status in {"timeout", "infrastructure_error"} for status in statuses):
                    infrastructure_failure = True

        task_results.append(task_summary(result))
        all_rows.extend(row_records(task_id, result, group_by_id))
        (args.output_dir / "matrix-execution.json").write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "repository": manifest["repository"],
                    "started_at": started_at,
                    "updated_at": now(),
                    "tasks": task_results,
                },
                indent=2,
                ensure_ascii=False,
            )
            + "\n",
            encoding="utf-8",
        )

    reference_rows = [row for row in all_rows if row["phase"] == "reference"]
    status_counts = Counter(row.get("status") for row in reference_rows)
    totals = {
        "tasks_total": len(task_results),
        "tasks_passed": sum(task.get("reference_status") == "passed" for task in task_results),
        "rows_total": len(reference_rows),
        "rows_passed": status_counts.get("passed", 0),
        "status": dict(sorted(status_counts.items())),
    }
    finished_at = now()
    document = {
        "schema_version": 1,
        "repository": manifest["repository"],
        "started_at": started_at,
        "finished_at": finished_at,
        "tasks": task_results,
        "totals": totals,
    }
    (args.output_dir / "matrix-execution.json").write_text(
        json.dumps(document, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    write_rows_csv(args.output_dir / "matrix-rows.csv", all_rows)
    report = markdown_summary(task_results, totals)
    (args.output_dir / "matrix-execution.md").write_text(report, encoding="utf-8")
    print(report)
    return 1 if infrastructure_failure else 0


if __name__ == "__main__":
    raise SystemExit(main())
