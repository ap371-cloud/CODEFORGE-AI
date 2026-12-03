from __future__ import annotations

import ast
import os
import re
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from .config import Settings

SKIP_DIRS = {
    ".git", ".hg", ".svn", ".tox", ".nox", ".venv", "venv", "env",
    "node_modules", "__pycache__", ".mypy_cache", ".pytest_cache", ".ruff_cache",
    "build", "dist", ".eggs", "htmlcov", ".idea", ".vscode",
}

_REQUIREMENT_NAME = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)")


@dataclass
class ModuleScan:
    path: str
    classes: int = 0
    functions: int = 0
    imports: int = 0
    lines: int = 0
    is_test: bool = False


@dataclass
class RepositoryAnalysis:
    source_dirs: list[str] = field(default_factory=list)
    test_dirs: list[str] = field(default_factory=list)
    dependencies: list[str] = field(default_factory=list)
    dependency_groups: dict[str, list[str]] = field(default_factory=dict)
    entry_points: list[str] = field(default_factory=list)
    modules: list[ModuleScan] = field(default_factory=list)
    third_party_imports: list[str] = field(default_factory=list)
    syntax_errors: list[dict] = field(default_factory=list)
    metadata_errors: list[str] = field(default_factory=list)
    test_command: str | None = None
    files_seen: int = 0
    files_parsed: int = 0
    files_skipped: int = 0
    truncated: bool = False

    @property
    def class_count(self) -> int:
        return sum(module.classes for module in self.modules)

    @property
    def function_count(self) -> int:
        return sum(module.functions for module in self.modules)

    @property
    def source_modules(self) -> list[ModuleScan]:
        return [module for module in self.modules if not module.is_test and not module.path.startswith("docs/")]

    def summary(self) -> dict:
        source = self.source_modules
        return {
            "module_count": len(self.modules),
            "class_count": self.class_count,
            "function_count": self.function_count,
            "source_module_count": len(source),
            "source_class_count": sum(module.classes for module in source),
            "source_function_count": sum(module.functions for module in source),
            "primary_source_dir": _primary_dir(source),
            "files_seen": self.files_seen,
            "files_parsed": self.files_parsed,
            "files_skipped": self.files_skipped,
            "truncated": self.truncated,
            "third_party_imports": self.third_party_imports,
            "dependency_groups": self.dependency_groups,
            "entry_points": self.entry_points,
            "test_command": self.test_command,
            "syntax_errors": self.syntax_errors[:20],
            "metadata_errors": self.metadata_errors,
        }


def _primary_dir(modules: list[ModuleScan]) -> str | None:
    counts: dict[str, int] = {}
    for module in modules:
        parent = module.path.rsplit("/", 1)[0] if "/" in module.path else "."
        counts[parent] = counts.get(parent, 0) + 1
    if not counts:
        return None
    return max(counts, key=lambda key: (counts[key], key))


def analyze_repository(path: Path, settings: Settings) -> RepositoryAnalysis:
    analysis = RepositoryAnalysis()
    max_files = settings.execution.max_files_per_repository
    max_bytes = settings.execution.max_file_size_bytes

    relative_files, analysis.truncated = _walk(path, max_files)
    analysis.files_seen = len(relative_files)

    test_dirs = sorted({rel.parent.as_posix() for rel in relative_files if _is_test_file(rel)})
    analysis.test_dirs = ["." if item == "" else item for item in test_dirs]

    package_names = {
        rel.parent.name
        for rel in relative_files
        if rel.name == "__init__.py" and len(rel.parts) > 1
    }
    internal_names = package_names | {rel.stem for rel in relative_files if _is_test_file(rel)}
    analysis.source_dirs = sorted(
        {
            rel.parent.as_posix()
            for rel in relative_files
            if rel.name == "__init__.py" and not _under_any(rel, test_dirs)
        }
    )

    for rel in relative_files:
        if rel.suffix != ".py":
            analysis.files_skipped += 1
            continue
        absolute = path / rel
        try:
            if absolute.stat().st_size > max_bytes:
                analysis.files_skipped += 1
                analysis.metadata_errors.append(f"{rel.as_posix()}: larger than {max_bytes} bytes")
                continue
            source = absolute.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            analysis.files_skipped += 1
            analysis.metadata_errors.append(f"{rel.as_posix()}: {exc}")
            continue

        try:
            tree = ast.parse(source, filename=str(rel))
        except SyntaxError as exc:
            analysis.files_skipped += 1
            analysis.syntax_errors.append(
                {"path": rel.as_posix(), "line": exc.lineno, "message": exc.msg}
            )
            continue

        analysis.files_parsed += 1
        in_tests = _is_test_file(rel) or _under_any(rel, test_dirs)
        analysis.modules.append(
            ModuleScan(
                path=rel.as_posix(),
                classes=sum(isinstance(node, ast.ClassDef) for node in ast.walk(tree)),
                functions=sum(
                    isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) for node in ast.walk(tree)
                ),
                imports=sum(isinstance(node, (ast.Import, ast.ImportFrom)) for node in ast.walk(tree)),
                lines=len(source.splitlines()),
                is_test=in_tests,
            )
        )
        if not in_tests and rel.parts[0] != "docs":
            _collect_imports(tree, internal_names, analysis)

    _read_metadata(path, analysis)
    return analysis


def _walk(root: Path, max_files: int) -> tuple[list[Path], bool]:
    found: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(name for name in dirnames if name not in SKIP_DIRS)
        for name in sorted(filenames):
            if len(found) >= max_files:
                return found, True
            found.append((Path(dirpath) / name).relative_to(root))
    return found, False


def _is_test_file(rel: Path) -> bool:
    return rel.name == "conftest.py" or (rel.name.startswith("test_") and rel.suffix == ".py")


def _under_any(rel: Path, dirs: list[str]) -> bool:
    parent = rel.parent.as_posix()
    return any(parent == item or parent.startswith(f"{item}/") for item in dirs if item != ".")


def _collect_imports(tree: ast.AST, package_names: set[str], analysis: RepositoryAnalysis) -> None:
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                _classify(alias.name, package_names, analysis)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                continue
            if node.module:
                _classify(node.module, package_names, analysis)


def _classify(module: str, package_names: set[str], analysis: RepositoryAnalysis) -> None:
    top = module.split(".", 1)[0]
    if top in package_names or top in sys.stdlib_module_names:
        return
    if top not in analysis.third_party_imports:
        analysis.third_party_imports.append(top)


def _read_metadata(root: Path, analysis: RepositoryAnalysis) -> None:
    pyproject = root / "pyproject.toml"
    if pyproject.exists():
        try:
            data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError) as exc:
            analysis.metadata_errors.append(f"pyproject.toml: {exc}")
            data = {}
        project = data.get("project", {})
        analysis.dependencies = _names(project.get("dependencies", []))
        groups = {
            **{f"optional:{key}": value for key, value in project.get("optional-dependencies", {}).items()},
            **data.get("dependency-groups", {}),
        }
        analysis.dependency_groups = {key: _names(value) for key, value in groups.items() if value}
        scripts = {**project.get("scripts", {}), **project.get("gui-scripts", {})}
        analysis.entry_points = [f"{name} = {target}" for name, target in sorted(scripts.items())]
        pytest_options = data.get("tool", {}).get("pytest", {}).get("ini_options", {})
        if pytest_options:
            analysis.test_command = "python -m pytest"

    setup_cfg = root / "setup.cfg"
    if setup_cfg.exists() and not analysis.dependencies:
        try:
            import configparser

            parser = configparser.ConfigParser()
            parser.read(setup_cfg, encoding="utf-8")
            raw = parser.get("options", "install_requires", fallback="")
            analysis.dependencies = _names(raw.splitlines())
        except (OSError, configparser.Error) as exc:
            analysis.metadata_errors.append(f"setup.cfg: {exc}")

    for requirements in sorted(root.glob("requirements*.txt")):
        try:
            lines = requirements.read_text(encoding="utf-8").splitlines()
        except OSError as exc:
            analysis.metadata_errors.append(f"{requirements.name}: {exc}")
            continue
        names = _names(lines)
        analysis.dependency_groups[requirements.stem] = names
        if requirements.name == "requirements.txt":
            analysis.dependencies = _merge(analysis.dependencies, names)

    if analysis.test_command is None and (root / "tests").is_dir():
        analysis.test_command = "python -m pytest"


def _names(entries) -> list[str]:
    if isinstance(entries, str):
        entries = entries.splitlines()
    names: list[str] = []
    for entry in entries:
        line = entry.strip()
        if not line or line.startswith(("#", "-", "git+", "http://", "https://")):
            continue
        match = _REQUIREMENT_NAME.match(line)
        if match:
            names.append(match.group(1))
    return _merge([], names)


def _merge(existing: list[str], incoming: list[str]) -> list[str]:
    return sorted({*existing, *incoming}, key=str.lower)
