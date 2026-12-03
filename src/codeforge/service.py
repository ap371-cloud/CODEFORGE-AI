from __future__ import annotations

import threading
from datetime import datetime, timezone

from .analysis import analyze_repository
from .config import Settings
from .discovery import discover_candidates
from .logging import get_logger
from .models import RepositoryRecord
from .repository import RepositoryManager
from .state import StateStore

logger = get_logger("codeforge.service")


class DiscoveryNotReady(Exception):
    code = "repository_not_ready"


class RepositoryService:
    def __init__(self, settings: Settings, store: StateStore, manager: RepositoryManager | None = None):
        self.settings = settings
        self.store = store
        self.manager = manager or RepositoryManager(settings)
        self._lock = threading.Lock()

    def register(self, url: str) -> dict:
        entry = self.manager.entry_for_url(url)
        with self._lock:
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
        with self._lock:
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


def _replace_candidates(state: dict, repository_id: str, candidates: list[dict]) -> None:
    state["candidates"] = [
        item for item in state["candidates"] if item.get("repository_id") != repository_id
    ]
    state["candidates"].extend(candidates)
