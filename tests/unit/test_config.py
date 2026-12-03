from pathlib import Path

import pytest

from codeforge.config import (
    DEFAULT_REPOSITORY_PATH,
    DEFAULT_SETTINGS_PATH,
    load_repository_catalog,
    load_settings,
)


def test_default_settings_load() -> None:
    settings = load_settings()
    assert settings.app.name == "CodeForge AI"
    assert settings.harbor.version == "0.25.0"
    assert settings.execution.timeout_sec == 300
    assert settings.path("data_dir").name == "state"


def test_environment_override(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("CODEFORGE_DATA_DIR", str(tmp_path / "custom-state"))
    monkeypatch.setenv("CODEFORGE_LOG_LEVEL", "DEBUG")
    monkeypatch.setenv("CODEFORGE_JSON_LOGS", "false")
    settings = load_settings()
    assert settings.app.data_dir == str(tmp_path / "custom-state")
    assert settings.logging.level == "DEBUG"
    assert settings.logging.json_output is False


def test_repository_catalog() -> None:
    catalog = load_repository_catalog()
    assert DEFAULT_REPOSITORY_PATH.exists()
    click = catalog.supported[0]
    assert click.name == "pallets/click"
    assert click.baseline_ref and len(click.baseline_ref) == 40
    assert "github.com" in catalog.allowed_hosts


def test_invalid_settings_are_rejected(tmp_path: Path) -> None:
    bad = tmp_path / "settings.yaml"
    bad.write_text("app:\n  name: Broken\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Invalid settings"):
        load_settings(bad)


def test_missing_settings_reports_path(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="Configuration file not found"):
        load_settings(tmp_path / "missing.yaml")


def test_default_settings_path_exists() -> None:
    assert DEFAULT_SETTINGS_PATH.is_file()
