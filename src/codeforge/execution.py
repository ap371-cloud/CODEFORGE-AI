from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath, PureWindowsPath

from .config import Settings
from .repository import GitFailed, RepositoryManager, run_git
from .state import StateStore


class TestExecutionError(Exception):
    code = "test_execution_failed"


class TestExecutionUnavailable(TestExecutionError):
    code = "test_execution_unavailable"


def execute_reference_tests(
    repository_path: Path,
    task: dict,
    reference: dict,
    artifacts_root: Path,
    worktree: Path,
    timeout_sec: int,
    max_total_duration_sec: int = 1800,
    max_tests: int = 200,
    log_max_bytes: int = 200_000,
    capture_baseline: bool = False,
    max_infra_retries: int = 1,
) -> dict:
    """Run extracted reference tests in a disposable git worktree.

    This is a bounded local subprocess runner, not a security sandbox. Callers
    must only use it with repositories they trust. Harbor/container execution
    should be used for untrusted repositories.
    """
    task_id = task["id"]
    # Keep every path absolute: git resolves the worktree target against its own
    # cwd, while later git/pytest calls use the process cwd.
    repository_path = repository_path.resolve()
    worktree = worktree.resolve()
    artifacts_root = artifacts_root.resolve()
    artifacts = reference.get("artifacts", {})
    solution_patch = Path(artifacts.get("solution_patch", ""))
    tests_patch = Path(artifacts.get("tests_patch", ""))
    if not solution_patch.is_file() or not tests_patch.is_file():
        raise TestExecutionUnavailable("Reference patch artifacts are missing; extract the reference first")

    test_plan = reference.get("tests") or {}
    planned = [
        (group, item)
        for group in ("feature", "regression", "negative")
        for item in test_plan.get(group, [])
    ]
    if not planned:
        raise TestExecutionUnavailable("No extracted tests are available for this task")
    if len(planned) > max_tests:
        raise TestExecutionUnavailable(
            f"Task has {len(planned)} extracted tests; configured max_tests is {max_tests}"
        )
    if min(timeout_sec, max_total_duration_sec, max_tests, log_max_bytes) <= 0 or max_infra_retries < 0:
        raise TestExecutionUnavailable("Execution limits must be positive and retries cannot be negative")

    log_dir = artifacts_root / task_id / "execution"
    log_dir.mkdir(parents=True, exist_ok=True)
    worktree.parent.mkdir(parents=True, exist_ok=True)
    _remove_worktree(repository_path, worktree)

    results: dict[str, list[dict]] = {"feature": [], "regression": [], "negative": []}
    baseline_results: list[dict] = []
    baseline_feature_results: list[dict] = []
    baseline_plan = [
        (group, item)
        for group in ("feature", "negative")
        for item in test_plan.get(group, [])
    ]
    started = datetime.now(timezone.utc)
    budget_started = time.monotonic()
    try:
        run_git(["worktree", "add", "--detach", "--force", str(worktree), task["baseline_commit"]], repository_path)

        def run_one(index: int, group: str, item: dict, prefix: str) -> dict:
            remaining_seconds = max_total_duration_sec - (time.monotonic() - budget_started)
            if remaining_seconds <= 0:
                return _result(item, "not_run", 0, f"Total test execution budget of {max_total_duration_sec} seconds was exhausted", None)
            test_timeout = min(float(timeout_sec), remaining_seconds)
            target = _pytest_target(item, group)
            if target is None:
                return _result(item, "failed", 0, "Test record has no safe file, class, or function target", None)
            command = [sys.executable, "-m", "pytest", "-q", target]
            env = _test_environment(worktree)
            name = item.get("name", "")
            attempts = 0
            while True:
                attempts += 1
                before = time.monotonic()
                try:
                    proc = subprocess.run(
                        command,
                        cwd=worktree,
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                        timeout=test_timeout,
                        env=env,
                        check=False,
                    )
                    duration_ms = int((time.monotonic() - before) * 1000)
                    output = (proc.stdout or "") + (proc.stderr or "")
                    status, failure = _pytest_outcome(proc.returncode, output)
                    exit_code = proc.returncode
                except subprocess.TimeoutExpired as exc:
                    duration_ms = int((time.monotonic() - before) * 1000)
                    output = _timeout_output(exc)
                    status, exit_code = "timeout", None
                    failure = f"Test timed out after {test_timeout:.1f} seconds"
                except OSError as exc:
                    duration_ms = int((time.monotonic() - before) * 1000)
                    output = str(exc)
                    status, exit_code = "infrastructure_error", None
                    failure = f"Could not start pytest: {exc}"
                if status != "infrastructure_error" or attempts > max_infra_retries:
                    break
                output += f"\nRetrying after infrastructure error (attempt {attempts + 1}).\n"
            log_path = log_dir / f"{prefix}{index:03d}-{group}-{_slug(name or target)}.log"
            log_path.write_text(_truncate_log(output, log_max_bytes), encoding="utf-8")
            return _result(item, status, duration_ms, failure, exit_code, str(log_path), attempts)

        if capture_baseline and _has_patch_content(tests_patch):
            run_git(["apply", "--whitespace=nowarn", str(tests_patch)], worktree)
            for index, (group, item) in enumerate(baseline_plan, start=1):
                row = run_one(index, group, item, f"baseline-{group}-")
                baseline_results.append(row)
                if group == "feature":
                    baseline_feature_results.append(row)
            # apply solution on top for reference phase
            run_git(["apply", "--whitespace=nowarn", str(solution_patch)], worktree)
        else:
            run_git(["apply", "--whitespace=nowarn", str(solution_patch)], worktree)
            if _has_patch_content(tests_patch):
                run_git(["apply", "--whitespace=nowarn", str(tests_patch)], worktree)

        for index, (group, item) in enumerate(planned, start=1):
            row = run_one(index, group, item, "")
            results[group].append(row)
            if row["status"] == "not_run" and "budget" in (row.get("failure_reason") or "").lower():
                for skipped_group, skipped_item in planned[index:]:
                    results[skipped_group].append(_result(skipped_item, "not_run", 0, row["failure_reason"], None))
                break

    except GitFailed as exc:
        raise TestExecutionError(str(exc)) from exc
    finally:
        _remove_worktree(repository_path, worktree)

    flat = [item for group in results.values() for item in group]
    counts = {status: sum(item["status"] == status for item in flat) for status in ("passed", "failed", "timeout", "infrastructure_error", "not_run", "skipped")}
    baseline_counts = {
        status: sum(item["status"] == status for item in baseline_results)
        for status in ("passed", "failed", "timeout", "infrastructure_error", "not_run", "skipped")
    }
    finished = datetime.now(timezone.utc)
    if counts["infrastructure_error"] > 0:
        overall = "infrastructure_error"
    elif counts["timeout"] > 0:
        overall = "timeout"
    elif counts["failed"] > 0:
        overall = "failed"
    elif counts["passed"] > 0 and counts["not_run"] == 0 and counts["skipped"] == 0:
        overall = "passed"
    else:
        overall = "failed" if flat else "not_run"

    if not baseline_plan or not baseline_results:
        baseline_overall = "not_run"
    elif baseline_counts["infrastructure_error"] > 0:
        baseline_overall = "infrastructure_error"
    elif baseline_counts["timeout"] > 0:
        baseline_overall = "timeout"
    elif baseline_counts["passed"] > 0:
        baseline_overall = "failed"
    elif baseline_counts["failed"] == len(baseline_plan):
        baseline_overall = "passed"
    else:
        baseline_overall = "not_run"

    return {
        "task_id": task_id,
        "status": overall,
        "reference_status": overall,
        "baseline_status": baseline_overall,
        "execution_mode": "local_process",
        "security_note": "Tests ran as local subprocesses; this is not a security sandbox.",
        "started_at": started.isoformat(),
        "finished_at": finished.isoformat(),
        "summary": {"total": len(flat), **counts},
        "baseline": baseline_results,
        "baseline_feature": baseline_feature_results,
        "baseline_summary": {"total": len(baseline_results), **baseline_counts},
        "tests": results,
        "validation": [{
            "id": "reference_test_execution",
            "title": "Extracted tests on reference implementation",
            "status": overall,
            "started_at": started.isoformat(),
            "finished_at": finished.isoformat(),
            "duration_ms": int((finished - started).total_seconds() * 1000),
            "failure_reason": None if overall == "passed" else f"{overall}: {counts}",
        }],
    }


def _has_patch_content(path: Path) -> bool:
    """A newline-only diff artifact is empty and must not be sent to git apply."""
    return bool(path.read_text(encoding="utf-8").strip())


def _truncate_log(output: str, max_bytes: int) -> str:
    """Keep the tail of a log while enforcing a UTF-8 byte budget."""
    return output.encode("utf-8")[-max_bytes:].decode("utf-8", errors="ignore")


def _safe_repo_path(value: str) -> str | None:
    if not isinstance(value, str) or not value or "\\" in value or "\x00" in value:
        return None
    path = Path(value)
    windows_path = PureWindowsPath(value)
    if (
        path.is_absolute()
        or windows_path.is_absolute()
        or windows_path.drive
        or PurePosixPath(value).is_absolute()
    ):
        return None
    if any(part in {"", ".", ".."} for part in path.parts):
        return None
    if any(ord(char) < 32 for char in value):
        return None
    return path.as_posix()


def _test_environment(worktree: Path) -> dict[str, str]:
    """Pass only process essentials, not API keys and unrelated host secrets."""
    env_keys = (
        "PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "HOME",
        "USERPROFILE", "PATHEXT", "COMSPEC", "LANG", "LC_ALL",
    )
    env = {key: os.environ[key] for key in env_keys if key in os.environ}
    env.update({
        "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
        "PYTHONPATH": os.pathsep.join([str(worktree / "src"), str(worktree)]),
        "PYTHONDONTWRITEBYTECODE": "1",
        "PIP_DISABLE_PIP_VERSION_CHECK": "1",
    })
    return env


def _pytest_target(item: dict, group: str) -> str | None:
    test_file = _safe_repo_path(item.get("file", ""))
    if not test_file:
        return None
    if group == "regression":
        return test_file
    name = item.get("name", "")
    if not isinstance(name, str) or not re.fullmatch(r"test_\w+", name):
        return None
    class_name = item.get("class_name")
    if class_name:
        if not isinstance(class_name, str):
            return None
        parts = class_name.split(".")
        if not all(re.fullmatch(r"[A-Za-z_]\w*", part) for part in parts):
            return None
        return f"{test_file}::" + "::".join(parts) + f"::{name}"
    return f"{test_file}::{name}"


def _pytest_outcome(returncode: int, output: str) -> tuple[str, str | None]:
    if returncode == 0:
        return "passed", None
    if returncode == 5:
        return "failed", "pytest collected no tests for the extracted target"
    if returncode in {2, 3, 4}:
        if "error collecting" in output.lower() or "importerror while importing" in output.lower():
            return "failed", f"pytest could not import the test target (exit code {returncode})"
        return "infrastructure_error", f"pytest could not run the test target (exit code {returncode})"
    if returncode == 1:
        return "failed", "pytest reported an assertion or collection failure (exit code 1)"
    return "failed", f"pytest exited with code {returncode}"


def _result(
    item: dict,
    status: str,
    duration_ms: int,
    failure: str | None,
    exit_code: int | None,
    log_path: str | None = None,
    attempts: int = 1,
) -> dict:
    return {
        **item,
        "status": status,
        "duration_ms": duration_ms,
        "exit_code": exit_code,
        "failure_reason": failure,
        "log_path": log_path,
        "attempts": attempts,
        "executed_at": datetime.now(timezone.utc).isoformat(),
    }


def _timeout_output(exc: subprocess.TimeoutExpired) -> str:
    stdout = exc.stdout or ""
    stderr = exc.stderr or ""
    if isinstance(stdout, bytes):
        stdout = stdout.decode("utf-8", errors="replace")
    if isinstance(stderr, bytes):
        stderr = stderr.decode("utf-8", errors="replace")
    return f"{stdout}{stderr}\nTimed out after {exc.timeout} seconds.\n"


def _slug(value: str) -> str:
    import re
    return re.sub(r"[^a-zA-Z0-9_-]+", "_", value).strip("_")[:80] or "test"


def _remove_worktree(repository_path: Path, worktree: Path) -> None:
    try:
        run_git(["worktree", "remove", "--force", str(worktree)], repository_path)
    except GitFailed:
        pass
    shutil.rmtree(worktree, ignore_errors=True)
    try:
        run_git(["worktree", "prune"], repository_path)
    except GitFailed:
        pass
