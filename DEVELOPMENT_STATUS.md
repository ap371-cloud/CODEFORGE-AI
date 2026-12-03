# Development Status

Last updated: Phase 6 complete — 2026-12-03

## Current milestone

All 25 discovered candidates are now generated tasks grounded in their evidence diffs. Reference-solution extraction and independent tests are next.

## Modules

| Area | State | Notes |
| --- | --- | --- |
| Product context / design brief | Complete | `PRODUCT.md`, pinned direction, surface brief |
| API contracts | Complete | `docs/API_CONTRACTS.md`; repository, discovery, generation endpoints implemented |
| Frontend pages | Complete | 8 hash-routed views in `frontend/` |
| Frontend verification | Complete | Live-backend run: 8/8 routes, 0 console errors, no overflow at 1440px and 390px |
| Python foundation | Complete | FastAPI app, config, models, logging, state store, CLI |
| Repository manager | Complete | Catalog gate, clone, origin verification, detached baseline pin |
| Repository analyzer | Complete | AST structure, source/test discovery, dependency metadata |
| Feature discovery | Complete | History mining, structural checks, duplicate handling |
| Task generator | Complete | Deterministic requirements and acceptance criteria from evidence diffs |
| Reference solution + tests | Implemented | Extracted patches, bounded local runner behind explicit opt-in; Harbor reference trial runs in Docker when enabled |
| Validation engine | Implemented | Evidence-backed eight-gate snapshot; extracted-but-unrun test records remain not_run |
| Harbor v0.25.0 integration | Implemented, runtime-dependent | Package generation, version-gated lint, opt-in Docker reference run; this environment still needs Harbor/Docker to produce a real trial result |
| Reporting | Implemented | Per-task JSON report persistence and exact JSON export from the frontend |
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

## Completed in Phase 6

- `src/codeforge/generation.py` — deterministic task construction from the evidence diff: symbol-level requirements, named test acceptance criteria, constraints, instruction, technical context.
- `src/codeforge/service.py` — `TaskGenerationService` selects candidates, verifies the pinned checkout, builds tasks, and replaces stale task/validation/test records per candidate.
- `src/codeforge/app.py` — `POST /api/tasks/generate`; `task_generation` capability enabled; explicit `400/404/409/502` errors.
- `src/codeforge/main.py` — `generate <repository-id> --candidate ID... --limit N` command.
- `src/codeforge/models.py` — task provenance (`evidence_commit`), `test_files`, category/difficulty, `generated_at`.
- `frontend/assets/app.js` — generation gates on `task_generation`, lists stored tasks, previews real requirements/criteria/instruction, and reports generated counts.
- `docs/GENERATION.md` — derivation rules, API/CLI contract, real run facts, limits.
- Real run: 25 candidates → 25 tasks, all `generated`; 23 tasks carry at least one named test in acceptance criteria; no instruction contains the evidence SHA.
- New tests for diff-derived requirements, named test criteria, evidence-SHA containment, determinism, and API generation wiring.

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

- `python -m pytest -q` → 42 passed, 1 third-party deprecation warning.
- `python -m codeforge.main sync click` → pinned SHA above, real directory and module counts.
- `python -m codeforge.main discover click --limit 25` → 529 commits scanned, 25 accepted, 1 duplicate; skip breakdown recorded in `docs/DISCOVERY.md`.
- `python -m codeforge.main generate click` → 25 tasks, all `generated`; 15 use the hunk-owner fallback where the diff changes no definition.
- Live API on `http://127.0.0.1:8002/`: `POST /api/repositories` with the click URL returned `analyzed`; unsupported URL returned `400 unsupported_repository`; `POST /api/discovery` returned the same 25 candidates; `POST /api/tasks/generate` returned a task for the selected candidate.
- Live UI on the same server: repository table shows the real SHA, comma-separated source/test directories, `0 detected` dependencies; form submission returned `Repository registered`; Discover rendered live candidates; selecting a candidate and generating moved the task count 3 → 4 with status `Generated 1 task(s)`; 0 console errors.
- Route and viewport regression: 8/8 routes loaded, no horizontal overflow at 1440px or 390px.

## Next milestone

Phase 7: reference solution and independent test extraction. Use an isolated worktree to materialise the evidence diff, split feature/regression/negative tests without copying the patch into the instruction, and record real execution evidence. Harbor packaging stays after validation exists.


## Phase 7/8 implementation update

- Harbor packages are generated per task with the pinned baseline, repository URL, solution patch, evidence test patch, Docker environment, Oracle solve script, and a reward-file verifier.
- Harbor lint is invoked only after checking the installed CLI version against the configured pin.
- Harbor reference execution uses Harbor's local job runner with the Oracle agent and a Docker environment. It remains opt-in and records reward/result evidence; no successful status is inferred from a zero CLI exit code alone.
- Validation treats extracted test rows as not_run until they have actual execution outcomes.
- Frontend controls are wired to task-specific test, validation, package, lint, and run endpoints; report exports are selected per task.
- Local execution no longer inherits arbitrary environment variables from the host and rejects Windows drive-qualified test paths.
