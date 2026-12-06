# Frontend architecture — Phase 1/2

## Stack and delivery model

The interface is a static single-page application served by Python. There is no Node build step: `frontend/index.html`, `frontend/assets/styles.css`, and `frontend/assets/app.js` are the production artifacts. The Python backend will serve the same directory and add `/api/*` endpoints.

Prototype preview: `python -m http.server 8765 --bind 127.0.0.1` from `frontend/`, then open `http://127.0.0.1:8765/index.html?demo=1`.

The `?demo=1` flag is the only way sample data is activated. Without it, the app calls `/api/meta`; if the backend is unavailable it renders an explicit error state and no sample numbers.

## Structure

| File | Responsibility |
| --- | --- |
| `frontend/index.html` | Shell: sidebar navigation, top bar, data-mode badge, prototype banner, main content mount, status bar. |
| `frontend/assets/styles.css` | Design tokens, layout, components, responsive rules, focus and reduced-motion handling. |
| `frontend/assets/app.js` | Route table, sample-mode adapter, state, render functions, event delegation, API calls. |
| `docs/API_CONTRACTS.md` | Request/response shapes consumed by the frontend. |

## Visual system

Graphite ground `#101010`, panels and sidebar `#171717`, elevated controls `#202020`, subtle surfaces and internal hairlines `#262626`, structural borders `#353535`. Brand red `#C62836` marks identity, the active navigation rail, and failure evidence; gold `#D6AD55` is reserved for primary actions, selection, focus, links, and the workspace glyph. Success `#55B987`, warning `#D6AD55`, failure `#D45B61`, information `#91A9B8`. Status is always text plus colour, never colour alone. Compact 5 px controls and 7 px panels, hairline borders, system sans for UI, and monospace for commit hashes, commands, counts, and evidence. No gradients (beyond the loading shimmer), glass, glow, decorative icon tiles, or fabricated statistics.

## Page responsibilities

1. **Dashboard** — candidate/validated/failed counts derived from response arrays, pinned baseline, eight-step validation rail, repository snapshot, and an honest empty execution history.
2. **Repositories** — HTTPS GitHub URL validation, registered repository table, analysis/identity record. Analysis claims come only from backend data.
3. **Task Discovery** — search and category filtering, candidate selection, duplicate badge, evidence commit detail, and a link into generation.
4. **Task Generation** — selected-candidate queue, requirement preview, acceptance criteria, instruction preview. Generate button is disabled until `capabilities.pipeline` is true.
5. **Reference Solution** — patch diff, changed files, and verification states. All verification badges remain `not_run` until real evidence exists.
6. **Test Management** — feature, regression, and negative/boundary tabs with behaviour-focused test rows and last-run status.
7. **Harbor Execution** — task package schema/lint/execution table, reward column, copyable lint command, and real execution history with status, reward, environment, run ID, timestamps, evidence URL, detail, and logs when a trial exists.
8. **Reports** — report table, JSON preview, and JSON export that downloads the exact report object. Prototype filename is prefixed `sample-`.

## Interaction model

- Hash routing (`#/dashboard` … `#/reports`) keeps navigation shareable and works on a static server.
- One delegated click/input/change/submit layer updates state; filters and selection update only the affected region so focus is preserved.
- Production requests are issued once per load via `Promise.allSettled`, so one failing endpoint does not erase unrelated data.
- Every action has a defined state: loading, success, empty, error, or explicitly disabled with a title explaining why.

## Verification performed (2026-12-03)

- `node --check frontend/assets/app.js` — passed.
- Playwright navigation through all eight routes — each rendered its expected heading and content region.
- Discovery: search reduced 6 rows to 1, selection count updated to 1, detail panel rendered 6 fields.
- Tests: switching to the negative tab rendered 2 negative tests.
- Repository URL validation rejected `ftp://` with an explicit message.
- Desktop 1440×900 and mobile 390×844: zero horizontal overflow; mobile navigation visible.
- Console in prototype mode: 0 errors, 0 warnings. The only earlier error (`favicon.ico` 404) was fixed with an inline SVG icon.
- Impeccable mechanical detector: first pass found low-contrast dim text and 10–11px labels; after raising dim text to `#7c8a94` and all small type to 12px, detector returned an empty findings array.
- Without `?demo=1`, the page shows `BACKEND OFFLINE` and `Backend unreachable` — sample data is not mixed into production state.

## Known frontend limitation

The Generate and Run pipeline buttons are intentionally disabled until backend capability flags are true. Screenshots are stored under `.impeccable/review/` as review evidence; this model could not visually inspect raster files directly, so verification relied on accessibility snapshots, computed layout measurements, and the mechanical detector.
