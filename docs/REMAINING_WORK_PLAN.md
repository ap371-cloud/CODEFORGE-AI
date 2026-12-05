# Remaining Work Plan

Date: 2026-12-05
Branch: `feat/complete-test-validation-pipeline`
Previous audited HEAD: `a596b96676c15bd7e6fb67e3d0810bc99740575d`
Current code HEAD: `464f17d` (`Parse Harbor 0.25 eval reward stats`), with Tests and Harbor Oracle CI green
Docs/frontend reconciliation: `a4c4edb`; docs metadata: `2a1399e`. Tests runs `47419989179` and `47420307374` passed. Harbor Oracle is path-filtered and last ran for `464f17d`.

## Status key

- **DONE** - implemented and exercised in this workspace.
- **VERIFIED** - executed with recorded evidence, not just unit tests.
- **PARTIAL** - implemented but not exercised across the full data set, or with a known gap.
- **BLOCKED** - cannot be completed in this environment.
- **MISSING** - not implemented.

## What already exists

| Area | State | Evidence / note |
| --- | --- | --- |
| Repository analysis, discovery, deterministic generation | VERIFIED | Real `pallets/click` run: 529 commits scanned, 25 candidates accepted, 25/25 tasks generated. Current generator links added/modified tests and the baseline-discrimination criterion. |
| Task quality assessment | DONE / VERIFIED | Real diff symbols and test targets; 25 assessed: 9 strong, 12 weak, 4 rejected. `quality` CLI backfill is non-destructive. |
| Reference extraction and test planning | VERIFIED | 25/25 references, 269 stored plan rows. Hardened extractor excludes context-only/docstring-only edits and records diagnostics. |
| Local reference-test execution | VERIFIED (sample) | Disposable worktree, env filtering, per-test timeout, bounded logs, total budget. 3 tasks executed, 10 reference rows passed. |
| Baseline-vs-reference comparison | DONE / PARTIAL | Feature and negative targets run on the unfixed tree before the solution patch. 7 baseline rows: 2 failed, 5 passed. Only 3 of 25 tasks exercised. |
| Eight-gate validation | DONE / VERIFIED (sample) | Gate 7 requires a reference pass and every applicable feature/negative row to fail on baseline. Partial or all-pass baselines fail. Verified on 3 tasks. |
| Execution status model | DONE | `passed`, `failed`, `timeout`, `not_run`, `skipped`, `infrastructure_error`. Timeouts and environment failures are not reported as assertion failures. Task `execution_status` follows Gate 7 after validation. |
| Harbor package generation and lint | VERIFIED | All 25 packages regenerated with target-scoped verifier scripts, `package_hash`, and `verification_targets`; 25/25 lint passed with 0 findings (`harbor 0.25.0`). |
| Harbor Docker/Oracle trial | VERIFIED (one task, CI Docker) | Frozen `task_f67c2bb6c2` package ran in GitHub Actions Docker: 1/1 trial completed, reward `1.0`, package hash matched, Trial summary/logs persisted. Local Docker is still unavailable. |
| JSON/CSV reporting | VERIFIED | JSON report plus flattened CSV with execution summary, gate evidence, baseline/reference statuses, failure reasons, and durations. |
| Saved log access | DONE | `GET /api/tasks/{task_id}/logs/{test_id}?phase=reference\|baseline`, path-scoped to `generated_tasks/`. |
| Frontend | DONE | Real dashboard state, quality badges, distinct status badges, baseline comparison, report body preview, JSON/CSV downloads, demo records isolated behind `?demo=1`. |
| Tests and static checks | VERIFIED | `python -m pytest -q` -> 85 passed, 1 third-party warning; offline fixture E2E passed; `compileall` and `node --check` pass. |
| CI | VERIFIED | Tests run `47418068903` and Harbor Oracle run `47418068805` passed for `464f17d`; docs/frontend Tests runs `47419989179` and `47420307374` passed. |

## Known bugs and quality findings

1. **Stored evidence predates the hardened extractor.**
   `task_34e513b402` has 3 stored feature rows and all 3 pass on the unfixed baseline. `task_c4dd0cd968` has 1 failed and 2 passed baseline rows. Strict Gate 7 correctly rejects both. Their old evidence was preserved; a read-only extraction check on `task_34e513b402` now selects only `test_sentinel_value_is_a_bare_object` as the discriminating feature row.
2. **Baseline comparison coverage is small.**
   Only 3 of 25 tasks have execution evidence. The remaining 259 reference rows are `not_run`.
3. **Only one Harbor trial has run.**
   All 25 packages now have `verification_targets` and `package_hash`, but only `task_f67c2bb6c2` has a real Docker/Oracle reward. The other 24 still need trials before they can be fully validated.
4. **No usable local Docker daemon.**
   Local Harbor execution remains blocked without a reboot. The real trial ran on CI Docker, so `task_f67c2bb6c2` is fully validated; the other 24 tasks have no trial evidence.
5. **Legacy mojibake.**
   Some old README/DEVELOPMENT_STATUS arrows and em dashes render incorrectly. Left alone to avoid noisy rewrites.

## Remaining work, prioritized

| Priority | Item | Status | Dependency / note |
| --- | --- | --- | --- |
| P0 | Confirm compatibility with the exact participant-provided starter repository and task interface | NOT VERIFIED | The repository evidence currently documents a `pallets/click` run. Compare against the challenge dashboard's supplied repository/interface; do not claim compliance until checked. Requires the official starter link/spec if it is not already available locally. |
| P0 | Run the full 269-row reference/baseline matrix in a trusted environment | BLOCKED | Needs an isolated host or container; the local subprocess runner is not a security sandbox. Record per-row evidence; do not prefill results. |
| P0 | Validate the full matrix with strict baseline discrimination | BLOCKED | Depends on the full run. Stored tasks that fail the stricter gate should be re-extracted deliberately, not patched to pass. |
| P1 | Harbor Docker/Oracle trial for a Gate-7-passed task | DONE / VERIFIED (CI) | `task_f67c2bb6c2`: 1/1 trial, reward `1.0`, package hash matched, artifacts persisted. Local Docker remains blocked. |
| P1 | Verify one real Harbor reward in Docker | DONE / VERIFIED (CI) | Reward `1.0` on GitHub Actions run `47418068805`. Do not present it as local Docker readiness. |
| P1 | Run Oracle trials for the other 24 regenerated packages | NOT RUN | Packages and lint are ready; Docker trials still require a Docker-capable runner. No reward exists for these 24. |
| P1 | Regenerate the other 24 Harbor packages | DONE | All 25 packages now carry `verification_targets` and `package_hash`; all 25 lint passed with 0 findings. |
| P1 | Push the current hardening commit and record current CI | DONE for code and docs | Tests `47418068903` and Harbor Oracle `47418068805` passed for `464f17d`; docs/frontend Tests `47419989179` passed for `a4c4edb`, and docs metadata Tests `47420307374` passed for `2a1399e`. |
| P1 | Enable local Docker/Harbor execution | BLOCKED | Requires reboot/WSL virtualization activation and an admin shell; the user declined reboot. Use CI Docker for trial evidence until then. |
| P2 | Improve feature-test extraction for commits whose tests also pass before the fix | DONE / PARTIAL | Hardened extractor excludes context-only/docstring-only changes and selects changed-symbol tests; verified on `task_34e513b402`, but stored tasks were not overwritten. |
| P2 | Containerize the local execution path for safe full-matrix runs | MISSING | Would remove the trusted-host requirement; not needed for the current Windows demo. |
| P2 | Re-extract selected tasks with outdated test plans | PARTIAL | Current extraction verified on one real task. Preserve old evidence unless replacement is intentional and documented. |
| P3 | PDF export | MISSING | JSON and CSV are complete. PDF needs a dependency decision. |
| P3 | Clean legacy mojibake in README/DEVELOPMENT_STATUS | MISSING | Cosmetic; do with an encoding-aware rewrite, not blind replacement. |
| P4 | CI for code HEAD `464f17d` | DONE | Tests `47418068903` and Harbor Oracle `47418068805` passed. |
| P4 | CI for docs/frontend reconciliation commit | DONE | Tests runs `47419989179` (`a4c4edb`) and `47420307374` (`2a1399e`) passed; Harbor Oracle is path-filtered and did not rerun for docs-only changes. |
| P4 | PR #1 description refresh | DONE after update | Keep evidence and limitations accurate; do not merge. |

## Security and operational notes

- Local execution remains **disabled by default**. Enabling it runs arbitrary repository code in a subprocess and is **not a sandbox**.
- Catalogued repositories only, HTTPS, pinned commits; generated paths and task IDs are validated.
- Local Harbor execution is opt-in and requires a passed lint, a matching package hash, and a reachable Docker daemon. CI runs a frozen fixture package in Docker, not arbitrary host code.
- `state/`, `generated_tasks/`, and `reports/` are gitignored; real execution artifacts must not be committed.
- State writes are atomic; local executions are serialized by a non-blocking lock, and a concurrent request returns `409 test_execution_unavailable`.

## Definition of done for the remaining benchmark goal

A task is fully validated only when all eight gates pass: a valid task specification, reference artifacts, applicable solution and test patches, reconstructed evidence, a non-empty behavioural test plan, a reference run with every applicable feature/negative row failing on the unfixed baseline, and a Harbor trial with a numeric reward at or above threshold. `task_f67c2bb6c2` now meets that definition with CI Docker evidence. The other 24 have regenerated packages but still need real trials; until then they stay `not_run` or `failed`, and the report must say so.
