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
) -> dict:
    """Run extracted reference tests in a disposable git worktree.

    This is a bounded local subprocess runner, not a security sandbox. Callers
    must only use it with repositories they trust. Harbor/container execution
    should be used for untrusted repositories.
    """
    task_id = task["id"]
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
    if min(timeout_sec, max_total_duration_sec, max_tests, log_max_bytes) <= 0:
        raise TestExecutionUnavailable("Execution limits must all be positive")

    log_dir = artifacts_root / task_id / "execution"
    log_dir.mkdir(parents=True, exist_ok=True)
    worktree.parent.mkdir(parents=True, exist_ok=True)
    _remove_worktree(repository_path, worktree)

    results: dict[str, list[dict]] = {"feature": [], "regression": [], "negative": []}
    baseline_results: list[dict] = []
    started = datetime.now(timezone.utc)
    budget_started = time.monotonic()
    try:
        run_git(["worktree", "add", "--detach", "--force", str(worktree), task["baseline_commit"]], repository_path)

        def run_one(index: int, group: str, item: dict, prefix: str) -> dict:
            remaining_seconds = max_total_duration_sec - (time.monotonic() - budget_started)
            if remaining_seconds <= 0:
                return _result(item, "not_run", 0, f"Total test execution budget of {max_total_duration_sec} seconds was exhausted", None)
            test_timeout = min(float(timeout_sec), remaining_seconds)
            test_file = _safe_repo_path(item.get("file", ""))
            if not test_file:
                return _result(item, "failed", 0, "Test record has no safe repository-relative file path", None)
            name = item.get("name", "")
            if group == "regression":
                target = test_file
            else:
                if not isinstance(name, str) or not name.startswith("test_"):
                    return _result(item, "failed", 0, "Invalid extracted test function name", None)
                target = f"{test_file}::{name}"
            command = [sys.executable, "-m", "pytest", "-q", target]
            env = _test_environment(worktree)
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
                status = "passed" if proc.returncode == 0 else "failed"
                exit_code = proc.returncode
                failure = None if proc.returncode == 0 else f"pytest exited with code {proc.returncode}"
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
            log_path = log_dir / f"{prefix}{index:03d}-{group}-{_slug(name or test_file)}.log"
            log_path.write_text(_truncate_log(output, log_max_bytes), encoding="utf-8")
            return _result(item, status, duration_ms, failure, exit_code, str(log_path))

        if capture_baseline and _has_patch_content(tests_patch):
            run_git(["apply", "--whitespace=nowarn", str(tests_patch)], worktree)
            for index, item in enumerate(test_plan.get("feature", []), start=1):
                baseline_results.append(run_one(index, "feature", item, "baseline-"))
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
    return {
        "task_id": task_id,
        "status": overall,
        "execution_mode": "local_process",
        "security_note": "Tests ran as local subprocesses; this is not a security sandbox.",
        "started_at": started.isoformat(),
        "finished_at": finished.isoformat(),
        "summary": {"total": len(flat), **counts},
        "baseline_feature": baseline_results,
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


def _result(item: dict, status: str, duration_ms: int, failure: str | None, exit_code: int | None, log_path: str | None = None) -> dict:
    return {
        **item,
        "status": status,
        "duration_ms": duration_ms,
        "exit_code": exit_code,
        "failure_reason": failure,
        "log_path": log_path,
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
