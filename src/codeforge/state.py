from __future__ import annotations

import json
import os
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .models import ApiError


class StateCorruptError(Exception):
    def __init__(self, path: Path, reason: str):
        self.path = path
        self.reason = reason
        super().__init__(f"State file is not valid JSON: {path} ({reason})")

    def as_api_error(self) -> ApiError:
        return ApiError(
            code="state_corrupt",
            message=str(self),
            details={"path": str(self.path)},
        )


def default_state() -> dict[str, Any]:
    return {
        "schema_version": 1,
        "repositories": [],
        "candidates": [],
        "tasks": [],
        "validation": {},
        "tests": {},
        "references": {},
        "harbor_packages": [],
        "reports": [],
        "pipeline_runs": [],
    }


class StateStore:
    def __init__(self, path: Path):
        self.path = path
        self._lock = threading.Lock()

    def load(self) -> dict[str, Any]:
        if not self.path.exists():
            state = default_state()
            self.save(state)
            return state
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise StateCorruptError(self.path, str(exc)) from exc
        if not isinstance(data, dict):
            raise StateCorruptError(self.path, "root is not an object")
        for key, value in default_state().items():
            data.setdefault(key, value)
        return data

    def save(self, state: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = self.path.with_suffix(self.path.suffix + ".tmp")
        temp_path.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(temp_path, self.path)

    def update(self, mutator: Callable[[dict[str, Any]], Any]) -> dict[str, Any]:
        with self._lock:
            state = self.load()
            result = mutator(state)
            self.save(state)
            return state if result is None else result
