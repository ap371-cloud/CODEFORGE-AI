from pathlib import Path

import pytest

from codeforge.config import (
    AppSettings,
    ExecutionSettings,
    HarborSettings,
    LoggingSettings,
    RepositoryCatalog,
    RepositoryEntry,
    Settings,
)
from codeforge.repository import (
    GitFailed,
    InvalidRepositoryUrl,
    RepositoryDirty,
    RepositoryManager,
    UnsupportedRepository,
    normalize_remote,
)


def make_settings(tmp_path: Path) -> Settings:
    return Settings(
        app=AppSettings(name="test", version="0.0.0", repositories_dir="repos"),
        harbor=HarborSettings(version="0.25.0"),
        execution=ExecutionSettings(timeout_sec=30),
        logging=LoggingSettings(),
        project_root=tmp_path,
    )


def make_catalog(url: str, baseline_ref: str | None = None) -> RepositoryCatalog:
    return RepositoryCatalog(
        allowed_hosts=["github.com"],
        supported=[
            RepositoryEntry(id="demo", url=url, name="example/demo", language="python", baseline_ref=baseline_ref)
        ],
    )


def run_git(path: Path, *args: str) -> str:
    import subprocess

    result = subprocess.run(["git", *args], cwd=path, capture_output=True, text=True, check=True)
    return result.stdout.strip()


def init_repo(path: Path, url: str) -> str:
    path.mkdir(parents=True)
    run_git(path, "init", "--quiet")
    run_git(path, "config", "user.email", "test@example.invalid")
    run_git(path, "config", "user.name", "Test")
    (path / "module.py").write_text("VALUE = 1\n", encoding="utf-8")
    run_git(path, "add", ".")
    run_git(path, "commit", "--quiet", "-m", "baseline")
    run_git(path, "remote", "add", "origin", url)
    return run_git(path, "rev-parse", "HEAD")


def test_normalize_remote_accepts_equivalent_forms() -> None:
    assert normalize_remote("https://github.com/Pallets/Click") == "github.com/pallets/click"
    assert normalize_remote("https://github.com/pallets/click.git") == "github.com/pallets/click"
    assert normalize_remote("https://github.com/pallets/click/") == "github.com/pallets/click"


@pytest.mark.parametrize(
    "url",
    [
        "git@github.com:pallets/click.git",
        "https://github.com/pallets",
        "https://github.com/pallets/click/tree/main",
    ],
)
def test_normalize_remote_rejects_unexpected_shapes(url: str) -> None:
    with pytest.raises(InvalidRepositoryUrl):
        normalize_remote(url)


def test_entry_lookup_enforces_catalog(tmp_path: Path) -> None:
    url = "https://github.com/pallets/click"
    manager = RepositoryManager(make_settings(tmp_path), make_catalog(url))

    assert manager.entry_for_url(url + ".git").id == "demo"
    with pytest.raises(InvalidRepositoryUrl, match="HTTPS"):
        manager.entry_for_url("http://github.com/pallets/click")
    with pytest.raises(InvalidRepositoryUrl, match="Host not allowed"):
        manager.entry_for_url("https://gitlab.com/pallets/click")
    with pytest.raises(UnsupportedRepository):
        manager.entry_for_url("https://github.com/other/project")
    with pytest.raises(UnsupportedRepository):
        manager.entry_for_id("missing")


def test_checkout_pins_configured_baseline(tmp_path: Path) -> None:
    url = "https://github.com/example/demo"
    repo = tmp_path / "repos" / "demo"
    baseline = init_repo(repo, url)
    (repo / "later.py").write_text("VALUE = 2\n", encoding="utf-8")
    run_git(repo, "add", ".")
    run_git(repo, "commit", "--quiet", "-m", "later")

    manager = RepositoryManager(make_settings(tmp_path), make_catalog(url, baseline_ref=baseline))
    checkout = manager.checkout(manager.entry_for_id("demo"))

    assert checkout.commit == baseline
    assert not (repo / "later.py").exists()
    assert run_git(repo, "rev-parse", "--abbrev-ref", "HEAD") == "HEAD"


def test_checkout_refuses_dirty_worktree(tmp_path: Path) -> None:
    url = "https://github.com/example/demo"
    repo = tmp_path / "repos" / "demo"
    baseline = init_repo(repo, url)
    (repo / "module.py").write_text("VALUE = 99\n", encoding="utf-8")

    manager = RepositoryManager(make_settings(tmp_path), make_catalog(url, baseline_ref=baseline))
    with pytest.raises(RepositoryDirty):
        manager.checkout(manager.entry_for_id("demo"))


def test_checkout_rejects_foreign_origin(tmp_path: Path) -> None:
    repo = tmp_path / "repos" / "demo"
    init_repo(repo, "https://github.com/someone/else")
    manager = RepositoryManager(
        make_settings(tmp_path),
        make_catalog("https://github.com/example/demo"),
    )
    with pytest.raises(GitFailed, match="points at"):
        manager.checkout(manager.entry_for_id("demo"))
