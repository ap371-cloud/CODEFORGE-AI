# Repository acquisition and analysis

Phase 4 turns a catalog entry into a verified checkout plus a static analysis record. It is intentionally narrower than the eventual pipeline: no task discovery, no generated code.

## Catalog gate

`config/repository.yaml` is the only source of repositories. `POST /api/repositories` accepts a URL only when:

1. the scheme is HTTPS;
2. the host is listed in `allowed_hosts`;
3. `owner/repository` matches a catalog entry, ignoring case, trailing slash, and `.git`.

Anything else fails before `git` runs. Expanding the catalog is an explicit edit, not a side effect of a user request.

## Checkout rules

`RepositoryManager` (`src/codeforge/repository.py`):

- clones into `repositories/<id>` using a staging directory and an atomic rename, with `core.autocrlf=false`;
- verifies `origin` against the catalog URL and refuses a checkout with a different remote;
- refuses to move a checkout with tracked changes (`repository_dirty`);
- checks out the pinned `baseline_ref` as a detached HEAD;
- returns the commit from `git rev-parse HEAD`, which is the only value written to `baseline_commit`.

`pallets/click` is pinned at `08b803cf32ceb2ae6a772c62d5da42757a897d44`, cloned on 2026-12-03.

## Analysis rules

`analyze_repository` (`src/codeforge/analysis.py`) is read-only and deterministic:

- skips VCS, virtualenv, cache, build, and editor directories;
- caps the number of files walked and the size of each parsed file (both configurable);
- parses Python with `ast`, recording syntax errors instead of aborting the run;
- derives package directories from `__init__.py` locations;
- finds test directories from `test_*.py` and `conftest.py` files;
- separates imports into internal, standard library, and third-party;
- reads runtime dependencies from `pyproject.toml`, `setup.cfg`, and root `requirements*.txt`;
- records optional/dev dependency groups, declared scripts, and the pytest command;
- reports `files_seen`, `files_parsed`, `files_skipped`, and truncation explicitly.

`source_module_count`, `source_class_count`, and `source_function_count` exclude test files and `docs/`, so the numbers describe production code. Raw totals include tests and examples. `primary_source_dir` is the directory holding the most production modules; for click that is `src/click`.

## Reproduce

```powershell
$env:PYTHONPATH='src'
python -m codeforge.main sync click
```

The same path runs behind `POST /api/repositories`. A failed analysis writes `analysis_status: "failed"` with `failure_reason` instead of a partial success record.
