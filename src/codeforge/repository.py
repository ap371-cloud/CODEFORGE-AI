from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

from .config import RepositoryCatalog, RepositoryEntry, Settings, load_repository_catalog
from .logging import get_logger

logger = get_logger("codeforge.repository")


class RepositoryError(Exception):
    code = "repository_error"


class InvalidRepositoryUrl(RepositoryError):
    code = "invalid_repository_url"


class UnsupportedRepository(RepositoryError):
    code = "unsupported_repository"


class GitFailed(RepositoryError):
    code = "git_failed"


class RepositoryDirty(RepositoryError):
    code = "repository_dirty"


def run_git(
    args: list[str],
    cwd: Path | None = None,
    timeout: int = 300,
    strip: bool = True,
) -> str:
    command = ["git", *args]
    try:
        result = subprocess.run(
            command,
            cwd=cwd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
            check=False,
        )
    except FileNotFoundError as exc:
        detail = exc.filename or exc.strerror or exc
        raise GitFailed(f"git executable not found on PATH (cwd={cwd}, detail={detail})") from exc
    except subprocess.TimeoutExpired as exc:
        raise GitFailed(f"git timed out after {exc.timeout}s: {' '.join(command)}") from exc

    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip().splitlines()
        message = detail[-1] if detail else f"exit code {result.returncode}"
        raise GitFailed(f"{' '.join(command)} failed: {message}")
    return result.stdout.strip() if strip else result.stdout


@dataclass(frozen=True)
class Checkout:
    entry: RepositoryEntry
    path: Path
    commit: str


def normalize_remote(url: str) -> str:
    """Reduce a GitHub remote to `owner/repo` so https and .git variants compare equal."""
    parsed = urlparse(url.strip())
    if parsed.scheme not in {"https", "http"} or not parsed.hostname:
        raise InvalidRepositoryUrl(f"Not an HTTP repository URL: {url}")
    host = parsed.hostname.lower()
    segments = [part for part in parsed.path.split("/") if part]
    if len(segments) != 2:
        raise InvalidRepositoryUrl(f"Expected a GitHub owner/repository path: {url}")
    owner, repo = segments
    if repo.endswith(".git"):
        repo = repo[: -len(".git")]
    return f"{host}/{owner}/{repo}".lower()


class RepositoryManager:
    def __init__(self, settings: Settings, catalog: RepositoryCatalog | None = None):
        self.settings = settings
        self.catalog = catalog or load_repository_catalog()
        self.root = settings.path("repositories_dir")

    def entry_for_url(self, url: str) -> RepositoryEntry:
        parsed = urlparse(url.strip())
        if parsed.scheme != "https":
            raise InvalidRepositoryUrl("Only HTTPS repository URLs are accepted")
        if parsed.hostname not in self.catalog.allowed_hosts:
            raise InvalidRepositoryUrl(f"Host not allowed: {parsed.hostname}")

        wanted = normalize_remote(url)
        for entry in self.catalog.supported:
            if normalize_remote(entry.url) == wanted:
                return entry
        raise UnsupportedRepository(
            f"{url} is not in the repository catalog. Add it to config/repository.yaml first."
        )

    def entry_for_id(self, repository_id: str) -> RepositoryEntry:
        for entry in self.catalog.supported:
            if entry.id == repository_id:
                return entry
        raise UnsupportedRepository(f"Unknown repository id: {repository_id}")


    def local_path(self, entry: RepositoryEntry) -> Path:
        return self.root / entry.id

    def checkout(self, entry: RepositoryEntry) -> Checkout:
        path = self.local_path(entry)
        if not (path / ".git").exists():
            self._clone(entry, path)

        self._verify_origin(entry, path)

        if entry.baseline_ref:
            self._require_clean(path)
            head = self._git(["rev-parse", "HEAD"], path)
            if head != entry.baseline_ref:
                self._git(["cat-file", "-e", f"{entry.baseline_ref}^{{commit}}"], path)
                self._git(["checkout", "--quiet", "--detach", entry.baseline_ref], path)
                logger.info(
                    "checked out baseline",
                    extra={"context": {"repository": entry.id, "commit": entry.baseline_ref}},
                )

        commit = self._git(["rev-parse", "HEAD"], path)
        return Checkout(entry=entry, path=path, commit=commit)

    def _clone(self, entry: RepositoryEntry, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        staging = path.parent / f".{entry.id}.clone-{os.getpid()}"
        shutil.rmtree(staging, ignore_errors=True)
        try:
            self._git(
                ["clone", "--quiet", "--config", "core.autocrlf=false", entry.url, str(staging)],
                cwd=path.parent,
                timeout=self.settings.execution.timeout_sec * 4,
            )
            os.replace(staging, path)
        finally:
            shutil.rmtree(staging, ignore_errors=True)
        logger.info("cloned repository", extra={"context": {"repository": entry.id, "path": str(path)}})

    def _verify_origin(self, entry: RepositoryEntry, path: Path) -> None:
        actual = self._git(["remote", "get-url", "origin"], path)
        try:
            matches = normalize_remote(actual) == normalize_remote(entry.url)
        except InvalidRepositoryUrl:
            matches = False
        if not matches:
            raise GitFailed(
                f"{path} points at {actual}, expected {entry.url}. Refusing to use it."
            )

    def _require_clean(self, path: Path) -> None:
        changes = self._git(["status", "--porcelain", "--untracked-files=no"], path)
        if changes:
            raise RepositoryDirty(
                f"{path} has uncommitted changes; commit or discard them before pinning a baseline"
            )

    def _git(
        self,
        args: list[str],
        cwd: Path | None = None,
        timeout: int | None = None,
    ) -> str:
        return run_git(args, cwd, timeout or self.settings.execution.timeout_sec)
