from __future__ import annotations

import json
import os
import shutil
import threading
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .models import ApiError

LIST_COLLECTIONS = (
    "repositories",
    "candidates",
    "tasks",
    "harbor_packages",
    "reports",
    "pipeline_runs",
)
DICT_COLLECTIONS = ("validation", "tests", "references")


class StateCorruptError(Exception):
    def __init__(self, path: Path, reason: str):
        self.path = path
        self.reason = reason
        super().__init__(f"State file is not valid JSON or shape: {path} ({reason})")

    def as_api_error(self) -> ApiError:
        return ApiError(
            code="state_corrupt",
            message=str(self),
            details={"path": str(self.path), "backup": str(self.path.with_suffix(self.path.suffix + ".bak"))},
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


def _check_shape(state: dict[str, Any], path: Path) -> None:
    if not isinstance(state.get("schema_version", 1), int):
        raise StateCorruptError(path, "schema_version must be an integer")
    for key in LIST_COLLECTIONS:
        value = state.get(key)
        if not isinstance(value, list):
            raise StateCorruptError(path, f"{key} must be a list")
        if any(not isinstance(item, dict) for item in value):
            raise StateCorruptError(path, f"{key} contains a non-object entry")
    for key in DICT_COLLECTIONS:
        if not isinstance(state.get(key), dict):
            raise StateCorruptError(path, f"{key} must be an object")


class StateStore:
    def __init__(self, path: Path):
        self.path = path
        self._lock = threading.Lock()

    @property
    def backup_path(self) -> Path:
        return self.path.with_suffix(self.path.suffix + ".bak")

    def load(self) -> dict[str, Any]:
        if not self.path.exists():
            state = default_state()
            self.save(state)
            return state
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise StateCorruptError(self.path, str(exc)) from exc
        if not isinstance(data, dict):
            raise StateCorruptError(self.path, "root is not an object")
        for key, value in default_state().items():
            data.setdefault(key, value)
        _check_shape(data, self.path)
        return data

    def _write_backup(self) -> None:
        if not self.path.exists():
            return
        try:
            json.loads(self.path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError, UnicodeDecodeError):
            # Never replace a good backup with a file we already know is broken.
            return
        temp_backup = self.backup_path.with_suffix(self.backup_path.suffix + ".tmp")
        shutil.copy2(self.path, temp_backup)
        os.replace(temp_backup, self.backup_path)

    def save(self, state: dict[str, Any]) -> None:
        _check_shape(state, self.path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._write_backup()
        temp_path = self.path.with_suffix(self.path.suffix + ".tmp")
        temp_path.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(temp_path, self.path)

    def update(self, mutator: Callable[[dict[str, Any]], Any]) -> dict[str, Any]:
        with self._lock:
            state = self.load()
            result = mutator(state)
            self.save(state)
            return state if result is None else result

    def restore_backup(self) -> Path:
        """Put the last good snapshot back, keeping the corrupt file for forensics."""
        if not self.backup_path.is_file():
            raise FileNotFoundError(f"No state backup exists at {self.backup_path}")
        corrupt_path = self.path.with_name(
            f"{self.path.name}.corrupt-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
        )
        if self.path.exists():
            os.replace(self.path, corrupt_path)
        shutil.copy2(self.backup_path, self.path)
        _check_shape(self.load(), self.path)
        return corrupt_path
