# CodeForge AI

**Automated coding-task generation and validation from real repository history.**

Team Ethics · Innodata AI Hackathon · Track 01

CodeForge AI takes a pinned open-source repository and turns verifiable commits into coding tasks. Every task ships with requirements, acceptance criteria, a reference solution, a behaviour test plan, provenance, and a Harbor task package. Nothing is marked as passed until the corresponding check actually ran.

## Verified run

The current workspace pipeline state is a real run against [`pallets/click`](https://github.com/pallets/click) at commit `08b803cf32ceb2ae6a772c62d5da42757a897d44`.

| Stage | Verified result |
| --- | --- |
| History scan | 529 commits scanned, 25 candidates accepted, 1 duplicate collapsed |
| Task generation | 25/25 deterministic tasks, all `generated`; current generator links added/modified tests and baseline criterion |
| Task quality | 25 assessed: 9 strong, 12 weak, 4 rejected with explicit reasons |
| Reference extraction | 25/25 references, five checks passed per task |
| Test plan | 269 rows: 202 feature, 42 regression, 25 negative (stored before extraction hardening) |
| Local test execution | 10/269 reference rows passed on 3 tasks; 7 baseline rows captured (2 failed, 5 passed) |
| Harbor packages | 25/25 original generated, 25/25 original lint passed; one target-scoped package regenerated and linted again, 0 findings |
| Automated tests | 85 passed, including an offline fixture E2E |
| Harbor trial execution | Verified on GitHub Actions Docker: `task_f67c2bb6c2` completed 1/1 Oracle trial with reward `1.0` |
| Fully validated tasks | 1/25 (`task_f67c2bb6c2`, all eight gates passed) |

The distinction matters: the local Windows Docker daemon still cannot start without a reboot, so the real trial ran on the Docker-capable CI runner. Its reward, verifier logs, command, timestamps, and GitHub Actions run URL are persisted in state and the task report. Local Harbor execution remains `not_run` until Docker is usable here.

## Pipeline

```text
pinned repository checkout
        │
        ├── repository analysis ──> AST map, source/test dirs, dependencies
        ├── feature discovery ────> history-mined candidates with evidence
        ├── task generation ──────> requirements, criteria, constraints, instruction
        ├── reference extraction ─> solution.patch + tests.patch + test plan
        ├── local runner ─────────> opt-in disposable worktree, budgeted pytest
        ├── eight-gate validation > evidence snapshot; missing evidence stays not_run
        └── Harbor packaging ─────> task tree + lint + optional Docker trial
                                      │
                                      └── FastAPI API + static frontend + JSON reports
```

No LLM API is required. Task wording and acceptance criteria are derived deterministically from the evidence diff, so the same commit produces the same task.

## Quick start

Requires Python 3.12+ and Git.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[test]"

python -m codeforge.main init-state
python -m codeforge.main sync click
python -m codeforge.main discover click --limit 25
python -m codeforge.main generate click --limit 25
python -m codeforge.main reference --limit 25
python -m codeforge.main quality
python -m codeforge.main validate task_34e513b402
python -m codeforge.main report task_34e513b402
python -m codeforge.main harbor-package task_34e513b402
python -m codeforge.main harbor-lint task_34e513b402
python -m codeforge.main serve
```

Open <http://127.0.0.1:8000>. The eight views are Dashboard, Repositories, Discovery, Generation, Reference Solution, Tests, Harbor Execution, and Reports.

The frontend has an explicit sample mode at <http://127.0.0.1:8000/?demo=1>. Sample rows are labelled and never mixed with pipeline results.

## API surface

| Area | Endpoints |
| --- | --- |
| Health and metadata | `GET /api/meta`, `GET /api/health` |
| Repositories | `GET/POST /api/repositories` |
| Discovery | `GET /api/candidates`, `POST /api/discovery` |
| Tasks | `GET /api/tasks`, `POST /api/tasks/generate` |
| References | `GET/POST /api/tasks/{task_id}/reference` |
| Tests | `GET /api/tests/{task_id}`, `POST /api/tasks/{task_id}/execute`, `GET /api/tasks/{task_id}/logs/{test_id}?phase=reference|baseline` |
| Validation | `GET /api/validation/{task_id}`, `POST /api/validation/{task_id}/run` |
| Harbor | `GET /api/harbor/packages`, `POST /api/harbor/packages/{task_id}`, `/lint`, `/run` |
| Reports | `GET /api/reports`, `POST /api/reports/{task_id}/generate`, `GET /api/reports/{task_id}`, `GET /api/reports/{task_id}/download?format=json|csv` |

The full request/response contract is in [`docs/API_CONTRACTS.md`](docs/API_CONTRACTS.md). Dynamic capabilities in `/api/meta` report actual runtime readiness, not implementation intent.

## Eight validation gates

1. Task specification
2. Reference artifacts
3. Solution patch applies at the baseline
4. Test patch applies at the baseline
5. Patched tree reconstructs the evidence commit
6. Extracted test plan is present
7. Reference tests pass and every changed feature/negative test fails on the unfixed baseline
8. Harbor package lint and trial validation passed

A task becomes `validated` only when all eight gates pass. Missing evidence is stored as `not_run`. Feature tests that also pass on the baseline fail gate 7 because they do not demonstrate the missing behaviour.

Execution results use distinct statuses: `passed`, `failed`, `timeout`, `not_run`, `skipped`, `infrastructure_error`. Timeouts and environment failures are never counted as assertion failures, and budget-exhausted tests remain `not_run`.

## Harbor packaging

Each task produces:

```text
generated_tasks/<task_id>/harbor_task/
├── task.toml
├── instruction.md
├── codeforge-manifest.json
├── environment/Dockerfile
├── solution/solution.patch
├── solution/solve.sh
├── solution/tests.patch
└── tests/test.sh
```

Generated verifiers use a separate environment sandbox, run only extracted test targets, and the image pins `pytest==9.0.2` so lint and trial runs are reproducible. Package records bind a directory hash and verification targets; old packages must be regenerated before relying on those fields. The frozen `task_f67c2bb6c2` package is also stored under `tests/fixtures/harbor/` so `.github/workflows/harbor-oracle.yml` can rerun the real Docker/Oracle trial. See [`docs/HARBOR.md`](docs/HARBOR.md) for the package contract and evidence.

## Safety and limits

- Local test execution is **disabled by default**. Repository tests execute arbitrary code and the subprocess runner is **not a security sandbox**.
- Enable local execution only for trusted repositories: set `execution.allow_local_execution: true` or `CODEFORGE_ALLOW_LOCAL_EXECUTION=true`.
- Baseline capture is enabled by default (`execution.capture_baseline` / `CODEFORGE_CAPTURE_BASELINE`). Feature and negative tests run once on the unfixed baseline and once after the reference patch.
- Saved test logs are available through the task log endpoint, scoped to the generated-tasks directory.
- Local Harbor execution requires explicit opt-in, Harbor CLI `0.25.0`, and a reachable Docker daemon. The CI workflow uses an `ubuntu-latest` Docker runner instead.
- Only catalogued repositories are accepted, over HTTPS, at pinned commits.
- Generated commands and artifacts are path-validated; unsafe task IDs are rejected.
- Unrun tests, unrun Harbor trials, and absent rewards are never presented as successes.

## Project structure

```text
config/             settings and pinned repository catalog
src/codeforge/      Python pipeline, API, validation, Harbor packaging, reporting
frontend/           static HTML/CSS/JS interface, no Node build step
tests/              unit and integration tests
docs/               API, analysis, discovery, generation, references, Harbor
state/              pipeline state (gitignored)
generated_tasks/    generated artifacts and Harbor packages (gitignored)
reports/            execution and lint logs (gitignored)
```

## Documentation

- [`DEVELOPMENT_STATUS.md`](DEVELOPMENT_STATUS.md) — implementation status and verified evidence
- [`CHANGELOG.md`](CHANGELOG.md) — dated changes
- [`docs/REPOSITORY_ANALYSIS.md`](docs/REPOSITORY_ANALYSIS.md) — acquisition and analysis rules
- [`docs/DISCOVERY.md`](docs/DISCOVERY.md) — history mining and scoring
- [`docs/GENERATION.md`](docs/GENERATION.md) — deterministic task construction
- [`docs/REFERENCE_SOLUTIONS.md`](docs/REFERENCE_SOLUTIONS.md) — patch extraction and test plans
- [`docs/HARBOR.md`](docs/HARBOR.md) — Harbor package layout, lint evidence, execution prerequisites
- [`docs/API_CONTRACTS.md`](docs/API_CONTRACTS.md) — live API contracts

- [`docs/REMAINING_WORK_PLAN.md`](docs/REMAINING_WORK_PLAN.md) - prioritized remaining work
- [`docs/PROJECT_COMPLETION_AUDIT.md`](docs/PROJECT_COMPLETION_AUDIT.md) - engineering audit and findings
- [`docs/FINAL_COMPLETION_REPORT.md`](docs/FINAL_COMPLETION_REPORT.md) - final evidence report

## Tests

```powershell
python -m pytest -q
```

CI also compiles Python sources, checks frontend JavaScript syntax with `node --check`, starts the app, and probes `/api/health`, `/api/meta`, and `/`. The separate Harbor Oracle workflow installs Harbor `0.25.0`, verifies Docker, lints the frozen package, runs the real Oracle trial, and uploads the reward/log artifacts.
