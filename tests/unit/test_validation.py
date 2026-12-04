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
        "baseline": [{"id": "ft_one", "status": "failed"}],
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


def test_reference_execution_without_baseline_evidence_stays_not_run() -> None:
    snapshot = build_validation(
        {
            "tasks": [task_record()],
            "references": {},
            "tests": {
                "task_demo": {
                    "feature": [{"id": "ft_one", "status": "passed"}],
                    "regression": [],
                    "negative": [],
                }
            },
            "harbor_packages": [],
        },
        "task_demo",
    )

    assert snapshot["items"][6]["status"] == "not_run"
    assert "baseline comparison evidence is missing" in snapshot["items"][6]["detail"]
    assert "feature" in snapshot["items"][6]["evidence"]["command"]


def test_baseline_all_passed_fails_reference_execution_gate() -> None:
    snapshot = build_validation(
        {
            "tasks": [task_record()],
            "references": {},
            "tests": {
                "task_demo": {
                    "feature": [{"id": "ft_one", "status": "passed"}],
                    "regression": [],
                    "negative": [],
                    "baseline": [{"id": "ft_one", "status": "passed"}],
                }
            },
            "harbor_packages": [],
        },
        "task_demo",
    )

    assert snapshot["items"][6]["status"] == "failed"
    assert "do not demonstrate the missing behaviour" in snapshot["items"][6]["detail"]


def test_any_discriminating_feature_passing_on_baseline_fails_the_gate() -> None:
    snapshot = build_validation(
        {
            "tasks": [task_record()],
            "references": {},
            "tests": {
                "task_demo": {
                    "feature": [
                        {"id": "ft_one", "status": "passed"},
                        {"id": "ft_two", "status": "passed"},
                    ],
                    "regression": [],
                    "negative": [],
                    "baseline": [
                        {"id": "ft_one", "status": "failed"},
                        {"id": "ft_two", "status": "passed"},
                    ],
                }
            },
            "harbor_packages": [],
        },
        "task_demo",
    )

    gate = snapshot["items"][6]
    assert gate["status"] == "failed"
    assert gate["evidence"]["non_discriminating"] == ["ft_two"]
    assert "ft_two" in gate["detail"]


def test_missing_negative_baseline_row_keeps_the_gate_not_run() -> None:
    snapshot = build_validation(
        {
            "tasks": [task_record()],
            "references": {},
            "tests": {
                "task_demo": {
                    "feature": [{"id": "ft_one", "status": "passed"}],
                    "regression": [],
                    "negative": [{"id": "nt_one", "status": "passed"}],
                    "baseline": [{"id": "ft_one", "status": "failed"}],
                }
            },
            "harbor_packages": [],
        },
        "task_demo",
    )

    gate = snapshot["items"][6]
    assert gate["status"] == "not_run"
    assert gate["evidence"]["missing_baseline"] == ["nt_one"]
    assert "Baseline comparison is incomplete" in gate["detail"]


def test_regression_only_test_plan_is_rejected() -> None:
    snapshot = build_validation(
        {
            "tasks": [task_record()],
            "references": {},
            "tests": {
                "task_demo": {
                    "feature": [],
                    "regression": [{"id": "rt_one", "status": "passed"}],
                    "negative": [],
                }
            },
            "harbor_packages": [],
        },
        "task_demo",
    )

    assert snapshot["items"][5]["status"] == "failed"
    assert "No changed feature or negative tests" in snapshot["items"][5]["detail"]


def test_baseline_infrastructure_error_fails_reference_execution_gate() -> None:
    snapshot = build_validation(
        {
            "tasks": [task_record()],
            "references": {},
            "tests": {
                "task_demo": {
                    "feature": [{"id": "ft_one", "status": "passed"}],
                    "regression": [],
                    "negative": [],
                    "baseline": [{"id": "ft_one", "status": "infrastructure_error"}],
                }
            },
            "harbor_packages": [],
        },
        "task_demo",
    )

    assert snapshot["items"][6]["status"] == "failed"
    assert "infrastructure error" in snapshot["items"][6]["detail"]


def test_baseline_timeout_fails_reference_execution_gate() -> None:
    snapshot = build_validation(
        {
            "tasks": [task_record()],
            "references": {},
            "tests": {
                "task_demo": {
                    "feature": [{"id": "ft_one", "status": "passed"}],
                    "regression": [],
                    "negative": [],
                    "baseline": [{"id": "ft_one", "status": "timeout"}],
                }
            },
            "harbor_packages": [],
        },
        "task_demo",
    )

    assert snapshot["items"][6]["status"] == "failed"
    assert "timed out" in snapshot["items"][6]["detail"]


def test_harbor_lint_alone_is_not_a_completed_trial() -> None:
    snapshot = build_validation(
        {
            "tasks": [task_record()],
            "references": {},
            "tests": {},
            "harbor_packages": [{"task_id": "task_demo", "lint_status": "passed", "execution_status": "not_run", "reward": None}],
        },
        "task_demo",
    )

    assert snapshot["items"][7]["status"] == "not_run"
    assert "no completed trial" in snapshot["items"][7]["detail"]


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
