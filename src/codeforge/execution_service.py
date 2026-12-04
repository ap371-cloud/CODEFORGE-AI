from __future__ import annotations

import threading

from .config import Settings
from .execution import TestExecutionUnavailable, execute_reference_tests
from .repository import RepositoryManager
from .state import StateStore
from .validation import build_validation


class ExecutionTaskNotFound(Exception):
    code = "task_not_found"


class ExecutionReferenceMissing(Exception):
    code = "reference_not_found"


class TestExecutionService:
    __test__ = False

    def __init__(self, settings: Settings, store: StateStore, manager: RepositoryManager | None = None):
        self.settings = settings
        self.store = store
        self.manager = manager or RepositoryManager(settings)
        # Local runs share worktrees and the JSON state file, so one run at a time.
        self._lock = threading.Lock()

    def run(self, task_id: str) -> dict:
        if not self.settings.execution.allow_local_execution:
            raise TestExecutionUnavailable(
                "Local test execution is disabled. Enable execution.allow_local_execution only for trusted repositories."
            )
        if not self._lock.acquire(blocking=False):
            raise TestExecutionUnavailable("Another test execution is already running")
        try:
            return self._run_locked(task_id)
        finally:
            self._lock.release()

    def _run_locked(self, task_id: str) -> dict:
        state = self.store.load()
        task = next((item for item in state["tasks"] if item.get("id") == task_id), None)
        if task is None:
            raise ExecutionTaskNotFound(f"No task named {task_id}")
        reference = state["references"].get(task_id)
        if reference is None:
            raise ExecutionReferenceMissing("Extract the reference solution before executing tests")

        entry = self.manager.entry_for_id(task["repository_id"])
        checkout = self.manager.checkout(entry)
        result = execute_reference_tests(
            repository_path=checkout.path,
            task=task,
            reference={**reference, "tests": state["tests"].get(task_id, {})},
            artifacts_root=self.settings.path("generated_tasks_dir"),
            worktree=self.settings.path("data_dir") / "worktrees" / f"{task_id}-execution",
            timeout_sec=self.settings.execution.timeout_sec,
            max_total_duration_sec=self.settings.execution.max_total_duration_sec,
            max_tests=self.settings.execution.max_tests,
            log_max_bytes=self.settings.execution.log_max_bytes,
            capture_baseline=self.settings.execution.capture_baseline,
        )

        baseline_rows = result.get("baseline") or result.get("baseline_feature") or []

        def persist(current: dict) -> None:
            tests_record = {**result["tests"]}
            if baseline_rows:
                tests_record["baseline"] = baseline_rows
            tests_record["execution"] = {
                key: result[key]
                for key in (
                    "status",
                    "execution_mode",
                    "started_at",
                    "finished_at",
                    "summary",
                    "baseline_summary",
                    "security_note",
                )
                if key in result
            }
            current["tests"][task_id] = tests_record
            snapshot = build_validation(current, task_id)
            current["validation"][task_id] = snapshot["items"]
            gate_status = next(
                (item["status"] for item in snapshot["items"] if item["id"] == "reference_tests"),
                "not_run",
            )
            for record in current["tasks"]:
                if record.get("id") == task_id:
                    # Reference execution passed does not mean the task passed Gate 7.
                    record["execution_status"] = gate_status
                    # A reference-test pass is only one validation gate; do not mark the task validated.

        updated_state = self.store.update(persist)
        result["validation"] = build_validation(updated_state, task_id)
        return result
