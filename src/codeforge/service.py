from __future__ import annotations

import threading
from datetime import datetime, timezone

from .analysis import analyze_repository
from .config import Settings
from .discovery import discover_candidates
from .generation import build_task
from .logging import get_logger
from .locks import exclusive
from .models import RepositoryRecord
from .quality import assess_tasks
from .repository import RepositoryManager
from .solutions import ReferenceNotFound, load_reference, prepare_reference
from .state import StateStore

logger = get_logger("codeforge.service")


class DiscoveryNotReady(Exception):
    code = "repository_not_ready"


class GenerationNotReady(Exception):
    code = "repository_not_ready"


class UnknownCandidates(Exception):
    code = "candidate_not_found"

    def __init__(self, ids: list[str]):
        self.ids = ids
        super().__init__(f"Unknown candidate ids: {', '.join(ids)}")


class NoCandidates(Exception):
    code = "no_candidates"


class TaskNotFound(Exception):
    code = "task_not_found"


class RepositoryService:
    def __init__(self, settings: Settings, store: StateStore, manager: RepositoryManager | None = None):
        self.settings = settings
        self.store = store
        self.manager = manager or RepositoryManager(settings)
        self._lock = threading.Lock()

    def register(self, url: str) -> dict:
        entry = self.manager.entry_for_url(url)
        with exclusive(self._lock):
            checkout = self.manager.checkout(entry)

            try:
                analysis = analyze_repository(checkout.path, self.settings)
            except Exception as exc:
                self._record_failure(entry, url, str(exc))
                raise

            record = RepositoryRecord(
                id=entry.id,
                url=entry.url,
                name=entry.name,
                language=entry.language,
                analysis_status="analyzed",
                baseline_commit=checkout.commit,
                source_dirs=analysis.source_dirs,
                test_dirs=analysis.test_dirs,
                dependencies=analysis.dependencies,
                analysis=analysis.summary(),
                local_path=str(checkout.path.relative_to(self.settings.project_root)),
                checked_at=datetime.now(timezone.utc),
            )

        payload = record.model_dump(mode="json")
        self.store.update(lambda state: _upsert(state["repositories"], payload))
        logger.info(
            "repository analyzed",
            extra={
                "context": {
                    "repository": entry.id,
                    "commit": checkout.commit,
                    "modules": len(analysis.modules),
                }
            },
        )
        return payload

    def _record_failure(self, entry, url: str, reason: str) -> None:
        payload = RepositoryRecord(
            id=entry.id,
            url=url,
            name=entry.name,
            language=entry.language,
            analysis_status="failed",
            failure_reason=reason,
            checked_at=datetime.now(timezone.utc),
        ).model_dump(mode="json")
        self.store.update(lambda state: _upsert(state["repositories"], payload))


def _upsert(records: list[dict], payload: dict) -> None:
    for index, existing in enumerate(records):
        if existing.get("id") == payload["id"]:
            records[index] = payload
            return
    records.append(payload)


class DiscoveryService:
    def __init__(self, settings: Settings, store: StateStore, manager: RepositoryManager | None = None):
        self.settings = settings
        self.store = store
        self.manager = manager or RepositoryManager(settings)
        self._lock = threading.Lock()

    def run(self, repository_id: str, limit: int = 25) -> dict:
        with exclusive(self._lock):
            record = _repository_record(self.store.load(), repository_id)
            if record is None or record.get("analysis_status") != "analyzed":
                raise DiscoveryNotReady(
                    f"{repository_id} is not analyzed yet. Register it before discovery."
                )

            entry = self.manager.entry_for_id(repository_id)
            checkout = self.manager.checkout(entry)
            analysis = analyze_repository(checkout.path, self.settings)
            candidates, stats = discover_candidates(
                repository_path=checkout.path,
                baseline=checkout.commit,
                repository_id=repository_id,
                analysis=analysis,
                limit=limit,
            )
            self.store.update(lambda state: _replace_candidates(state, repository_id, candidates))

        logger.info(
            "discovery finished",
            extra={
                "context": {
                    "repository": repository_id,
                    "commit": checkout.commit,
                    "candidates": len(candidates),
                }
            },
        )
        return {"items": candidates, "stats": stats, "source": "pipeline"}


def _repository_record(state: dict, repository_id: str) -> dict | None:
    for record in state["repositories"]:
        if record.get("id") == repository_id:
            return record
    return None


class TaskGenerationService:
    def __init__(self, settings: Settings, store: StateStore, manager: RepositoryManager | None = None):
        self.settings = settings
        self.store = store
        self.manager = manager or RepositoryManager(settings)
        self._lock = threading.Lock()

    def run(
        self,
        repository_id: str,
        candidate_ids: list[str] | None = None,
        limit: int | None = None,
    ) -> dict:
        with exclusive(self._lock):
            state = self.store.load()
            record = _repository_record(state, repository_id)
            if record is None or record.get("analysis_status") != "analyzed":
                raise GenerationNotReady(
                    f"{repository_id} is not analyzed yet. Register it before generating tasks."
                )

            available = {
                item["id"]: item
                for item in state["candidates"]
                if item.get("repository_id") == repository_id and not item.get("duplicate_of")
            }
            if candidate_ids:
                missing = [item for item in candidate_ids if item not in available]
                if missing:
                    raise UnknownCandidates(missing)
                selected = [available[item] for item in dict.fromkeys(candidate_ids)]
            else:
                selected = list(available.values())

            if limit is not None:
                selected = selected[:limit]
            if not selected:
                raise NoCandidates(f"No candidates available for {repository_id}. Run discovery first.")

            entry = self.manager.entry_for_id(repository_id)
            checkout = self.manager.checkout(entry)
            tasks = [build_task(checkout.path, item, record) for item in selected]
            tasks = assess_tasks(tasks, checkout.path)
            self.store.update(lambda current: _replace_tasks(current, tasks))

        logger.info(
            "tasks generated",
            extra={
                "context": {
                    "repository": repository_id,
                    "tasks": len(tasks),
                    "candidates": len(selected),
                }
            },
        )
        return {"items": tasks, "source": "pipeline"}


def _replace_tasks(state: dict, tasks: list[dict]) -> None:
    replaced = {task["candidate_id"] for task in tasks}
    state["tasks"] = [item for item in state["tasks"] if item.get("candidate_id") not in replaced]
    state["tasks"].extend(tasks)
    stale = {task["id"] for task in tasks}
    for task_id in stale:
        state["validation"].pop(task_id, None)
        state["tests"].pop(task_id, None)
        state["references"].pop(task_id, None)
        state["reports"] = [item for item in state["reports"] if item.get("task_id") != task_id]
        state["harbor_packages"] = [item for item in state["harbor_packages"] if item.get("task_id") != task_id]


class ReferenceService:
    def __init__(self, settings: Settings, store: StateStore, manager: RepositoryManager | None = None):
        self.settings = settings
        self.store = store
        self.manager = manager or RepositoryManager(settings)
        self._lock = threading.Lock()

    def extract(self, task_id: str) -> dict:
        with exclusive(self._lock):
            state = self.store.load()
            task = _task_record(state, task_id)
            if task is None:
                raise TaskNotFound(f"No task named {task_id}")

            entry = self.manager.entry_for_id(task["repository_id"])
            checkout = self.manager.checkout(entry)
            artifacts_root = self.settings.path("generated_tasks_dir")
            worktree = self.settings.path("data_dir") / "worktrees" / task_id
            reference = prepare_reference(checkout.path, task, artifacts_root, worktree)
            self.store.update(lambda current: _store_reference(current, task_id, reference))

        logger.info(
            "reference extracted",
            extra={
                "context": {
                    "task": task_id,
                    "source_files": len(reference["changed_files"]),
                    "test_files": len(reference["test_files"]),
                }
            },
        )
        return reference

    def get(self, task_id: str) -> dict:
        state = self.store.load()
        reference = state["references"].get(task_id)
        if reference is None:
            raise ReferenceNotFound(f"No reference prepared for {task_id}")
        loaded = load_reference(reference)
        loaded["tests"] = state["tests"].get(task_id, _empty_tests())
        return loaded


def _store_reference(state: dict, task_id: str, reference: dict) -> None:
    stored = {key: value for key, value in reference.items() if key not in {"patch", "tests"}}
    state["references"][task_id] = stored
    state["tests"][task_id] = reference["tests"]


def _task_record(state: dict, task_id: str) -> dict | None:
    for record in state["tasks"]:
        if record.get("id") == task_id:
            return record
    return None


def _empty_tests() -> dict:
    return {"feature": [], "regression": [], "negative": [], "source": "pipeline"}


def _replace_candidates(state: dict, repository_id: str, candidates: list[dict]) -> None:
    state["candidates"] = [
        item for item in state["candidates"] if item.get("repository_id") != repository_id
    ]
    state["candidates"].extend(candidates)
