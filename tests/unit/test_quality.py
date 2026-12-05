from __future__ import annotations

import subprocess
from pathlib import Path

from codeforge.quality import assess_tasks


def git(path: Path, *args: str) -> str:
    result = subprocess.run(["git", *args], cwd=path, capture_output=True, text=True, check=True)
    return result.stdout.strip()


def write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def history(root: Path) -> dict:
    root.mkdir(parents=True, exist_ok=True)
    git(root, "init", "--quiet")
    git(root, "config", "user.email", "tests@example.invalid")
    git(root, "config", "user.name", "Tests")
    write(root / "src" / "pkg" / "__init__.py", "")
    write(root / "src" / "pkg" / "core.py", 'def greet():\n    return "hi"\n')
    write(root / "tests" / "test_core.py", 'from pkg.core import greet\n\ndef test_greet():\n    assert greet() == "hi"\n')
    git(root, "add", "-A")
    git(root, "commit", "--quiet", "-m", "baseline")
    base = git(root, "rev-parse", "HEAD")
    write(
        root / "src" / "pkg" / "core.py",
        'def greet():\n    return "hello"\n\n\ndef farewell(name):\n    return f"bye {name}"\n',
    )
    write(
        root / "tests" / "test_core.py",
        'from pkg.core import farewell, greet\n\ndef test_greet():\n    assert greet() == "hello"\n\n'
        'def test_farewell():\n    assert farewell("ada") == "bye ada"\n',
    )
    git(root, "add", "-A")
    git(root, "commit", "--quiet", "-m", "change greeting and add farewell")
    return {"base": base, "evidence": git(root, "rev-parse", "HEAD")}


def task(facts: dict, task_id: str, requirements: list[str]) -> dict:
    return {
        "id": task_id,
        "repository_id": "demo",
        "baseline_commit": facts["base"],
        "evidence_commit": facts["evidence"],
        "changed_files": ["src/pkg/core.py"],
        "test_files": ["tests/test_core.py"],
        "requirements": requirements,
        "acceptance_criteria": ["`tests/test_core.py::test_farewell` passes on the completed change."],
    }


def test_quality_uses_real_symbols_and_flags_near_duplicates(tmp_path: Path) -> None:
    facts = history(tmp_path)
    tasks = [
        task(facts, "task_one", ["Add `farewell` and update `greet` in `src/pkg/core.py`."]),
        task(facts, "task_two", ["Add `farewell` and update `greet` in `src/pkg/core.py`."]),
    ]

    assess_tasks(tasks, tmp_path)

    assert {"greet", "farewell"}.issubset(set(tasks[0]["quality"]["changed_symbols"]))
    assert tasks[0]["quality"]["duplicate_of"] is None
    assert tasks[1]["quality"]["duplicate_of"] == "task_one"
    assert any("Near-duplicate" in reason for reason in tasks[1]["quality"]["rejection_reasons"])


def test_quality_rejects_generic_requirements_and_baseline_passing_tests(tmp_path: Path) -> None:
    facts = history(tmp_path)
    bad = task(facts, "task_bad", ["Implement the requested change.", "Preserve unrelated public behaviour."])
    tests = {
        "task_bad": {
            "feature": [{"id": "ft_one", "name": "test_farewell", "status": "passed"}],
            "negative": [],
            "baseline": [{"id": "ft_one", "name": "test_farewell", "status": "passed"}],
        }
    }

    assess_tasks([bad], tmp_path, tests)

    reasons = " ".join(bad["quality"]["rejection_reasons"])
    assert bad["quality"]["classification"] == "rejected"
    assert "do not name any changed production symbol" in reasons
    assert "also pass on the unfixed baseline" in reasons
