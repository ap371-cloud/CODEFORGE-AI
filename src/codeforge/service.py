from __future__ import annotations

import threading
from datetime import datetime, timezone

from .analysis import analyze_repository
from .config import Settings
from .logging import get_logger
from .models import RepositoryRecord
from .repository import RepositoryManager
from .state import StateStore

logger = get_logger("codeforge.service")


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
