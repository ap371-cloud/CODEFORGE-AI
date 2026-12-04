# Remaining Work Plan

Date: 2026-12-05
Branch: `feat/complete-test-validation-pipeline` (latest checked implementation HEAD `c7b9f2c1a9c85b3e58486c675a45891b796b75ee`)

## Status key

- **DONE** - implemented and exercised in this workspace.
- **VERIFIED** - executed with recorded evidence, not just unit tests.
- **PARTIAL** - implemented but not exercised across the full data set, or with a known gap.
- **MISSING** - not implemented.
- **BLOCKED** - cannot be completed in this environment.

## What already exists

| Area | State | Evidence / note |
| --- | --- | --- |
| Repository analysis, discovery, deterministic generation | VERIFIED | Real `pallets/click` run: 529 commits scanned, 25 candidates accepted, 25/25 tasks generated. |
| Reference extraction and test planning | VERIFIED | 25/25 references, 269 test-plan rows. |
| Local reference-test execution | VERIFIED | Disposable worktree, env filtering, per-test timeout, bounded logs, total budget. 3 tasks executed, 10 reference rows passed. |
| Baseline-vs-reference comparison | DONE / PARTIAL | Feature tests run on the unfixed tree before the solution patch. 7 baseline rows captured: 2 failed, 5 passed. Only 3 of 25 tasks exercised. |
| Eight-gate validation | DONE / VERIFIED | Gate 7 requires a reference pass plus baseline evidence showing feature tests fail before the fix. Verified on 3 tasks; missing evidence stays `not_run`. |
| Execution status model | DONE | `passed`, `failed`, `timeout`, `not_run`, `skipped`, `infrastructure_error`. Timeouts and environment failures are not reported as assertion failures. |
| Harbor package generation and lint | VERIFIED | 25/25 packages generated, 25/25 lint passed, 0 findings (`harbor 0.25.0`). |
| JSON/CSV reporting | VERIFIED | JSON report plus flattened CSV with execution summary, gate evidence, baseline/reference statuses, failure reasons, and durations. |
| Saved log access | DONE | `GET /api/tasks/{task_id}/logs/{test_id}?phase=reference\|baseline`, path-scoped to `generated_tasks/`. |
| Frontend | DONE | Eight routes; distinct status badges; baseline comparison table; log links; demo records isolated behind `?demo=1`. |
| Tests and static checks | VERIFIED | `python -m pytest -q` -> 73 passed, 1 third-party warning; `compileall` and `node --check` pass. |
| CI | VERIFIED for current audited HEAD | Latest checked HEAD `c7b9f2c1a9c85b3e58486c675a45891b796b75ee`: push run `47406246312` and PR run `47406252938` both completed successfully. |

## Known bugs and quality findings

1. **Extracted feature tests do not always distinguish the baseline.**
   `task_34e513b402` has 3 feature rows and all 3 pass on the unfixed baseline. Gate 7 correctly reports `failed` with "Feature tests passed on the unfixed baseline, so they do not demonstrate the missing behaviour". This is a benchmark-quality limitation in feature-test extraction, not a validator bug; forcing it to pass would be dishonest.
2. **Baseline comparison coverage is small.**
   Only 3 of 25 tasks have execution evidence. The remaining 259 reference rows are `not_run`.
3. **README/DEVELOPMENT_STATUS contain legacy non-ASCII mojibake.**
   Content is readable but some old arrows/em dashes render incorrectly. Not touched by this pass to avoid noisy rewrites.

## Remaining work, prioritized

| Priority | Item | Status | Dependency / note |
| --- | --- | --- | --- |
| P0 | Confirm compatibility with the exact participant-provided starter repository and task interface | NOT VERIFIED | The repository evidence currently documents a `pallets/click` run. Compare against the challenge dashboard's supplied repository/interface; do not claim compliance until checked. Requires the official starter link/spec if it is not already available locally. |\n| P0 | Run the full 269-row reference/baseline matrix in a trusted environment | PARTIAL / BLOCKED | Needs an isolated host or container; the local subprocess runner is not a security sandbox. Record per-row evidence; do not prefill results. |
| P0 | Validate full matrix with baseline discrimination | BLOCKED | Depends on the full run and on fixing feature-test extraction where baseline passes. |
| P1 | Improve feature-test extraction for commits whose tests also pass before the fix | MISSING | Investigate `task_34e513b402`; prefer tests that reference the removed/changed symbol directly. Track as benchmark quality. |
| P1 | Harbor Docker/Oracle trial execution | BLOCKED | `docker_installed=false`, `docker_ready=false`. No trial, reward, or fully validated task is claimed. |
| P1 | Verify one real Harbor reward in Docker | BLOCKED | Same Docker dependency. |
| P2 | Containerize the local execution path for safe full-matrix runs | MISSING | Would remove the trusted-host requirement; not needed for the current Windows demo. |
| P2 | Frontend polish for baseline/failure detail | PARTIAL | Baseline table and badges exist; richer per-gate diagnostics could be added. |
| P3 | PDF export | MISSING | JSON and CSV are complete. PDF needs a dependency decision. |
| P3 | Clean legacy mojibake in README/DEVELOPMENT_STATUS | MISSING | Cosmetic; do with an encoding-aware rewrite, not blind replacement. |
| P4 | CI for latest checked HEAD | DONE | Push run `47406246312` and PR run `47406252938` both completed successfully for `c7b9f2c1a9c85b3e58486c675a45891b796b75ee`. |
| P4 | PR #1 description refresh | DONE after update | Keep evidence and limitations accurate; do not merge. |

## Security and operational notes

- Local execution remains **disabled by default**. Enabling it runs arbitrary repository code in a subprocess and is **not a sandbox**.
- Catalogued repositories only, HTTPS, pinned commits; generated paths and task IDs are validated.
- Harbor execution is opt-in and requires a passed lint plus a reachable Docker daemon.
- `state/`, `generated_tasks/`, and `reports/` are gitignored; real execution artifacts must not be committed.
- State writes are atomic; local executions are serialized by a non-blocking lock, and a concurrent request returns `409 test_execution_unavailable`.

## Definition of done for the remaining benchmark goal

A task is only fully validated when all eight gates pass, including a passed reference run, baseline evidence that feature tests fail before the fix, and a passed Harbor trial with a numeric reward at or above threshold. Until then it stays `not_run` or `failed`, and the report must say so.
