# CODEFORGE-AI

**An evidence-driven coding-task generation and validation platform.**

CODEFORGE-AI analyses a pinned software repository, discovers feature changes from its Git history, and turns those changes into structured engineering tasks. Each task is designed to be traceable to source commits, tests, reference patches, validation evidence, and a Harbor package.

The project is built around one rule: **a result is only successful when the corresponding check has actually run and its evidence is recorded.**

> **Project status:** Functional engineering prototype / hackathon project. Core pipeline stages are implemented and covered by automated tests, with additional end-to-end evidence from GitHub Actions. This README documents verified capabilities and known limitations; it does not claim enterprise or production-SaaS readiness.

---

## At a glance

| | |
|---|---|
| **Primary language** | Python 3.12+ |
| **Backend** | FastAPI |
| **Frontend** | Static HTML, CSS and JavaScript |
| **State storage** | Atomic JSON state store |
| **Task source** | Pinned Git repository history and code/test diffs |
| **Validation** | Eight evidence-based gates |
| **Benchmark packaging** | Harbor 0.25.0 |
| **AI API requirement** | None for the deterministic pipeline |
| **Current reference repository** | [pallets/click](https://github.com/pallets/click) |

## What it does

CODEFORGE-AI follows a repository-to-task workflow:

1. **Register a repository** from the configured, approved repository catalog.
2. **Analyse its structure** to identify source files, tests, dependencies and Python symbols.
3. **Discover candidate changes** by inspecting the history of a pinned baseline commit.
4. **Generate engineering tasks** from source and test evidence, including requirements and acceptance criteria.
5. **Extract reference artifacts** such as the solution patch, test patch and behaviour-oriented test plan.
6. **Run applicable checks** against the reference implementation and, where configured, the unfixed baseline.
7. **Validate each task** using eight gates that preserve missing evidence as `not_run`.
8. **Package tasks for Harbor**, lint packages and run Docker-backed trials where the required environment is available.
9. **Produce reports** in JSON and CSV formats.

## Key capabilities

- Repository acquisition and analysis with HTTPS, host/catalog and pinned-commit checks.
- Git-history-based feature discovery with structural checks and duplicate handling.
- Deterministic task generation from evidence diffs; no paid LLM API is required.
- Task quality assessment using changed symbols, test targets, evidence completeness and diversity.
- Reference extraction into production and test patches.
- Feature, regression and negative test-plan categories.
- Bounded local test execution with timeouts, log limits and execution budgets.
- Baseline-versus-reference comparison for detecting tests that do not demonstrate missing behaviour.
- Eight-gate validation with explicit states such as `passed`, `failed` and `not_run`.
- Harbor 0.25.0 package generation, integrity hashes, target-scoped verifiers and linting.
- FastAPI endpoints and an eight-view static frontend.
- Per-task JSON reports and flattened CSV exports.

## Application workflow

```mermaid
flowchart TD
    A[Register approved repository] --> B[Pin baseline commit]
    B --> C[Analyse source, tests and dependencies]
    C --> D[Discover history-grounded candidates]
    D --> E[Generate engineering tasks]
    E --> F[Extract reference and test patches]
    F --> G[Run reference and baseline checks]
    G --> H[Evaluate eight validation gates]
    H --> I[Generate Harbor package]
    I --> J[Lint and optional Docker trial]
    H --> K[Generate JSON / CSV report]
    J --> K
```

The frontend exposes these eight views:

- Dashboard
- Repositories
- Discovery
- Generation
- Reference Solution
- Tests
- Harbor Execution
- Reports

The production interface reads backend data. Illustrative sample records are isolated behind the explicit `?demo=1` query parameter and are labelled as sample data.

## Verified engineering evidence

The following results are documented in the repository's development and audit records. Different rows represent different kinds of evidence; a CI fixture-matrix result must not be confused with the local pipeline's persisted execution state.

| Area | Recorded evidence |
|---|---|
| Repository discovery | 529 commits scanned; 25 candidates accepted; 1 duplicate collapsed |
| Task generation | 25/25 candidate tasks generated deterministically |
| Task quality | 25 assessed: 9 strong, 12 weak, 4 rejected |
| Reference extraction | 25/25 reference sets extracted; 269 test-plan rows recorded |
| Harbor package generation | 25/25 packages regenerated with target-scoped verifiers, package hashes and verification targets |
| Harbor lint | 25/25 packages passed lint with 0 findings |
| Automated tests | 85 tests passed in the recorded test run |
| Full CI reference matrix | GitHub Actions run [47541719733](https://github.com/ap371-cloud/CODEFORGE-AI/actions/runs/47541719733): 25/25 tasks and 269/269 reference rows passed, with 0 infrastructure errors |
| CI Harbor package matrix | GitHub Actions run [47541722543](https://github.com/ap371-cloud/CODEFORGE-AI/actions/runs/47541722543): 25/25 package fixtures returned reward 1.0 |
| Individual Oracle trial | GitHub Actions run [47536882079](https://github.com/ap371-cloud/CODEFORGE-AI/actions/runs/47536882079): frozen task package completed 1/1 trial with reward 1.0 |

### Important evidence distinction

The audited local pipeline state recorded 10/269 reference rows as passed and 259 as `not_run`; only `task_f67c2bb6c2` had a persisted individual Harbor reward in that state. The later GitHub Actions matrix runs exercised the committed task/package fixtures independently and passed the full 269-row and 25-package matrices.

These results are not interchangeable. CI matrix success does not silently rewrite the local application's stored task history. Check the linked workflow runs and the audit documents when evaluating a specific task's persisted status.

## Quick start

### Requirements

- Python 3.12 or newer
- Git
- Windows PowerShell, macOS or Linux terminal

### 1. Clone the repository

```bash
git clone https://github.com/ap371-cloud/CODEFORGE-AI.git
cd CODEFORGE-AI
```

### 2. Create and activate a virtual environment

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install the project

```bash
python -m pip install --upgrade pip
python -m pip install -e ".[test]"
```

For optional Harbor CLI integration, install the Harbor extra:

```bash
python -m pip install -e ".[test,harbor]"
```

### 4. Initialise state and start the application

```bash
python -m codeforge.main init-state
python -m codeforge.main serve
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000).

The application serves the static frontend and FastAPI backend from the same local process.

## Run the pipeline

The following commands describe the current CLI workflow for the configured `click` repository:

```bash
# Register / synchronise the configured repository
python -m codeforge.main sync click

# Discover up to 25 candidates from repository history
python -m codeforge.main discover click --limit 25

# Generate tasks from discovered candidates
python -m codeforge.main generate click --limit 25

# Extract reference artifacts
python -m codeforge.main reference --limit 25

# Assess generated task quality
python -m codeforge.main quality

# Validate and inspect an individual task
python -m codeforge.main validate task_f67c2bb6c2
python -m codeforge.main report task_f67c2bb6c2

# Generate and lint its Harbor package
python -m codeforge.main harbor-package task_f67c2bb6c2
python -m codeforge.main harbor-lint task_f67c2bb6c2
```

Use a task ID that exists in your current state. The IDs above are examples from the recorded reference run.

## API overview

Base path: `/api`  
Content type: `application/json`

| Area | Method and endpoint |
|---|---|
| Health | `GET /api/health` |
| Runtime metadata and capabilities | `GET /api/meta` |
| Repositories | `GET/POST /api/repositories` |
| Candidates | `GET /api/candidates` |
| Discovery | `POST /api/discovery` |
| Candidate selection | `POST /api/candidates/selection` |
| Tasks | `GET /api/tasks` |
| Task generation | `POST /api/tasks/generate` |
| Reference extraction | `GET/POST /api/tasks/{task_id}/reference` |
| Test plan | `GET /api/tests/{task_id}` |
| Test execution | `POST /api/tasks/{task_id}/execute` |
| Validation | `GET /api/validation/{task_id}`, `POST /api/validation/{task_id}/run` |
| Harbor packages | `GET /api/harbor/packages`, `POST /api/harbor/packages/{task_id}` |
| Reports | `GET /api/reports`, `POST /api/reports/{task_id}/generate` |
| Report download | `GET /api/reports/{task_id}/download?format=json` or `format=csv` |

The full request/response shapes, error conventions and endpoint behaviour are documented in [API Contracts](docs/API_CONTRACTS.md). Runtime readiness is reported by `/api/meta`; a UI element or implemented code path does not imply that a local dependency is ready.

## Validation model

A task is marked validated only when all applicable evidence gates pass:

1. Task specification is valid.
2. Reference artifacts exist and are valid.
3. The solution patch applies to the pinned baseline.
4. The test patch applies to the pinned baseline.
5. The patched tree reconstructs the evidence commit.
6. A non-empty extracted test plan exists.
7. Reference tests pass and applicable feature/negative tests fail on the unfixed baseline.
8. Harbor package lint and trial validation pass.

Missing evidence remains `not_run`. A timeout, skipped check or infrastructure failure is not silently converted into a test assertion failure. A task that does not distinguish the unfixed baseline is rejected by the strict baseline gate.

## Safety and security boundaries

Repository tests and generated task code are untrusted code.

- Local execution is disabled by default.
- The local subprocess/worktree runner provides bounded execution controls, but **it is not a security sandbox**.
- Do not enable local execution for untrusted repositories or code.
- Full benchmark execution should use a trusted isolated host or properly configured container environment.
- Harbor execution requires explicit opt-in, Harbor CLI 0.25.0, a passed package lint and a reachable Docker daemon.
- The local Windows Docker daemon was not available in the recorded environment; Docker-backed trial evidence was produced on GitHub Actions.
- Repository acquisition is restricted to approved catalog entries over HTTPS and pinned commits.
- Do not commit secrets, local state, generated task artifacts or execution reports.

For production use with arbitrary public repositories, a hardened isolated execution service, resource/network restrictions, monitoring and operational controls are still required.

## Project structure

```text
CODEFORGE-AI/
├── config/                 # Application settings and approved repository catalog
├── docs/                   # API contracts, architecture and engineering reports
├── frontend/
│   ├── index.html          # Application shell
│   └── assets/
│       ├── app.js          # Routing, UI state and API integration
│       └── styles.css      # Design system and responsive styles
├── src/
│   └── codeforge/          # FastAPI app, CLI and pipeline modules
├── tests/
│   ├── unit/               # Unit and component-level tests
│   └── integration/        # Offline pipeline integration fixtures
├── .github/
│   └── workflows/          # GitHub Actions checks and Harbor workflows
├── PRODUCT.md              # Product scope and principles
├── DEVELOPMENT_STATUS.md   # Development progress and evidence
├── CHANGELOG.md             # Dated changes
├── pyproject.toml           # Package metadata and dependencies
└── README.md
```

Runtime directories such as `state/`, `generated_tasks/` and `reports/` are local application data and are gitignored.

## Tests and local checks

Install the test dependencies, then run:

```bash
python -m pytest -q
python -m compileall -q src tests
node --check frontend/assets/app.js
```

There is no Node build step for the frontend; it is served as static HTML/CSS/JavaScript by the Python application.

## Known limitations and roadmap

The following are intentionally disclosed rather than presented as completed features:

- **Challenge compatibility:** the recorded integration repository is `pallets/click`. Compatibility with the exact participant-provided starter repository and task interface must be checked before claiming full Track 1 compliance.
- **Local sandboxing:** the local runner is not a security boundary. Full execution of untrusted repositories requires isolated infrastructure.
- **Local Docker:** Docker-backed Harbor execution was verified in GitHub Actions, but local Windows Docker readiness remains environment-dependent and was not established in the recorded workspace.
- **Persisted versus matrix evidence:** local state and CI fixture-matrix results are separate evidence sources; consult the task report and workflow run for the exact claim.
- **PDF export:** not implemented. JSON and CSV report downloads are available.
- **SaaS features:** this repository is a local engineering prototype, not a finished multi-tenant hosted SaaS. Authentication, tenant isolation, production job orchestration and operational infrastructure must be designed and verified before that positioning is appropriate.

See the [Remaining Work Plan](docs/REMAINING_WORK_PLAN.md), [Project Completion Audit](docs/PROJECT_COMPLETION_AUDIT.md), [Final Completion Report](docs/FINAL_COMPLETION_REPORT.md) and [Harbor Documentation](docs/HARBOR.md) for detailed evidence and outstanding work.

## Contributing

Contributions should preserve the evidence-first design:

1. Create a focused branch from `main`.
2. Make a small, reviewable change.
3. Add or update tests for changed behaviour.
4. Run the relevant tests and static checks locally.
5. Document new API contracts, configuration and operational constraints.
6. Open a pull request with a clear summary, test evidence and known limitations.

Do not mark checks as passed unless they were actually run. Do not include secrets, local runtime state or generated benchmark output unless the change specifically requires a reviewed fixture.

## License

No license file was present in the repository when this README was prepared. Until a license is added, do not assume the project is open source or that reuse, modification or redistribution is permitted.

---

**Maintained by [ap371-cloud](https://github.com/ap371-cloud).**  
**Project:** [CODEFORGE-AI](https://github.com/ap371-cloud/CODEFORGE-AI) · **Issues:** [Report a bug or request a feature](https://github.com/ap371-cloud/CODEFORGE-AI/issues)
