from pathlib import Path

import pytest

from codeforge.solutions import (
    ReferenceArtifactMissing,
    ReferenceUnavailable,
    load_reference,
    prepare_reference,
)


def run_git(path: Path, *args: str) -> str:
    import subprocess

    result = subprocess.run(["git", *args], cwd=path, capture_output=True, text=True, check=True)
    return result.stdout.strip()


def write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def commit(path: Path, message: str) -> str:
    run_git(path, "add", ".")
    run_git(path, "commit", "--quiet", "-m", message)
    return run_git(path, "rev-parse", "HEAD")


def build_history(root: Path) -> dict:
    run_git(root, "init", "--quiet")
    run_git(root, "config", "user.email", "test@example.invalid")
    run_git(root, "config", "user.name", "Test")

    write(root / "src" / "pkg" / "__init__.py", "")
    write(root / "src" / "pkg" / "core.py", 'def greet():\n    return "hi"\n')
    write(
        root / "tests" / "test_core.py",
        'from pkg.core import greet\n\n\ndef test_greet():\n    assert greet() == "hi"\n',
    )
    base = commit(root, "Initial greeting")

    write(
        root / "src" / "pkg" / "core.py",
        'def greet(name: str = "world"):\n    return f"hello {name}"\n\n\n'
        "def farewell(name: str = \"\"):\n"
        '    if not name:\n        raise ValueError("name required")\n'
        '    return f"bye {name}"\n',
    )
    write(
        root / "tests" / "test_core.py",
        'import pytest\n\nfrom pkg.core import farewell, greet\n\n\n'
        "def test_greet():\n"
        '    assert greet() == "hello world"\n\n\n'
        "def test_farewell():\n"
        '    assert farewell("ada") == "bye ada"\n\n\n'
        "class TestRejects:\n"
        "    def test_empty_name(self):\n"
        "        with pytest.raises(ValueError):\n"
        '            farewell("")\n',
    )
    evidence = commit(root, "Greet with a name and add farewell")
    return {"base": base, "evidence": evidence}


def task_for(facts: dict) -> dict:
    return {
        "id": "task_demo",
        "repository_id": "demo",
        "baseline_commit": facts["base"],
        "evidence_commit": facts["evidence"],
        "changed_files": ["src/pkg/core.py"],
        "test_files": ["tests/test_core.py"],
    }


def test_reference_patch_and_tests_come_from_evidence(tmp_path: Path) -> None:
    facts = build_history(tmp_path)
    artifacts = tmp_path / "artifacts"
    worktree = tmp_path / "worktrees" / "task_demo"

    reference = prepare_reference(tmp_path, task_for(facts), artifacts, worktree)

    assert [check["name"] for check in reference["checks"]] == [
        "solution_patch_present",
        "tests_patch_present",
        "solution_applies_at_base",
        "tests_apply_at_base",
        "patched_tree_matches_evidence",
    ]
    assert all(check["passed"] for check in reference["checks"])
    assert "+def farewell" in reference["patch"]
    assert "tests.patch" in reference["artifacts"]["tests_patch"]
    assert not worktree.exists()

    names = {row["name"] for row in reference["tests"]["feature"]}
    assert names == {"test_greet", "test_farewell"}
    assert [row["name"] for row in reference["tests"]["negative"]] == ["test_empty_name"]
    assert reference["tests"]["regression"][0]["file"] == "tests/test_core.py"
    assert all(row["status"] == "not_run" for row in reference["tests"]["feature"])


def test_reference_is_readable_after_extraction(tmp_path: Path) -> None:
    facts = build_history(tmp_path)
    artifacts = tmp_path / "artifacts"
    reference = prepare_reference(tmp_path, task_for(facts), artifacts, tmp_path / "worktrees" / "task_demo")
    stored = {key: value for key, value in reference.items() if key not in {"patch", "tests"}}

    loaded = load_reference(stored)

    assert loaded["patch"] == reference["patch"]
    assert loaded["task_id"] == "task_demo"


def test_reference_requires_source_and_test_files(tmp_path: Path) -> None:
    facts = build_history(tmp_path)
    task = {**task_for(facts), "test_files": []}

    with pytest.raises(ReferenceUnavailable):
        prepare_reference(tmp_path, task, tmp_path / "artifacts", tmp_path / "worktrees" / "task_demo")


def test_missing_artifact_is_reported(tmp_path: Path) -> None:
    with pytest.raises(ReferenceArtifactMissing):
        load_reference({"artifacts": {"solution_patch": str(tmp_path / "gone.patch")}})
