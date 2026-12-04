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

STATUSES = ("passed", "failed", "timeout", "infrastructure_error", "not_run", "skipped")


def _status_counts(rows: list[dict]) -> dict[str, int]:
    return {
        name: sum(row.get("status") == name for row in rows)
        for name in STATUSES
    }


def _timing(rows: list[dict]) -> tuple[str | None, str | None, int]:
    stamps = [row["executed_at"] for row in rows if row.get("executed_at")]
    duration = sum(int(row.get("duration_ms") or 0) for row in rows)
    return (min(stamps) if stamps else None, max(stamps) if stamps else None, duration)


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
    baseline_rows = tests.get("baseline") or tests.get("baseline_feature") or []
    packages = [
        item for item in state.get("harbor_packages", [])
        if item.get("task_id") == task_id
    ]
    package = packages[-1] if packages else None

    def result(gate_id: str, title: str, status: str, detail: str, evidence: dict | None = None) -> dict:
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
            "evidence": evidence or {},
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
        {
            "solution_patch": str(solution_path) if solution_path else None,
            "tests_patch": str(tests_path) if tests_path else None,
        },
    )

    checks = {item.get("name"): item for item in (reference or {}).get("checks", [])}
    def check_gate(gate_id: str, title: str, check_name: str) -> dict:
        check = checks.get(check_name)
        if check is None:
            return result(gate_id, title, "not_run", "Reference extraction evidence is unavailable")
        return result(
            gate_id, title, "passed" if check.get("passed") is True else "failed",
            str(check.get("detail") or check_name),
            {"check": check_name, "passed": check.get("passed")},
        )

    solution_gate = check_gate("solution_patch", GATES[2][1], "solution_applies_at_base")
    test_patch_gate = check_gate("test_patch", GATES[3][1], "tests_apply_at_base")
    reconstruction_gate = check_gate("evidence_reconstruction", GATES[4][1], "patched_tree_matches_evidence")

    feature_rows = tests.get("feature", [])
    negative_rows = tests.get("negative", [])
    applicable_rows = [*feature_rows, *negative_rows]
    tests_available = any(tests.get(group) for group in ("feature", "regression", "negative"))
    plan_ok = bool(applicable_rows)
    plan_status = "passed" if plan_ok else ("failed" if tests_available else "not_run")
    plan_detail = (
        f"{len(applicable_rows)} changed feature/negative test(s) and "
        f"{len(tests.get('regression', []))} regression target(s) available"
        if plan_ok
        else "No changed feature or negative tests were extracted from the evidence diff"
        if tests_available
        else "No extracted test plan is available"
    )
    plan_gate = result(
        "test_plan", GATES[5][1], plan_status, plan_detail,
        {
            "feature": len(feature_rows),
            "regression": len(tests.get("regression", [])),
            "negative": len(negative_rows),
            "diagnostics": tests.get("diagnostics", {}),
        },
    )

    executed_statuses = [row.get("status") for row in execution_rows]
    counts = _status_counts(execution_rows)
    baseline_counts = _status_counts(baseline_rows)
    baseline_by_id = {
        row.get("id"): row
        for row in baseline_rows
        if row.get("id")
    }
    missing_baseline = [
        row.get("id") or row.get("name", "unknown")
        for row in applicable_rows
        if row.get("id") not in baseline_by_id
        or baseline_by_id[row.get("id")].get("status") in {None, "not_run", "skipped"}
    ]
    non_discriminating = [
        row.get("id") or row.get("name", "unknown")
        for row in applicable_rows
        if row.get("id") in baseline_by_id
        and baseline_by_id[row.get("id")].get("status") == "passed"
    ]
    baseline_required = bool(applicable_rows) and any(
        status not in {None, "not_run", "skipped"} for status in executed_statuses
    )
    execute_command = "python -m pytest -q <feature/regression/negative targets>"

    if not execution_rows or all(status in {None, "not_run", "skipped"} for status in executed_statuses):
        execution_status, execution_detail = "not_run", "Reference tests have not been executed"
    elif not applicable_rows:
        execution_status = "not_run"
        execution_detail = "No changed feature or negative tests were extracted, so reference execution cannot validate behaviour"
    elif counts["infrastructure_error"] > 0:
        execution_status = "failed"
        execution_detail = f"{counts['passed']}/{len(execution_rows)} passed; {counts['infrastructure_error']} infrastructure error(s)"
    elif counts["timeout"] > 0:
        execution_status = "failed"
        execution_detail = f"{counts['passed']}/{len(execution_rows)} passed; {counts['timeout']} timed out"
    elif counts["failed"] > 0:
        execution_status = "failed"
        execution_detail = f"{counts['passed']}/{len(execution_rows)} test record(s) passed; {counts['failed']} failed"
    elif counts["passed"] > 0 and counts["not_run"] == 0 and counts["skipped"] == 0:
        if not baseline_required:
            execution_status, execution_detail = "passed", f"{counts['passed']}/{len(execution_rows)} test record(s) passed"
        elif not baseline_rows:
            execution_status = "not_run"
            execution_detail = "Reference tests executed, but baseline comparison evidence is missing; rerun with baseline capture enabled"
        elif baseline_counts["infrastructure_error"] > 0:
            execution_status = "failed"
            execution_detail = f"Baseline run had {baseline_counts['infrastructure_error']} infrastructure error(s)"
        elif baseline_counts["timeout"] > 0:
            execution_status = "failed"
            execution_detail = f"Baseline run had {baseline_counts['timeout']} timed out test(s)"
        elif missing_baseline:
            execution_status = "not_run"
            execution_detail = (
                "Baseline comparison is incomplete for: "
                + ", ".join(missing_baseline[:5])
                + ("..." if len(missing_baseline) > 5 else "")
            )
        elif non_discriminating:
            execution_status = "failed"
            execution_detail = (
                f"{len(non_discriminating)} changed test(s) passed on the unfixed baseline and do not "
                "demonstrate the missing behaviour: "
                + ", ".join(non_discriminating[:5])
                + ("..." if len(non_discriminating) > 5 else "")
            )
        elif baseline_counts["failed"] == len(applicable_rows):
            execution_status = "passed"
            execution_detail = (
                f"{counts['passed']}/{len(execution_rows)} reference test record(s) passed; "
                f"all {len(applicable_rows)} changed feature/negative test(s) failed on the baseline as expected"
            )
        else:
            execution_status = "not_run"
            execution_detail = "Baseline comparison is incomplete"
    else:
        execution_status, execution_detail = "not_run", "Reference test execution is incomplete"

    started_at, finished_at, duration_ms = _timing(baseline_rows + execution_rows)
    execution_gate = result(
        "reference_tests", GATES[6][1], execution_status, execution_detail,
        {
            "reference": counts,
            "baseline": baseline_counts,
            "baseline_required": baseline_required,
            "applicable_tests": len(applicable_rows),
            "missing_baseline": missing_baseline,
            "non_discriminating": non_discriminating,
            "command": execute_command,
            "logs": [
                row.get("log_path")
                for row in baseline_rows + execution_rows
                if row.get("log_path")
            ][:10],
        },
    )
    execution_gate.update({
        "command": execute_command,
        "duration_ms": duration_ms or None,
        "started_at": started_at,
        "finished_at": finished_at,
        "log_path": (execution_gate["evidence"]["logs"][0] if execution_gate["evidence"]["logs"] else None),
    })

    lint_status = (package or {}).get("lint_status", "not_run")
    trial_status = (package or {}).get("execution_status", "not_run")
    reward = (package or {}).get("reward")
    reward_ok = (
        isinstance(reward, (int, float))
        and not isinstance(reward, bool)
        and reward >= 1.0
    )
    if package and lint_status == "passed" and trial_status == "passed" and reward_ok:
        harbor_status = "passed"
        harbor_detail = f"Harbor lint passed and the reference trial completed with reward {reward}"
    elif package and (lint_status == "failed" or trial_status == "failed"):
        harbor_status = "failed"
        harbor_detail = f"Harbor lint={lint_status}, trial={trial_status}"
    elif package and lint_status == "passed" and trial_status == "passed":
        harbor_status = "failed"
        harbor_detail = f"Harbor trial completed but reward {reward!r} is below the required 1.0"
    elif package and lint_status == "passed":
        harbor_status = "not_run"
        harbor_detail = "Harbor lint passed, but no completed trial with a verifier reward is recorded"
    else:
        harbor_status = "not_run"
        harbor_detail = "Harbor package lint and execution evidence is unavailable"
    harbor_gate = result(
        "harbor_validation", GATES[7][1], harbor_status, harbor_detail,
        {
            "lint_status": lint_status,
            "execution_status": trial_status,
            "reward": reward,
            "reward_required": 1.0,
        },
    )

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
