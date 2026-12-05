from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

from codeforge.config import load_settings
from codeforge.harbor import HarborExecutionDisabled, HarborPackageError, HarborService, _verification_targets
from codeforge.state import StateStore


def git(path: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=path, capture_output=True, text=True, check=True
    )
    return result.stdout.strip()


def test_harbor_package_generation_creates_valid_task_tree(tmp_path: Path) -> None:
    base = load_settings()
    app = base.app.model_copy(update={
        "data_dir": "state",
        "repositories_dir": "repositories",
        "generated_tasks_dir": "generated_tasks",
        "reports_dir": "reports",
    })
    settings = base.model_copy(update={"app": app, "project_root": tmp_path})
    repository = tmp_path / "repositories" / "click"
    repository.mkdir(parents=True)
    git(repository, "init", "--quiet")
    git(repository, "config", "user.email", "tests@example.invalid")
    git(repository, "config", "user.name", "CodeForge Tests")
    (repository / "README.md").write_text("fixture\n", encoding="utf-8")
    git(repository, "add", "README.md")
    git(repository, "commit", "--quiet", "-m", "fixture")
    baseline = git(repository, "rev-parse", "HEAD")
    git(repository, "remote", "add", "origin", "https://github.com/pallets/click")

    artifact_dir = tmp_path / "generated_tasks" / "task_demo"
    artifact_dir.mkdir(parents=True)
    solution_patch = artifact_dir / "solution.patch"
    tests_patch = artifact_dir / "tests.patch"
    solution_patch.write_text("diff --git a/a.py b/a.py\n", encoding="utf-8")
    tests_patch.write_text("diff --git a/test_a.py b/test_a.py\n", encoding="utf-8")

    task = {
        "id": "task_demo",
        "title": "Add an example feature",
        "status": "generated",
        "repository_id": "click",
        "baseline_commit": baseline,
        "evidence_commit": baseline,
        "difficulty": "easy",
        "category": "validation",
        "instruction": "Implement the example feature.",
        "requirements": ["Add the behaviour."],
        "acceptance_criteria": ["The new test passes."],
    }
    store = StateStore(tmp_path / "state" / "pipeline.json")
    store.update(lambda state: (
        state["repositories"].append({
            "id": "click",
            "url": "https://github.com/pallets/click",
            "analysis_status": "analyzed",
        }),
        state["tasks"].append(task),
        state["references"].update({
            "task_demo": {
                "artifacts": {
                    "solution_patch": str(solution_patch),
                    "tests_patch": str(tests_patch),
                }
            }
        }),
    ))

    package = HarborService(settings, store).generate("task_demo")
    root = Path(package["package_path"])
    assert (root / "task.toml").is_file()
    task_toml = (root / "task.toml").read_text(encoding="utf-8")
    assert 'environment_mode = "shared"' in task_toml
    assert 'ignore = ["shared-verifier"]' in task_toml
    assert (root / "instruction.md").is_file()
    assert (root / "environment" / "Dockerfile").is_file()
    assert (root / "solution" / "solution.patch").read_text(encoding="utf-8") == solution_patch.read_text(encoding="utf-8")
    assert (root / "solution" / "tests.patch").is_file()
    assert (root / "tests" / "tests.patch").read_bytes() == tests_patch.read_bytes()
    # Windows chmod cannot set POSIX executable bits; Harbor runs these scripts in Linux.
    if os.name != "nt":
        assert (root / "solution" / "solve.sh").stat().st_mode & 0o111
    solve_script = (root / "solution" / "solve.sh").read_text(encoding="utf-8")
    assert "grep -q '^diff --git '" in solve_script
    dockerfile = (root / "environment" / "Dockerfile").read_text(encoding="utf-8")
    assert "https://github.com/pallets/click" in dockerfile
    assert baseline in dockerfile
    assert "ARG CODEFORGE_REPOSITORY_URL" not in dockerfile
    assert "pytest==9.0.2" in dockerfile
    assert " ca-certificates less " in dockerfile
    if os.name != "nt":
        assert (root / "tests" / "test.sh").stat().st_mode & 0o111
    test_script = (root / "tests" / "test.sh").read_text(encoding="utf-8")
    assert "No extracted feature, negative, or regression targets were recorded." in test_script
    assert "python -m pytest -q; then" not in test_script
    assert "git checkout -- tests" in test_script
    assert "git apply --whitespace=nowarn /tests/tests.patch" in test_script
    assert package["package_hash"]
    assert package["verification_targets"] == []
    assert package["lint_status"] == "not_run"
    assert package["execution_status"] == "not_run"
    assert store.load()["harbor_packages"][0]["task_id"] == "task_demo"


def test_harbor_accepts_eval_level_reward_stats(tmp_path: Path) -> None:
    result = tmp_path / "result.json"
    result.write_text(
        json.dumps({
            "n_total_trials": 1,
            "stats": {
                "n_completed_trials": 1,
                "n_errored_trials": 0,
                "evals": {
                    "oracle__adhoc": {
                        "n_trials": 1,
                        "n_errors": 0,
                        "metrics": [{"mean": 1.0}],
                        "reward_stats": {"reward": {"1.0": ["task_demo__abc"]}},
                        "exception_stats": {},
                    }
                },
            },
        }),
        encoding="utf-8",
    )

    status, reward, summary, detail = HarborService._read_job_result(None, result)

    assert status == "passed"
    assert reward == 1.0
    assert summary["reward"] == 1.0
    assert summary["failures"] == []
    assert "passed with reward 1.0" in detail


def test_harbor_rejects_zero_eval_level_reward(tmp_path: Path) -> None:
    result = tmp_path / "result.json"
    result.write_text(
        json.dumps({
            "n_total_trials": 1,
            "stats": {
                "n_completed_trials": 1,
                "n_errored_trials": 0,
                "evals": {
                    "oracle__adhoc": {
                        "n_trials": 1,
                        "n_errors": 0,
                        "reward_stats": {"reward": {"0.0": ["task_demo__abc"]}},
                        "exception_stats": {},
                    }
                },
            },
        }),
        encoding="utf-8",
    )

    status, reward, summary, detail = HarborService._read_job_result(None, result)

    assert status == "failed"
    assert reward == 0.0
    assert summary["failures"] == ["Harbor reward was 0.000, not 1.0"]
    assert "not 1.0" in detail


def test_harbor_verification_targets_use_extracted_class_and_file_targets() -> None:
    targets = _verification_targets(
        {
            "feature": [
                {"file": "tests/test_core.py", "name": "test_value"},
                {"file": "tests/test_core.py", "name": "test_method", "class_name": "TestRejects"},
                {"file": "../escape.py", "name": "test_bad"},
            ],
            "negative": [{"file": "tests/test_core.py", "name": "test_error"}],
            "regression": [{"file": "tests/test_core.py"}],
        }
    )

    assert targets == [
        "tests/test_core.py::test_value",
        "tests/test_core.py::TestRejects::test_method",
        "tests/test_core.py::test_error",
        "tests/test_core.py",
    ]


def test_harbor_run_is_disabled_by_default(tmp_path: Path) -> None:
    base = load_settings()
    app = base.app.model_copy(update={"data_dir": str(tmp_path / "state")})
    settings = base.model_copy(update={"app": app, "project_root": tmp_path})
    store = StateStore(tmp_path / "state" / "pipeline.json")
    with pytest.raises(HarborExecutionDisabled):
        HarborService(settings, store).run("task_demo")


def test_harbor_task_ids_cannot_traverse_paths(tmp_path: Path) -> None:
    settings = load_settings()
    app = settings.app.model_copy(update={"data_dir": str(tmp_path / "state")})
    scoped = settings.model_copy(update={"app": app, "project_root": tmp_path})
    with pytest.raises(Exception):
        HarborService(scoped, StateStore(tmp_path / "state" / "pipeline.json")).generate("../escape")


def test_harbor_dockerfile_rejects_untrusted_or_unpinned_sources() -> None:
    with pytest.raises(HarborPackageError):
        HarborService._dockerfile("https://example.com/owner/repo", "a" * 40)
    with pytest.raises(HarborPackageError):
        HarborService._dockerfile("https://github.com/pallets/click", "main")
