from __future__ import annotations

import re
from pathlib import Path

from .repository import GitFailed, run_git
from .solutions import _changed_symbols

GENERIC_REQUIREMENTS = (
    "implement the requested change",
    "update the behaviour implemented in",
    "update the behaviour of",
    "preserve unrelated public behaviour",
    "do not modify test files",
)
TARGET = re.compile(r"`([^`\s]+::[A-Za-z_]\w*)`")


def assess_tasks(
    tasks: list[dict],
    repository_path: Path,
    tests_by_task: dict[str, dict] | None = None,
) -> list[dict]:
    tests_by_task = tests_by_task or {}
    facts = {
        task["id"]: _facts(task, repository_path, tests_by_task.get(task["id"], {}))
        for task in tasks
    }
    signatures = {task["id"]: _signature(facts[task["id"]]) for task in tasks}

    for index, task in enumerate(tasks):
        fact = facts[task["id"]]
        similarities: list[tuple[float, str]] = []
        for other in tasks[:index]:
            other_fact = facts[other["id"]]
            overlap = _jaccard(signatures[task["id"]], signatures[other["id"]])
            if overlap > 0:
                similarities.append((overlap, other["id"]))
        strongest = max(similarities, default=(0.0, ""))
        duplicate_of = strongest[1] if strongest[0] >= 0.8 else None

        reasons: list[str] = []
        if not fact["source_files"]:
            reasons.append("No production files are recorded for the task")
        if not fact["changed_symbols"]:
            reasons.append("No changed production symbol could be tied to the diff")
        if not fact["test_targets"] and not fact["feature_tests"]:
            reasons.append("No changed test is linked to the acceptance criteria")
        if fact["changed_symbols"] and not fact["named_symbols"]:
            reasons.append("Requirements do not name any changed production symbol")
        if fact["feature_tests"] and fact["baseline_passed"]:
            reasons.append(
                "Changed feature tests also pass on the unfixed baseline: "
                + ", ".join(fact["baseline_passed"][:5])
            )
        if duplicate_of:
            reasons.append(f"Near-duplicate of {duplicate_of}")

        quality_score = _quality_score(fact)
        evidence_score = _evidence_score(fact)
        diversity_score = round((1.0 - strongest[0]) * 100) if similarities else 100
        classification = "rejected" if reasons else "strong" if quality_score >= 70 else "weak"

        task["quality"] = {
            "classification": classification,
            "quality_score": quality_score,
            "evidence_completeness": evidence_score,
            "diversity_score": diversity_score,
            "specificity_score": fact["specificity_score"],
            "changed_symbols": fact["changed_symbols"],
            "test_targets": fact["test_targets"],
            "feature_tests": fact["feature_tests"],
            "negative_tests": fact["negative_tests"],
            "baseline_passed": fact["baseline_passed"],
            "duplicate_of": duplicate_of,
            "duplicate_similarity": round(strongest[0], 3) if strongest[1] else None,
            "rejection_reasons": reasons,
            "assessed_from": "git_diff_and_test_plan",
        }
    return tasks


def _facts(task: dict, repository_path: Path, tests: dict) -> dict:
    source_files = list(task.get("changed_files") or [])
    test_files = list(task.get("test_files") or [])
    changed_symbols = _safe_symbols(
        repository_path,
        task.get("baseline_commit", ""),
        task.get("evidence_commit", ""),
        source_files,
    )
    requirements = [str(item) for item in task.get("requirements") or []]
    acceptance = [str(item) for item in task.get("acceptance_criteria") or []]
    test_targets = sorted(set(TARGET.findall(" ".join(acceptance))))
    generic_requirements = sum(
        1
        for item in requirements
        if any(phrase in item.casefold() for phrase in GENERIC_REQUIREMENTS)
    )
    symbol_names = {item.rsplit(".", 1)[-1] for item in changed_symbols}
    named_symbols = sum(
        1
        for item in requirements
        if any(name and name in item for name in symbol_names)
    )
    feature_tests = len(tests.get("feature", []))
    negative_tests = len(tests.get("negative", []))
    baseline_passed = [
        row.get("name") or row.get("id")
        for row in tests.get("baseline", [])
        if row.get("status") == "passed"
    ]
    specificity_score = (
        100
        if changed_symbols and named_symbols >= max(1, len(changed_symbols) // 2)
        else 60 if changed_symbols and named_symbols
        else 20 if changed_symbols
        else 0
    )
    return {
        "source_files": source_files,
        "test_files": test_files,
        "changed_symbols": changed_symbols,
        "requirements": requirements,
        "test_targets": test_targets,
        "generic_requirements": generic_requirements,
        "named_symbols": named_symbols,
        "feature_tests": feature_tests,
        "negative_tests": negative_tests,
        "baseline_passed": baseline_passed,
        "specificity_score": specificity_score,
    }


def _quality_score(fact: dict) -> int:
    score = 0
    score += 25 if fact["source_files"] else 0
    score += min(25, 5 * len(fact["changed_symbols"]))
    score += min(20, 5 * len(fact["test_targets"]))
    score += 10 if fact["feature_tests"] else 0
    score += min(10, 5 * fact["negative_tests"])
    score += round(fact["specificity_score"] * 0.1)
    if fact["generic_requirements"] >= 2:
        score -= 10
    return max(0, min(100, score))


def _evidence_score(fact: dict) -> int:
    score = 0
    score += 25 if fact["source_files"] else 0
    score += 25 if fact["test_files"] else 0
    score += 20 if fact["changed_symbols"] else 0
    score += 20 if fact["test_targets"] else 0
    score += 10 if fact["feature_tests"] else 0
    return score


def _signature(fact: dict) -> set[str]:
    return {
        *fact["source_files"],
        *fact["test_files"],
        *(f"sym:{item}" for item in fact["changed_symbols"]),
        *(f"test:{item}" for item in fact["test_targets"]),
    }


def _jaccard(left: set[str], right: set[str]) -> float:
    if not left or not right:
        return 0.0
    return len(left & right) / len(left | right)


def _safe_symbols(repository_path: Path, base: str, evidence: str, paths: list[str]) -> list[str]:
    if not base or not evidence or not paths:
        return []
    try:
        return _changed_symbols(repository_path, base, evidence, paths)
    except (GitFailed, OSError):
        return []


def state_quality(state: dict, repository_path: Path, task_ids: list[str] | None = None) -> dict[str, dict]:
    selected = [
        task for task in state.get("tasks", [])
        if not task_ids or task.get("id") in task_ids
    ]
    if not selected:
        return {}
    repository_ids = {task.get("repository_id") for task in selected}
    context = [
        task for task in state.get("tasks", [])
        if task.get("repository_id") in repository_ids
    ]
    assessed = assess_tasks(context, repository_path, state.get("tests", {}))
    selected_ids = {task["id"] for task in selected}
    return {
        task["id"]: task["quality"]
        for task in assessed
        if task["id"] in selected_ids
    }
