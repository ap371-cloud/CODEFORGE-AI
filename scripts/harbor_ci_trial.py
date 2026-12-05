#!/usr/bin/env python3
"""Run a frozen Harbor task package in a Docker-capable CI runner.

The local Windows workspace has no usable Docker daemon. This script lets the
GitHub Actions Docker runner execute the same package without pretending the
trial ran locally.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

from codeforge.harbor import HarborService, _directory_digest


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _result_summary(path: Path) -> tuple[str, float | None, dict, str]:
    return HarborService._read_job_result(None, path)


def run_trial(
    package: Path,
    run_root: Path,
    expected_hash: str | None,
    timeout_sec: int,
) -> dict:
    if not (package / "task.toml").is_file():
        raise SystemExit(f"Harbor package is missing task.toml: {package}")

    package_hash = _directory_digest(package)
    if expected_hash and package_hash != expected_hash:
        raise SystemExit(
            f"Package hash mismatch: expected {expected_hash}, found {package_hash}"
        )

    harbor = shutil.which("harbor")
    if not harbor:
        raise SystemExit("Harbor CLI is not installed or not on PATH.")
    docker = shutil.which("docker")
    if not docker:
        raise SystemExit("Docker CLI is not installed or not on PATH.")

    docker_info = subprocess.run(
        [docker, "info", "--format", "{{.ServerVersion}}"],
        capture_output=True,
        text=True,
        timeout=60,
    )
    if docker_info.returncode != 0 or not docker_info.stdout.strip():
        raise SystemExit(
            "Docker daemon is not reachable: "
            + ((docker_info.stderr or docker_info.stdout or "").strip() or "no output")
        )

    harbor_version = subprocess.run(
        [harbor, "--version"],
        capture_output=True,
        text=True,
        timeout=30,
    )
    version_text = (harbor_version.stdout or harbor_version.stderr or "").strip()

    run_root.mkdir(parents=True, exist_ok=True)
    jobs_dir = run_root / "jobs"
    jobs_dir.mkdir(parents=True, exist_ok=True)
    job_name = f"codeforge-ci-{package.name}"
    config_path = run_root / "job.yaml"
    config_path.write_text(
        yaml.safe_dump(
            {
                "job_name": job_name,
                "jobs_dir": str(jobs_dir.resolve()),
                "n_attempts": 1,
                "n_concurrent_trials": 1,
                "quiet": True,
                "tasks": [{"path": str(package.resolve())}],
                "agents": [{"name": "oracle"}],
            },
            sort_keys=False,
        ),
        encoding="utf-8",
    )

    started_at = _now()
    log_path = run_root / "harbor-run.log"
    result_path = jobs_dir / job_name / "result.json"
    command = [harbor, "run", "--config", str(config_path), "--yes", "--quiet"]

    try:
        process = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_sec,
        )
        output = (process.stdout or "") + (process.stderr or "")
        log_path.write_text(output, encoding="utf-8")
        finished_at = _now()

        if process.returncode != 0:
            status, reward = "failed", None
            summary = {"completed": 0, "total": 1, "errored": 1}
            detail = f"Harbor exited with code {process.returncode}"
        elif not result_path.is_file():
            status, reward = "failed", None
            summary = {"completed": 0, "total": 1, "errored": 1}
            detail = "Harbor finished without writing result.json"
        else:
            status, reward, summary, detail = _result_summary(result_path)
    except subprocess.TimeoutExpired:
        finished_at = _now()
        log_path.write_text(
            f"Harbor trial timed out after {timeout_sec} seconds\n",
            encoding="utf-8",
        )
        status, reward = "failed", None
        summary = {"completed": 0, "total": 1, "errored": 1}
        detail = "Harbor trial timed out"
    except OSError as exc:
        finished_at = _now()
        log_path.write_text(f"Could not start Harbor: {exc}\n", encoding="utf-8")
        status, reward = "failed", None
        summary = {"completed": 0, "total": 1, "errored": 1}
        detail = f"Could not start Harbor: {exc}"

    record = {
        "task_id": package.name,
        "package_hash": package_hash,
        "harbor_version": version_text,
        "docker_server": docker_info.stdout.strip(),
        "started_at": started_at,
        "finished_at": finished_at,
        "status": status,
        "reward": reward,
        "execution_summary": summary,
        "detail": detail,
        "result_path": str(result_path),
        "command": command,
    }
    (run_root / "trial-summary.json").write_text(
        json.dumps(record, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(record, indent=2, ensure_ascii=False))
    return record


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--run-root", type=Path, required=True)
    parser.add_argument("--expected-hash")
    parser.add_argument("--timeout", type=int, default=2400)
    args = parser.parse_args()

    record = run_trial(
        package=args.package.resolve(),
        run_root=args.run_root.resolve(),
        expected_hash=args.expected_hash,
        timeout_sec=args.timeout,
    )
    return 0 if record["status"] == "passed" else 1


if __name__ == "__main__":
    sys.exit(main())
