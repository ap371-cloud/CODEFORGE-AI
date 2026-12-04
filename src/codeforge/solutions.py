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

    tests = extract_changed_tests(repository_path, base, evidence, tests_patch, test_files, source_files)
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


def extract_changed_tests(
    repository_path: Path,
    base: str,
    evidence: str,
    tests_patch: str,
    test_files: list[str],
    source_files: list[str],
) -> dict:
    changes = _patch_changes(tests_patch)
    changed_symbols = _changed_symbols(repository_path, base, evidence, source_files)
    feature: list[dict] = []
    negative: list[dict] = []
    used: set[str] = set()
    diagnostics: dict[str, list[str]] = {
        "context_only": [],
        "docstring_only": [],
        "removed_tests": [],
        "not_collectable": [],
        "missing_targets": [],
        "unmapped_tests": [],
    }

    for path in test_files:
        old_functions = _test_functions(repository_path, base, path)
        new_functions = _test_functions(repository_path, evidence, path)
        if not new_functions:
            diagnostics["missing_targets"].append(path)
            continue
        file_changes = changes.get(path, {"added": set(), "removed": set()})
        added_lines = file_changes["added"]
        removed_lines = file_changes["removed"]

        for key, info in new_functions.items():
            old_info = old_functions.get(key)
            if old_info is None:
                change_kind = "added"
            else:
                changed_new = added_lines.intersection(range(info["start"], info["end"] + 1))
                changed_old = removed_lines.intersection(range(old_info["start"], old_info["end"] + 1))
                if not changed_new and not changed_old:
                    diagnostics["context_only"].append(key)
                    continue
                if not _meaningful_change(info, old_info, changed_new, changed_old):
                    diagnostics["docstring_only"].append(key)
                    continue
                change_kind = "modified"

            if not info["collectable"]:
                diagnostics["not_collectable"].append(key)
                continue

            related = sorted(set(changed_symbols).intersection(info["identifiers"]))
            if not related:
                related = sorted(
                    symbol
                    for symbol in changed_symbols
                    if symbol.rsplit(".", 1)[-1] in info["identifiers"]
                )
            row = {
                "id": _unique(f"{'nt' if info['negative'] else 'ft'}_{key.replace('.', '_')}", used),
                "name": info["name"],
                "class_name": info["class_name"],
                "file": path,
                "line": info["start"],
                "change_kind": change_kind,
                "expected": "raises the documented error" if info["negative"] else "matches the evidence behaviour",
                "raises": info["raises"],
                "mixed_assertions": info["raises"] and not info["negative"],
                "related_symbols": related,
                "relevance": "direct" if related else "unmapped",
                "status": "not_run",
            }
            if not related:
                diagnostics["unmapped_tests"].append(key)
            (negative if info["negative"] else feature).append(row)

        for key in old_functions:
            if key not in new_functions:
                diagnostics["removed_tests"].append(key)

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
        "changed_symbols": changed_symbols,
        "diagnostics": diagnostics,
        "source": "pipeline",
        "prepared_at": datetime.now(timezone.utc).isoformat(),
    }


def _patch_changes(patch: str) -> dict[str, dict[str, set[int]]]:
    """Return added/removed new- and old-side line numbers for each test file."""
    files: dict[str, dict[str, set[int]]] = {}
    current: dict[str, set[int]] | None = None
    old_line = new_line = 0
    in_hunk = False

    for line in patch.splitlines():
        if line.startswith("diff --git "):
            current = None
            in_hunk = False
            continue
        if line.startswith("+++ "):
            target = line[4:].strip()
            if target == "/dev/null":
                current = None
                continue
            path = target[2:] if target.startswith("b/") else target
            current = files.setdefault(path, {"added": set(), "removed": set()})
            continue
        if current is None:
            continue
        if line.startswith("@@"):
            match = re.match(r"@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@", line)
            if match:
                old_line = int(match.group(1))
                new_line = int(match.group(2))
                in_hunk = True
            continue
        if not in_hunk:
            continue
        if line.startswith("\\"):
            continue
        if line.startswith(" "):
            old_line += 1
            new_line += 1
        elif line.startswith("-"):
            current["removed"].add(old_line)
            old_line += 1
        elif line.startswith("+"):
            current["added"].add(new_line)
            new_line += 1
    return files


def _test_functions(repository_path: Path, revision: str, path: str) -> dict[str, dict]:
    source = _source_at(repository_path, revision, path)
    if source is None:
        return {}
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return {}
    lines = source.splitlines()
    found: dict[str, dict] = {}

    def visit(node: ast.AST, class_name: str | None, in_function: bool) -> None:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            collectable = not in_function and (
                class_name is None or class_name.rsplit(".", 1)[-1].startswith("Test")
            )
            if not in_function and node.name.startswith("test_"):
                key = f"{class_name}.{node.name}" if class_name else node.name
                raises, other_assertions = _exception_usage(node)
                docstring_lines = _docstring_lines(node)
                found[key] = {
                    "name": node.name,
                    "class_name": class_name,
                    "start": node.lineno,
                    "end": node.end_lineno or node.lineno,
                    "docstring_lines": docstring_lines,
                    "lines": lines,
                    "raises": raises,
                    "negative": raises and other_assertions == 0,
                    "collectable": collectable,
                    "identifiers": _referenced_identifiers(node),
                }
            for child in ast.iter_child_nodes(node):
                visit(child, class_name, True)
            return
        if isinstance(node, ast.ClassDef):
            nested_name = f"{class_name}.{node.name}" if class_name else node.name
            for child in ast.iter_child_nodes(node):
                visit(child, nested_name, in_function)
            return
        for child in ast.iter_child_nodes(node):
            visit(child, class_name, in_function)

    visit(tree, None, False)
    return found


def _source_at(repository_path: Path, revision: str, path: str) -> str | None:
    try:
        return run_git(["show", f"{revision}:{path}"], repository_path, strip=False)
    except GitFailed:
        return None


def _docstring_lines(node: ast.AST) -> set[int]:
    body = getattr(node, "body", None) or []
    if not body:
        return set()
    first = body[0]
    if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
        return set(range(first.lineno, (first.end_lineno or first.lineno) + 1))
    return set()


def _meaningful_change(
    info: dict,
    old_info: dict,
    changed_new: set[int],
    changed_old: set[int],
) -> bool:
    for line_no in changed_new:
        if _line_is_meaningful(info["lines"], line_no, info["docstring_lines"]):
            return True
    for line_no in changed_old:
        if _line_is_meaningful(old_info["lines"], line_no, old_info["docstring_lines"]):
            return True
    return False


def _line_is_meaningful(lines: list[str], line_no: int, docstring_lines: set[int]) -> bool:
    if line_no in docstring_lines:
        return False
    if line_no < 1 or line_no > len(lines):
        return True
    text = lines[line_no - 1].strip()
    return bool(text) and not text.startswith("#")


def _exception_usage(node: ast.AST) -> tuple[bool, int]:
    """Separate a test whose expected outcome is an exception from a mixed test."""
    has_raises = False
    other_assertions = 0

    def visit(current: ast.AST, in_raises: bool = False) -> None:
        nonlocal has_raises, other_assertions
        if isinstance(current, ast.With):
            raises_context = any(_is_raises_call(item.context_expr) for item in current.items)
            has_raises = has_raises or raises_context
            for item in current.items:
                visit(item.context_expr, in_raises)
                if item.optional_vars is not None:
                    visit(item.optional_vars, in_raises)
            for statement in current.body:
                visit(statement, in_raises or raises_context)
            return
        if isinstance(current, ast.Call):
            if _is_raises_call(current):
                has_raises = True
            elif (
                isinstance(current.func, ast.Attribute)
                and current.func.attr.startswith("assert")
                and not in_raises
            ):
                other_assertions += 1
        if isinstance(current, ast.Assert) and not in_raises:
            other_assertions += 1
        for child in ast.iter_child_nodes(current):
            visit(child, in_raises)

    visit(node)
    return has_raises, other_assertions


def _is_raises_call(node: ast.AST) -> bool:
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    if isinstance(func, ast.Attribute):
        return func.attr in {"raises", "assertRaises", "assertRaisesRegex"}
    return isinstance(func, ast.Name) and func.id == "raises"


def _referenced_identifiers(node: ast.AST) -> set[str]:
    identifiers: set[str] = set()
    for child in ast.walk(node):
        if isinstance(child, ast.Name):
            identifiers.add(child.id)
        elif isinstance(child, ast.Attribute):
            identifiers.add(child.attr)
    return identifiers


def _changed_symbols(
    repository_path: Path,
    base: str,
    evidence: str,
    source_files: list[str],
) -> list[str]:
    changed: set[str] = set()
    for path in source_files:
        old_source = _source_at(repository_path, base, path)
        new_source = _source_at(repository_path, evidence, path)
        old_defs = _definitions(old_source) if old_source is not None else {}
        new_defs = _definitions(new_source) if new_source is not None else {}
        for key in old_defs.keys() | new_defs.keys():
            if old_defs.get(key) != new_defs.get(key):
                changed.add(key)
    return sorted(changed)


def _definitions(source: str) -> dict[str, str]:
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return {}
    definitions: dict[str, str] = {}

    def visit(node: ast.AST, prefix: str) -> None:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            key = f"{prefix}{node.name}"
            definitions[key] = ast.get_source_segment(source, node) or ""
            for child in ast.iter_child_nodes(node):
                visit(child, f"{key}.")
            return
        for child in ast.iter_child_nodes(node):
            visit(child, prefix)

    visit(tree, "")
    return definitions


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
