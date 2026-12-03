from __future__ import annotations

import subprocess
from pathlib import Path

from codeforge.execution import execute_reference_tests
from codeforge.solutions import prepare_reference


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
    assert result["summary"] == {"total": 4, "passed": 4, "failed": 0}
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
