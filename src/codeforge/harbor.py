from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import threading
from datetime import datetime, timezone
from pathlib import Path

import yaml

from .config import Settings
from .repository import RepositoryManager, run_git
from .state import StateStore


TASK_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,79}$")
COMMIT_RE = re.compile(r"^[0-9a-f]{40,64}$")
PYTEST_PIN = "pytest==9.0.2"


class HarborError(Exception):
    code = "harbor_error"


class HarborUnavailable(HarborError):
    code = "harbor_unavailable"


class HarborExecutionDisabled(HarborError):
    code = "harbor_execution_disabled"


class HarborTaskNotFound(HarborError):
    code = "task_not_found"


class HarborReferenceMissing(HarborError):
    code = "reference_not_found"


class HarborPackageMissing(HarborError):
    code = "harbor_package_not_found"


class HarborPackageError(HarborError):
    code = "harbor_package_error"


class HarborService:
    """Build, lint and execute evidence-backed Harbor v0.25 task packages.

    Package generation is deterministic and does not execute repository code.
    Lint uses the pinned Harbor CLI. Trial execution is opt-in and requires a
    working Docker daemon; Harbor runs the reference solution inside its task
    container rather than using the local subprocess test runner.
    """

    def __init__(
        self,
        settings: Settings,
        store: StateStore,
        manager: RepositoryManager | None = None,
    ):
        self.settings = settings
        self.store = store
        self.manager = manager or RepositoryManager(settings)
        # A trial shells out to Docker for minutes; a second click must not start
        # a competing job that writes the same package record.
        self._run_lock = threading.Lock()

    def runtime_status(self) -> dict:
        binary = self._binary()
        version_text = None
        version_ok = False
        if binary:
            try:
                result = subprocess.run(
                    [binary, "--version"],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=10,
                    check=False,
                )
                version_text = ((result.stdout or "") + (result.stderr or "")).strip()[:500]
                version_ok = (
                    result.returncode == 0
                    and self.settings.harbor.version in version_text
                )
            except (OSError, subprocess.TimeoutExpired):
                version_ok = False

        docker_binary = shutil.which("docker")
        docker_ready = False
        if docker_binary and self.settings.execution.allow_harbor_execution and version_ok:
            try:
                docker = subprocess.run(
                    [docker_binary, "info", "--format", "{{.ServerVersion}}"],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=10,
                    check=False,
                )
                docker_ready = docker.returncode == 0 and bool((docker.stdout or "").strip())
            except (OSError, subprocess.TimeoutExpired):
                docker_ready = False

        return {
            "cli_installed": bool(binary),
            "cli_version": version_text,
            "version_matches": version_ok,
            "lint_ready": bool(binary and version_ok),
            "docker_installed": bool(docker_binary),
            "docker_ready": docker_ready,
            "execution_enabled": self.settings.execution.allow_harbor_execution,
            "execution_ready": bool(binary and version_ok and docker_ready and self.settings.execution.allow_harbor_execution),
            "required_version": self.settings.harbor.version,
        }

    def generate(self, task_id: str) -> dict:
        task, entry, repository_path, solution_patch, tests_patch, tests = self._context(task_id)
        targets = _verification_targets(tests)
        package_root = self.settings.path("generated_tasks_dir") / task_id
        package_path = package_root / "harbor_task"
        package_root.mkdir(parents=True, exist_ok=True)

        temporary = package_root / ".harbor_task.tmp"
        backup = package_root / ".harbor_task.previous"
        shutil.rmtree(temporary, ignore_errors=True)
        shutil.rmtree(backup, ignore_errors=True)
        try:
            (temporary / "environment").mkdir(parents=True)
            (temporary / "solution").mkdir(parents=True)
            (temporary / "tests").mkdir(parents=True)

            (temporary / "task.toml").write_text(
                self._task_toml(task), encoding="utf-8", newline="\n"
            )
            instruction = (
                "Repository workspace: /workspace/repo\n\n"
                "The repository is checked out at the exact baseline commit recorded "
                "in task.toml metadata. Make the requested production-code change only. "
                "Do not modify tests or task infrastructure.\n\n"
                + task["instruction"].rstrip()
                + "\n"
            )
            (temporary / "instruction.md").write_text(
                instruction, encoding="utf-8", newline="\n"
            )
            (temporary / "environment" / "Dockerfile").write_text(
                self._dockerfile(entry.url, task["baseline_commit"]), encoding="utf-8", newline="\n"
            )
            (temporary / "solution" / "solution.patch").write_bytes(
                solution_patch.read_bytes()
            )
            (temporary / "solution" / "tests.patch").write_bytes(
                tests_patch.read_bytes()
            )
            (temporary / "tests" / "tests.patch").write_bytes(
                tests_patch.read_bytes()
            )
            solve = temporary / "solution" / "solve.sh"
            solve.write_text(
                "#!/bin/sh\n"
                "set -eu\n"
                "cd /workspace/repo\n"
                "git apply --whitespace=nowarn /solution/solution.patch\n"
                "if grep -q '^diff --git ' /solution/tests.patch; then\n"
                "  git apply --whitespace=nowarn /solution/tests.patch\n"
                "fi\n",
                encoding="utf-8",
                newline="\n",
            )
            target_args = " ".join(shlex.quote(target) for target in targets)
            run_tests = (
                "if python -m pytest -q --disable-warnings "
                + target_args
                + "; then\n"
                "    echo 1 > /logs/verifier/reward.txt\n"
                "  fi\n"
                if targets
                else "echo 'No extracted feature, negative, or regression targets were recorded.' >&2\n"
            )
            verify = temporary / "tests" / "test.sh"
            verify.write_text(
                "#!/bin/sh\n"
                "set -eu\n"
                "mkdir -p /logs/verifier\n"
                "echo 0 > /logs/verifier/reward.txt\n"
                "cd /workspace/repo\n"
                "git checkout -- tests 2>/dev/null || true\n"
                "if [ -d tests ]; then git clean -fdxq tests; fi\n"
                "if [ -f /tests/tests.patch ] && grep -q '^diff --git ' /tests/tests.patch; then\n"
                "  git apply --whitespace=nowarn /tests/tests.patch\n"
                "fi\n"
                "if python -m pip install --no-cache-dir -e .; then\n"
                "  "
                + run_tests
                + "fi\n"
                "exit 0\n",
                encoding="utf-8",
                newline="\n",
            )
            solve.chmod(0o755)
            verify.chmod(0o755)

            digest = hashlib.sha256(
                solution_patch.read_bytes() + b"\0" + tests_patch.read_bytes()
            ).hexdigest()
            manifest = {
                "task_id": task_id,
                "repository_id": task["repository_id"],
                "repository_url": entry.url,
                "baseline_commit": task["baseline_commit"],
                "evidence_commit": task.get("evidence_commit"),
                "solution_patch_sha256": hashlib.sha256(solution_patch.read_bytes()).hexdigest(),
                "tests_patch_sha256": hashlib.sha256(tests_patch.read_bytes()).hexdigest(),
                "combined_patch_sha256": digest,
                "harbor_version": self.settings.harbor.version,
                "schema_version": self.settings.harbor.package_schema_version,
                "generated_at": datetime.now(timezone.utc).isoformat(),
            }
            (temporary / "codeforge-manifest.json").write_text(
                json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )

            if package_path.exists():
                os.replace(package_path, backup)
            os.replace(temporary, package_path)
            shutil.rmtree(backup, ignore_errors=True)
        except Exception:
            shutil.rmtree(temporary, ignore_errors=True)
            if backup.exists() and not package_path.exists():
                os.replace(backup, package_path)
            raise

        record = {
            "task_id": task_id,
            "name": f"codeforge/{task_id}",
            "schema_version": self.settings.harbor.package_schema_version,
            "package_path": str(package_path.resolve()),
            "package_hash": _directory_digest(package_path),
            "combined_patch_sha256": digest,
            "verification_targets": targets,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "lint_status": "not_run",
            "lint_findings": [],
            "execution_status": "not_run",
            "reward": None,
            "logs": [],
        }
        self._save_package(record)
        return record

    def lint(self, task_id: str) -> dict:
        record = self._package(task_id)
        package = self._package_path(record)
        binary = self._require_cli()
        log_dir = self.settings.path("reports_dir") / "harbor" / task_id
        log_dir.mkdir(parents=True, exist_ok=True)
        log_path = log_dir / "lint.log"
        command = [binary, "lint", str(package), "--json"]
        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=min(self.settings.harbor.timeout_sec, 600),
                check=False,
                env=_runtime_env(),
            )
            output = ((result.stdout or "") + (result.stderr or ""))[-250_000:]
            log_path.write_text(output, encoding="utf-8")
            try:
                findings = json.loads(result.stdout or "[]")
                if not isinstance(findings, list):
                    raise ValueError("Harbor lint JSON response is not an array")
                parse_ok = True
            except (json.JSONDecodeError, ValueError):
                findings, parse_ok = [], False
            status = "passed" if result.returncode == 0 and parse_ok and not findings else "failed"
            detail = (
                "Harbor lint completed with no findings"
                if status == "passed"
                else f"Harbor lint exited {result.returncode}; {len(findings)} finding(s)"
                if parse_ok
                else "Harbor lint did not return valid JSON"
            )
        except subprocess.TimeoutExpired:
            output = f"Harbor lint timed out after {self.settings.harbor.timeout_sec} seconds"
            log_path.write_text(output, encoding="utf-8")
            findings, status, detail = [], "failed", output
        except OSError as exc:
            findings, status, detail = [], "failed", f"Could not start Harbor lint: {exc}"
            log_path.write_text(detail, encoding="utf-8")

        updated = {
            **record,
            "lint_status": status,
            "lint_findings": findings,
            "lint_detail": detail,
            "linted_at": datetime.now(timezone.utc).isoformat(),
            "logs": list(dict.fromkeys([*(record.get("logs") or []), str(log_path)])),
        }
        self._save_package(updated)
        return updated

    def run(self, task_id: str) -> dict:
        if not self._run_lock.acquire(blocking=False):
            raise HarborPackageError(
                "A Harbor trial is already running. Wait for it to finish before starting another."
            )
        try:
            return self._run_locked(task_id)
        finally:
            self._run_lock.release()

    def _run_locked(self, task_id: str) -> dict:
        if not self.settings.execution.allow_harbor_execution:
            raise HarborExecutionDisabled(
                "Harbor trial execution is disabled. Enable execution.allow_harbor_execution only when Docker is configured."
            )
        record = self._package(task_id)
        package = self._package_path(record)
        if record.get("lint_status") != "passed":
            raise HarborPackageError("Run Harbor lint successfully before starting a Harbor trial.")

        runtime = self.runtime_status()
        if not runtime["execution_ready"]:
            raise HarborUnavailable(
                "Harbor execution requires the pinned Harbor CLI and a reachable Docker daemon."
            )

        run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        run_root = self.settings.path("reports_dir") / "harbor" / task_id / run_id
        jobs_dir = run_root / "jobs"
        jobs_dir.mkdir(parents=True, exist_ok=True)
        job_name = f"codeforge-{task_id}-{run_id}"
        config_path = run_root / "job.yaml"
        job_config = {
            "job_name": job_name,
            "jobs_dir": str(jobs_dir.resolve()),
            "n_attempts": 1,
            "n_concurrent_trials": 1,
            "quiet": True,
            "tasks": [{"path": str(package)}],
            "agents": [{"name": "oracle"}],
        }
        config_path.write_text(
            yaml.safe_dump(job_config, sort_keys=False), encoding="utf-8"
        )
        output_path = run_root / "harbor-run.log"
        command = [self._binary(), "run", "--config", str(config_path), "--yes", "--quiet"]
        try:
            process = subprocess.run(
                command,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=self.settings.harbor.timeout_sec,
                check=False,
                env=_runtime_env(),
            )
            output = ((process.stdout or "") + (process.stderr or ""))[-500_000:]
            output_path.write_text(output, encoding="utf-8")
            result_path = jobs_dir / job_name / "result.json"
            if process.returncode != 0:
                status, reward = "failed", None
                detail = f"Harbor exited with code {process.returncode}"
                summary = {"completed": 0, "total": 1, "errored": 1, "detail": detail}
            elif not result_path.is_file():
                status, reward = "failed", None
                detail = "Harbor finished without writing its job result.json"
                summary = {"completed": 0, "total": 1, "errored": 1, "detail": detail}
            else:
                status, reward, summary, detail = self._read_job_result(result_path)
        except subprocess.TimeoutExpired:
            output = f"Harbor trial timed out after {self.settings.harbor.timeout_sec} seconds"
            output_path.write_text(output, encoding="utf-8")
            status, reward = "failed", None
            detail = output
            summary = {"completed": 0, "total": 1, "errored": 1, "detail": detail}
        except OSError as exc:
            detail = f"Could not start Harbor: {exc}"
            output_path.write_text(detail, encoding="utf-8")
            status, reward = "failed", None
            summary = {"completed": 0, "total": 1, "errored": 1, "detail": detail}

        job_log = jobs_dir / job_name / "job.log"
        result_file = jobs_dir / job_name / "result.json"
        logs = list(record.get("logs") or []) + [str(output_path)]
        if job_log.is_file():
            logs.append(str(job_log))
        if result_file.is_file():
            logs.append(str(result_file))
        updated = {
            **record,
            "execution_status": status,
            "reward": reward,
            "execution_summary": summary,
            "execution_detail": detail,
            "run_id": run_id,
            "executed_at": datetime.now(timezone.utc).isoformat(),
            "command": " ".join(command),
            "logs": list(dict.fromkeys(logs)),
        }
        self._save_package(updated)
        return updated

    def _context(self, task_id: str):
        self._validate_task_id(task_id)
        state = self.store.load()
        task = next((item for item in state["tasks"] if item.get("id") == task_id), None)
        if task is None:
            raise HarborTaskNotFound(f"No task named {task_id}")
        repo_record = next(
            (item for item in state["repositories"] if item.get("id") == task.get("repository_id")),
            None,
        )
        if repo_record is None or repo_record.get("analysis_status") != "analyzed":
            raise HarborPackageError("Register and analyze the task repository before packaging.")
        try:
            entry = self.manager.entry_for_id(task["repository_id"])
        except Exception as exc:
            raise HarborPackageError(f"Repository is not allowed by the configured catalog: {exc}") from exc
        repository_path = self.manager.local_path(entry).resolve()
        try:
            repository_path.relative_to(self.manager.root.resolve())
        except ValueError as exc:
            raise HarborPackageError("Repository checkout path escapes the configured repository directory.") from exc
        if not (repository_path / ".git").exists():
            raise HarborPackageError("The pinned repository checkout is missing; register it again.")
        self.manager._verify_origin(entry, repository_path)

        baseline = task.get("baseline_commit", "")
        if not isinstance(baseline, str) or not COMMIT_RE.fullmatch(baseline):
            raise HarborPackageError("Task baseline commit is not a valid Git commit SHA.")
        try:
            run_git(["cat-file", "-e", f"{baseline}^{{commit}}"], repository_path)
        except Exception as exc:
            raise HarborPackageError("Task baseline commit is not present in the local checkout.") from exc

        reference = state["references"].get(task_id)
        if reference is None:
            raise HarborReferenceMissing("Extract the reference solution before creating a Harbor package.")
        artifacts_root = self.settings.path("generated_tasks_dir").resolve() / task_id
        artifacts = reference.get("artifacts", {})
        solution_patch = self._artifact_path(artifacts.get("solution_patch"), artifacts_root)
        tests_patch = self._artifact_path(artifacts.get("tests_patch"), artifacts_root)
        if solution_patch is None or tests_patch is None:
            raise HarborReferenceMissing("Reference solution and tests patch files must exist under this task's artifact directory.")
        if solution_patch.stat().st_size == 0 or tests_patch.stat().st_size == 0:
            raise HarborReferenceMissing("Both the solution patch and test patch must contain evidence.")
        return task, entry, repository_path, solution_patch, tests_patch, state["tests"].get(task_id, {})

    @staticmethod
    def _artifact_path(value, root: Path) -> Path | None:
        if not isinstance(value, str) or not value:
            return None
        try:
            path = Path(value).resolve(strict=True)
            path.relative_to(root.resolve())
        except (OSError, ValueError):
            return None
        return path if path.is_file() else None

    @staticmethod
    def _validate_task_id(task_id: str) -> None:
        if not isinstance(task_id, str) or not TASK_ID_RE.fullmatch(task_id):
            raise HarborPackageError("Task id contains unsafe path characters.")

    def _task_toml(self, task: dict) -> str:
        task_id = task["id"]
        difficulty = task.get("difficulty")
        if difficulty not in {"easy", "medium", "hard"}:
            difficulty = "medium"
        category = re.sub(r"[^a-z0-9-]+", "-", str(task.get("category") or "programming").lower()).strip("-") or "programming"
        schema = self.settings.harbor.package_schema_version
        return (
            f'schema_version = {json.dumps(schema)}\n\n'
            f'[task]\nname = {json.dumps("codeforge/" + task_id)}\n'
            f'description = {json.dumps(str(task.get("title") or task_id))}\n'
            'authors = [{ name = "Team Ethics" }]\n'
            'keywords = ["codeforge-ai", "reference-task", "repository-history"]\n\n'
            '[metadata]\n'
            f'difficulty = {json.dumps(difficulty)}\n'
            f'category = {json.dumps(category)}\n\n'
            '[metadata.harbor.lint]\n'
            'ignore = ["shared-verifier"]\n\n'
            '[verifier]\ntimeout_sec = 1800.0\nenvironment_mode = "shared"\n\n'
            '[agent]\ntimeout_sec = 1800.0\n\n'
            '[environment]\nos = "linux"\nbuild_timeout_sec = 900.0\n'
            'cpus = 2\nmemory_mb = 4096\nstorage_mb = 10240\n'
        )

    @staticmethod
    def _dockerfile(repository_url: str, baseline_commit: str) -> str:
        """Build from the catalog-approved URL at the task's exact baseline."""
        if (
            not repository_url.startswith("https://github.com/")
            or not COMMIT_RE.fullmatch(baseline_commit)
        ):
            raise HarborPackageError(
                "Harbor Dockerfile requires a catalog HTTPS GitHub URL and full commit SHA."
            )
        return (
            "FROM python:3.12-slim\n"
            "ENV DEBIAN_FRONTEND=noninteractive PYTHONDONTWRITEBYTECODE=1 PIP_DISABLE_PIP_VERSION_CHECK=1\n"
            "RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates less "
            "&& rm -rf /var/lib/apt/lists/*\n"
            "RUN git clone --quiet " + shlex.quote(repository_url) + " /workspace/repo "
            "&& git -C /workspace/repo checkout --quiet --detach "
            + shlex.quote(baseline_commit) + "\n"
            "RUN python -m pip install --no-cache-dir " + PYTEST_PIN + "\n"
            "WORKDIR /workspace/repo\n"
        )

    def _binary(self) -> str | None:
        override = os.environ.get("CODEFORGE_HARBOR_BIN")
        if override:
            return override
        return shutil.which("harbor")

    def _require_cli(self) -> str:
        status = self.runtime_status()
        binary = self._binary()
        if not binary:
            raise HarborUnavailable("Harbor CLI is not installed or not on PATH.")
        if not status["version_matches"]:
            raise HarborUnavailable(
                f"Harbor {self.settings.harbor.version} is required; detected {status['cli_version'] or 'unknown version'}."
            )
        return binary

    def _package(self, task_id: str) -> dict:
        self._validate_task_id(task_id)
        record = next(
            (item for item in self.store.load()["harbor_packages"] if item.get("task_id") == task_id),
            None,
        )
        if record is None:
            raise HarborPackageMissing(f"No Harbor package has been generated for {task_id}.")
        return record

    def _package_path(self, record: dict) -> Path:
        root = self.settings.path("generated_tasks_dir").resolve()
        try:
            package = Path(record.get("package_path", "")).resolve(strict=True)
            package.relative_to(root)
        except (OSError, ValueError):
            raise HarborPackageMissing("Stored Harbor package path is invalid or missing.") from None
        if not (package / "task.toml").is_file():
            raise HarborPackageMissing("Stored Harbor package is missing task.toml.")
        expected = record.get("package_hash")
        if expected and _directory_digest(package) != expected:
            raise HarborPackageError(
                "Stored Harbor package changed after generation; regenerate it before lint or execution."
            )
        return package

    def _save_package(self, record: dict) -> None:
        def persist(state: dict) -> None:
            rows = state["harbor_packages"]
            for index, current in enumerate(rows):
                if current.get("task_id") == record["task_id"]:
                    rows[index] = record
                    break
            else:
                rows.append(record)
        self.store.update(persist)

    def _read_job_result(self, path: Path):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            detail = f"Harbor result.json could not be read: {exc}"
            return "failed", None, {"completed": 0, "total": 1, "errored": 1}, detail

        stats = data.get("stats") or {}
        trials = data.get("trial_results") or []
        total = data.get("n_total_trials", 1)
        completed = stats.get("n_completed_trials", len(trials))
        errored = stats.get("n_errored_trials", 0)
        rewards: list[float] = []
        failures: list[str] = []
        for trial in trials:
            exceptions = []
            if trial.get("exception_info"):
                exceptions.append(trial["exception_info"])
            for step in trial.get("step_results") or []:
                if step.get("exception_info"):
                    exceptions.append(step["exception_info"])
            if exceptions:
                failures.append("Trial recorded an execution exception")
                continue
            verifier = trial.get("verifier_result") or {}
            reward_map = verifier.get("rewards") or {}
            reward = reward_map.get("reward")
            if reward is None and len(reward_map) == 1:
                reward = next(iter(reward_map.values()))
            if isinstance(reward, (int, float)):
                rewards.append(float(reward))
            else:
                failures.append("Trial did not record a numeric verifier reward")

        # Harbor 0.25 writes eval-level reward_stats instead of trial_results.
        evals = stats.get("evals") or {}
        if not trials and isinstance(evals, dict):
            for eval_data in evals.values():
                if not isinstance(eval_data, dict):
                    continue
                if eval_data.get("n_errors"):
                    failures.append("Harbor eval recorded execution errors")
                if eval_data.get("exception_stats"):
                    failures.append("Harbor eval recorded execution exceptions")
                reward_stats = eval_data.get("reward_stats") or {}
                reward_map = reward_stats.get("reward") or {}
                if not isinstance(reward_map, dict):
                    continue
                for raw_reward, trial_ids in reward_map.items():
                    try:
                        reward_value = float(raw_reward)
                    except (TypeError, ValueError):
                        failures.append(f"Harbor reward key is not numeric: {raw_reward!r}")
                        continue
                    count = len(trial_ids) if isinstance(trial_ids, list) else 1
                    rewards.extend([reward_value] * count)

        if not rewards and isinstance(data.get("reward"), (int, float)):
            rewards.append(float(data["reward"]))
        reward = rewards[0] if len(rewards) == 1 else None
        if len(rewards) > 1:
            failures.append(f"Harbor recorded {len(rewards)} rewards for {total} trials")
        if reward is not None and reward < 1.0:
            failures.append(f"Harbor reward was {reward:.3f}, not 1.0")

        success = (
            total == 1
            and completed == 1
            and errored == 0
            and len(rewards) == 1
            and rewards[0] >= 1.0
            and not failures
        )
        status = "passed" if success else "failed"
        detail = "Harbor reference trial passed with reward 1.0" if success else (
            "; ".join(failures) or f"Harbor result incomplete: {completed}/{total} completed, {errored} errored"
        )
        summary = {
            "completed": completed,
            "total": total,
            "errored": errored,
            "reward": reward,
            "failures": failures,
        }
        return status, reward, summary, detail


def _verification_targets(tests: dict) -> list[str]:
    targets: list[str] = []
    for group in ("feature", "negative", "regression"):
        for row in tests.get(group, []):
            if not isinstance(row, dict):
                continue
            path = row.get("file")
            if not _safe_target_path(path):
                continue
            if group == "regression":
                target = path
            else:
                name = row.get("name")
                if not isinstance(name, str) or not re.fullmatch(r"test_\w+", name):
                    continue
                class_name = row.get("class_name")
                if class_name:
                    if not isinstance(class_name, str):
                        continue
                    parts = class_name.split(".")
                    if not all(re.fullmatch(r"[A-Za-z_]\w*", part) for part in parts):
                        continue
                    target = f"{path}::" + "::".join(parts) + f"::{name}"
                else:
                    target = f"{path}::{name}"
            if target not in targets:
                targets.append(target)
    return targets


def _safe_target_path(value: object) -> bool:
    if not isinstance(value, str) or not value or "\\" in value:
        return False
    path = Path(value)
    windows = __import__("pathlib").PureWindowsPath(value)
    if path.is_absolute() or windows.is_absolute() or windows.drive:
        return False
    if any(part in {"", ".", ".."} for part in path.parts):
        return False
    return path.suffix == ".py"


def _directory_digest(root: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(item for item in root.rglob("*") if item.is_file()):
        relative = path.relative_to(root).as_posix().encode("utf-8")
        digest.update(relative)
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def _safe_test_files(values: object) -> list[str]:
    if not isinstance(values, list):
        return []
    result: list[str] = []
    for value in values:
        if not isinstance(value, str) or not value or "\\\\" in value:
            continue
        path = Path(value)
        windows = __import__("pathlib").PureWindowsPath(value)
        if path.is_absolute() or windows.is_absolute() or windows.drive:
            continue
        if any(part in {"", ".", ".."} for part in path.parts):
            continue
        normalised = path.as_posix()
        if normalised not in result:
            result.append(normalised)
    return result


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


def _runtime_env() -> dict[str, str]:
    allowed = {
        "PATH", "HOME", "USERPROFILE", "SYSTEMROOT", "WINDIR", "COMSPEC",
        "PATHEXT", "TMP", "TEMP", "TMPDIR", "DOCKER_HOST", "DOCKER_CONFIG",
        "DOCKER_CONTEXT", "XDG_RUNTIME_DIR", "APPDATA", "LOCALAPPDATA",
        "PROGRAMDATA", "PROGRAMFILES", "PROGRAMFILES(X86)", "SSL_CERT_FILE",
        "REQUESTS_CA_BUNDLE",
    }
    return {
        key: value
        for key, value in os.environ.items()
        if key in allowed or key.startswith("HARBOR_")
    }
