# Remaining Work Plan

Date: 2026-12-05
Branch: `feat/complete-test-validation-pipeline`
Previous audited HEAD: `a596b96676c15bd7e6fb67e3d0810bc99740575d`
Current hardening pass: working tree with changed-test extraction, strict baseline discrimination, quality scoring, target-scoped Harbor verifier scripts, package-hash binding, and an offline fixture E2E test. Its commit and CI result are recorded after push; nothing here is inferred from the previous HEAD.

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
| Harbor package generation and lint | VERIFIED | Original 25/25 packages generated and linted with 0 findings. `task_f67c2bb6c2` was regenerated with target-scoped verifier scripts and `package_hash`, then linted again with 0 findings (`harbor 0.25.0`). |
| JSON/CSV reporting | VERIFIED | JSON report plus flattened CSV with execution summary, gate evidence, baseline/reference statuses, failure reasons, and durations. |
| Saved log access | DONE | `GET /api/tasks/{task_id}/logs/{test_id}?phase=reference|baseline`, path-scoped to `generated_tasks/`. |
| Frontend | DONE | Real dashboard state, quality badges, distinct status badges, baseline comparison, report body preview, JSON/CSV downloads, demo records isolated behind `?demo=1`. |
| Tests and static checks | VERIFIED | `python -m pytest -q` -> 81 passed, 1 third-party warning; offline fixture E2E passed; `compileall` and `node --check` pass. |
| CI | PARTIAL | `.github/workflows/tests.yml` now includes the fixture E2E step and failure artifact upload. Previous HEAD `a596b966...` passed run `47406093998`; current pass CI is pending push. |

## Known bugs and quality findings

1. **Stored evidence predates the hardened extractor.**
   `task_34e513b402` has 3 stored feature rows and all 3 pass on the unfixed baseline. `task_c4dd0cd968` has 1 failed and 2 passed baseline rows. Strict Gate 7 correctly rejects both. Their old evidence was preserved; a read-only extraction check on `task_34e513b402` now selects only `test_sentinel_value_is_a_bare_object` as the discriminating feature row.
2. **Baseline comparison coverage is small.**
   Only 3 of 25 tasks have execution evidence. The remaining 259 reference rows are `not_run`.
3. **Older Harbor packages lack the new integrity fields.**
   Only regenerated `task_f67c2bb6c2` has `verification_targets` and `package_hash`. The other 24 records must be regenerated before relying on target-scoped verification or hash binding.
4. **No usable Docker daemon.**
   Harbor trial execution and reward verification remain blocked. No task is fully validated.
5. **Legacy mojibake.**
   Some old README/DEVELOPMENT_STATUS arrows and em dashes render incorrectly. Left alone to avoid noisy rewrites.

## Remaining work, prioritized

| Priority | Item | Status | Dependency / note |
| --- | --- | --- | --- |
| P0 | Run the full 269-row reference/baseline matrix in a trusted environment | BLOCKED | Needs an isolated host or container; the local subprocess runner is not a security sandbox. Record per-row evidence; do not prefill results. |
| P0 | Validate the full matrix with strict baseline discrimination | BLOCKED | Depends on the full run. Stored tasks that fail the stricter gate should be re-extracted deliberately, not patched to pass. |
| P1 | Harbor Docker/Oracle trial for a Gate-7-passed task | BLOCKED | `docker_installed=false`, `docker_ready=false`. Keep trial status `not_run` and reward `null`. |
| P1 | Regenerate the other 24 Harbor packages | DONE for one, remaining 24 | Needed for `verification_targets` and `package_hash` coverage. Regeneration replaces stale lint evidence; re-lint each package. |
| P1 | Push the current hardening commit and record current CI | PARTIAL | Previous HEAD was green; current tests pass locally. Do not claim CI for the new HEAD until the workflow finishes. |
| P2 | Containerize the local execution path for safe full-matrix runs | MISSING | Would remove the trusted-host requirement; not needed for the current Windows demo. |
| P2 | Re-extract selected tasks with outdated test plans | PARTIAL | Current extraction verified on one real task. Preserve old evidence unless replacement is intentional and documented. |
| P3 | PDF export | MISSING | JSON and CSV are complete. PDF needs a dependency decision. |
| P3 | Clean legacy mojibake in README/DEVELOPMENT_STATUS | MISSING | Cosmetic; do with an encoding-aware rewrite, not blind replacement. |

## Security and operational notes

- Local execution remains **disabled by default**. Enabling it runs arbitrary repository code in a subprocess and is **not a sandbox**.
- Catalogued repositories only, HTTPS, pinned commits; generated paths and task IDs are validated.
- Harbor execution is opt-in and requires a passed lint, a matching package hash, and a reachable Docker daemon.
- `state/`, `generated_tasks/`, and `reports/` are gitignored; real execution artifacts must not be committed.
- State writes are atomic; local executions are serialized by a non-blocking lock, and a concurrent request returns `409 test_execution_unavailable`.

## Definition of done for the remaining benchmark goal

A task is fully validated only when all eight gates pass: a valid task specification, reference artifacts, applicable solution and test patches, reconstructed evidence, a non-empty behavioural test plan, a reference run with every applicable feature/negative row failing on the unfixed baseline, and a Harbor trial with a numeric reward at or above threshold. Until then it stays `not_run` or `failed`, and the report must say so.
