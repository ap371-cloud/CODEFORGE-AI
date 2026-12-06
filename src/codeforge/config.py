from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field, ValidationError

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SETTINGS_PATH = PROJECT_ROOT / "config" / "settings.yaml"
DEFAULT_REPOSITORY_PATH = PROJECT_ROOT / "config" / "repository.yaml"


class AppSettings(BaseModel):
    name: str
    version: str
    data_dir: str = "state"
    reports_dir: str = "reports"
    repositories_dir: str = "repositories"
    generated_tasks_dir: str = "generated_tasks"


class HarborSettings(BaseModel):
    version: str
    package_schema_version: str = "1.4"
    timeout_sec: int = Field(default=3600, gt=0)


class ExecutionSettings(BaseModel):
    timeout_sec: int = Field(default=300, gt=0)
    max_total_duration_sec: int = Field(default=1800, gt=0)
    max_tests: int = Field(default=200, gt=0)
    log_max_bytes: int = Field(default=200_000, gt=0)
    max_file_size_bytes: int = Field(default=200_000, gt=0)
    max_files_per_repository: int = Field(default=4000, gt=0)
    allow_local_execution: bool = False
    allow_harbor_execution: bool = False
    capture_baseline: bool = True


class LoggingSettings(BaseModel):
    level: str = "INFO"
    json_output: bool = True


class SecuritySettings(BaseModel):
    allowed_origins: list[str] = Field(default_factory=list)
    api_token: str | None = None
    rate_limit_per_minute: int = Field(default=240, gt=0)
    heavy_rate_limit_per_minute: int = Field(default=20, gt=0)
    max_request_bytes: int = Field(default=1_000_000, gt=0)


class Settings(BaseModel):
    app: AppSettings
    harbor: HarborSettings
    execution: ExecutionSettings
    logging: LoggingSettings
    security: SecuritySettings = Field(default_factory=SecuritySettings)
    project_root: Path = PROJECT_ROOT

    def path(self, key: str) -> Path:
        return self.project_root / getattr(self.app, key)


class RepositoryEntry(BaseModel):
    id: str
    url: str
    name: str
    language: str
    baseline_ref: str | None = None


class RepositoryCatalog(BaseModel):
    allowed_hosts: list[str]
    supported: list[RepositoryEntry]


def _read_yaml(path: Path) -> dict[str, Any]:
    try:
        raw = path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise FileNotFoundError(f"Configuration file not found: {path}") from exc
    data = yaml.safe_load(raw)
    if not isinstance(data, dict):
        raise ValueError(f"Configuration root must be a mapping: {path}")
    return data


def _coerce(raw: str, current: Any) -> Any:
    if isinstance(current, bool):
        return raw.strip().lower() in {"1", "true", "yes", "on"}
    if isinstance(current, int):
        return int(raw)
    return raw


def load_settings(path: Path | None = None) -> Settings:
    config_path = path or DEFAULT_SETTINGS_PATH
    data = _read_yaml(config_path)

    overrides = {
        ("app", "data_dir"): "CODEFORGE_DATA_DIR",
        ("app", "reports_dir"): "CODEFORGE_REPORTS_DIR",
        ("app", "repositories_dir"): "CODEFORGE_REPOSITORIES_DIR",
        ("app", "generated_tasks_dir"): "CODEFORGE_GENERATED_TASKS_DIR",
        ("harbor", "version"): "CODEFORGE_HARBOR_VERSION",
        ("execution", "timeout_sec"): "CODEFORGE_EXECUTION_TIMEOUT_SEC",
        ("execution", "max_total_duration_sec"): "CODEFORGE_MAX_TEST_DURATION_SEC",
        ("execution", "max_tests"): "CODEFORGE_MAX_TESTS",
        ("execution", "log_max_bytes"): "CODEFORGE_TEST_LOG_MAX_BYTES",
        ("execution", "allow_local_execution"): "CODEFORGE_ALLOW_LOCAL_EXECUTION",
        ("execution", "allow_harbor_execution"): "CODEFORGE_ALLOW_HARBOR_EXECUTION",
        ("execution", "capture_baseline"): "CODEFORGE_CAPTURE_BASELINE",
        ("harbor", "timeout_sec"): "CODEFORGE_HARBOR_TIMEOUT_SEC",
        ("logging", "level"): "CODEFORGE_LOG_LEVEL",
        ("logging", "json_output"): "CODEFORGE_JSON_LOGS",
        ("security", "api_token"): "CODEFORGE_API_TOKEN",
        ("security", "rate_limit_per_minute"): "CODEFORGE_RATE_LIMIT_PER_MINUTE",
        ("security", "heavy_rate_limit_per_minute"): "CODEFORGE_HEAVY_RATE_LIMIT_PER_MINUTE",
        ("security", "max_request_bytes"): "CODEFORGE_MAX_REQUEST_BYTES",
    }
    for (section, key), env_name in overrides.items():
        if env_name in os.environ:
            current = data.get(section, {}).get(key, "")
            if current is None:
                current = ""
            data.setdefault(section, {})[key] = _coerce(os.environ[env_name], current)

    if "CODEFORGE_ALLOWED_ORIGINS" in os.environ:
        raw_origins = os.environ["CODEFORGE_ALLOWED_ORIGINS"]
        data.setdefault("security", {})["allowed_origins"] = [
            item.strip().rstrip("/") for item in raw_origins.split(",") if item.strip()
        ]

    try:
        return Settings.model_validate(data)
    except ValidationError as exc:
        raise ValueError(f"Invalid settings in {config_path}: {exc}") from exc


def load_repository_catalog(path: Path | None = None) -> RepositoryCatalog:
    config_path = path or DEFAULT_REPOSITORY_PATH
    data = _read_yaml(config_path)
    try:
        return RepositoryCatalog.model_validate(data)
    except ValidationError as exc:
        raise ValueError(f"Invalid repository catalog in {config_path}: {exc}") from exc
