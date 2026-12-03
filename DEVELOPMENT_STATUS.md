# Development Status

Last updated: Phase 5 complete — 2026-12-03

## Current milestone

History-grounded discovery produces 25 structurally verified candidates from 529 real commits. Task generation is next.

## Modules

| Area | State | Notes |
| --- | --- | --- |
| Product context / design brief | Complete | `PRODUCT.md`, pinned direction, surface brief |
| API contracts | Complete | `docs/API_CONTRACTS.md`; repository and discovery endpoints implemented |
| Frontend pages | Complete | 8 hash-routed views in `frontend/` |
| Frontend verification | Complete | Live-backend run: 8/8 routes, 0 console errors, no overflow at 1440px and 390px |
| Python foundation | Complete | FastAPI app, config, models, logging, state store, CLI |
| Repository manager | Complete | Catalog gate, clone, origin verification, detached baseline pin |
| Repository analyzer | Complete | AST structure, source/test discovery, dependency metadata |
| Feature discovery | Complete | History mining, structural checks, duplicate handling |
| Task generator | Pending | Deterministic structured tasks |
| Reference solution + tests | Pending | Isolated worktrees, real execution |
| Validation engine | Pending | 8-step validation sequence |
| Harbor v0.25.0 integration | Pending | CLI pin + lint; execution blocked by missing Docker/WSL |
| Reporting | Pending | Machine-readable JSON reports |
| E2E / docs | Pending | Final gate |

## Completed in Phase 1/2

- `PRODUCT.md`, `DEVELOPMENT_STATUS.md`, `CHANGELOG.md`, `.gitignore`
- `docs/API_CONTRACTS.md`, `docs/FRONTEND_ARCHITECTURE.md`
- `frontend/index.html`, `frontend/assets/styles.css`, `frontend/assets/app.js`
- Direction contract written via Impeccable surface brief
- Review captures: `.impeccable/review/desktop.png`, `.impeccable/review/mobile.png`

## Completed in Phase 3

- `src/codeforge/config.py` — typed settings, YAML load, environment overrides, repository catalog validation.
- `src/codeforge/logging.py` — JSON structured logging to file and stderr.
- `src/codeforge/models.py` — repository, candidate, task, validation, Harbor, report models.
- `src/codeforge/state.py` — atomic JSON state store with corruption detection.
- `src/codeforge/app.py` — FastAPI app; real reads for state-backed endpoints; unimplemented writes return explicit `501 not_implemented`.
- `src/codeforge/main.py` — `serve` and `init-state` CLI commands.
- `config/settings.yaml`, `config/repository.yaml`.
- `tests/unit/` — 21 tests across config, logging, state, and API.

## Completed in Phase 4

- `src/codeforge/repository.py` — HTTPS/host/catalog gate, atomic clone, origin check, dirty-tree guard, detached baseline checkout.
- `src/codeforge/analysis.py` — bounded walk, AST parse, source/test/package discovery, import classification, dependency and script metadata.
- `src/codeforge/service.py` — registration orchestration, failure recording, state upsert.
- `src/codeforge/app.py` — `POST /api/repositories` now performs the real flow; `repository_analysis` capability enabled.
- `src/codeforge/main.py` — `sync <repository-id>` command.
- `config/repository.yaml` — baseline pinned to `08b803cf32ceb2ae6a772c62d5da42757a897d44`.
- `docs/REPOSITORY_ANALYSIS.md` — acquisition and analysis rules.
- `frontend/assets/app.js` — repository form gates on `repository_analysis`; directory cells join with commas instead of escaped `<br>`.
- New tests for URL normalization, catalog enforcement, checkout pinning, dirty/foreign checkouts, analysis structure, syntax errors, and file limits.

## Completed in Phase 5

- `src/codeforge/discovery.py` — history mining over the pinned baseline, structural gates, evidence capture, difficulty/category scoring, duplicate collapsing.
- `src/codeforge/service.py` — `DiscoveryService` runs against an analyzed repository and persists candidates into state.
- `src/codeforge/app.py` — `POST /api/discovery`; `discovery` capability enabled; injected dispatcher for tests.
- `src/codeforge/main.py` — `discover <repository-id> --limit N` command.
- `src/codeforge/models.py` — candidate evidence fields, check results, base/evidence commits.
- `frontend/assets/app.js` — Discover action calls the live endpoint; candidate detail renders evidence, checks, and base commit.
- `docs/DISCOVERY.md` — filters, scoring, stats, and limits.
- Real run: 529 commits scanned, 25 accepted, 1 duplicate collapsed; skips: 309 no source, 89 no test, 16 too large/deletion-only, 12 excluded subjects, 3 too small.
- New tests for history parsing, structural rejection, dedupe ordering, and capability wiring.

## Real repository facts

- Clone: `https://github.com/pallets/click` at `08b803cf32ceb2ae6a772c62d5da42757a897d44` (`Python 3.11 cleanups (#3921)`, 2026-11-16).
- Source packages: `src/click`, plus `examples/complex/*`.
- Test directories: `tests`, `tests/test_exceptions`, `tests/test_types`, `tests/test_utils`.
- Analyzer: 179 files seen, 91 Python modules parsed, 88 non-Python files skipped, 0 syntax errors.
- Production code (excluding tests and `docs/`): 31 modules, 91 classes, 671 function definitions.
- Runtime dependencies: none declared. Dev groups include `pytest`, `ruff`, `mypy`, `pyright`.
- Pytest command detected: `python -m pytest`.

## Known environment constraints

- Docker CLI absent; WSL not installed. Harbor trial execution cannot be verified here yet.
- Python 3.14.6 installed; Harbor v0.25.0 requires Python >=3.12.
- `pallets/click` requires Python >=3.11, so it can run under the installed interpreter.

## Latest successful verification

- `python -m pytest -q` → 37 passed, 1 third-party deprecation warning.
- `python -m codeforge.main sync click` → pinned SHA above, real directory and module counts.
- `python -m codeforge.main discover click --limit 25` → 529 commits scanned, 25 accepted, 1 duplicate; skip breakdown recorded in `docs/DISCOVERY.md`.
- Live API on `http://127.0.0.1:8002/`: `POST /api/repositories` with the click URL returned `analyzed`; unsupported URL returned `400 unsupported_repository`; `POST /api/discovery` returned the same 25 candidates.
- Live UI on the same server: repository table shows the real SHA, comma-separated source/test directories, `0 detected` dependencies; form submission returned `Repository registered`; Discover rendered live candidates; 0 console errors.
- Route and viewport regression: 8/8 routes loaded, no horizontal overflow at 1440px or 390px.

## Next milestone

Phase 6: deterministic task generation. Turn selected discovery candidates into structured tasks — instruction text, requirement list, acceptance criteria, test hints — grounded in the evidence commit and its parent baseline. No reference solution or validation claim until the isolated-worktree extraction and execution stages exist.
