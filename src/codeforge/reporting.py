from __future__ import annotations

import csv
import io
import json
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from .config import Settings
from .state import StateStore
from .validation import build_validation


class ReportTaskNotFound(Exception):
    code = "task_not_found"


def _execution_summary(tests: dict) -> dict:
    statuses = ("passed", "failed", "timeout", "infrastructure_error", "not_run", "skipped")
    summary = {}
    for group in ("feature", "regression", "negative", "baseline"):
        rows = tests.get(group, [])
        summary[group] = {
            "total": len(rows),
            **{name: sum(row.get("status") == name for row in rows) for name in statuses},
        }
    reference_rows = [
        row
        for group in ("feature", "regression", "negative")
        for row in tests.get(group, [])
    ]
    summary["reference_total"] = {
        "total": len(reference_rows),
        **{name: sum(row.get("status") == name for row in reference_rows) for name in statuses},
    }
    return summary


class ReportService:
    """Create an exact, durable JSON snapshot for a task."""

    def __init__(self, settings: Settings, store: StateStore):
        self.settings = settings
        self.store = store

    def generate(self, task_id: str) -> dict:
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", task_id):
            raise ReportTaskNotFound("Invalid task id")
        state = self.store.load()
        task = next((item for item in state["tasks"] if item.get("id") == task_id), None)
        if task is None:
            raise ReportTaskNotFound("No task named " + task_id)
        repository = next(
            (item for item in state["repositories"] if item.get("id") == task.get("repository_id")),
            None,
        )
        candidate = next(
            (item for item in state["candidates"] if item.get("id") == task.get("candidate_id")),
            None,
        )
        validation = build_validation(state, task_id)
        generated_at = datetime.now(timezone.utc).isoformat()
        body = {
            "report_schema_version": 1,
            "product": "CodeForge AI",
            "task_id": task_id,
            "generated_at": generated_at,
            "status": validation["status"],
            "task": task,
            "repository": repository,
            "candidate": candidate,
            "reference": state["references"].get(task_id),
            "tests": state["tests"].get(task_id, {}),
            "execution_summary": _execution_summary(state["tests"].get(task_id, {})),
            "validation": validation,
            "harbor_packages": [
                item for item in state["harbor_packages"]
                if item.get("task_id") == task_id
            ],
        }
        output_path = self.path_for(task_id)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        handle = tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=output_path.parent,
            prefix="." + task_id + ".",
            suffix=".tmp",
            delete=False,
        )
        temp_path = Path(handle.name)
        try:
            with handle:
                json.dump(body, handle, indent=2, ensure_ascii=False)
                handle.write("\n")
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp_path, output_path)
        finally:
            temp_path.unlink(missing_ok=True)

        record = {
            "task_id": task_id,
            "status": validation["status"],
            "generated_at": generated_at,
            "path": output_path.relative_to(self.settings.project_root).as_posix(),
            "download_url": "/api/reports/" + task_id + "/download",
            "body": body,
        }

        def persist(current: dict) -> None:
            current["reports"] = [
                item for item in current["reports"]
                if item.get("task_id") != task_id
            ]
            current["reports"].append(record)

        self.store.update(persist)
        return record

    def path_for(self, task_id: str) -> Path:
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", task_id):
            raise ReportTaskNotFound("Invalid task id")
        return self.settings.path("reports_dir") / "tasks" / (task_id + ".json")

    def csv_for(self, task_id: str) -> str:
        body = self.load_body(task_id)
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["section", "field", "value"])
        writer.writerow(["report", "task_id", body.get("task_id")])
        writer.writerow(["report", "status", body.get("status")])
        writer.writerow(["report", "generated_at", body.get("generated_at")])
        task = body.get("task") or {}
        for key in ("id", "title", "status", "repository_id", "baseline_commit", "evidence_commit", "category", "difficulty"):
            writer.writerow(["task", key, task.get(key)])
        repository = body.get("repository") or {}
        for key in ("id", "url", "name", "baseline_commit"):
            writer.writerow(["repository", key, repository.get(key)])
        summary = body.get("execution_summary") or {}
        for group, counts in summary.items():
            for field, value in counts.items():
                writer.writerow(["execution_summary", f"{group}.{field}", value])
        validation = body.get("validation") or {}
        writer.writerow(["validation", "status", validation.get("status")])
        for item in validation.get("items", []):
            writer.writerow(["gate", item.get("id"), item.get("status")])
            writer.writerow(["gate_detail", item.get("id"), item.get("detail")])
            writer.writerow(["gate_command", item.get("id"), item.get("command")])
            writer.writerow(["gate_duration_ms", item.get("id"), item.get("duration_ms")])
            writer.writerow(["gate_failure_reason", item.get("id"), item.get("failure_reason")])
        tests = body.get("tests") or {}
        for group in ("feature", "regression", "negative", "baseline"):
            for row in tests.get(group, []):
                label = row.get("name") or row.get("file")
                writer.writerow([f"test:{group}", label, row.get("status")])
                writer.writerow([f"test:{group}:failure", label, row.get("failure_reason")])
                writer.writerow([f"test:{group}:duration_ms", label, row.get("duration_ms")])
        for package in body.get("harbor_packages", []):
            writer.writerow(["harbor", "lint_status", package.get("lint_status")])
            writer.writerow(["harbor", "execution_status", package.get("execution_status")])
            writer.writerow(["harbor", "reward", package.get("reward")])
            writer.writerow(["harbor", "lint_findings", len(package.get("lint_findings") or [])])
        return output.getvalue()

    def load_body(self, task_id: str) -> dict:
        path = self.path_for(task_id)
        if not path.is_file():
            raise ReportTaskNotFound(f"No downloadable report for {task_id}")
        return json.loads(path.read_text(encoding="utf-8"))
