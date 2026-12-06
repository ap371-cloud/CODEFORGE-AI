# DESIGN.md — CodeForge AI Frontend Redesign

## Provenance
- **Date**: 2026-12-05 (original pass) · 2026-12-06 (red/black/gold visual revision)
- **Branch**: `stabilization/audit-hardening` at `c794ecc`
- **Author**: Aryan Pandey (human review + AI-assisted implementation)
- **Scope**: Frontend-only visual-world redesign of the CodeForge AI single-page application. No backend, API, database, infrastructure, auth, or test files modified.

## Visual Direction (red / black / gold, revised 2026-12-06)
**Pinned palette** (user-specified):
- Page ground: `#101010`
- Secondary surface: `#171717` — panels, sidebar, cards
- Elevated surface: `#202020` — controls, workspace card
- Subtle surface: `#262626` — hover, tracks, chips
- Borders: `#353535` — structural / controls; `#262626` hairlines derived from the subtle surface for internal dividers
- Primary text: `#F5F1E8`
- Secondary text: `#B8B3AA`
- Muted text: `#858078`
- Brand red: `#C62836` — identity mark, active navigation, failure states
- Deep red: `#8F1725`
- Gold: `#D6AD55` — primary actions, selection, links, premium highlights
- Light gold: `#E8C778`
- Success: `#55B987`
- Warning: `#D6AD55`
- Failure: `#D45B61`
- Information: `#91A9B8`

**Usage rules**: graphite dominates (≈94% of dashboard pixels sampled were neutral dark). Red is reserved for identity, the active nav rail, and failure evidence; gold for primary actions, selected rows, focus, links, and the workspace glyph. Red and gold never fill a card together. Status is never colour-only — every badge carries a dot and a text label.

**Typography**:
- UI: `"Inter", "Segoe UI Variable Text", "Segoe UI", system-ui`
- Mono: `"Cascadia Code", "Cascadia Mono", "SFMono-Regular", Consolas, ui-monospace`
- Hierarchy: 25 px page title (600), 13 px panel titles, 10 px uppercase labels with 0.08–0.13 em tracking, mono tabular numerals for counts and durations.

**Icon language**: Single 1.7-stroke SVG set (24×24 viewBox), no external font or sprite sheet. Inline via `icon(name)` helper.

**Density**: Compact — 12–14 px body, 5 px control radius, 7 px panel radius, 1 px hairline borders, no gradients, glass, glow, or decorative tiles. The only filled brand colour block is the red sidebar mark.

**Responsive breakpoints**:
- Desktop: ≥1280 px (sidebar 260 px fixed)
- Tablet landscape: 1024–1279 px (sidebar 238 px)
- Tablet portrait: 768–1023 px (sidebar off-canvas drawer, 272 px)
- Mobile: ≤767 px (sidebar drawer, topbar wraps, tables reflow to cards)

**Reduced motion**: `@media (prefers-reduced-motion: reduce)` disables all animations/transitions.

## Architecture Preserved
- Vanilla ES module SPA: `index.html` + `assets/app.js` + `assets/styles.css`
- No build step, no new dependencies
- Hash routing (`#/route`) with eight original routes preserved, plus three new frontend-only routes backed by existing data:
  - `#/pipeline` — lifecycle canvas from stored gates, tests, packages, reports
  - `#/execution` — reference/baseline row comparison, timeline, metadata, log viewer
  - `#/tasks` — searchable task explorer with detail panel
- All original API contracts and action names unchanged:
  `go`, `tab`, `inspect-task`, `extract-reference`, `retry`, `export`, `copy`, `discover`, `generate`, `execute-tests`, `run-validation`, `harbor-generate`, `harbor-lint`, `harbor-run`
- Demo mode (`?demo=1`) remains visibly labelled; no mock metrics in live mode.

## Redesigned Pages

### Shell (all pages)
- **Sidebar** (`#171717`): red solid brand mark, grouped navigation (Overview / Build / Verify / Deliver), active item marked with a 2 px red rail and faint red tint. Collapsible to 78 px icon rail (persisted), mobile drawer with scrim. Workspace identity card (repo name, baseline commit) sits on the elevated surface with a gold folder glyph.
- **Topbar**: breadcrumb (`Workspace / Group / Page`), global search/command trigger (Ctrl+K), repository selector, live/sample badge.
- **Command palette** (`<dialog>`): routes, tasks, actions; keyboard navigable (↑/↓/Enter/Esc).
- **Log viewer** (`<dialog>`): loads `/api/tasks/{id}/logs/{testId}?phase=`, line numbers, severity classes (error/warn/pass/meta/dim), copy button.
- **Toast region**: fixed bottom-right, auto-dismiss, success/error/warning.
- **Statusbar**: live connection dot, runtime version, Harbor version, static attribution.

### Dashboard (`#/dashboard`)
- **Stat strip** (5 items): Generated tasks, Reference-tests gate (passed/recorded), Candidates, Validation gates (passed/8), Reports.
- **Task generation activity** (full-width line chart): daily task creation counts from stored `task.generated_at`, bucketed by UTC day. Segmented filter for 7 / 30 / 90 days (default 7). Zero-filled days, integer axis ticks, peak value label, native SVG `<title>` tooltips, caption with in-window count and excluded missing timestamps. Empty and endpoint-error states are explicit.
- **Task status distribution** (donut): mutually exclusive Validated / Failed / Pending / Other slices counted once per task. Centre is the Generated total. Pending maps to the stored `generated` and `draft` statuses; Other catches any unknown status. Hover tooltips show count and percentage; legend shows counts and shares.
- **Task performance overview**: total generated, successfully validated, failed validations, and completed reference test runs from report snapshots that carry `body.tests.execution.finished_at`, scoped to workspace task IDs.
- **Lifecycle summary**: 7-stage vertical list with live status badges, click → Pipeline.
- **Distributions** (CSS horizontal bars): Task outcomes, Quality mix, Execution distribution.
- **Execution health** (selected task): reference vs baseline counts, run window, duration, button → Execution.
- **Recent tasks** table (newest 5): status, quality, execution, actions.
- **Recent reports** table (newest 6): open → Reports detail.
- **Repository panel**: identity, baseline, analysis stats.
- **System readiness** panel: runtime capabilities as badges (Available/Unavailable).
- **Recent evidence**: actual timestamps only (execution start/finish, package gen, report gen).

### Pipeline (`#/pipeline`)
- **Horizontal canvas** (desktop): 7 stage cards connected by hairline, each shows number, title, meta, status badge. Stage status derived only from stored evidence (repo analysis, gates, execution, package, report). Downstream after failure → `blocked`. Current stage highlighted (first running/failed/not_run).
- **Branch board** below Execution stage: Reference path + Baseline control cards with counts/status, converging at Validation gate badge.
- **Stage detail panel** (click): facts grid, gate evidence table (for gate stages), branch comparison (for Execution).
- **Validation gate evidence table**: all 8 gates with status, detail, duration, recorded timestamp.
- **Responsive**: tablet → 4-col horizontal scroll; mobile → vertical stack with vertical connectors and inline branch cards.

### Execution (`#/execution`)
- **Overview header**: task picker, execution status badge, validation badge.
- **What executed?**: execution mode, run window, duration, reference/baseline summary, security note.
- **Reference vs Baseline comparison table**: every feature/negative test row with reference status/duration/exit, baseline status/duration/exit, derived outcome badge (Discriminating / Non-discriminating / No baseline row / Mixed). Log buttons load saved log via API.
- **Failure details**: failed validation gates, failed reference rows, non-discriminating baseline controls, infrastructure/timeout rows — all from stored evidence, no inference.
- **Event timeline** (chronological): execution start, baseline rows, reference rows, execution finish, gate timestamps, reference prepared, package generated/linted/trial, report generated. Only real timestamps.
- **Metadata panel**: task identity, quality, baseline/evidence commits, execution mode, package hash/path, verification targets, environment, run id, security note, report download link.
- **History panel** (Execution page): filterable table of all tasks with reference-tests gate verdict, quality, task status, generated timestamp.

### Task Explorer (`#/tasks`)
- **Toolbar**: search, status filter, quality filter, sort (newest/oldest/title/status), live count badge.
- **Table**: task title (link), repo, status, quality, reference-tests gate, generated, action.
- **Detail panel** (click row): full evidence grid, requirements, acceptance criteria, action buttons (Reference, Execution, Test plans, Harbor).

### Task Factory (`#/generation`)
- **Three-panel workspace**: Repository context + generation queue (left), Generated tasks table + Task specification (center), Acceptance/Instruction (right).
- Preserves candidate selection, generate action, capability gating.

### Discovery (`#/discovery`)
- Search, category filter, selection checkboxes, candidate detail panel (evidence, checks, select/deselect).

### Repositories (`#/repositories`)
- Register form (disabled in demo), active repository record, all repositories table.

### Reference (`#/solution`)
- Implementation patch (syntax-highlighted diff lines), extraction checks, changed/test files, test plan summary, diagnostics.

### Test Plans (`#/tests`)
- Execution summary panel, category tabs (feature/regression/negative/baseline), per-row table with log buttons, baseline comparison panel, actions.

### Harbor (`#/harbor`)
- Workspace packages table, selected task package card (lint/trial status, reward, verification targets, logs, copy verify command).

### Reports (`#/reports`)
- Reports table, detail preview (task, validation gates, harbor snapshots, execution summary), JSON/CSV export.

## Components & Utilities
- `badge(status, label)` — non-color-only status pill with dot glyph + text; tones: success/danger/warning/info/running/timeout/infra/neutral/sample/brand.
- `statusBadge(status)` / `qualityBadge(task)` / `validationBadge()`.
- `barChart(rows, total)` — CSS horizontal bars, no chart library.
- `generationLineChart(rows, days, width)` — hand-built SVG line chart sized to the measured host width; UTC daily buckets, integer ticks, peak marker, native tooltips. No chart dependency.
- `taskStatusDonut(rows)` / `performanceMetrics(rows)` — SVG donut + legend and a 2×2 metric grid, both driven by task records and report snapshots.
- `mountAnalyticsCharts()` — re-measures the activity chart host after render, debounced window resize, and sidebar collapse so SVG text keeps its CSS size.
- `patchBlock(patch)` — syntax-highlighted diff (add/del/hunk/meta lines).
- `table.wrap` + `data-table` — desktop table, mobile reflow to `data-label` cards (auto-applied via `enhanceTables()`).
- `detailsGrid([label, value, mono?])` — `<dl class="detail-grid">` 2-col responsive.
- `simpleList`, `checkList`, `callout`, `emptyState`, `skeleton`.
- `icon(name, size)` — inline SVG.
- `toast(text, kind)` — ephemeral notification.
- All timestamps rendered via `formatTimestamp()` (UTC, en-GB locale). Durations via `formatDuration()`.

## Accessibility
- Skip link, ARIA labels on nav, dialogs, buttons, inputs.
- `:focus-visible` ring (light gold, 2 px offset); inputs take a gold focus border.
- Live regions: statusbar message, toast region.
- Dialogs use native `<dialog>` with `::backdrop`.
- Status never color-only: dot glyph + text label in every badge.
- Reduced motion honored.
- Tables reflow to accessible card layout on mobile.

## Validation Results
Run against the live server at `http://127.0.0.1:8001` with Playwright (Chromium), full data from the stored pipeline state, after the red/black/gold pass and dashboard analytics (`?v=0.4.1`).

- **Syntax**: `node --check frontend/assets/app.js` ✅
- **Contract tests**: `pytest tests/unit/test_app.py -q` → **19 passed** (tests untouched; `index.html` keeps the literal `CODEFORGE AI` string the suite asserts).
- **Console / page errors**: 0 across all 11 routes at 1440 px and the six checked routes at 390 px. The only console entry in the aborted-request test is the browser's expected `net::ERR_FAILED`; the app itself does not throw.
- **Horizontal overflow**: 11 routes × 1440 px + 6 routes × 390 px, plus dashboard at 1280/1024/768/390 — **none** overflow.
- **Analytics against live data**: chart shows 25 tasks on `3 Dec` (all stored `generated_at` values fall on that UTC day); donut reads Validated 1 / Failed 2 / Pending 22 / Other 0 with centre 25; metrics read 25 generated / 1 validated / 2 failed / 3 completed test runs. The 3 completed runs come from the three stored reports whose `body.tests.execution.finished_at` exists.
- **Range switching**: 7D / 30D / 90D each render the correct window, keep the `aria-pressed` state, and preserve the same real data. At 1440 px the chart is 1098×222; at 1024 px 716×222; at 390 px 340×192, with axis text held at 9.5 CSS px.
- **Analytics empty state**: fulfilled `/api/tasks` with `{items: []}` → "No generation activity", "No status data", and four `— / No data available` metric cells; no console errors, no overflow.
- **Analytics error state**: aborted `/api/tasks` → chart shows "Task records could not be loaded" with Retry, header banner lists `tasks: Failed to fetch`, metrics stay unavailable; no crash.
- **Missing timestamps**: synthetic tasks with `generated_at: null` and `"not-a-date"` are excluded from the series; the caption reports "2 without a timestamp excluded" while the donut and metrics still count all valid task records.
- **Analytics contrast**: minimum measured ratio for new labels/axes/captions is **4.57:1** on the panel surface (AA normal text); values/peak labels are 15.9:1.
- **Palette integrity**: computed styles on the live dashboard resolved **zero** legacy teal/coral/blue values; all accents come from the new tokens. No webfont or new dependency was added.
- **Contrast**: body text **16.9:1** on the ground; gold primary button ink **8.9:1**; table headers **4.85:1**; muted labels **4.67:1** on panels. Automated AA scan found **zero** text nodes below 4.5:1 (normal) / 3:1 (large) across all 11 routes at 1440 px and six routes at 390 px.
- **Neutral dominance**: pixel sample of the 1440 dashboard (every 4th pixel) — **94.1% neutral dark**, red 0.20%, gold 0.59%, green 0.49%, info blue-grey 0.69%; execution 93.8% dark; pipeline 92.5% dark. Mobile dashboard stays 87.6% dark with 3.8% gold (the single full-width primary CTA).
- **Interactive states**: primary button `#D6AD55` → `#E8C778` on hover; input focus border `#D6AD55`; focus ring light gold; selected rows 7.5% gold tint with a 2 px inset rail.
- **Deep links**: every route renders its own view and title on first load (`#/execution`, `#/tasks`, `#/reports`, …), with the matching sidebar item marked `aria-current="page"` and carrying the red active treatment.
- **Command palette**: `Ctrl+K` opens the palette, typing filters (`execu` → 1 result), `Enter` navigates, `Esc`, the close button and the backdrop all dismiss.
- **Log viewer**: "Latest saved log" and per-row log buttons load the real log text from `/api/tasks/{id}/logs/{test_id}?phase=…`; dialog closes with `Esc`/backdrop/close button.
- **Task picker**: switching task in the page header reloads reference, baseline, validation, logs, and the header subtitle; `task_34e513b402` shows the Gate 7 mismatch callout and 4 failure cards.
- **Filters**: task explorer and execution-history search/status/quality/sort filters keep their typed value and focus across re-renders.
- **Exports**: Reports JSON and CSV both download with server filenames (`codeforge-<task>-report.json|.csv`).
- **Sidebar**: desktop collapse persists across reload, stays reachable from the collapsed rail, and syncs `aria-label`/`aria-expanded`; mobile drawer opens from the topbar, closes on navigation, scrim, or `Esc`.
- **Demo mode**: `?demo=1` shows the sample-data banner, badge, and disables the repository selector; no API calls are made.
- **No dead controls**: DOM scan of `#main-content` across all routes found zero buttons/links without an action, form submit, or href.
- **Screenshots**: full-page captures for the dashboard at 1440/1280/1024/768/390, all 11 routes at 1440, and execution/pipeline/tasks/tests at 390 under `artifacts/`.

### Fixes found and shipped during verification
1. Deep links rendered Dashboard on first load — `state.route = routeFromHash()` now runs in `init()`.
2. Palette keyboard shortcut ignored uppercase `K` — comparison is now case-insensitive.
3. Typing in the palette did not filter — dedicated `input` listener calls `renderCommandResults()`.
4. Task picker `<select>` had no change handler — `handleChange` routes it to `chooseTask()`.
5. Header “Open log” had no test id and always showed “No log content loaded” — now targets the newest row that actually has a saved log.
6. Report export threw `downloadReport is not defined` — implemented against the existing download endpoint.
7. Sidebar toggle only toggled the mobile drawer and the toggle was hidden when collapsed — desktop now toggles `sidebar-collapsed` with persistence; the rail keeps a visible expand control.
8. Mobile drawer stayed open after tapping a nav link — sidebar link clicks now call `closeSidebar()`.
9. Long task titles in the header picker pushed the page wider than 390 px — picker/actions are constrained (`max-width:100%`, `min-width:0`).
10. Filters lost their value and focus on every keystroke — `restoreBindings()` re-applies state and selection after render.
11. Duplicate “Validation” column in execution history removed (task status already carries the validation outcome); table gains an empty state and an `Inspect` action that stays on the execution page.
12. `frontend/index.html` brand restored to `CODEFORGE AI` to satisfy the existing unit contract.
13. The task record's `execution_status` is actually the Gate 7 (`reference_tests`) verdict, not the raw test-process result — UI now labels it **Reference-tests gate** everywhere, while the stored run is labelled **Test run**. A warning callout explains the pass/fail mismatch (tests passed, but they also pass on the unfixed baseline).
14. Initial load landed on whichever task the API listed first (a failed one) — it now prefers a validated task when one exists, without hiding failures in the stats, history, or task explorer.

## Files Changed
| File | Change |
|------|--------|
| `frontend/index.html` | Shell markup; `theme-color` and favicon moved to the red/black palette; asset version `?v=0.4.1` |
| `frontend/assets/styles.css` | Red/black/gold token system + full component pass: sidebar/nav, topbar, stat strip, panels, tables, badges, buttons, tabs, forms, bars, pipeline, timeline, failure cards, dialogs, logs, toasts, responsive blocks, reduced motion. Added line-chart, donut, legend, metric-grid, and chart empty/loading styles |
| `frontend/assets/app.js` | Semantic accent tokens for status dots; Gate 7 / test-run labelling; validated-task landing preference. Added `analyticsRange` state, UTC day bucketing, responsive SVG line chart, status donut, performance metrics, range action, chart remount on render/resize/sidebar toggle. No route or API-shape changes |
| `DESIGN.md` | This document — palette, architecture, page map, dashboard analytics, execution/pipeline behavior, validation, known issues |
| `docs/FRONTEND_REDESIGN_AUDIT.md` | Audit, preserved features, implementation plan, validation plan |
| `.impeccable/surfaces/frontend-index-html.md` | Updated direction contract v2 with pinned palette and new routes |
| `artifacts/*.png` | Before/after screenshots (5 dashboard widths, 11 routes at 1440, execution/pipeline/tasks/tests at 390) |

## Backend / Tests / Infrastructure — Unchanged
- No modifications to `src/`, `tests/`, `.github/workflows/`, `config/`, `state/`, `repositories/`, `generated_tasks/`, `reports/`, `pyproject.toml`, `requirements*.txt`.
- All API calls use existing endpoints with identical shapes.
- CI frontend check (`node --check`) passes.
- Existing unit tests (`tests/unit/test_app.py`) untouched.

## Known Issues / Constraints
1. **Harbor package inconsistency**: Live `GET /api/harbor/packages` for `task_f67c2bb6c2` shows `execution_status: not_run` while its stored report records Harbor trial passed with reward `1.0`. UI displays both honestly; no reconciliation or invention.
2. **Local Docker/Harbor execution unavailable**: `docker_ready: false`, `harbor_execution: false`; trial buttons correctly disabled.
3. **Official Track 1 interface spec unavailable**: Implementation follows observed API contracts and product truth only.
4. **Impeccable detector not run locally** (requires CDP attach to running browser); craft-floor checks performed manually via Playwright DOM/overflow/console verification.
5. **Screenshots captured** under `artifacts/` for before/after comparison; before images use the earlier dark teal/coral theme. The model cannot raster-inspect PNGs, so visual conclusions rest on Playwright DOM, computed-style, contrast, pixel-sample, overflow, and console checks.
6. **Generation history is one day**: all 25 stored tasks have `generated_at` on 2026-12-03, so 7/30/90-day windows show the same single spike. The chart does not synthesize older activity; the other days render as real zeros. Ranges become more informative as new tasks accumulate.
7. **Generated is the donut total, not a slice**: the stored `generated` status is the pending state, so a separate Generated slice would double count. The centre shows the Generated total and the mutually exclusive slices are Validated, Failed, Pending, and Other.

## Screenshots Captured
| Viewport | Before | After |
|----------|--------|-------|
| 1440×1000 | `artifacts/before-dashboard-1440.png` | `artifacts/after-dashboard-1440.png` |
| 1280×1000 | — | `artifacts/after-dashboard-1280.png` |
| 1024×1000 | — | `artifacts/after-dashboard-1024.png` |
| 768×1000 | — | `artifacts/after-dashboard-768.png` |
| 390×1000 | — | `artifacts/after-dashboard-390.png` |
| 1440×1000 (all routes) | — | `artifacts/after-{route}-1440.png` |
| 390×844 (execution, pipeline, tasks, tests) | — | `artifacts/after-{route}-390.png` |
| Analytics detail | — | `artifacts/analytics-activity-1440.png`, `artifacts/analytics-grid-1440.png` |
| Analytics empty / error | — | `artifacts/dashboard-analytics-empty.png`, `artifacts/dashboard-analytics-error.png` |

All screenshots are full-page, CSS-pixel scale, PNG (analytics detail shots are element captures).