from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from .repository import run_git
from .solutions import extract_changed_tests

HUNK_CONTEXT = re.compile(r"^@@ [^@]* @@ ?(.*)$")
DEFINITION = re.compile(r"^\s*(?:async\s+)?def\s+([A-Za-z_]\w*)\s*\(")
CLASS = re.compile(r"^\s*class\s+([A-Za-z_]\w*)\s*[\(:]")
TEST_DEFINITION = re.compile(r"^\s*(?:async\s+)?def\s+(test_\w+)\s*\(")
OWNER = re.compile(r"^(?:class|def|async def)\s+([A-Za-z_]\w*)")


@dataclass
class FileChanges:
    path: str
    added: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    contexts: list[str] = field(default_factory=list)
    added_tests: list[str] = field(default_factory=list)


def build_task(
    repository_path: Path,
    candidate: dict,
    repository: dict,
) -> dict:
    base = candidate["base_commit"]
    evidence = candidate["evidence_commit"]
    source_files = list(candidate.get("evidence", {}).get("source_files") or [])
    test_files = list(candidate.get("evidence", {}).get("test_files") or [])

    source_changes = _file_changes(_patch(repository_path, base, evidence, source_files), tests=False)
    tests_patch = _patch(repository_path, base, evidence, test_files)
    test_changes = _file_changes(tests_patch, tests=True)
    test_plan = extract_changed_tests(
        repository_path, base, evidence, tests_patch, test_files, source_files
    )

    requirements = _requirements(candidate, source_changes, source_files)
    acceptance = _acceptance(test_changes, test_files, test_plan)
    constraints = _constraints()
    context = _technical_context(candidate, repository, source_files, test_files)
    title = candidate["title"]
    expected = candidate.get("summary") or title

    return {
        "id": f"task_{evidence[:10]}",
        "title": title,
        "status": "generated",
        "repository_id": candidate["repository_id"],
        "candidate_id": candidate["id"],
        "baseline_commit": base,
        "evidence_commit": evidence,
        "category": candidate.get("category", ""),
        "difficulty": candidate.get("difficulty", ""),
        "requirements": requirements,
        "acceptance_criteria": acceptance,
        "constraints": constraints,
        "expected_behaviour": expected,
        "instruction": _instruction(title, expected, source_files, requirements, acceptance, constraints, base),
        "technical_context": context,
        "changed_files": source_files,
        "test_files": test_files,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


def _patch(repository_path: Path, base: str, evidence: str, paths: list[str]) -> str:
    if not paths:
        return ""
    return run_git(["diff", "--unified=3", base, evidence, "--", *paths], repository_path)


def _file_changes(patch: str, tests: bool) -> list[FileChanges]:
    results: list[FileChanges] = []
    current: FileChanges | None = None
    for line in patch.splitlines():
        if line.startswith("+++ "):
            target = line[4:].strip()
            if target == "/dev/null":
                current = None
                continue
            path = target[2:] if target.startswith("b/") else target
            current = FileChanges(path=path)
            results.append(current)
            continue
        if current is None:
            continue
        if line.startswith("@@"):
            match = HUNK_CONTEXT.match(line)
            if match and match.group(1).strip():
                context = match.group(1).strip()
                if context not in current.contexts:
                    current.contexts.append(context)
            continue
        if line.startswith("+") and not line.startswith("+++"):
            body = line[1:]
            if tests:
                match = TEST_DEFINITION.match(body)
                if match and match.group(1) not in current.added_tests:
                    current.added_tests.append(match.group(1))
            else:
                _collect_symbol(body, current.added)
        elif line.startswith("-") and not line.startswith("---"):
            body = line[1:]
            if not tests:
                _collect_symbol(body, current.removed)
    return results


def _collect_symbol(line: str, bucket: list[str]) -> None:
    match = DEFINITION.match(line) or CLASS.match(line)
    if match and match.group(1) not in bucket:
        bucket.append(match.group(1))


def _owner(changes: FileChanges) -> str | None:
    for context in changes.contexts:
        match = OWNER.match(context)
        if match:
            return match.group(1)
    return None


def _symbol_phrase(changes: FileChanges) -> str:
    owner = _owner(changes)
    if changes.removed and not changes.added:
        names = _join(changes.removed)
        verb = f"Remove {names}"
        return f"{verb} from `{owner}` in `{changes.path}`." if owner else f"{verb} in `{changes.path}`."
    if changes.added and not changes.removed:
        names = _join(changes.added)
        verb = f"Add {names}"
        return f"{verb} to `{owner}` in `{changes.path}`." if owner else f"{verb} in `{changes.path}`."
    if changes.added and changes.removed:
        return (
            f"Update `{owner or changes.path}`: add {_join(changes.added)} and remove "
            f"{_join(changes.removed)} in `{changes.path}`."
        )
    if owner:
        return f"Update the behaviour of `{owner}` in `{changes.path}`."
    return f"Update the behaviour implemented in `{changes.path}`."


def _join(names: list[str]) -> str:
    quoted = [f"`{name}`" for name in names]
    if len(quoted) == 1:
        return quoted[0]
    return ", ".join(quoted[:-1]) + f" and {quoted[-1]}"


def _requirements(candidate: dict, source_changes: list[FileChanges], source_files: list[str]) -> list[str]:
    requirements = [f"Implement the requested change: {candidate['title']}."]
    if source_changes:
        requirements.extend(_symbol_phrase(changes) for changes in source_changes)
    elif source_files:
        requirements.append(f"Change the implementation in {_join(source_files)}.")
    requirements.append(
        "Preserve unrelated public behaviour and keep the diff limited to the production files listed above."
    )
    requirements.append("Do not modify test files; they describe the expected behaviour and are read-only.")
    return requirements


def _acceptance(
    test_changes: list[FileChanges],
    test_files: list[str],
    test_plan: dict,
) -> list[str]:
    criteria: list[str] = []
    changed_rows = [
        row
        for group in ("feature", "negative")
        for row in test_plan.get(group, [])
    ]
    for row in changed_rows:
        class_name = row.get("class_name")
        qualified = f"{row['file']}::{class_name}::{row['name']}" if class_name else f"{row['file']}::{row['name']}"
        criteria.append(f"`{qualified}` passes on the completed change.")
    if changed_rows:
        criteria.append(
            "Every changed feature/negative test fails on the unfixed baseline before the production change."
        )
    for changes in test_changes:
        if not changes.added_tests and changes.path in test_files and not changed_rows:
            criteria.append(f"All tests in `{changes.path}` pass.")
    for path in test_files:
        if not any(changes.path == path for changes in test_changes):
            criteria.append(f"All tests in `{path}` pass.")
    criteria.append("The existing test suite passes with no regressions.")
    criteria.append("No test file is modified by the solution.")
    return criteria


def _constraints() -> list[str]:
    return [
        "Only production code may be modified.",
        "Do not add runtime dependencies.",
        "Follow the repository's existing Python and type-annotation conventions.",
    ]


def _technical_context(
    candidate: dict,
    repository: dict,
    source_files: list[str],
    test_files: list[str],
) -> list[str]:
    analysis = repository.get("analysis") or {}
    test_command = analysis.get("test_command") or "python -m pytest"
    context = [
        f"Repository: {repository.get('name', candidate['repository_id'])} at baseline `{candidate['base_commit']}`.",
        f"Test command: `{test_command}`.",
        f"Category: {candidate.get('category', 'unknown')}; difficulty: {candidate.get('difficulty', 'unknown')}.",
        f"Production files in scope: {_join(source_files) if source_files else 'none recorded'}.",
        f"Test files describing the behaviour: {_join(test_files) if test_files else 'none recorded'}.",
    ]
    return context


def _instruction(
    title: str,
    expected: str,
    source_files: list[str],
    requirements: list[str],
    acceptance: list[str],
    constraints: list[str],
    base: str,
) -> str:
    lines = [
        f"# {title}",
        "",
        f"Work in the repository at baseline `{base}`.",
        "",
        expected,
        "",
        "## Files expected to change",
        "",
        *[f"- `{path}`" for path in source_files],
        "",
        "## Requirements",
        "",
        *[f"- {item}" for item in requirements],
        "",
        "## Acceptance",
        "",
        *[f"- {item}" for item in acceptance],
        "",
        "## Constraints",
        "",
        *[f"- {item}" for item in constraints],
    ]
    return "\n".join(lines)
