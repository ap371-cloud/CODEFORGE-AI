from __future__ import annotations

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
    def __init__(self, settings: Settings, store: StateStore, manager: RepositoryManager | None = None):
        self.settings = settings
        self.store = store
        self.manager = manager or RepositoryManager(settings)

    def run(self, task_id: str) -> dict:
        if not self.settings.execution.allow_local_execution:
            raise TestExecutionUnavailable(
                "Local test execution is disabled. Enable execution.allow_local_execution only for trusted repositories."
            )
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
        )

        def persist(current: dict) -> None:
            current["tests"][task_id] = result["tests"]
            current["validation"][task_id] = build_validation(current, task_id)["items"]
            for record in current["tasks"]:
                if record.get("id") == task_id:
                    record["execution_status"] = result["status"]
                    # A reference-test pass is only one validation gate; do not mark the task validated.

        updated_state = self.store.update(persist)
        result["validation"] = build_validation(updated_state, task_id)
        return result
