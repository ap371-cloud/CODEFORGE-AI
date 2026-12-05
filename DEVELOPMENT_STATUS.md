# Development Status

Last updated: Harbor CI Docker Oracle trial, strict baseline, and docs reconciliation - 2026-12-05

## Current milestone

All 25 discovered candidates are generated tasks, and reference extraction produced 25 oracle patch/test sets. All 25 Harbor v0.25.0 packages have now been regenerated with target-scoped verifier scripts, `package_hash`, and `verification_targets`; all 25 pass lint with 0 findings. Baseline-vs-reference execution now runs feature and negative tests on both trees: 3 tasks executed, 10 reference rows passed, and 7 baseline rows captured. Strict Gate 7 rejects `task_c4dd0cd968` and `task_34e513b402` because changed rows also pass on the baseline. Quality backfill assessed all 25 tasks: 9 strong, 12 weak, 4 rejected.

The real Harbor Oracle trial now has execution evidence. The frozen `task_f67c2bb6c2` package ran on GitHub Actions Docker (`harbor 0.25.0`, Docker server `29.4.2`) and completed 1/1 trial with reward `1.0`; all eight gates pass and the task is `validated`. The full 25-package Harbor Oracle matrix also passed in Docker with reward `1.0` for every package. Local Windows Docker remains unavailable without a reboot, so this is CI evidence, not a local-runtime claim.

The exported 269-row matrix now runs on GitHub Actions. The latest run passed `25/25` tasks and `269/269` reference rows with zero infrastructure errors. The last two failures were test-isolation bugs in `task_bc32a92cd2`: `test_echo_via_pager.py` monkeypatched `click._termui_impl` without importing the submodule, so it only worked when the companion `test_termui.py` module happened to import it first. The verifier-owned test patch now imports `click._termui_impl` explicitly; behavior under test is unchanged, the Harbor package hash was regenerated, and both the isolated matrix and the Docker matrix pass.

## Modules

| Area | State | Notes |
| --- | --- | --- |
| Product context / design brief | Complete | `PRODUCT.md`, pinned direction, surface brief |
| API contracts | Complete | `docs/API_CONTRACTS.md`; repository, discovery, generation, reference, execution, validation, Harbor, and report endpoints documented |
| Frontend pages | Complete | 8 hash-routed views in `frontend/` |
| Frontend verification | Complete | Live-backend run: 8/8 routes, 0 console errors, no overflow at 1440px and 390px |
| Python foundation | Complete | FastAPI app, config, models, logging, state store, CLI |
| Repository manager | Complete | Catalog gate, clone, origin verification, detached baseline pin |
| Repository analyzer | Complete | AST structure, source/test discovery, dependency metadata |
| Feature discovery | Complete | History mining, structural checks, duplicate handling |
| Task generator | Complete | Deterministic requirements and added/modified test criteria from evidence diffs, linked to changed symbols |
| Task quality | Complete | `quality.py` scores real diff symbols, test targets, evidence, diversity, duplicates; non-destructive CLI backfill |
| Reference solution + tests | Implemented, baseline-compared | Extracted patches, context/docstring exclusion, class-qualified targets, bounded local runner, baseline feature/negative run |
| Validation engine | Implemented | Evidence-backed eight-gate snapshot; every applicable feature/negative row must fail on baseline; regression-only plans rejected |
| Harbor v0.25.0 integration | Implemented, CI-verified | 25/25 regenerated with target-scoped verifiers, package hash, and verification targets; 25/25 lint passed. The CI Docker Oracle trial returned reward `1.0`, and the 25-package CI matrix returned reward `1.0` for all 25. Local Docker remains unavailable |
| Reporting | Implemented | Per-task JSON report persistence; exact JSON and flattened CSV export |
| E2E / docs | Complete | Offline fixture E2E in CI, full test suite, live frontend verification, pipeline docs reconciled |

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

## Completed in Phase 7

- `src/codeforge/solutions.py` — splits the evidence diff into production and test patches, validates both in a detached worktree, stages new files before the tree comparison, and enumerates feature/regression/negative test rows.
- `src/codeforge/service.py` — `ReferenceService` persists references and test plans; re-extraction clears stale execution evidence.
- `src/codeforge/app.py` — `GET/POST /api/tasks/{task_id}/reference`; `reference_solutions` capability enabled.
- `src/codeforge/main.py` — `reference <task_id>` and `reference --limit N` commands.
- `frontend/assets/app.js` — task picker, extract/re-extract action, patch preview, and test-plan rendering.
- `docs/REFERENCE_SOLUTIONS.md` — extraction rules, checks, API/CLI, real run, and limits.
- Real run: 25/25 tasks extracted; all five checks passed for every task; 202 feature + 42 regression + 25 negative rows, all `not_run`.
- Tests were not executed during extraction. A task remains `generated`.

## Phase 8–10 implementation

- Local reference-test execution is implemented in `execution.py` and `execution_service.py`; it is disabled by default, uses a disposable worktree, isolates environment variables, and enforces time/log/test budgets. Baseline capture is enabled by default and records feature-test outcomes before applying the solution.
- Real local opt-in execution sample with baseline comparison: `task_f67c2bb6c2` reference 2/2 passed, baseline 1 failure; `task_c4dd0cd968` reference 4/4 passed, baseline 1 failure; `task_34e513b402` reference 4/4 passed, baseline 3/3 passed and is correctly rejected by gate 7.
- Execution results use `passed`, `failed`, `timeout`, `not_run`, `skipped`, and `infrastructure_error`. Budget-exhausted tests remain `not_run` instead of being reported as failures.
- `validation.py` produces the eight-gate evidence snapshot. Gate 7 requires a passed reference run plus baseline evidence showing that feature tests fail on the unfixed tree. Missing evidence stays `not_run`; only a complete pass can mark a task `validated`.
- Saved logs are exposed through `GET /api/tasks/{task_id}/logs/{test_id}?phase=reference|baseline`, restricted to the generated-tasks directory.
- `harbor.py` generates Harbor v0.25.0 task trees, runs version-gated lint when the CLI is available, and requires explicit opt-in plus Docker for execution. A zero CLI exit code alone is not treated as a successful trial.
- Generated verifier configs use `environment_mode = "shared"` with a package-level `shared-verifier` lint ignore. The verifier restores `tests/` from the verifier-owned patch before grading, and Dockerfiles install exact `pytest==9.0.2` plus `less` for pager regressions. A separate verifier would grade a fresh baseline and produce false rewards.
- Hardened extraction excludes context-only/docstring-only test edits, qualifies class targets, distinguishes standalone raises from mixed feature assertions, and records diagnostics.
- Strict Gate 7 requires every applicable feature/negative row to fail on the unfixed baseline; partial and all-pass baselines now fail.
- Harbor verifier scripts run only extracted targets, fail closed on an empty target list, and records bind `package_hash`, `combined_patch_sha256`, and `verification_targets`.
- `quality.py` and `python -m codeforge.main quality` add non-destructive quality/evidence/diversity/duplicate assessment.
- Real package run: 25/25 packages generated under `generated_tasks/<task_id>/harbor_task`; Harbor CLI `0.25.0` lint passed all 25 with 0 findings.
- `docs/HARBOR.md` documents the package layout, shared-verifier decision and test-reset mitigation, pinned pytest, lint evidence, and Docker execution gates.
- `reporting.py` persists per-task JSON reports and supports exact JSON download.
- Frontend controls are wired for task-specific tests, validation, packages, lint, run, and report export.
- The frozen `task_f67c2bb6c2` package executed in GitHub Actions Docker: `execution_status=passed`, reward `1.0`, and the trial summary/logs are persisted in the report. Local Harbor execution remains `not_run`; the other 24 packages have no trial evidence.

## Real repository facts

- Clone: `https://github.com/pallets/click` at `08b803cf32ceb2ae6a772c62d5da42757a897d44` (`Python 3.11 cleanups (#3921)`, 2026-11-16).
- Source packages: `src/click`, plus `examples/complex/*`.
- Test directories: `tests`, `tests/test_exceptions`, `tests/test_types`, `tests/test_utils`.
- Analyzer: 179 files seen, 91 Python modules parsed, 88 non-Python files skipped, 0 syntax errors.
- Production code (excluding tests and `docs/`): 31 modules, 91 classes, 671 function definitions.
- Runtime dependencies: none declared. Dev groups include `pytest`, `ruff`, `mypy`, `pyright`.
- Pytest command detected: `python -m pytest`.

## Known environment constraints

- Windows-only setup; no usable local Docker daemon. The real Harbor trial therefore ran on GitHub Actions Docker; local Harbor execution remains unverified here, even though package generation, static lint, and the CI trial are verified.
- Harbor CLI `0.25.0` is installed separately and works for package lint without Docker.
- Python 3.14.6 installed; Harbor v0.25.0 requires Python >=3.12.
- `pallets/click` requires Python >=3.11, so it can run under the installed interpreter.

## Latest successful verification

- `python -m pytest -q` -> 89 passed, 1 third-party deprecation warning.
- `python -m pytest tests/integration/test_fixture_pipeline.py -q` -> 1 passed; offline build/extract/execute/validate/report, 7 gates passed and Harbor gate `not_run`.
- `python -m compileall -q src tests scripts` and `node --check frontend/assets/app.js` -> passed.
- `python -m codeforge.main quality` -> 25 assessed: 9 strong, 12 weak, 4 rejected.
- `python -m codeforge.main validate` -> `task_f67c2bb6c2` all eight gates passed after the CI trial; `task_c4dd0cd968` and `task_34e513b402` Gate 7 failed and stay failed.
- `python -m codeforge.main harbor-package task_f67c2bb6c2` + `harbor-lint` -> target-scoped package, `package_hash` recorded, lint passed with 0 findings.
- GitHub Actions Tests run `47418068903` -> success; Harbor Oracle run `47418068805` -> success in 1m42s, package hash matched, trial summary `status=passed`, `reward=1.0`, `completed=1`, `errored=0`.
- CI evidence after the shared-verifier fix: Harbor Oracle trial `47536882079` -> success; Harbor Oracle matrix `47536882057` -> success with `25/25` packages at reward `1.0`.
- Full test matrix `47541719733` on commit `a91053e` -> success in 3m50s: `25/25` tasks passed, `269/269` reference rows passed, zero infrastructure errors.
- Harbor Oracle matrix `47541722543` on the same commit -> success with `25/25` packages at reward `1.0`; the regenerated `task_bc32a92cd2` package hash is `d3eff9d93f10…` and its verifier passes in Docker.
- Harbor Oracle trial `47541726518` -> success, reward `1.0`, package hash `7d4be9e6…`.
- Docs/frontend reconciliation commit `a4c4edb` -> Tests run `47419989179` success; docs metadata commit `2a1399e` -> Tests run `47420307374` success. Harbor Oracle is path-filtered and last ran for `464f17d`.
- Live API smoke on port 8767 -> `/api/health` `ok`, 25 tasks, 3 reports, 25 Harbor packages, JSON and CSV downloads 200, root 200; `task_f67c2bb6c2` Gate 7 `passed` and overall report `passed`.
- Live Harbor view in Chromium -> selected `task_f67c2bb6c2`; execution history rendered `passed`, reward `1`, environment `github-actions ubuntu-latest Docker`, run `gh-47418068805`, both timestamps, evidence URL, detail, and saved log paths.
- `python -m codeforge.main sync click` → pinned SHA above, real directory and module counts.
- `python -m codeforge.main discover click --limit 25` → 529 commits scanned, 25 accepted, 1 duplicate; skip breakdown recorded in `docs/DISCOVERY.md`.
- `python -m codeforge.main generate click` → 25 tasks, all `generated`; 15 use the hunk-owner fallback where the diff changes no definition.
- `python -m codeforge.main reference --limit 25` → 25/25 references extracted, five checks passed per task, 269 test rows recorded as `not_run`.
- Harbor package batch → 25/25 regenerated with target-scoped verifiers, `package_hash`, and `verification_targets`; `harbor lint` passed 25/25 with 0 findings. `task_f67c2bb6c2` completed a CI Docker Oracle trial with reward `1.0`; the other 24 `execution_status` values remain `not_run`.
- Live API smoke on `http://127.0.0.1:8765/`: `/api/health`, `/api/meta`, `/api/tasks`, `/api/harbor/packages`, and `/` returned 200; 1 repository, 25 tasks, 25 packages; live `POST /api/harbor/packages/task_34e513b402/lint` returned `passed` with no findings.
- Live API on `http://127.0.0.1:8002/`: `POST /api/repositories` with the click URL returned `analyzed`; unsupported URL returned `400 unsupported_repository`; `POST /api/discovery` returned the same 25 candidates; `POST /api/tasks/generate` returned a task for the selected candidate.
- Live UI on the same server: repository table shows the real SHA, comma-separated source/test directories, `0 detected` dependencies; form submission returned `Repository registered`; Discover rendered live candidates; selecting a candidate and generating moved the task count 3 → 4 with status `Generated 1 task(s)`; 0 console errors.
- Reference UI: task picker loaded generated tasks, extract/re-extract produced a patch preview and test plan, switching tasks reloaded the correct reference, and generation's Open action routed to the solution view; 0 console errors.
- Route and viewport regression: 8/8 routes loaded, no horizontal overflow at 1440px or 390px.

## Next milestone

Run the Oracle trials for the other 24 regenerated packages in a Docker-capable environment. The CI Docker path is proven for `task_f67c2bb6c2` and the 25-package fixture matrix; local Windows Docker is still unavailable without a reboot. Official Track 1 interface compatibility remains unverified.
