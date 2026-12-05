# Changelog

## 2026-12-05

### Added
- Baseline-vs-reference execution: feature tests run on the unfixed baseline before the solution patch, and baseline rows are stored separately from reference rows.
- `execution.capture_baseline` setting and `CODEFORGE_CAPTURE_BASELINE` environment override (enabled by default).
- `GET /api/tasks/{task_id}/logs/{test_id}?phase=reference|baseline`, scoped to `generated_tasks/`.
- Distinct `timeout`, `infrastructure_error`, and `skipped` execution statuses across execution, validation, reporting, and frontend badges.
- Baseline comparison table and saved-log links in the frontend test view.
- JSON `execution_summary` and expanded CSV export with baseline/reference rows, failure reasons, durations, gate evidence, and Harbor details.
- Frozen `task_f67c2bb6c2` Harbor fixture, CI Docker Oracle trial workflow, and trial-summary artifact writer.
- All 25 Harbor packages regenerated with target-scoped verifiers, `package_hash`, and `verification_targets`; 25/25 lint passed with 0 findings.
- Real Harbor `0.25` eval-level `reward_stats` parsing and parser tests.
- Frontend Harbor execution history now renders real reward, environment, run ID, timestamps, evidence URL, detail, and logs.

### Changed
- Gate 7 (`reference_tests`) now requires a passing reference run plus baseline evidence showing that at least one feature test fails before the fix.
- An all-pass baseline is reported as `failed` with an explicit "does not demonstrate the missing behaviour" reason instead of being accepted.
- Budget-exhausted tests are recorded as `not_run`; timeouts and environment failures are no longer collapsed into assertion failures.
- Local executions are serialized with a non-blocking lock; concurrent requests return `409 test_execution_unavailable`.
- Completion audit, final report, and remaining-work plan moved under `docs/`.
- `task_f67c2bb6c2` is now fully validated: CI Docker Oracle trial reward `1.0`, all eight gates passed, report status `passed`.
- Test count updated to 85.

### Fixed
- Pytest no longer collects `TestExecutionService` as a test class.
- Harbor lint and Harbor trial are reported separately; lint-only evidence leaves the Harbor gate `not_run` instead of implying success.

## 2026-12-04

### Added
- Reference extraction: split the evidence diff into production and test patches, materialise them in a detached worktree, and verify the patched files against the evidence commit.
- `solution.patch`, `tests.patch`, and `metadata.json` artifacts per task, with five recorded checks.
- Test plan extraction into feature, regression, and negative rows; every row starts as `not_run`.
- `GET/POST /api/tasks/{task_id}/reference`, `codeforge reference <task_id>`, and `--limit` batch extraction.
- Reference UI: task picker, extract/re-extract action, patch preview, and test-plan display.
- `docs/REFERENCE_SOLUTIONS.md` with the extraction rules, checks, API/CLI contract, and real run facts.
- Opt-in local reference-test execution with isolated environment variables, worktrees, and time/log/test budgets.
- Eight-gate validation snapshot and per-task JSON reporting with exact export.
- Harbor v0.25.0 package generation, version-gated lint, and opt-in Docker execution path.
- Generated and linted all 25 Harbor packages; `harbor lint` passed 25/25 with zero findings.
- `docs/HARBOR.md` with package layout, lint decisions, verified lint evidence, and execution gates.
- README rewritten as the project entry point with architecture, commands, verified evidence, API surface, gates, and limits.

### Changed
- `reference_solutions` capability is now enabled; Harbor execution remains runtime-dependent and disabled by default.
- API contracts now match live responses for meta runtime readiness, reference test plans, eight-gate validation, Harbor packages, and reports.
- Frontend cache token bumped to `v=0.1.4`.
- Test suite now covers reference extraction, execution limits, validation, Harbor packaging, and reporting.
- Harbor tasks now use a separate verifier sandbox and pin `pytest==9.0.2` in the generated image.

### Fixed
- Patch context lines were being stripped by `run_git`; patch-fidelity reads now keep whitespace intact.
- New files created by `git apply` were invisible to the tree check; extraction now stages touched files before comparing.
- POSIX-absolute test paths are rejected on Windows instead of slipping through as root-relative paths.
- Windows cannot set POSIX executable bits, so Harbor script-mode assertions are platform-aware; generated scripts still run in Linux containers.
- `index.html` was re-saved as UTF-8 without a BOM after mixed encoding crept into the status text.
- Harbor lint findings for an unpinned pytest dependency and a shared verifier sandbox were fixed; the meta capability test now follows real runtime readiness instead of a hard-coded snapshot.

## 2026-12-03

### Added
- Product context with pinned engineering-frontend direction.
- Development tracker and initial phase status.
- Eight-page static frontend with explicit `?demo=1` sample mode and API contract document.
- Frontend architecture and verification record.
- FastAPI backend with `/api/meta`, `/api/health`, and state-backed read endpoints.
- Typed YAML settings with environment overrides, and a validated repository catalog.
- Atomic JSON state store with corruption errors surfaced as structured API errors.
- Structured JSON logging.
- Domain models for repositories, candidates, tasks, validation steps, Harbor packages, and reports.
- `codeforge` CLI with `serve` and `init-state`.
- Repository manager: catalog/HTTPS gate, atomic clone, origin verification, dirty-tree guard, detached baseline checkout.
- Repository analyzer: bounded file walk, AST parsing, source/test discovery, import classification, dependency and script metadata.
- `POST /api/repositories` performs clone, pin, and analysis; `repository_analysis` capability is enabled.
- `codeforge sync <repository-id>` CLI command.
- `docs/REPOSITORY_ANALYSIS.md` with acquisition and analysis rules.
- 21 unit tests covering config, logging, state, and API behaviour.
- 13 unit tests covering repository safety and analyzer behaviour.
- History-grounded discovery: `discover_candidates()` mines the pinned baseline, applies structural gates, scores difficulty/category, and collapses duplicates.
- `POST /api/discovery` and `codeforge discover <repository-id> --limit N`; `discovery` capability enabled.
- Discovery UI action with live candidate table, evidence commits, check results, and skip breakdown.
- `docs/DISCOVERY.md` documenting filters, scoring, the real 529-commit run, and structural-only verification limits.
- 3 unit tests covering history parsing, structural rejection, and duplicate ordering (37 total).
- Deterministic task generation from evidence diffs: symbol-level requirements, named test acceptance criteria, constraints, instruction, and technical context.
- `POST /api/tasks/generate` and `codeforge generate <repository-id> --candidate ID... --limit N`; `task_generation` capability enabled.
- Generation UI lists stored tasks, previews real requirements/criteria/instruction, and reports generated counts from the live endpoint.
- `docs/GENERATION.md` with derivation rules, API/CLI contract, and the real 25-candidate run.
- 5 unit tests covering diff-derived requirements, test criteria, evidence-SHA containment, determinism, and API generation wiring (42 total).

### Changed
- Raised dim text contrast and minimum small-type size after Impeccable detector findings.
- Added inline SVG favicon to remove a console 404.
- Unimplemented write endpoints now return explicit `501 not_implemented` instead of pretending success.
- Repository form gates on the real `repository_analysis` capability instead of the umbrella `pipeline` flag.
- `config/repository.yaml` pins `pallets/click` at `08b803cf32ceb2ae6a772c62d5da42757a897d44`.
- Bumped the frontend cache-bust token to `v=0.1.2` for the discovery UI changes.
- Bumped the frontend cache-bust token to `v=0.1.3` for the generation UI changes.
- Generation is gated on `task_generation` instead of the umbrella `pipeline` flag.
- Task records now retain evidence commit, test files, category, difficulty, and generation time.
- Duplicate discovery commits with equal timestamps now prefer the older log entry deterministically.

### Fixed
- Demo banner stayed visible because `[hidden]` lost to a more specific display rule.
- Validation empty state crashed on a missing `items` array.
- Repository table rendered source/test directories as literal `<br>` text.
