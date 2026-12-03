from __future__ import annotations

from pathlib import Path

from codeforge.validation import build_validation


def task_record() -> dict:
    return {
        "id": "task_demo",
        "instruction": "Implement the documented behaviour.",
        "acceptance_criteria": ["The function returns the expected value."],
        "status": "generated",
    }


def test_validation_keeps_missing_evidence_not_run() -> None:
    snapshot = build_validation(
        {"tasks": [task_record()], "references": {}, "tests": {}, "harbor_packages": []},
        "task_demo",
    )

    assert snapshot["total"] == 8
    assert snapshot["status"] == "not_run"
    assert snapshot["passed"] == 1
    assert snapshot["failed"] == 0
    assert snapshot["not_run"] == 7
    assert all(item["status"] in {"passed", "failed", "not_run"} for item in snapshot["items"])


def test_validation_requires_harbor_and_reference_execution_to_pass(tmp_path: Path) -> None:
    solution_patch = tmp_path / "solution.patch"
    tests_patch = tmp_path / "tests.patch"
    solution_patch.write_text("diff --git a/src/example.py b/src/example.py\\n", encoding="utf-8")
    tests_patch.write_text("diff --git a/tests/test_example.py b/tests/test_example.py\\n", encoding="utf-8")
    reference = {
        "artifacts": {"solution_patch": str(solution_patch), "tests_patch": str(tests_patch)},
        "checks": [
            {"name": "solution_applies_at_base", "passed": True, "detail": "ok"},
            {"name": "tests_apply_at_base", "passed": True, "detail": "ok"},
            {"name": "patched_tree_matches_evidence", "passed": True, "detail": "ok"},
        ],
    }
    tests = {
        "feature": [{"id": "ft_one", "status": "passed"}],
        "regression": [],
        "negative": [],
    }
    snapshot = build_validation(
        {
            "tasks": [task_record()],
            "references": {"task_demo": reference},
            "tests": {"task_demo": tests},
            "harbor_packages": [],
        },
        "task_demo",
    )

    assert snapshot["status"] == "not_run"
    assert snapshot["items"][2]["status"] == "passed"
    assert snapshot["items"][3]["status"] == "passed"
    assert snapshot["items"][4]["status"] == "passed"
    assert snapshot["items"][6]["status"] == "passed"
    assert snapshot["items"][7]["status"] == "not_run"


def test_extracted_but_unrun_tests_remain_not_run() -> None:
    snapshot = build_validation(
        {
            "tasks": [task_record()],
            "references": {},
            "tests": {
                "task_demo": {
                    "feature": [{"id": "ft_one", "status": "not_run"}],
                    "regression": [],
                    "negative": [],
                }
            },
            "harbor_packages": [],
        },
        "task_demo",
    )

    assert snapshot["items"][6]["status"] == "not_run"
    assert snapshot["status"] == "not_run"


def test_a_real_failed_test_fails_the_reference_test_gate() -> None:
    snapshot = build_validation(
        {
            "tasks": [task_record()],
            "references": {},
            "tests": {
                "task_demo": {
                    "feature": [
                        {"id": "ft_one", "status": "passed"},
                        {"id": "ft_two", "status": "failed"},
                    ],
                    "regression": [],
                    "negative": [],
                }
            },
            "harbor_packages": [],
        },
        "task_demo",
    )

    assert snapshot["items"][6]["status"] == "failed"
    assert snapshot["status"] == "failed"
