from __future__ import annotations

import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from codeforge.config import load_settings
from codeforge.execution import TestExecutionUnavailable as ExecutionUnavailable
from codeforge.execution import _has_patch_content, _pytest_outcome, _truncate_log, execute_reference_tests
from codeforge.execution_service import TestExecutionService
from codeforge.solutions import prepare_reference
from codeforge.state import StateStore


def git(root: Path, *args: str) -> str:
    result = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=True)
    return result.stdout.strip()


def write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def commit(root: Path, message: str) -> str:
    git(root, "add", "-A")
    git(root, "commit", "--quiet", "-m", message)
    return git(root, "rev-parse", "HEAD")


def history(root: Path) -> dict:
    git(root, "init", "--quiet")
    git(root, "config", "user.email", "tests@example.invalid")
    git(root, "config", "user.name", "CodeForge Tests")
    write(root / "src" / "pkg" / "__init__.py", "")
    write(root / "src" / "pkg" / "maths.py", "def add(a, b):\n    return a - b\n")
    write(root / "tests" / "test_maths.py", "from pkg.maths import add\n\ndef test_existing():\n    assert add(3, 2) == 1\n")
    base = commit(root, "baseline")
    write(root / "src" / "pkg" / "maths.py", "def add(a, b):\n    return a + b\n")
    write(root / "tests" / "test_maths.py", "import pytest\nfrom pkg.maths import add\n\ndef test_existing():\n    assert add(3, 2) == 5\n\ndef test_negative_inputs_are_supported():\n    assert add(-3, 2) == -1\n\ndef test_invalid_type_is_rejected():\n    with pytest.raises(TypeError):\n        add(None, 2)\n")
    evidence = commit(root, "fix addition")
    return {"base": base, "evidence": evidence}


def test_reference_tests_execute_and_logs_are_persisted(tmp_path: Path) -> None:
    repository = tmp_path / "repository"
    repository.mkdir()
    facts = history(repository)
    task = {
        "id": "task_execution",
        "repository_id": "demo",
        "baseline_commit": facts["base"],
        "evidence_commit": facts["evidence"],
        "changed_files": ["src/pkg/maths.py"],
        "test_files": ["tests/test_maths.py"],
    }
    artifacts = tmp_path / "generated"
    reference = prepare_reference(repository, task, artifacts, tmp_path / "prepare-worktree")

    result = execute_reference_tests(
        repository_path=repository,
        task=task,
        reference=reference,
        artifacts_root=artifacts,
        worktree=tmp_path / "execute-worktree",
        timeout_sec=30,
    )

    assert result["status"] == "passed"
    assert result["summary"]["total"] == 4
    assert result["summary"]["passed"] == 4
    assert result["summary"]["failed"] == 0
    assert result["summary"]["timeout"] == 0
    assert result["summary"]["infrastructure_error"] == 0
    assert [row["status"] for row in result["tests"]["feature"]] == ["passed", "passed"]
    assert [row["status"] for row in result["tests"]["negative"]] == ["passed"]
    assert all(Path(row["log_path"]).is_file() for group in result["tests"].values() for row in group)
    assert not (tmp_path / "execute-worktree").exists()


def test_unsafe_test_path_is_rejected(tmp_path: Path) -> None:
    from codeforge.execution import _safe_repo_path

    assert _safe_repo_path("../outside.py") is None
    assert _safe_repo_path("/tmp/outside.py") is None
    assert _safe_repo_path("C:/outside.py") is None
    assert _safe_repo_path("tests\\\\..\\\\outside.py") is None
    assert _safe_repo_path("tests/test_ok.py") == "tests/test_ok.py"


def test_empty_patch_artifact_is_not_applied(tmp_path: Path) -> None:
    patch = tmp_path / "tests.patch"
    patch.write_text("\n  \t\n", encoding="utf-8")
    assert _has_patch_content(patch) is False
    patch.write_text("diff --git a/tests/test_example.py b/tests/test_example.py\n", encoding="utf-8")
    assert _has_patch_content(patch) is True


def test_log_truncation_enforces_utf8_byte_limit() -> None:
    clipped = _truncate_log("prefix🙂suffix", 7)
    assert len(clipped.encode("utf-8")) <= 7
    assert clipped.endswith("suffix")


def test_baseline_capture_records_feature_baseline_and_reference(tmp_path: Path) -> None:
    repository = tmp_path / "repository"
    repository.mkdir()
    facts = history(repository)
    task = {
        "id": "task_execution",
        "repository_id": "demo",
        "baseline_commit": facts["base"],
        "evidence_commit": facts["evidence"],
        "changed_files": ["src/pkg/maths.py"],
        "test_files": ["tests/test_maths.py"],
    }
    artifacts = tmp_path / "generated"
    reference = prepare_reference(repository, task, artifacts, tmp_path / "prepare-worktree")

    result = execute_reference_tests(
        repository_path=repository,
        task=task,
        reference=reference,
        artifacts_root=artifacts,
        worktree=tmp_path / "execute-worktree",
        timeout_sec=30,
        capture_baseline=True,
    )

    assert result["status"] == "passed"
    assert result["summary"]["passed"] == 4
    assert len(result["baseline_feature"]) == 2
    assert all(row["status"] in {"passed", "failed"} for row in result["baseline_feature"])
    # feature tests that encode the fixed behavior should fail on the unfixed baseline
    assert any(row["status"] == "failed" for row in result["baseline_feature"])


def test_execution_rejects_test_plan_above_configured_limit(tmp_path: Path) -> None:
    artifacts = tmp_path / "artifacts"
    artifacts.mkdir()
    solution_patch = artifacts / "solution.patch"
    tests_patch = artifacts / "tests.patch"
    solution_patch.write_text("diff --git a/src/example.py b/src/example.py\n", encoding="utf-8")
    tests_patch.write_text("diff --git a/tests/test_example.py b/tests/test_example.py\n", encoding="utf-8")
    reference = {
        "artifacts": {
            "solution_patch": str(solution_patch),
            "tests_patch": str(tests_patch),
        },
        "tests": {
            "feature": [
                {"id": "ft_one", "name": "test_one", "file": "tests/test_example.py"},
                {"id": "ft_two", "name": "test_two", "file": "tests/test_example.py"},
            ],
            "regression": [],
            "negative": [],
        },
    }
    with pytest.raises(ExecutionUnavailable, match="configured max_tests"):
        execute_reference_tests(
            repository_path=tmp_path / "repository",
            task={"id": "task_limit"},
            reference=reference,
            artifacts_root=tmp_path / "generated",
            worktree=tmp_path / "worktree",
            timeout_sec=30,
            max_tests=1,
        )


def test_execution_service_persists_baseline_and_execution_metadata(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    settings = load_settings()
    app_settings = settings.app.model_copy(update={
        "data_dir": str(tmp_path / "state"),
        "generated_tasks_dir": str(tmp_path / "generated"),
    })
    scoped = settings.model_copy(update={
        "app": app_settings,
        "project_root": tmp_path,
        "execution": settings.execution.model_copy(update={"allow_local_execution": True}),
    })
    store = StateStore(scoped.path("data_dir") / "pipeline.json")
    store.update(lambda state: state.update({
        "tasks": [{
            "id": "task_demo",
            "repository_id": "click",
            "baseline_commit": "a" * 40,
            "instruction": "Fix it.",
            "acceptance_criteria": ["It works."],
        }],
        "references": {"task_demo": {"artifacts": {}, "tests": {}}},
        "tests": {"task_demo": {"feature": [], "regression": [], "negative": []}},
    }) or None)

    fake_result = {
        "task_id": "task_demo",
        "status": "passed",
        "execution_mode": "local_process",
        "security_note": "not a sandbox",
        "started_at": "2026-12-05T00:00:00Z",
        "finished_at": "2026-12-05T00:00:02Z",
        "summary": {"total": 1, "passed": 1, "failed": 0, "timeout": 0, "infrastructure_error": 0, "not_run": 0, "skipped": 0},
        "tests": {
            "feature": [{"id": "ft_one", "status": "passed"}],
            "regression": [],
            "negative": [],
        },
        "baseline_feature": [{"id": "ft_one", "status": "failed"}],
    }
    monkeypatch.setattr("codeforge.execution_service.execute_reference_tests", lambda **_kwargs: dict(fake_result))

    class StubManager:
        def entry_for_id(self, repository_id: str):
            assert repository_id == "click"
            return object()

        def checkout(self, _entry):
            return SimpleNamespace(path=tmp_path / "repository")

    result = TestExecutionService(scoped, store, manager=StubManager()).run("task_demo")

    saved = store.load()["tests"]["task_demo"]
    assert result["status"] == "passed"
    assert saved["baseline"][0]["status"] == "failed"
    assert saved["execution"]["summary"]["passed"] == 1
    assert store.load()["tasks"][0]["execution_status"] == "passed"

def test_collection_import_error_is_a_failure_not_infrastructure():
    status, reason = _pytest_outcome(
        4,
        "ERROR collecting tests/test_testing.py\nImportError: cannot import name '_get_binary_stream'",
    )
    assert status == "failed"
    assert "import" in reason.lower()


def test_missing_test_target_stays_infrastructure_error():
    status, reason = _pytest_outcome(4, "ERROR: file or directory not found: tests/missing.py")
    assert status == "infrastructure_error"
    assert "exit code 4" in reason
