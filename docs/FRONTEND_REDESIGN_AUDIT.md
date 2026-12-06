# Frontend redesign — audit and implementation plan

Date: 2026-12-05
Branch: `stabilization/audit-hardening` at `c794ecc`
Scope: frontend presentation only. Backend source, API contracts, state data, tests, and deployment files are out of scope.

> **Palette status (2026-12-06):** the coral/teal palette described below was superseded by the pinned red/black/gold system documented in `DESIGN.md`. The structural audit, preserved-behaviour rules, and scope boundaries in this document remain valid.

## 1. Existing architecture

The product ships a static, hash-routed SPA served by FastAPI. There is no Node build step and no frontend test suite; the CI frontend guard is `node --check frontend/assets/app.js` plus server/API smoke checks.

| File | Current responsibility |
| --- | --- |
| `frontend/index.html` | Document shell, sidebar, top bar, repository selector, data-mode badge, demo banner, content mount, status bar. |
| `frontend/assets/app.js` | Route table, sample adapter, shared state, all render functions, API calls, delegated actions, filters, exports. |
| `frontend/assets/styles.css` | Tokens, layout, tables, panels, buttons, forms, status badges, responsive rules, reduced motion. |

State is one module-level object: route, meta, collection data, loading/error state, candidate selection, discovery query/category, active task, reference, test-tab selection, and message. Collection reads are wrapped by `items()`, `tasks()`, `candidates()`, etc.

## 2. Current pages and routes

| Hash route | Current page | Primary data |
| --- | --- | --- |
| `#/dashboard` | Dashboard | repositories, candidates, tasks, validation, reports |
| `#/repositories` | Repositories | repositories, analysis metadata |
| `#/discovery` | Task Discovery | candidates, selection |
| `#/generation` | Task Generation | candidates, tasks, current task |
| `#/solution` | Reference Solution | current task, reference, tests |
| `#/tests` | Test Management | tests by category and baseline |
| `#/harbor` | Harbor Execution | packages, runtime capabilities |
| `#/reports` | Reports | report records and report body |

## 3. Reusable components already present

- `badge(status, label)` and `qualityBadge(task)`.
- `icon(name)` inline SVG set.
- `emptyState`, `pageHead`, `endpointErrorBanner`, `sourceLabel`.
- `taskPicker`, `currentTask`, `currentReference`, `aggregateStatus`, `baselineStatus`, `testRows`.
- `api(path, options)` with consistent error shape handling.
- `downloadReport`, `demoReportCsv`, `setMessage`.

The redesign extends this vocabulary rather than introducing a framework.

## 4. API integrations that must not change

Read: `/api/meta`, `/api/repositories`, `/api/candidates`, `/api/tasks`, `/api/harbor/packages`, `/api/reports`, `/api/tasks/{id}/reference`, `/api/tests/{id}`, `/api/validation/{id}`, `/api/tasks/{id}/logs/{testId}`, `/api/reports/{id}/download`.

Write: `POST /api/repositories`, `/api/discovery`, `/api/tasks/generate`, `/api/tasks/{id}/reference`, `/api/tasks/{id}/execute`, `/api/validation/{id}/run`, `/api/harbor/packages/{id}`, `.../lint`, `.../run`, `/api/reports/{id}/generate`.

Existing action names are preserved: `go`, `tab`, `inspect-task`, `extract-reference`, `retry`, `export`, `copy`, `discover`, `generate`, `execute-tests`, `run-validation`, `harbor-generate`, `harbor-lint`, `harbor-run`.

## 5. Audit findings

Confirmed implementation issues and opportunities:

1. The fallback validation rail in `GATES` uses invented labels that do not match the backend's eight gate ids.
2. Task-detail fetch failures silently replace test/validation data with empty state; transport errors look like "not run".
3. `messageKind` is stored but never used; status-bar feedback does not distinguish success from failure.
4. The asset version is stale (`?v=0.1.4`).
5. Loading is a single text panel; there are no skeletons.
6. Tables are horizontally scrollable on mobile but are not reformatted for narrow widths.
7. Execution evidence is fragmented across Harbor, Tests, and validation; there is no single execution-monitoring view.
8. Reference and baseline rows are separated but never compared side by side.
9. Logs are exposed only as raw links; there is no in-product log viewer.
10. The dashboard shows counts and a gate rail but no distributions, quality mixture, execution health, or recent execution history.
11. The backend lifecycle is not represented as a pipeline; the dashboard rail only lists validation gates.
12. The shell has no collapsible navigation, mobile drawer, command palette, or global task search.
13. No toast notification surface; form feedback is confined to one page.
14. Status treatment is mostly colour + text but lacks a consistent non-colour status glyph language across execution views.
15. `Harbor Execution` and `Test Management` repeat contextual task selectors and status fragments instead of sharing a coherent flow.
16. Some content wraps poorly at 390 px because detail grids and form fields rely on desktop widths.

## 6. Features that must be preserved

- All eight original routes and their hash behaviour.
- Demo mode only through `?demo=1`, visibly labelled, with no backend calls.
- Candidate search, category filter, selection, detail, and generation.
- Repository URL validation and registration.
- Task selection across pages.
- Reference extraction and error reporting.
- Test category tabs and baseline comparison.
- Local test execution, eight-gate validation, and disabled states from capability flags.
- Harbor package generation, lint, trial, reward, logs, and timestamps when present.
- JSON/CSV export through the existing download endpoint.
- Copy-to-clipboard for the Harbor command.
- Endpoint-partial-failure banner.

## 7. Redesign approach

Visual world: a dark engineering intelligence console. Coral is the brand/critical signal; teal is the active execution signal; soft blue is informational; green, amber, orange, purple, and grey carry success, warning, timeout, infrastructure, and neutral states. Hairline borders, compact tables, tabular numerals, and code blocks carry the technical character. No gradients, glass, decorative icon tiles, or invented metrics.

New frontend-only views backed by existing data:

- **Pipeline** (`#/pipeline`): lifecycle canvas with repository → specification → reference → parallel execution → validation → package → report, derived only from stored gates, tests, packages, and reports.
- **Execution Monitoring** (`#/execution`): overview, history, selected-run detail, reference/baseline comparison, failure evidence, event timeline, metadata, and saved log viewer.
- **Task Explorer** (`#/tasks`): search, status/quality filters, sorting, task detail, and execution shortcuts.

Dashboard becomes an evidence-led overview: compact stat strip, task outcome and quality distributions, current execution health, latest execution, system readiness, recent reports, and the pipeline summary. Task Factory becomes a three-panel workspace. The remaining pages are re-composed with the same components and the same API calls.

## 8. Implementation stages

1. Design tokens, base primitives, form/table/status/empty/loading components.
2. Application shell: collapsible sidebar, responsive drawer, top bar, breadcrumbs, command palette, toasts, log dialog.
3. Dashboard.
4. Pipeline visualizer.
5. Execution monitoring.
6. Task Explorer and Task Factory workspace.
7. Discovery, repositories, reference, tests, Harbor, reports.
8. Responsive and interaction polish; browser measurements and route smoke checks.

## 9. Validation plan

- `node --check frontend/assets/app.js`.
- Playwright navigation through every route at 1440, 1280, 1024, 768, and 390 px.
- Assert no page-level horizontal overflow, no console errors, visible status labels, working filters/tabs, command palette, sidebar drawer, log dialog, and exports.
- Existing backend API checks remain untouched. No backend or test file is edited.
- Capture screenshots under `artifacts/` when browser tooling is available; report exactly what was captured.
