# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

delegated: Python + FastAPI serving a static HTML/CSS/JavaScript application. The workspace was empty and Python is the required primary language, so the interface avoids a second Node build toolchain while keeping a real backend integration path.

## Users

Software engineers and hackathon evaluators reviewing an automated coding-task factory: they need to inspect repository analysis, select discovered task candidates, review generated requirements and reference solutions, verify validation evidence, and export reports.

## Product Purpose

CodeForge AI turns a working software repository into verified software-development tasks. Each task carries requirements, a reference implementation, behaviour tests, a pinned baseline commit, and reproducible evidence. Success means a reviewer can trace every claim to an executed check.

## Positioning

A deterministic, history-grounded task factory: candidate tasks come from verifiable repository evidence rather than invented feature descriptions. The pipeline is reusable across repositories and operates without a paid AI API.

## Operating Context

Local engineering tool used before a hackathon demo and during evaluation. Operators work from a desktop browser; the Python backend performs repository analysis, isolated test execution, Harbor packaging, and JSON report generation. Evidence files and logs are first-class outputs.

## Capabilities and Constraints

- Eight working views: Dashboard, Repositories, Discovery, Generation, Reference Solution, Tests, Harbor Execution, Reports.
- Prototype data is allowed only behind an explicit `?demo=1` mode and must be labelled as illustrative sample data.
- Production data must come from the Python backend; no fabricated counts, statuses, rewards, or execution history.
- Target repository: `pallets/click`; Harbor is pinned to v0.25.x.
- No usable local Docker daemon is available in the current Windows-only environment. The real Oracle trial for `task_f67c2bb6c2` ran on GitHub Actions Docker with reward `1.0`; local Harbor trial execution remains blocked.
- No credentials, API keys, or network-based AI calls are required by the initial pipeline.

## Brand Commitments

Name: **CODEFORGE AI — Automated Coding Task Generation & Validation Platform**. Team: Team Ethics. Visual direction is user-pinned: dark engineering interface, deep charcoal background, muted neutral surfaces, restrained cyan/teal accents, clean typography, minimal technical treatment. Avoid excessive gradients, glow, decorative randomness, generic AI branding, and fake statistics.

## Evidence on Hand

- Real `pallets/click` run at `08b803cf32ceb2ae6a772c62d5da42757a897d44`: 529 commits scanned, 25 candidates, 25 tasks.
- 25/25 reference sets extracted; 269 test-plan rows, with 10 reference rows later executed.
- 25/25 Harbor `0.25.0` packages generated and linted with zero findings.
- `task_f67c2bb6c2` completed a CI Docker Oracle trial with reward `1.0`; all eight gates pass.
- 85 automated tests pass.
- Only one task is fully validated, and 259 reference rows remain `not_run`. Sample-mode numbers remain illustrative and must never be presented as pipeline evidence.

## Product Principles

- Evidence before status: a result is visible only when a check actually ran.
- Traceability over polish: repository commit, task id, test output, and report stay linked.
- Reusability over hardcoding: logic works from repository inputs, not one prepared example.
- Deterministic fallback first: optional AI can be added later, never required for correctness.
- Honest limitations: unavailable tooling and failed checks stay visible.

## Accessibility & Inclusion

Keyboard-reachable navigation and controls, visible focus states, sufficient contrast for dark surfaces, semantic tables and status text, and responsive layouts for desktop and mobile widths.
