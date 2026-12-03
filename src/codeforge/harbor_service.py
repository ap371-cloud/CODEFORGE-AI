from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
import threading
import tomllib
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable
from urllib.parse import urlsplit

from .config import Settings
from .repository import GitFailed, RepositoryManager, run_git
from .state import StateStore
from .validation import build_validation


class HarborError(Exception):
    code = "harbor_error"


class HarborTaskNotFound(HarborError):
    code = "task_not_found"


class HarborReferenceMissing(HarborError):
    code = "reference_not_found"


class HarborPackageNotFound(HarborError):
    code = "harbor_package_not_found"


class HarborCliUnavailable(HarborError):
    code = "harbor_cli_unavailable"


class HarborVersionMismatch(HarborError):
    code = "harbor_version_mismatch"


class HarborExecutionUnavailable(HarborError):
    code = "harbor_execution_unavailable"


class HarborOperationError(HarborError):
    code = "harbor_operation_failed"


_SAFE_ID = re.compile(r"^[A-Za-z0-9_-]{1,80}$")
_SAFE_COMMIT = re.compile(r"^[0-9a-fA-F]{40}$")
_LOG_LIMIT = 250_000


class HarborPackageService:
    """Generate, lint, and run Harbor tasks with the pinned Oracle agent."""

    def __init__(
        self,
        settings: Settings,
        store: StateStore,
        manager: RepositoryManager | None = None,
        runner: Callable = subprocess.run,
    ):
        self.settings = settings
        self.store = store
        self.manager = manager or RepositoryManager(settings)
        self.runner = runner
        self._lock = threading.Lock()

    def is_cli_available(self) -> bool:
        return shutil.which(self.settings.harbor.executable) is not None

    def is_execution_available(self) -> bool:
        return self.is_cli_available() and shutil.which("docker") is not None

    def get_package(self, task_id: str) -> dict:
        records = [
            item for item in self.store.load()["harbor_packages"]
            if item.get("task_id") == task_id
        ]
        if not records:
            raise HarborPackageNotFound("No Harbor package exists for " + task_id)
        return records[-1]

    def generate(self, task_id: str) -> dict:
        with self._lock:
            state = self.store.load()
            task = _find(state["tasks"], task_id)
            if task is None:
                raise HarborTaskNotFound("No task named " + task_id)
            reference = state["references"].get(task_id)
            if reference is None:
                raise HarborReferenceMissing("Extract the reference solution first")
            if _find(state["repositories"], task.get("repository_id", "")) is None:
                raise HarborOperationError("The task's registered repository is missing")
            if not _SAFE_ID.fullmatch(task_id):
                raise HarborOperationError("Task id contains unsafe path characters")
            baseline = str(task.get("baseline_commit", ""))
            if not _SAFE_COMMIT.fullmatch(baseline):
                raise HarborOperationError("Task baseline must be a full 40-character commit")

            entry = self.manager.entry_for_id(task["repository_id"])
            checkout = self.manager.checkout(entry)
            artifact_dir = self.settings.path("generated_tasks_dir") / task_id
            root = artifact_dir.resolve()
            artifacts = reference.get("artifacts", {})
            solution = _artifact_path(artifacts.get("solution_patch"), root)
            tests = _artifact_path(artifacts.get("tests_patch"), root)
            if solution is None or tests is None:
                raise HarborReferenceMissing("Reference patch files are missing or unsafe")
            if solution.stat().st_size == 0:
                raise HarborReferenceMissing("Reference solution patch is empty")
            if solution.stat().st_size > 5_000_000 or tests.stat().st_size > 5_000_000:
                raise HarborOperationError("A reference patch exceeds 5 MB")
            test_files = _normalise_test_files(task.get("test_files", []))
            if not test_files:
                raise HarborReferenceMissing("No safe repository test files were extracted")
            try:
                pyproject = run_git(["show", baseline + ":pyproject.toml"], checkout.path)
            except GitFailed:
                pyproject = ""

            package_dir = artifact_dir / "harbor"
            temp_dir = artifact_dir / ".harbor-package.tmp"
            _write_package(
                temp_dir, "codeforge/" + _slug(task_id), task, entry.url, baseline,
                solution, tests, test_files, self.settings.harbor.package_schema_version,
                pyproject,
            )
            if package_dir.exists():
                shutil.rmtree(package_dir)
            os.replace(temp_dir, package_dir)
            record = {
                "task_id": task_id,
                "name": "codeforge/" + _slug(task_id),
                "schema_version": self.settings.harbor.package_schema_version,
                "package_path": str(package_dir.resolve()),
                "generated_at": _now(),
                "lint_status": "not_run",
                "lint_details": [],
                "lint_exit_code": None,
                "lint_command": None,
                "execution_status": "not_run",
                "execution_exit_code": None,
                "execution_command": None,
                "execution_reason": None,
                "reward": None,
                "job_dir": None,
                "logs": [],
            }
            self._save_package(record)
            return record

    def lint(self, task_id: str) -> dict:
        with self._lock:
            record = dict(self.get_package(task_id))
            package_dir = Path(record["package_path"])
            if not package_dir.is_dir():
                raise HarborPackageNotFound("Harbor package directory is missing")
            binary = self._require_cli()
            command = [binary, "lint", "--json", str(package_dir)]
            started = _now()
            try:
                proc = self.runner(
                    command, cwd=self.settings.project_root, capture_output=True,
                    text=True, encoding="utf-8", errors="replace",
                    timeout=self.settings.harbor.lint_timeout_sec,
                    env=_safe_environment(), check=False,
                )
                output = _bounded_output(proc.stdout, proc.stderr)
                exit_code = proc.returncode
                status = "passed" if exit_code == 0 else "failed"
                reason = None if status == "passed" else "Harbor lint exited with code " + str(exit_code)
            except subprocess.TimeoutExpired as exc:
                output, exit_code, status = _timeout_text(exc), None, "failed"
                reason = "Harbor lint timed out"
            except OSError as exc:
                raise HarborOperationError("Could not start Harbor lint: " + str(exc)) from exc
            log_path = self._write_log(task_id, "lint", output)
            record.update({
                "lint_status": status,
                "lint_details": _lint_details(output),
                "lint_exit_code": exit_code,
                "lint_command": shlex.join(command),
                "lint_started_at": started,
                "lint_finished_at": _now(),
                "lint_reason": reason,
                "logs": _append_unique(record.get("logs", []), _relative(log_path, self.settings.project_root)),
            })
            self._save_package(record)
            return record

    def run(self, task_id: str) -> dict:
        with self._lock:
            record = dict(self.get_package(task_id))
            if record.get("lint_status") != "passed":
                raise HarborExecutionUnavailable("Harbor lint must pass before execution")
            package_dir = Path(record["package_path"])
            if not package_dir.is_dir():
                raise HarborPackageNotFound("Harbor package directory is missing")
            binary = self._require_cli()
            docker = shutil.which("docker")
            if docker is None:
                raise HarborExecutionUnavailable("Docker CLI is not installed")
            try:
                check = self.runner(
                    [docker, "info", "--format", "{{.ServerVersion}}"],
                    capture_output=True, text=True, encoding="utf-8",
                    errors="replace", timeout=15, env=_safe_environment(), check=False,
                )
            except (OSError, subprocess.TimeoutExpired) as exc:
                raise HarborExecutionUnavailable("Docker daemon is unavailable: " + str(exc)) from exc
            if check.returncode != 0:
                detail = (check.stderr or check.stdout or "Docker daemon unavailable").strip()
                raise HarborExecutionUnavailable(detail[-2000:])

            run_root = self.settings.path("reports_dir") / "harbor" / task_id
            jobs_dir = run_root / "jobs"
            jobs_dir.mkdir(parents=True, exist_ok=True)
            job_name = "codeforge-" + _slug(task_id) + "-" + datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
            config_path = run_root / (job_name + ".json")
            config_path.write_text(json.dumps({
                "job_name": job_name,
                "jobs_dir": str(jobs_dir.resolve()),
                "n_attempts": 1,
                "n_concurrent_trials": 1,
                "quiet": True,
                "tasks": [{"path": str(package_dir.resolve())}],
                "agents": [{"name": "oracle"}],
            }, indent=2), encoding="utf-8")
            command = [binary, "run", "--config", str(config_path)]
            started = _now()
            try:
                proc = self.runner(
                    command, cwd=self.settings.project_root, capture_output=True,
                    text=True, encoding="utf-8", errors="replace",
                    timeout=self.settings.harbor.run_timeout_sec,
                    env=_safe_environment(), check=False,
                )
                output, exit_code = _bounded_output(proc.stdout, proc.stderr), proc.returncode
            except subprocess.TimeoutExpired as exc:
                output, exit_code = _timeout_text(exc), None
            except OSError as exc:
                raise HarborOperationError("Could not start Harbor run: " + str(exc)) from exc

            job_dir = jobs_dir / job_name
            result = _harbor_job_result(job_dir)
            rewards = result["rewards"]
            if exit_code != 0:
                status = "failed"
                reason = "Harbor run timed out" if exit_code is None else "Harbor exited with code " + str(exit_code)
            elif result["completed"] != 1 or result["errored"] != 0 or result["pending"] != 0:
                status = "failed" if result["errored"] else "not_run"
                reason = "Harbor did not complete one clean trial: " + str(result)
            elif not rewards:
                status, reason = "not_run", "Harbor completed without a recorded reward"
            elif all(score >= 1.0 for score in rewards):
                status, reason = "passed", None
            else:
                status, reason = "failed", "Reference verifier reward below 1.0: " + str(rewards)

            log_path = self._write_log(task_id, "run", output)
            record.update({
                "execution_status": status,
                "execution_exit_code": exit_code,
                "execution_command": shlex.join(command),
                "execution_started_at": started,
                "execution_finished_at": _now(),
                "execution_reason": reason,
                "reward": sum(rewards) / len(rewards) if rewards else None,
                "job_dir": str(job_dir.resolve()) if job_dir.is_dir() else None,
                "logs": _append_unique(record.get("logs", []), _relative(log_path, self.settings.project_root)),
            })
            self._save_package(record)
            return record

    def _require_cli(self) -> str:
        binary = shutil.which(self.settings.harbor.executable)
        if binary is None:
            raise HarborCliUnavailable("Harbor CLI is not installed; install the pinned Harbor extra")
        try:
            proc = self.runner(
                [binary, "--version"], capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=10,
                env=_safe_environment(), check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise HarborCliUnavailable("Could not query Harbor version: " + str(exc)) from exc
        reported = ((proc.stdout or "") + " " + (proc.stderr or "")).strip()
        if proc.returncode != 0 or self.settings.harbor.version not in reported:
            raise HarborVersionMismatch(
                "Expected Harbor " + self.settings.harbor.version + "; CLI reported " + (reported or "no version")
            )
        return binary

    def _write_log(self, task_id: str, operation: str, output: str) -> Path:
        log_dir = self.settings.path("reports_dir") / "harbor" / task_id / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        filename = operation + "-" + datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S%f") + ".log"
        path = log_dir / filename
        path.write_text(output[-_LOG_LIMIT:], encoding="utf-8")
        return path

    def _save_package(self, record: dict) -> None:
        task_id = record["task_id"]
        def persist(state: dict) -> None:
            state["harbor_packages"] = [
                item for item in state["harbor_packages"] if item.get("task_id") != task_id
            ]
            state["harbor_packages"].append(record)
            snapshot = build_validation(state, task_id)
            state["validation"][task_id] = snapshot["items"]
            for task in state["tasks"]:
                if task.get("id") == task_id:
                    task["status"] = (
                        "validated" if snapshot["status"] == "passed"
                        else "failed" if snapshot["status"] == "failed"
                        else "generated"
                    )
        self.store.update(persist)


def _write_package(
    temporary_dir: Path,
    package_name: str,
    task: dict,
    repository_url: str,
    baseline: str,
    solution: Path,
    tests: Path,
    test_files: list[str],
    schema_version: str,
    pyproject: str,
) -> None:
    parsed = urlsplit(repository_url)
    if (
        parsed.scheme != "https" or parsed.hostname != "github.com"
        or parsed.username or parsed.password or parsed.query or parsed.fragment
    ):
        raise HarborOperationError("Only canonical HTTPS GitHub repositories can be packaged")
    shutil.rmtree(temporary_dir, ignore_errors=True)
    for folder in ("environment", "solution", "tests"):
        (temporary_dir / folder).mkdir(parents=True, exist_ok=True)
    slug = package_name.split("/", 1)[-1]
    category = _slug(str(task.get("category") or "feature"))
    difficulty = str(task.get("difficulty") or "medium").lower()
    config = "\n".join([
        "schema_version = " + _toml_string(schema_version),
        "",
        "[task]",
        "name = " + _toml_string(package_name),
        "description = " + _toml_string(str(task.get("title") or slug)),
        "keywords = " + _toml_array(["codeforge", category, difficulty]),
        "",
        "[metadata]",
        'author_name = "CodeForge AI"',
        "category = " + _toml_string(category),
        "difficulty = " + _toml_string(difficulty),
        "tags = " + _toml_array(["codeforge", "generated", category, difficulty]),
        "",
        "[environment]",
        'workdir = "/workspace/repo"',
        "build_timeout_sec = 900.0",
        "cpus = 2",
        "memory_mb = 4096",
        "",
        "[agent]",
        "timeout_sec = 600.0",
        "",
        "[verifier]",
        "timeout_sec = 600.0",
        'environment_mode = "separate"',
        "",
    ])
    (temporary_dir / "task.toml").write_text(config, encoding="utf-8")
    (temporary_dir / "instruction.md").write_text(
        str(task.get("instruction") or task.get("expected_behaviour") or task.get("title") or ""),
        encoding="utf-8",
    )
    dockerfile = "\n".join([
        "FROM python:3.12-slim",
        "ENV DEBIAN_FRONTEND=noninteractive PIP_DISABLE_PIP_VERSION_CHECK=1 PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1",
        "RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates && rm -rf /var/lib/apt/lists/*",
        "WORKDIR /workspace",
        "RUN git clone --filter=blob:none --no-checkout " + shlex.quote(repository_url)
        + " /workspace/repo && git -C /workspace/repo checkout --detach " + shlex.quote(baseline),
        "WORKDIR /workspace/repo",
        "RUN python -m pip install --no-cache-dir --upgrade pip",
        "RUN python -m pip install --no-cache-dir -e .",
        _test_dependency_install(pyproject),
        "ENV PYTHONPATH=/workspace/repo/src:/workspace/repo",
        "WORKDIR /workspace/repo",
        "",
    ])
    (temporary_dir / "environment" / "Dockerfile").write_text(dockerfile, encoding="utf-8")
    (temporary_dir / "solution" / "solution.patch").write_text(solution.read_text(encoding="utf-8"), encoding="utf-8")
    solve_script = "\n".join([
        "#!/usr/bin/env bash", "set -euo pipefail", "cd /workspace/repo",
        "git apply --check --whitespace=nowarn /solution/solution.patch",
        "git apply --whitespace=nowarn /solution/solution.patch", "",
    ])
    solve = temporary_dir / "solution" / "solve.sh"
    solve.write_text(solve_script, encoding="utf-8")
    solve.chmod(0o755)
    (temporary_dir / "tests" / "tests.patch").write_text(tests.read_text(encoding="utf-8"), encoding="utf-8")
    targets = " ".join(shlex.quote(path) for path in test_files)
    test_script = "\n".join([
        "#!/usr/bin/env bash", "set -u", "cd /workspace/repo || exit 1",
        "mkdir -p /logs/verifier",
        "write_failure() {",
        '  printf "0\\n" > /logs/verifier/reward.txt',
        '  printf "%s\\n" "$1" > /logs/verifier/reason.txt',
        "  exit 0", "}",
        'if [ -s /tests/tests.patch ]; then',
        "  git apply --check --whitespace=nowarn /tests/tests.patch || write_failure 'test patch does not apply'",
        "  git apply --whitespace=nowarn /tests/tests.patch || write_failure 'test patch could not be applied'",
        "fi", "set +e", "python -m pytest -q " + targets, "TEST_EXIT=$?", "set -e",
        'if [ "$TEST_EXIT" -eq 0 ]; then',
        '  printf "1\\n" > /logs/verifier/reward.txt',
        '  printf "reference tests passed\\n" > /logs/verifier/reason.txt',
        "else",
        '  printf "0\\n" > /logs/verifier/reward.txt',
        '  printf "reference tests failed with exit code %s\\n" "$TEST_EXIT" > /logs/verifier/reason.txt',
        "fi", "exit 0", "",
    ])
    test_script_path = temporary_dir / "tests" / "test.sh"
    test_script_path.write_text(test_script, encoding="utf-8")
    test_script_path.chmod(0o755)
    (temporary_dir / "README.md").write_text(
        "# CodeForge Harbor task\n\nTask: " + str(task.get("title", slug))
        + "\n\nRepository: " + repository_url
        + "\n\nBaseline commit: " + baseline
        + "\n\nReference implementation and tests are pinned to the commits in this package.\n",
        encoding="utf-8",
    )


def _test_dependency_install(pyproject: str) -> str:
    try:
        data = tomllib.loads(pyproject) if pyproject.strip() else {}
    except tomllib.TOMLDecodeError:
        data = {}
    groups = data.get("dependency-groups", {})
    if isinstance(groups, dict):
        for group in ("tests", "test", "testing"):
            if group in groups:
                return "RUN python -m pip install --no-cache-dir --group " + shlex.quote(group)
    extras = data.get("project", {}).get("optional-dependencies", {})
    if isinstance(extras, dict):
        for extra in ("tests", "test", "testing"):
            if extra in extras:
                return "RUN python -m pip install --no-cache-dir -e " + shlex.quote(".[" + extra + "]")
    return "RUN python -m pip install --no-cache-dir pytest"


def _harbor_job_result(job_dir: Path) -> dict:
    path = job_dir / "result.json"
    if not path.is_file():
        return {"completed": 0, "errored": 0, "pending": 1, "rewards": []}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"completed": 0, "errored": 0, "pending": 1, "rewards": []}
    stats = payload.get("stats") or {}
    rewards: list[float] = []
    for evaluation in (stats.get("evals") or {}).values():
        reward_buckets = (evaluation.get("reward_stats") or {}).get("reward", {})
        if isinstance(reward_buckets, dict):
            for score, trials in reward_buckets.items():
                if trials:
                    try:
                        rewards.append(float(score))
                    except (TypeError, ValueError):
                        continue
    if not rewards:
        for path in job_dir.glob("*/result.json"):
            try:
                trial = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            for value in ((trial.get("verifier_result") or {}).get("rewards") or {}).values():
                try:
                    rewards.append(float(value))
                except (TypeError, ValueError):
                    continue
    return {
        "completed": int(stats.get("n_completed_trials", 0) or 0),
        "errored": int(stats.get("n_errored_trials", 0) or 0),
        "pending": int(stats.get("n_pending_trials", 0) or 0),
        "rewards": rewards,
    }


def _artifact_path(value: object, root: Path) -> Path | None:
    if not isinstance(value, str) or not value:
        return None
    path = Path(value).resolve()
    try:
        path.relative_to(root)
    except ValueError:
        return None
    return path if path.is_file() else None


def _normalise_test_files(values: object) -> list[str]:
    if not isinstance(values, list):
        return []
    result: list[str] = []
    for value in values:
        if not isinstance(value, str) or not value or "\\" in value:
            continue
        path = Path(value)
        if path.is_absolute() or any(part in {"", ".", ".."} for part in path.parts):
            continue
        normalised = path.as_posix()
        if normalised not in result:
            result.append(normalised)
    return result


def _lint_details(output: str) -> list[str]:
    if not output.strip():
        return []
    try:
        payload = json.loads(output)
    except json.JSONDecodeError:
        return [line.strip() for line in output.splitlines() if line.strip()][-50:]
    if isinstance(payload, list):
        return [json.dumps(item, sort_keys=True, ensure_ascii=False) if isinstance(item, dict) else str(item) for item in payload]
    return [json.dumps(payload, sort_keys=True, ensure_ascii=False)]


def _safe_environment() -> dict[str, str]:
    allow = {
        "PATH", "HOME", "USERPROFILE", "SYSTEMROOT", "WINDIR", "COMSPEC",
        "PATHEXT", "TMP", "TEMP", "TMPDIR", "DOCKER_HOST", "DOCKER_CONFIG",
        "DOCKER_CONTEXT", "XDG_RUNTIME_DIR",
    }
    return {key: value for key, value in os.environ.items() if key in allow}


def _bounded_output(stdout: str | None, stderr: str | None) -> str:
    return ((stdout or "") + "\n" + (stderr or ""))[-_LOG_LIMIT:]


def _timeout_text(exc: subprocess.TimeoutExpired) -> str:
    stdout, stderr = exc.stdout or "", exc.stderr or ""
    if isinstance(stdout, bytes):
        stdout = stdout.decode("utf-8", errors="replace")
    if isinstance(stderr, bytes):
        stderr = stderr.decode("utf-8", errors="replace")
    return (str(stdout) + str(stderr) + "\nHarbor command timed out.\n")[-_LOG_LIMIT:]


def _toml_string(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def _toml_array(values: list[str]) -> str:
    return "[" + ", ".join(_toml_string(value) for value in values) + "]"


def _find(records: list[dict], key: str) -> dict | None:
    return next((item for item in records if item.get("id") == key), None)


def _slug(value: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "-", value).strip("-_").lower()
    return cleaned[:64] or "task"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _relative(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return str(path.resolve())


def _append_unique(items: list[str], item: str) -> list[str]:
    return list(dict.fromkeys([*items, item]))
