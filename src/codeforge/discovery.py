from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from .analysis import RepositoryAnalysis
from .repository import GitFailed, run_git

LOG_FORMAT = "%x1e%H%x1f%P%x1f%ct%x1f%s"

EXCLUDED_TITLE = re.compile(
    r"^(merge|revert|release|bump|version|changelog|docs?[:\s]|pre-commit|lint\b|typo\b|"
    r"fix typo|update readme|code style|formatting only|drop support|support for python|"
    r"require.*python|cleanups?\b|refactor (docs|tests|typing))"
    r"|(\btyping\b|t\.self|issue and pr references|references outside)",
    re.IGNORECASE,
)

CATEGORY_RULES = [
    ("validation", ("validat", "check", "bounds", "range", "constraint")),
    ("parsing", ("pars", "argument", "option", "flag", "token")),
    ("formatting", ("format", "wrap", "width", "indent", "color", "colour", "style")),
    ("completion", ("complet",)),
    ("error handling", ("error", "exception", "abort", "exit code", "raise")),
    ("prompting", ("prompt", "confirm", "input")),
    ("terminal", ("terminal", "tty", "console", "windows")),
    ("help output", ("help", "usage", "message")),
    ("typing", ("typing", "type annotation", "annotat")),
]

MAX_SOURCE_CHURN = 400
MIN_SOURCE_CHURN = 2


@dataclass
class Change:
    path: str
    additions: int
    deletions: int


@dataclass
class Commit:
    sha: str
    parents: list[str]
    timestamp: int
    subject: str
    changes: list[Change] = field(default_factory=list)


@dataclass
class DiscoveryStats:
    commits_scanned: int = 0
    accepted: int = 0
    duplicates: int = 0
    skipped: Counter = field(default_factory=Counter)

    def as_dict(self) -> dict:
        return {
            "commits_scanned": self.commits_scanned,
            "accepted": self.accepted,
            "duplicates": self.duplicates,
            "skipped": dict(self.skipped),
        }


def discover_candidates(
    repository_path: Path,
    baseline: str,
    repository_id: str,
    analysis: RepositoryAnalysis,
    limit: int = 25,
    scan_limit: int = 600,
) -> tuple[list[dict], dict]:
    source_root = analysis.summary().get("primary_source_dir")
    test_roots = [item for item in analysis.test_dirs if item != "."]

    stats = DiscoveryStats()
    commits = _read_history(repository_path, baseline, scan_limit, stats)
    parent_trees: dict[str, set[str]] = {}
    commit_trees: dict[str, set[str]] = {}
    collected: list[tuple[str, int, dict]] = []
    collection_cap = max(limit * 4, 100)

    for commit in commits:
        if len(collected) >= collection_cap:
            break
        stats.commits_scanned += 1

        source_changes = [c for c in commit.changes if _is_source(c.path, source_root)]
        test_changes = [c for c in commit.changes if _is_test(c.path, test_roots)]

        if not source_changes:
            stats.skipped["no_source_change"] += 1
            continue
        if not test_changes:
            stats.skipped["no_test_change"] += 1
            continue
        if EXCLUDED_TITLE.search(commit.subject):
            stats.skipped["excluded_message"] += 1
            continue
        if not commit.parents:
            stats.skipped["root_commit"] += 1
            continue

        source_churn = sum(c.additions + c.deletions for c in source_changes)
        if source_churn < MIN_SOURCE_CHURN:
            stats.skipped["too_small"] += 1
            continue
        if source_churn > MAX_SOURCE_CHURN or sum(c.deletions for c in source_changes) == 0:
            stats.skipped["too_large_or_deletion_only"] += 1
            continue

        parent = commit.parents[0]
        if parent not in parent_trees:
            parent_trees[parent] = _tree(repository_path, parent)
        if commit.sha not in commit_trees:
            commit_trees[commit.sha] = _tree(repository_path, commit.sha)

        missing_source = [c.path for c in source_changes if c.path not in parent_trees[parent]]
        if missing_source:
            stats.skipped["source_added_in_commit"] += 1
            continue
        missing_tests = [c.path for c in test_changes if c.path not in commit_trees[commit.sha]]
        if missing_tests:
            stats.skipped["test_missing_at_commit"] += 1
            continue
        if not _has_test_functions(repository_path, commit.sha, [c.path for c in test_changes]):
            stats.skipped["tests_have_no_test_functions"] += 1
            continue

        fingerprint = _fingerprint(commit.subject, source_changes)
        body = _commit_body(repository_path, commit.sha)
        collected.append(
            (
                fingerprint,
                commit.timestamp,
                _candidate(
                    commit=commit,
                    parent=parent,
                    repository_id=repository_id,
                    source_changes=source_changes,
                    test_changes=test_changes,
                    body=body,
                ),
            )
        )

    candidates = _deduplicate(collected, limit, stats)
    stats.accepted = len(candidates)
    return candidates, stats.as_dict()


def _deduplicate(collected: list[tuple[str, int, dict]], limit: int, stats: DiscoveryStats) -> list[dict]:
    earliest: dict[str, tuple[int, dict]] = {}
    for fingerprint, timestamp, candidate in collected:
        current = earliest.get(fingerprint)
        # git log is newest-first, so on equal second the later entry is the older commit.
        if current is None or timestamp <= current[0]:
            earliest[fingerprint] = (timestamp, candidate)
    stats.duplicates = len(collected) - len(earliest)
    keep = {id(candidate) for _, candidate in earliest.values()}
    return [candidate for _, _, candidate in collected if id(candidate) in keep][:limit]


def _read_history(
    repository_path: Path,
    baseline: str,
    scan_limit: int,
    stats: DiscoveryStats,
) -> list[Commit]:
    raw = run_git(
        [
            "log",
            "--no-merges",
            "--no-renames",
            f"-n{scan_limit}",
            f"--format={LOG_FORMAT}",
            "--numstat",
            baseline,
        ],
        repository_path,
    )
    commits: list[Commit] = []
    for block in raw.split("\x1e"):
        lines = block.strip("\n").splitlines()
        if not lines:
            continue
        parts = lines[0].split("\x1f", 3)
        if len(parts) != 4:
            stats.skipped["unparsed_commit"] += 1
            continue
        sha, parents, timestamp, subject = parts
        commit = Commit(
            sha=sha,
            parents=[item for item in parents.split() if item],
            timestamp=int(timestamp),
            subject=subject.strip(),
            changes=_parse_numstat(lines[1:]),
        )
        commits.append(commit)
    return commits


def _parse_numstat(lines: list[str]) -> list[Change]:
    changes: list[Change] = []
    for line in lines:
        parts = line.split("\t")
        if len(parts) != 3:
            continue
        added, deleted, path = parts
        if added == "-" or deleted == "-":
            continue
        changes.append(Change(path=path, additions=int(added), deletions=int(deleted)))
    return changes


def _tree(repository_path: Path, rev: str) -> set[str]:
    try:
        raw = run_git(["ls-tree", "-r", "--name-only", rev], repository_path)
    except GitFailed:
        return set()
    return {line for line in raw.splitlines() if line}


def _commit_body(repository_path: Path, sha: str) -> str:
    try:
        raw = run_git(["show", "-s", "--format=%B", sha], repository_path)
    except GitFailed:
        return ""
    lines = [line for line in raw.splitlines() if not line.lower().startswith(("co-authored-by:", "signed-off-by:"))]
    return " ".join(line.strip() for line in lines[1:] if line.strip())


def _has_test_functions(repository_path: Path, sha: str, paths: list[str]) -> bool:
    for path in paths:
        try:
            content = run_git(["show", f"{sha}:{path}"], repository_path)
        except GitFailed:
            continue
        if re.search(r"^\s*def test_", content, re.MULTILINE):
            return True
    return False


def _is_source(path: str, source_root: str | None) -> bool:
    if not path.endswith(".py"):
        return False
    if source_root:
        return path == source_root or path.startswith(f"{source_root}/")
    return path.startswith("src/") or "/" not in path


def _is_test(path: str, test_roots: list[str]) -> bool:
    if not path.endswith(".py"):
        return False
    name = path.rsplit("/", 1)[-1]
    if not (name.startswith("test_") or name == "conftest.py"):
        return False
    roots = test_roots or ["tests"]
    return any(path == root or path.startswith(f"{root}/") for root in roots)


def _fingerprint(subject: str, changes: list[Change]) -> str:
    words = re.sub(r"[^a-z0-9]+", " ", subject.lower()).strip()
    return f"{words}|{','.join(sorted(c.path for c in changes))}"


def _category(text: str) -> str:
    lowered = text.lower()
    for name, needles in CATEGORY_RULES:
        if any(needle in lowered for needle in needles):
            return name
    return "behaviour change"


def _difficulty(source_churn: int, file_count: int) -> str:
    if source_churn <= 20 and file_count <= 2:
        return "easy"
    if source_churn <= 100 and file_count <= 4:
        return "medium"
    return "hard"


def _candidate(
    commit: Commit,
    parent: str,
    repository_id: str,
    source_changes: list[Change],
    test_changes: list[Change],
    body: str,
) -> dict:
    source_churn = sum(c.additions + c.deletions for c in source_changes)
    test_churn = sum(c.additions + c.deletions for c in test_changes)
    paths = [c.path for c in source_changes] + [c.path for c in test_changes]
    summary = body or (
        f"Changes {', '.join(c.path for c in source_changes)} with coverage in "
        f"{', '.join(c.path for c in test_changes)}."
    )
    source_files = [c.path for c in source_changes]
    test_files = [c.path for c in test_changes]
    when = datetime.fromtimestamp(commit.timestamp, timezone.utc)

    checks = [
        {
            "name": "ancestor_of_baseline",
            "passed": True,
            "detail": "commit is listed in the pinned baseline history",
        },
        {
            "name": "source_present_at_parent",
            "passed": True,
            "detail": f"{len(source_files)} source file(s) exist at {parent[:12]}",
        },
        {
            "name": "tests_present_at_commit",
            "passed": True,
            "detail": f"{len(test_files)} test file(s) present at {commit.sha[:12]}",
        },
        {
            "name": "test_functions_present",
            "passed": True,
            "detail": "at least one changed test file defines a test function",
        },
    ]
    return {
        "id": f"cand_{commit.sha[:10]}",
        "repository_id": repository_id,
        "title": commit.subject[:140],
        "summary": summary[:400],
        "category": _category(commit.subject),
        "difficulty": _difficulty(source_churn, len(source_files)),
        "evidence_commit": commit.sha,
        "base_commit": parent,
        "duplicate_of": None,
        "evidence_paths": paths,
        "rejected_reason": None,
        "checks": checks,
        "evidence": {
            "commit_date": when.isoformat(),
            "subject": commit.subject,
            "source_files": source_files,
            "test_files": test_files,
            "source_additions": sum(c.additions for c in source_changes),
            "source_deletions": sum(c.deletions for c in source_changes),
            "test_additions": sum(c.additions for c in test_changes),
            "test_deletions": sum(c.deletions for c in test_changes),
            "source_churn": source_churn,
            "test_churn": test_churn,
        },
    }
