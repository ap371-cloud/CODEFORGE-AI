from __future__ import annotations

import subprocess
from pathlib import Path

from codeforge.config import load_settings
from codeforge.execution import execute_reference_tests
from codeforge.generation import build_task
from codeforge.reporting import ReportService
from codeforge.solutions import prepare_reference
from codeforge.state import StateStore
from codeforge.validation import build_validation


def git(path: Path, *args: str) -> str:
    result = subprocess.run(["git", *args], cwd=path, capture_output=True, text=True, check=True)
    return result.stdout.strip()


def write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def fixture_repository(root: Path) -> dict:
    root.mkdir(parents=True)
    git(root, "init", "--quiet")
    git(root, "config", "user.email", "fixture@example.invalid")
    git(root, "config", "user.name", "Fixture")
    write(root / "src" / "pkg" / "__init__.py", "")
    write(root / "src" / "pkg" / "core.py", 'def greeting(name):\n    return f"hi {name}"\n')
    write(
        root / "tests" / "test_core.py",
        'from pkg.core import greeting\n\n\ndef test_greeting():\n    assert greeting("Ada") == "hi Ada"\n',
    )
    git(root, "add", "-A")
    git(root, "commit", "--quiet", "-m", "Baseline greeting")
    base = git(root, "rev-parse", "HEAD")

    write(root / "src" / "pkg" / "core.py", 'def greeting(name):\n    return f"hello {name}"\n')
    write(
        root / "tests" / "test_core.py",
        'from pkg.core import greeting\n\n\ndef test_greeting():\n    assert greeting("Ada") == "hello Ada"\n',
    )
    git(root, "add", "-A")
    git(root, "commit", "--quiet", "-m", "Greeting now says hello")
    return {"base": base, "evidence": git(root, "rev-parse", "HEAD")}


def test_local_fixture_end_to_end_without_network(tmp_path: Path) -> None:
    repository_path = tmp_path / "repository"
    facts = fixture_repository(repository_path)
    task = build_task(
        repository_path,
        {
            "id": "cand_fixture",
            "repository_id": "fixture",
            "title": "Make greeting return hello",
            "summary": "The greeting helper must use hello instead of hi.",
            "category": "behaviour",
            "difficulty": "small",
            "evidence_commit": facts["evidence"],
            "base_commit": facts["base"],
            "evidence": {
                "source_files": ["src/pkg/core.py"],
                "test_files": ["tests/test_core.py"],
            },
        },
        {
            "id": "fixture",
            "name": "fixture/pkg",
            "analysis": {"test_command": "python -m pytest"},
        },
    )
    reference = prepare_reference(
        repository_path,
        task,
        tmp_path / "artifacts",
        tmp_path / "worktrees" / task["id"],
    )
    execution = execute_reference_tests(
        repository_path,
        task,
        reference,
        tmp_path / "artifacts",
        tmp_path / "worktrees" / "execution",
        timeout_sec=120,
        max_total_duration_sec=300,
        capture_baseline=True,
    )

    assert execution["status"] == "passed"
    assert execution["baseline_status"] == "passed"
    assert [row["status"] for row in execution["baseline"]] == ["failed"]
    assert [row["status"] for row in execution["tests"]["feature"]] == ["passed"]

    state = {
        "tasks": [task],
        "references": {task["id"]: reference},
        "tests": {
            task["id"]: {
                **execution["tests"],
                "baseline": execution["baseline"],
            }
        },
        "repositories": [],
        "candidates": [],
        "harbor_packages": [],
        "reports": [],
        "validation": {},
    }
    validation = build_validation(state, task["id"])
    assert [item["status"] for item in validation["items"][:7]] == ["passed"] * 7
    assert validation["items"][7]["status"] == "not_run"
    assert validation["status"] == "not_run"

    app = load_settings().app.model_copy(update={
        "data_dir": "state",
        "reports_dir": "reports",
        "repositories_dir": "repositories",
        "generated_tasks_dir": "generated_tasks",
    })
    settings = load_settings().model_copy(update={"app": app, "project_root": tmp_path})
    store = StateStore(tmp_path / "state" / "pipeline.json")
    store.update(lambda current: current.update(state) or None)

    report = ReportService(settings, store).generate(task["id"])
    assert report["status"] == "not_run"
    assert report["path"].endswith(f"{task['id']}.json")
    assert report["body"]["validation"]["items"][6]["status"] == "passed"
    assert report["body"]["validation"]["items"][7]["status"] == "not_run"
    assert (tmp_path / report["path"]).is_file()
