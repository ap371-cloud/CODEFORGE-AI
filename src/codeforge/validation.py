from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path


GATES = (
    ("task_specification", "Task specification"),
    ("reference_artifacts", "Reference artifacts"),
    ("solution_patch", "Solution patch verification"),
    ("test_patch", "Test patch verification"),
    ("evidence_reconstruction", "Evidence reconstruction"),
    ("test_plan", "Extracted test plan"),
    ("reference_tests", "Reference test execution"),
    ("harbor_validation", "Harbor package validation"),
)


def build_validation(state: dict, task_id: str) -> dict:
    """Build an evidence-backed eight-gate snapshot; missing evidence stays not_run."""
    now = datetime.now(timezone.utc).isoformat()
    task = next((item for item in state.get("tasks", []) if item.get("id") == task_id), None)
    reference = state.get("references", {}).get(task_id)
    tests = state.get("tests", {}).get(task_id, {})
    execution_rows = [
        row
        for group in ("feature", "regression", "negative")
        for row in tests.get(group, [])
    ]
    packages = [
        item for item in state.get("harbor_packages", [])
        if item.get("task_id") == task_id
    ]
    package = packages[-1] if packages else None

    def result(gate_id: str, title: str, status: str, detail: str) -> dict:
        return {
            "id": gate_id,
            "title": title,
            "status": status,
            "command": None,
            "exit_code": None,
            "duration_ms": None,
            "log_path": None,
            "started_at": None,
            "finished_at": None,
            "failure_reason": detail if status == "failed" else None,
            "detail": detail,
        }

    criteria_ok = bool(task and task.get("acceptance_criteria") and task.get("instruction"))
    task_gate = result(
        "task_specification", GATES[0][1],
        "passed" if criteria_ok else ("failed" if task else "not_run"),
        "Task has an instruction and acceptance criteria" if criteria_ok else "Task or acceptance criteria are missing",
    )

    artifacts = (reference or {}).get("artifacts", {})
    solution_path = Path(artifacts.get("solution_patch", "")) if artifacts.get("solution_patch") else None
    tests_path = Path(artifacts.get("tests_patch", "")) if artifacts.get("tests_patch") else None
    artifacts_ok = bool(solution_path and solution_path.is_file() and tests_path and tests_path.is_file())
    artifact_status = "passed" if artifacts_ok else ("failed" if reference is not None else "not_run")
    artifact_gate = result(
        "reference_artifacts", GATES[1][1],
        artifact_status,
        "Solution and test patch artifacts exist" if artifacts_ok
        else "Reference record exists but one or more patch artifacts are missing" if reference is not None
        else "Extract reference patches first",
    )

    checks = {item.get("name"): item for item in (reference or {}).get("checks", [])}
    def check_gate(gate_id: str, title: str, check_name: str) -> dict:
        check = checks.get(check_name)
        if check is None:
            return result(gate_id, title, "not_run", "Reference extraction evidence is unavailable")
        return result(
            gate_id, title, "passed" if check.get("passed") is True else "failed",
            str(check.get("detail") or check_name),
        )

    solution_gate = check_gate("solution_patch", GATES[2][1], "solution_applies_at_base")
    test_patch_gate = check_gate("test_patch", GATES[3][1], "tests_apply_at_base")
    reconstruction_gate = check_gate("evidence_reconstruction", GATES[4][1], "patched_tree_matches_evidence")

    plan_ok = bool(execution_rows or any(tests.get(group) for group in ("feature", "regression", "negative")))
    plan_gate = result(
        "test_plan", GATES[5][1],
        "passed" if plan_ok else "not_run",
        f"{len(execution_rows)} extracted test record(s) available" if plan_ok else "No extracted test plan is available",
    )

    executed_statuses = [row.get("status") for row in execution_rows]
    if not execution_rows or all(status in {None, "not_run", "skipped"} for status in executed_statuses):
        execution_status, execution_detail = "not_run", "Reference tests have not been executed"
    elif any(status == "failed" for status in executed_statuses):
        failed_rows = sum(status == "failed" for status in executed_statuses)
        passed_rows = sum(status == "passed" for status in executed_statuses)
        execution_status = "failed"
        execution_detail = f"{passed_rows}/{len(execution_rows)} test record(s) passed; {failed_rows} failed"
    elif all(status == "passed" for status in executed_statuses):
        execution_status = "passed"
        execution_detail = f"{len(execution_rows)}/{len(execution_rows)} test record(s) passed"
    else:
        execution_status, execution_detail = "not_run", "Reference test execution is incomplete"
    execution_gate = result("reference_tests", GATES[6][1], execution_status, execution_detail)

    if package and package.get("lint_status") == "passed" and package.get("execution_status") == "passed":
        harbor_status, harbor_detail = "passed", "Harbor lint and execution both passed"
    elif package and (package.get("lint_status") == "failed" or package.get("execution_status") == "failed"):
        harbor_status, harbor_detail = "failed", "Harbor lint or execution failed"
    else:
        harbor_status, harbor_detail = "not_run", "Harbor package lint and execution evidence is unavailable"
    harbor_gate = result("harbor_validation", GATES[7][1], harbor_status, harbor_detail)

    items = [
        task_gate, artifact_gate, solution_gate, test_patch_gate,
        reconstruction_gate, plan_gate, execution_gate, harbor_gate,
    ]
    statuses = [item["status"] for item in items]
    overall = "failed" if "failed" in statuses else ("passed" if all(s == "passed" for s in statuses) else "not_run")
    return {
        "task_id": task_id,
        "status": overall,
        "passed": statuses.count("passed"),
        "failed": statuses.count("failed"),
        "not_run": statuses.count("not_run"),
        "total": len(items),
        "generated_at": now,
        "items": items,
    }
