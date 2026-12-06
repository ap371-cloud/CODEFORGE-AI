from __future__ import annotations

import shutil
import time
from pathlib import Path

from .config import Settings
from .logging import get_logger
from .repository import run_git

logger = get_logger("codeforge.maintenance")


def _age_seconds(path: Path) -> float:
    try:
        return time.time() - path.stat().st_mtime
    except OSError:
        return 0.0


def cleanup_stale_artifacts(settings: Settings) -> dict[str, int]:
    """Remove leftovers from a previous process that died mid-run.

    Execution locks only exist inside one process, so at startup nothing can be
    using these paths. The age guard still protects a second server process
    started against the same workspace while a run is in flight.
    """
    min_age = max(settings.execution.max_total_duration_sec * 2, 3600)
    removed_worktrees = 0
    worktrees_root = settings.path("data_dir") / "worktrees"
    if worktrees_root.is_dir():
        for child in worktrees_root.iterdir():
            if _age_seconds(child) < min_age:
                continue
            try:
                if child.is_dir():
                    shutil.rmtree(child, ignore_errors=True)
                else:
                    child.unlink(missing_ok=True)
                removed_worktrees += 1
            except OSError as exc:
                logger.warning("could not remove stale worktree", extra={"context": {"path": str(child), "error": str(exc)}})

    repositories_root = settings.path("repositories_dir")
    pruned = 0
    if repositories_root.is_dir():
        for repo in repositories_root.iterdir():
            if not (repo / ".git").exists():
                continue
            try:
                run_git(["worktree", "prune"], cwd=repo, timeout=60)
                pruned += 1
            except Exception as exc:  # git failure here must not stop startup
                logger.warning("git worktree prune failed", extra={"context": {"path": str(repo), "error": str(exc)}})

    removed_temp = 0
    reports_root = settings.path("reports_dir")
    if reports_root.is_dir():
        for temp in reports_root.rglob("*.tmp"):
            if _age_seconds(temp) > 86_400:
                try:
                    temp.unlink()
                    removed_temp += 1
                except OSError:
                    pass

    summary = {
        "worktrees": removed_worktrees,
        "repositories_pruned": pruned,
        "temp_files": removed_temp,
    }
    if any(summary.values()):
        logger.info("startup cleanup", extra={"context": summary})
    return summary
