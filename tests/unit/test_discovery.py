from pathlib import Path

from codeforge.analysis import RepositoryAnalysis
from codeforge.discovery import discover_candidates


def run_git(path: Path, *args: str) -> str:
    import subprocess

    result = subprocess.run(["git", *args], cwd=path, capture_output=True, text=True, check=True)
    return result.stdout.strip()


def commit(path: Path, message: str) -> str:
    run_git(path, "add", ".")
    run_git(path, "commit", "--quiet", "-m", message)
    return run_git(path, "rev-parse", "HEAD")


def write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def build_history(root: Path) -> dict:
    root.mkdir(parents=True, exist_ok=True)
    run_git(root, "init", "--quiet")
    run_git(root, "config", "user.email", "test@example.invalid")
    run_git(root, "config", "user.name", "Test")

    write(root / "src" / "pkg" / "__init__.py", "")
    write(root / "src" / "pkg" / "core.py", 'def greet():\n    return "hi"\n')
    write(root / "tests" / "test_core.py", "def test_greet():\n    assert True\n")
    first = commit(root, "Initial greeting")

    write(root / "src" / "pkg" / "core.py", 'def greet():\n    return "hello"\n')
    write(root / "tests" / "test_core.py", 'from pkg.core import greet\n\n\ndef test_greet():\n    assert greet() == "hello"\n')
    accepted = commit(root, "Fix greeting validation")

    write(root / "README.md", "words\n")
    commit(root, "Update docs")

    write(root / "src" / "pkg" / "core.py", 'def greet():\n    return "hey"\n')
    commit(root, "Change greeting again")

    write(root / "src" / "pkg" / "core.py", 'def greet():\n    return "hi"\n')
    write(root / "tests" / "test_core.py", 'from pkg.core import greet\n\n\ndef test_greet():\n    assert greet() == "hi"\n')
    commit(root, "Fix greeting validation")

    write(root / "src" / "pkg" / "core.py", "\n".join(f"VALUE_{i} = {i}" for i in range(500)))
    write(root / "tests" / "test_core.py", "\n".join(["def test_bulk():", "    assert True"]))
    commit(root, "Replace core with constants")

    return {"first": first, "accepted": accepted, "head": run_git(root, "rev-parse", "HEAD")}


def analysis() -> RepositoryAnalysis:
    return RepositoryAnalysis(source_dirs=["src/pkg"], test_dirs=["tests"])


def test_discovers_verified_commit_and_skips_noise(tmp_path: Path) -> None:
    facts = build_history(tmp_path)
    candidates, stats = discover_candidates(
        repository_path=tmp_path,
        baseline=facts["head"],
        repository_id="demo",
        analysis=analysis(),
        limit=10,
        scan_limit=50,
    )

    assert len(candidates) == 1
    candidate = candidates[0]
    assert candidate["evidence_commit"] == facts["accepted"]
    assert candidate["base_commit"] == facts["first"]
    assert candidate["title"] == "Fix greeting validation"
    assert candidate["category"] == "validation"
    assert candidate["difficulty"] == "easy"
    assert candidate["evidence"]["source_files"] == ["src/pkg/core.py"]
    assert candidate["evidence"]["test_files"] == ["tests/test_core.py"]
    assert all(check["passed"] for check in candidate["checks"])

    assert stats["accepted"] == 1
    assert stats["duplicates"] == 1
    assert stats["skipped"]["no_test_change"] == 1
    assert stats["skipped"]["no_source_change"] == 1
    assert stats["skipped"]["too_large_or_deletion_only"] == 1


def test_limit_is_respected(tmp_path: Path) -> None:
    facts = build_history(tmp_path)
    candidates, stats = discover_candidates(
        repository_path=tmp_path,
        baseline=facts["head"],
        repository_id="demo",
        analysis=analysis(),
        limit=1,
        scan_limit=50,
    )
    assert len(candidates) == 1
    assert stats["accepted"] == 1
