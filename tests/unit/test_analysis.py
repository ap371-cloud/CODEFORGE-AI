from pathlib import Path

from codeforge.analysis import analyze_repository
from codeforge.config import (
    AppSettings,
    ExecutionSettings,
    HarborSettings,
    LoggingSettings,
    Settings,
)


def make_settings(tmp_path: Path, **execution) -> Settings:
    return Settings(
        app=AppSettings(name="test", version="0.0.0"),
        harbor=HarborSettings(version="0.25.0"),
        execution=ExecutionSettings(**execution),
        logging=LoggingSettings(),
        project_root=tmp_path,
    )


def build_fixture(root: Path) -> None:
    package = root / "src" / "pkg"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text("", encoding="utf-8")
    (package / "helpers.py").write_text("def helper():\n    return 1\n", encoding="utf-8")
    (package / "core.py").write_text(
        "\n".join(
            [
                "import json",
                "from pathlib import Path",
                "",
                "import requests",
                "from pkg.helpers import helper",
                "",
                "class Widget:",
                "    def draw(self):",
                "        return helper()",
                "",
                "def run():",
                "    return Widget().draw()",
                "",
            ]
        ),
        encoding="utf-8",
    )
    tests = root / "tests"
    tests.mkdir()
    (tests / "conftest.py").write_text("", encoding="utf-8")
    (tests / "test_core.py").write_text(
        "from pkg.core import run\n\n\ndef test_run():\n    assert run() == 1\n",
        encoding="utf-8",
    )
    (root / "pyproject.toml").write_text(
        "\n".join(
            [
                "[project]",
                'name = "fixture"',
                'version = "0.1.0"',
                'dependencies = ["requests>=2", "typing_extensions; python_version < \'3.12\'"]',
                "",
                "[project.optional-dependencies]",
                'cli = ["rich"]',
                "",
                "[project.scripts]",
                'demo = "pkg.core:run"',
                "",
                "[dependency-groups]",
                'dev = ["pytest"]',
                "",
                "[tool.pytest.ini_options]",
                'testpaths = ["tests"]',
                "",
            ]
        ),
        encoding="utf-8",
    )


def test_analyze_structure_and_metadata(tmp_path: Path) -> None:
    build_fixture(tmp_path)
    analysis = analyze_repository(tmp_path, make_settings(tmp_path))

    assert analysis.source_dirs == ["src/pkg"]
    assert analysis.test_dirs == ["tests"]
    assert analysis.dependencies == ["requests", "typing_extensions"]
    assert analysis.dependency_groups == {
        "optional:cli": ["rich"],
        "dev": ["pytest"],
    }
    assert analysis.entry_points == ["demo = pkg.core:run"]
    assert analysis.third_party_imports == ["requests"]
    assert analysis.test_command == "python -m pytest"
    assert analysis.syntax_errors == []
    assert analysis.metadata_errors == []

    summary = analysis.summary()
    assert summary["source_module_count"] == 3
    assert summary["source_class_count"] == 1
    assert summary["source_function_count"] == 3
    assert summary["primary_source_dir"] == "src/pkg"
    assert summary["truncated"] is False


def test_syntax_errors_are_recorded_not_fatal(tmp_path: Path) -> None:
    package = tmp_path / "src" / "pkg"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text("", encoding="utf-8")
    (package / "broken.py").write_text("def broken(:\n", encoding="utf-8")

    analysis = analyze_repository(tmp_path, make_settings(tmp_path))

    assert len(analysis.syntax_errors) == 1
    assert analysis.syntax_errors[0]["path"] == "src/pkg/broken.py"
    assert analysis.files_parsed == 1


def test_file_limits_are_enforced(tmp_path: Path) -> None:
    build_fixture(tmp_path)
    analysis = analyze_repository(tmp_path, make_settings(tmp_path, max_files_per_repository=2))

    assert analysis.truncated is True
    assert analysis.files_seen == 2

    tiny = analyze_repository(tmp_path, make_settings(tmp_path, max_file_size_bytes=10))
    assert tiny.files_skipped >= 1
    assert any("larger than 10 bytes" in item for item in tiny.metadata_errors)
