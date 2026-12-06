# CODEFORGE-AI

<p align="center">
  <strong>Turn real repository changes into testable engineering tasks.</strong>
  <br />
  An evidence-first pipeline for discovering, generating, validating and packaging coding benchmark tasks.
</p>

<p align="center">
  <img alt="Python 3.12+" src="https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white" />
  <img alt="FastAPI" src="https://img.shields.io/badge/Backend-FastAPI-009688?logo=fastapi&logoColor=white" />
  <img alt="Harbor 0.25.0" src="https://img.shields.io/badge/Benchmark-Harbor%200.25.0-5B6DCD" />
  <img alt="Project status" src="https://img.shields.io/badge/Status-Working%20Prototype-orange" />
  <img alt="AI API requirement" src="https://img.shields.io/badge/Deterministic%20Pipeline-No%20Paid%20AI%20API-success" />
</p>

<p align="center">
  <a href="#why-codeforge-ai">Why CODEFORGE-AI</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#verified-results">Results</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#project-structure">Project structure</a>
</p>

---

## Why CODEFORGE-AI?

Building reliable coding benchmarks takes more than writing a prompt. Each task needs a clear requirement, a meaningful reference implementation, relevant tests and evidence that the expected behaviour was actually checked.

**CODEFORGE-AI automates much of that workflow using the history of a real software repository.**

It analyses a pinned Git baseline, finds meaningful feature changes and turns them into structured engineering tasks. Each task can be traced back to its source changes, reference artifacts, validation results and Harbor package.

> **Our core principle:** A check is successful only when it has actually run and its evidence has been recorded. Missing evidence stays `not_run`—never an assumed pass.

<details>
<summary><strong>Project status and scope</strong></summary>

CODEFORGE-AI is a functional engineering prototype built for a hackathon. Its core pipeline stages are implemented and covered by automated tests, with additional evidence from GitHub Actions. It is not presented as an enterprise-ready product or a finished hosted SaaS platform.

</details>

## At a glance

| Area | Technology / approach |
|---|---|
| Primary language | Python 3.12+ |
| Backend | FastAPI |
| Frontend | Static HTML, CSS and JavaScript |
| State storage | Atomic JSON state store |
| Task source | Pinned Git history and source/test diffs |
| Validation | Eight evidence-based gates |
| Benchmark packaging | Harbor 0.25.0 |
| Paid AI API | Not required for the deterministic pipeline |
| Reference repository | [pallets/click](https://github.com/pallets/click) |

## What it does

- **Repository analysis** — register an approved repository, pin a baseline and inspect its source, tests, dependencies and Python symbols.
- **Change discovery** — scan Git history to identify feature candidates and handle duplicates.
- **Task generation** — convert evidence-backed changes into structured engineering tasks with requirements and acceptance criteria.
- **Reference extraction** — collect solution patches, test patches and behaviour-oriented test plans.
- **Evidence-based validation** — evaluate tasks through eight gates and keep missing checks explicitly marked as `not_run`.
- **Harbor packaging** — generate Harbor 0.25.0 packages with verification targets and integrity hashes, then lint them.
- **Reports and dashboard** — inspect the pipeline through eight web views and export JSON/CSV reports.

## How it works

```mermaid
flowchart TD
    A[Register approved repository] --> B[Pin baseline commit]
    B --> C[Analyse source, tests and dependencies]
    C --> D[Discover changes from Git history]
    D --> E[Generate engineering tasks]
    E --> F[Extract reference and test artifacts]
    F --> G[Run configured checks]
    G --> H[Evaluate eight evidence gates]
    H --> I[Create Harbor package]
    I --> J[Lint and optional Docker trial]
    H --> K[Generate JSON / CSV reports]
    J --> K
```

### Dashboard views

The web interface is organised into eight sections:

| View | Purpose |
|---|---|
| Dashboard | Overall pipeline status |
| Repositories | Repository registration and baseline details |
| Discovery | Review history-based candidates |
| Generation | Generate and inspect engineering tasks |
| Reference Solution | Review extracted reference artifacts |
| Tests | Inspect test plans and execution evidence |
| Harbor Execution | Package, lint and review Harbor tasks |
| Reports | View and export task reports |

The production interface reads backend data. Illustrative sample records are isolated behind the explicit `?demo=1` query parameter and labelled as sample data.

## Verified results

The following figures come from the project's recorded development and audit evidence.

| Measure | Recorded result |
|---|---:|
| Git commits scanned | 529 |
| Candidates accepted | 25 |
| Duplicate candidates collapsed | 1 |
| Tasks generated deterministically | 25 / 25 |
| Task quality assessment | 9 strong · 12 weak · 4 rejected |
| Reference sets extracted | 25 / 25 |
| Test-plan rows recorded | 269 |
| Harbor packages regenerated | 25 / 25 |
| Harbor package lint | 25 / 25 passed · 0 findings |
| Recorded automated test run | 85 passed |

### CI evidence

- **Full reference matrix:** [GitHub Actions run 47541719733](https://github.com/ap371-cloud/CODEFORGE-AI/actions/runs/47541719733) — 25/25 tasks and 269/269 reference rows passed, with zero infrastructure errors.
- **Harbor package matrix:** [GitHub Actions run 47541722543](https://github.com/ap371-cloud/CODEFORGE-AI/actions/runs/47541722543) — 25/25 package fixtures returned reward 1.0.
- **Individual Oracle trial:** [GitHub Actions run 47536882079](https://github.com/ap371-cloud/CODEFORGE-AI/actions/runs/47536882079) — one frozen task package completed its trial with reward 1.0.

<blockquote>
  <strong>Important: local state and CI results are different evidence sources.</strong>
  <br /><br />
  The audited local pipeline state recorded 10 of 269 reference rows as passed and 259 as <code>not_run</code>. Only <code>task_f67c2bb6c2</code> had a persisted individual Harbor reward in that state. The GitHub Actions matrix runs tested committed task/package fixtures separately. Their results do not rewrite the local application's stored task history.
</blockquote>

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

### 2. Create a virtual environment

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

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -e ".[test]"
```

For optional Harbor CLI integration:

```bash
python -m pip install -e ".[test,harbor]"
```

### 4. Initialise and run

```bash
python -m codeforge.main init-state
python -m codeforge.main serve
```

Open **http://127.0.0.1:8000** in your browser. The FastAPI backend and static frontend are served by the same local process.

## Run the pipeline

These commands show the recorded workflow for the configured `click` repository:

```bash
# Register / synchronise the configured repository
python -m codeforge.main sync click

# Discover candidates from repository history
python -m codeforge.main discover click --limit 25

# Generate engineering tasks
python -m codeforge.main generate click --limit 25

# Extract reference artifacts
python -m codeforge.main reference --limit 25

# Assess task quality
python -m codeforge.main quality

# Validate and inspect an individual task
python -m codeforge.main validate task_f67c2bb6c2
python -m codeforge.main report task_f67c2bb6c2

# Generate and lint its Harbor package
python -m codeforge.main harbor-package task_f67c2bb6c2
python -m codeforge.main harbor-lint task_f67c2bb6c2
```

Use a task ID that exists in your current state. The ID above is from the recorded reference run.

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

A skipped check, timeout or missing result is not silently treated as a pass. Missing evidence remains `not_run`.

## API overview

Base path: `/api` · Content type: `application/json`

| Area | Endpoint |
|---|---|
| Health and runtime | `GET /api/health`, `GET /api/meta` |
| Repositories | `GET/POST /api/repositories` |
| Candidates | `GET /api/candidates` |
| Discovery | `POST /api/discovery` |
| Candidate selection | `POST /api/candidates/selection` |
| Tasks | `GET /api/tasks`, `POST /api/tasks/generate` |
| Reference artifacts | `GET/POST /api/tasks/{task_id}/reference` |
| Test plans | `GET /api/tests/{task_id}` |
| Test execution | `POST /api/tasks/{task_id}/execute` |
| Validation | `GET /api/validation/{task_id}`, `POST /api/validation/{task_id}/run` |
| Harbor packages | `GET /api/harbor/packages`, `POST /api/harbor/packages/{task_id}` |
| Reports | `GET /api/reports`, `POST /api/reports/{task_id}/generate` |

Report downloads are available as JSON or CSV. See [API Contracts](docs/API_CONTRACTS.md) for request/response details and error conventions.

## Safety and security boundaries

Repository tests and generated task code must be treated as untrusted code.

- Local execution is disabled by default.
- The local subprocess/worktree runner has bounded execution controls, but **it is not a security sandbox**.
- Do not enable local execution for untrusted repositories or code.
- Full execution of untrusted code requires a properly isolated environment with resource and network restrictions.
- Harbor execution requires explicit opt-in, Harbor CLI 0.25.0, a passed package lint and a reachable Docker daemon.
- Docker was not available in the recorded local Windows environment; Docker-backed trial evidence was produced on GitHub Actions.
- Repository acquisition is restricted to approved catalog entries over HTTPS and pinned commits.
- Never commit secrets, local runtime state or private credentials.

## Project structure

```text
CODEFORGE-AI/
├── config/                 # Settings and approved repository catalog
├── docs/                   # API contracts, architecture and engineering reports
├── frontend/
│   ├── index.html          # Application shell
│   └── assets/             # JavaScript and CSS
├── src/
│   └── codeforge/          # FastAPI app, CLI and pipeline modules
├── tests/
│   ├── unit/               # Unit and component tests
│   └── integration/        # Offline pipeline fixtures
├── .github/
│   └── workflows/          # GitHub Actions workflows
├── PRODUCT.md
├── DEVELOPMENT_STATUS.md
├── CHANGELOG.md
├── pyproject.toml
└── README.md
```

Runtime folders such as `state/`, `generated_tasks/` and `reports/` contain local application data and are gitignored.

## Tests and local checks

After installing test dependencies:

```bash
python -m pytest -q
python -m compileall -q src tests
node --check frontend/assets/app.js
```

The frontend is served as static HTML/CSS/JavaScript; there is no Node build step.

## Current limitations

We prefer to be clear about what is not finished:

- **Challenge compatibility:** the recorded integration repository is `pallets/click`. Compatibility with a participant-provided starter repository and the exact challenge interface must be checked before claiming full Track 1 compliance.
- **Local sandboxing:** the local runner is not a security boundary. Arbitrary untrusted code needs isolated execution infrastructure.
- **Local Docker:** Docker-backed Harbor execution was verified in GitHub Actions, but local Windows Docker readiness was not established in the recorded workspace.
- **Evidence separation:** local persisted state and CI fixture-matrix results are separate. Review the task report and workflow run before making a task-specific claim.
- **PDF export:** not implemented; JSON and CSV report downloads are available.
- **Hosted SaaS features:** this is a local engineering prototype. Authentication, tenant isolation, production job orchestration and operational infrastructure would need to be designed and verified.

For more detail, see the [Remaining Work Plan](docs/REMAINING_WORK_PLAN.md), [Project Completion Audit](docs/PROJECT_COMPLETION_AUDIT.md), [Final Completion Report](docs/FINAL_COMPLETION_REPORT.md) and [Harbor Documentation](docs/HARBOR.md).

## Contributing

Contributions are welcome. To keep changes reviewable:

1. Create a focused branch from `main`.
2. Make a small, clearly scoped change.
3. Add or update tests for changed behaviour.
4. Run relevant tests and checks.
5. Update documentation when behaviour, configuration or API contracts change.
6. Open a pull request with a summary, test evidence and known limitations.

Please preserve the evidence-first approach: do not mark a check as passed unless it actually ran.

## License

No license file was present when this README was last checked. Until a license is added, do not assume that reuse, modification or redistribution is permitted.

---

<p align="center">
  Built by <a href="https://github.com/ap371-cloud">Team Ethics</a>
  <br />
  <strong><a href="https://github.com/ap371-cloud/CODEFORGE-AI">CODEFORGE-AI</a></strong> ·
  <a href="https://github.com/ap371-cloud/CODEFORGE-AI/issues">Report an issue</a>
</p>
