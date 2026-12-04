from pathlib import Path

from codeforge.generation import build_task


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
    root.mkdir(parents=True, exist_ok=True)
    run_git(root, "init", "--quiet")
    run_git(root, "config", "user.email", "test@example.invalid")
    run_git(root, "config", "user.name", "Test")

    write(root / "src" / "pkg" / "__init__.py", "")
    write(root / "src" / "pkg" / "core.py", 'def greet():\n    return "hi"\n')
    write(root / "tests" / "test_core.py", 'from pkg.core import greet\n\n\ndef test_greet():\n    assert greet() == "hi"\n')
    base = commit(root, "Initial greeting")

    write(
        root / "src" / "pkg" / "core.py",
        'def greet():\n    return "hello"\n\n\ndef farewell():\n    return "bye"\n',
    )
    write(
        root / "tests" / "test_core.py",
        'from pkg.core import farewell, greet\n\n\ndef test_greet():\n    assert greet() == "hello"\n\n\n'
        'def test_farewell():\n    assert farewell() == "bye"\n',
    )
    evidence = commit(root, "Fix greeting and add farewell")
    return {"base": base, "evidence": evidence, "head": run_git(root, "rev-parse", "HEAD")}


def candidate(facts: dict) -> dict:
    return {
        "id": "cand_demo",
        "repository_id": "demo",
        "title": "Fix greeting and add farewell",
        "summary": "Greeting returns hello and a farewell helper is added.",
        "category": "behaviour change",
        "difficulty": "easy",
        "evidence_commit": facts["evidence"],
        "base_commit": facts["base"],
        "evidence": {
            "source_files": ["src/pkg/core.py"],
            "test_files": ["tests/test_core.py"],
        },
    }


def test_task_is_grounded_in_the_evidence_diff(tmp_path: Path) -> None:
    facts = build_history(tmp_path)
    task = build_task(
        tmp_path,
        candidate(facts),
        {"id": "demo", "name": "demo/pkg", "analysis": {"test_command": "python -m pytest"}},
    )

    assert task["status"] == "generated"
    assert task["baseline_commit"] == facts["base"]
    assert task["changed_files"] == ["src/pkg/core.py"]
    assert task["test_files"] == ["tests/test_core.py"]
    assert any("farewell" in item for item in task["requirements"])
    assert "`tests/test_core.py::test_farewell` passes on the completed change." in task["acceptance_criteria"]
    assert "`tests/test_core.py::test_greet` passes on the completed change." in task["acceptance_criteria"]
    assert "Every changed feature/negative test fails on the unfixed baseline before the production change." in task["acceptance_criteria"]
    assert "The existing test suite passes with no regressions." in task["acceptance_criteria"]
    assert "Only production code may be modified." in task["constraints"]


def test_instruction_keeps_the_evidence_commit_internal(tmp_path: Path) -> None:
    facts = build_history(tmp_path)
    task = build_task(tmp_path, candidate(facts), {"id": "demo", "name": "demo/pkg"})

    assert facts["evidence"] not in task["instruction"]
    assert facts["evidence"] not in " ".join(task["technical_context"])
    assert f"baseline `{facts['base']}`" in task["instruction"]


def test_generation_is_deterministic(tmp_path: Path) -> None:
    facts = build_history(tmp_path)
    repository = {"id": "demo", "name": "demo/pkg"}

    first = build_task(tmp_path, candidate(facts), repository)
    second = build_task(tmp_path, candidate(facts), repository)

    first.pop("generated_at")
    second.pop("generated_at")
    assert first == second
