from __future__ import annotations

import ast
import re
from datetime import datetime, timezone
from pathlib import Path

from .repository import GitFailed, run_git

TEST_CONTEXT = re.compile(r"^(?:async\s+)?def\s+(test_\w+)\s*\(")
TEST_ADDED = re.compile(r"^\s*(?:async\s+)?def\s+(test_\w+)\s*\(")


class ReferenceError(Exception):
    code = "reference_failed"


class ReferenceUnavailable(ReferenceError):
    code = "reference_unavailable"


class ReferenceArtifactMissing(ReferenceError):
    code = "reference_artifact_missing"


class ReferenceNotFound(ReferenceError):
    code = "reference_not_found"


def prepare_reference(
    repository_path: Path,
    task: dict,
    artifacts_root: Path,
    worktree: Path,
) -> dict:
    base = task["baseline_commit"]
    evidence = task["evidence_commit"]
    source_files = list(task.get("changed_files") or [])
    test_files = list(task.get("test_files") or [])
    if not source_files:
        raise ReferenceUnavailable(f"{task['id']} has no source files to extract")
    if not test_files:
        raise ReferenceUnavailable(f"{task['id']} has no test files to extract")

    artifact_dir = artifacts_root / task["id"]
    artifact_dir.mkdir(parents=True, exist_ok=True)

    solution_patch = _diff(repository_path, base, evidence, source_files)
    tests_patch = _diff(repository_path, base, evidence, test_files)
    if not solution_patch.strip():
        raise ReferenceUnavailable("The evidence diff produced an empty solution patch")

    solution_path = artifact_dir / "solution.patch"
    tests_path = artifact_dir / "tests.patch"
    solution_path.write_text(_ensure_newline(solution_patch), encoding="utf-8", newline="\n")
    tests_path.write_text(_ensure_newline(tests_patch), encoding="utf-8", newline="\n")

    checks = [
        _check("solution_patch_present", bool(solution_patch.strip()), f"{len(source_files)} source file(s)"),
        _check("tests_patch_present", bool(tests_patch.strip()), f"{len(test_files)} test file(s)"),
    ]

    worktree.parent.mkdir(parents=True, exist_ok=True)
    _remove_worktree(repository_path, worktree)
    try:
        run_git(["worktree", "add", "--detach", "--force", str(worktree), base], repository_path)
        run_git(["apply", "--check", "--whitespace=nowarn", str(solution_path)], worktree)
        checks.append(_check("solution_applies_at_base", True, f"git apply --check at {base[:12]}"))
        if tests_patch.strip():
            run_git(["apply", "--check", "--whitespace=nowarn", str(tests_path)], worktree)
            checks.append(_check("tests_apply_at_base", True, "test patch applies to the baseline tree"))
        run_git(["apply", "--whitespace=nowarn", str(solution_path)], worktree)
        if tests_patch.strip():
            run_git(["apply", "--whitespace=nowarn", str(tests_path)], worktree)

        touched = [*source_files, *test_files]
        # New files stay untracked after `git apply`; staging makes them visible to the
        # tree comparison, which is the only reason this throwaway index is touched.
        run_git(["add", "-A", "--", *touched], worktree)
        drift = run_git(["diff", "--cached", "--name-only", evidence, "--", *touched], worktree)
        checks.append(
            _check(
                "patched_tree_matches_evidence",
                not drift.strip(),
                "patched files match the evidence commit" if not drift.strip() else f"drift: {drift.strip()}",
            )
        )
        if drift.strip():
            raise ReferenceUnavailable(f"Patched tree does not match evidence: {drift.strip()}")
    finally:
        _remove_worktree(repository_path, worktree)

    tests = _extract_tests(repository_path, evidence, tests_patch, test_files)
    metadata = {
        "task_id": task["id"],
        "repository_id": task["repository_id"],
        "baseline_commit": base,
        "evidence_commit": evidence,
        "changed_files": source_files,
        "test_files": test_files,
        "artifacts": {
            "solution_patch": str(solution_path),
            "tests_patch": str(tests_path),
        },
        "checks": checks,
        "prepared_at": datetime.now(timezone.utc).isoformat(),
    }
    metadata_path = artifact_dir / "metadata.json"
    metadata_path.write_text(_json(metadata), encoding="utf-8")
    metadata["artifacts"]["metadata"] = str(metadata_path)
    metadata["patch"] = solution_path.read_text(encoding="utf-8")
    metadata["tests"] = tests
    return metadata


def load_reference(reference: dict) -> dict:
    solution_path = Path(reference["artifacts"]["solution_patch"])
    if not solution_path.is_file():
        raise ReferenceArtifactMissing(f"Missing solution patch: {solution_path}")
    return {**reference, "patch": solution_path.read_text(encoding="utf-8")}


def _diff(repository_path: Path, base: str, evidence: str, paths: list[str]) -> str:
    # `run_git` strips trailing whitespace by default, which corrupts patch context lines.
    return run_git(
        ["diff", "--no-color", "--no-ext-diff", base, evidence, "--", *paths],
        repository_path,
        strip=False,
    )


def _ensure_newline(text: str) -> str:
    return text if text.endswith("\n") else f"{text}\n"


def _json(payload: dict) -> str:
    import json

    return json.dumps(payload, indent=2, ensure_ascii=False)


def _check(name: str, passed: bool, detail: str) -> dict:
    return {"name": name, "passed": passed, "detail": detail}


def _remove_worktree(repository_path: Path, worktree: Path) -> None:
    try:
        run_git(["worktree", "remove", "--force", str(worktree)], repository_path)
    except GitFailed:
        pass
    try:
        run_git(["worktree", "prune"], repository_path)
    except GitFailed:
        pass
    import shutil

    shutil.rmtree(worktree, ignore_errors=True)


def _extract_tests(repository_path: Path, evidence: str, tests_patch: str, test_files: list[str]) -> dict:
    touched = _touched_tests(tests_patch)
    feature: list[dict] = []
    negative: list[dict] = []
    used: set[str] = set()

    for path in test_files:
        functions = _test_functions(repository_path, evidence, path)
        for name in touched.get(path, []):
            if name not in functions:
                continue
            raises = functions[name]
            row = {
                "id": _unique(f"{'nt' if raises else 'ft'}_{name}", used),
                "name": name,
                "file": path,
                "expected": "raises the documented error" if raises else "matches the evidence behaviour",
                "status": "not_run",
            }
            (negative if raises else feature).append(row)

    regression = [
        {
            "id": _unique(f"rt_{_slug(path)}", used),
            "name": f"Existing tests in {path}",
            "file": path,
            "expected": "baseline behaviour unchanged",
            "status": "not_run",
        }
        for path in test_files
    ]
    return {
        "feature": feature,
        "regression": regression,
        "negative": negative,
        "source": "pipeline",
        "prepared_at": datetime.now(timezone.utc).isoformat(),
    }


def _touched_tests(patch: str) -> dict[str, list[str]]:
    touched: dict[str, list[str]] = {}
    current: str | None = None
    for line in patch.splitlines():
        if line.startswith("+++ "):
            target = line[4:].strip()
            current = target[2:] if target.startswith("b/") else target
            touched.setdefault(current, [])
            continue
        if current is None:
            continue
        if line.startswith("@@"):
            match = TEST_CONTEXT.match(line.split("@@", 2)[-1].strip())
            if match:
                _remember(touched[current], match.group(1))
        elif line.startswith(" "):
            match = TEST_CONTEXT.match(line.strip())
            if match:
                _remember(touched[current], match.group(1))
        elif line.startswith("+") and not line.startswith("+++"):
            match = TEST_ADDED.match(line[1:])
            if match:
                _remember(touched[current], match.group(1))
    return touched


def _remember(bucket: list[str], name: str) -> None:
    if name not in bucket:
        bucket.append(name)


def _test_functions(repository_path: Path, evidence: str, path: str) -> dict[str, bool]:
    try:
        source = run_git(["show", f"{evidence}:{path}"], repository_path)
    except GitFailed:
        return {}
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return {}
    found: dict[str, bool] = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_"):
            found[node.name] = _raises(node)
    return found


def _raises(node: ast.AST) -> bool:
    for child in ast.walk(node):
        if isinstance(child, ast.Call):
            func = child.func
            if isinstance(func, ast.Attribute) and func.attr == "raises":
                return True
            if isinstance(func, ast.Name) and func.id == "raises":
                return True
    return False


def _slug(path: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", path.lower()).strip("_")


def _unique(candidate: str, used: set[str]) -> str:
    name = candidate
    index = 2
    while name in used:
        name = f"{candidate}_{index}"
        index += 1
    used.add(name)
    return name
