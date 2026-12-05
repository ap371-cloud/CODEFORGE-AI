# Reference solutions and tests

Reference extraction turns a generated task into an auditable oracle: a production patch, a test patch, and a test plan. It does not run those tests. A row stays `not_run` until the execution stage records a real command, exit code, and timestamp.

## Inputs

- Task record from `state/pipeline.json`: `baseline_commit`, `evidence_commit`, `changed_files`, `test_files`.
- The pinned `pallets/click` checkout. Git commands are read-only; patches are applied only inside a disposable worktree.
- Artifact root: `generated_tasks/<task_id>/`.

`base_commit` is the parent of the evidence commit. Both SHAs must exist in the pinned checkout, and the evidence commit must still be an ancestor of the pinned baseline.

## Extraction

1. Split the evidence diff by path: production files become `solution.patch`, test files become `tests.patch`.
2. Reject an empty solution patch. An empty test patch is allowed and is treated as "no evidence test change".
3. Create a detached worktree at the baseline commit under `state/worktrees/<task_id>`.
4. Run `git apply --check` for both patches, then apply them for real.
5. Stage the touched files with `git add -A`. New files are untracked after `git apply`, so staging is required before the tree comparison.
6. Compare `git diff --cached --name-only <evidence_commit> -- <touched files>`. Any drift fails the extraction.
7. Parse the patched test files and keep only test functions whose behavioral body changed. Context-only functions, docstring-only edits, removed tests, uncollectable targets, and tests outside the changed-symbol map are recorded as diagnostics instead of behavior rows. `pytest.raises` with no other assertion becomes a negative row; mixed raises/assertion tests stay feature rows. Class-qualified targets are preserved. Each touched test file also gets one regression row.
8. Remove the worktree and persist the artifacts.

The worktree is always removed in a `finally` block, including failed checks. The repository checkout itself is never modified.

## Artifacts

```
generated_tasks/<task_id>/
  solution.patch   # production change only
  tests.patch      # evidence test change, may be empty
  metadata.json    # provenance, checks, plan, timestamps
```

`metadata.json` records the task id, repository id, baseline and evidence SHAs, changed/test files, artifact paths, the five checks, and `prepared_at`. The API response also includes the full `patch` text and the `tests` plan.

## Checks

Every extracted task records these checks:

| Check | Meaning |
| --- | --- |
| `solution_patch_present` | The production diff is non-empty |
| `tests_patch_present` | The test diff is non-empty |
| `solution_applies_at_base` | `git apply --check` succeeds at the baseline |
| `tests_apply_at_base` | The test patch also applies at the baseline |
| `patched_tree_matches_evidence` | The applied patches reproduce the evidence commit exactly for all touched files |

The tree check is not a test run. It proves that the oracle patches represent the historical change; it does not prove that the tests pass at that commit.

## Extraction diagnostics

Every test plan includes `diagnostics` with `context_only`, `docstring_only`, `removed_tests`, `not_collectable`, `missing_targets`, and `unmapped_tests`. These arrays explain why a changed test file did not produce a behavioral row. A non-empty feature/negative plan is required for Gate 6; a regression-only plan fails Gate 6 because it cannot demonstrate the missing behavior.

## API and CLI

`POST /api/tasks/{task_id}/reference` extracts and persists a reference. The call is synchronous and idempotent: re-extraction replaces the saved artifacts and test plan.

`GET /api/tasks/{task_id}/reference` returns the stored reference plus the current test plan. It does not re-extract.

| Case | Status | `error.code` |
| --- | --- | --- |
| Unknown task on `POST` | 404 | `task_not_found` |
| Task has no extractable source or test files | 409 | `reference_unavailable` |
| Evidence and baseline do not reconstruct | 409 | `reference_unavailable` |
| Git or checkout failure | 502 | `git_failed` |
| No reference stored on `GET` | 404 | `reference_not_found` |
| Stored patch file is missing on `GET` | 500 | `reference_artifact_missing` |

CLI:

```
python -m codeforge.main reference task_34e513b402
python -m codeforge.main reference --limit 25
```

## Real run on 2026-12-03

- Tasks processed: 25 of 25.
- Tasks with all five checks passing: 25.
- Test plan rows: 269 total — 202 feature, 42 regression, 25 negative.
- Rows executed: 0 at extraction time. Later local runs populated 10 reference rows and 7 baseline rows.
- No task status changed by extraction; no task became `validated`.

The stored 269-row plan predates the extraction hardening. New extraction is covered by tests and was checked read-only against `task_34e513b402`, where only the discriminating `test_sentinel_value_is_a_bare_object` remains a feature row. Existing evidence was preserved rather than silently re-extracted.

## Limits and safety

- No language model writes the reference. It is a git diff between two real commits.
- Extraction checks patch applicability and tree identity, not test outcomes.
- Running tests is a separate, opt-in stage because repository tests execute arbitrary Python. It is not a security sandbox.
- A passing reference test run is one validation gate. It does not mark the task validated while other gates are missing.
- Harbor packages contain the oracle patches, but package generation is not a Harbor execution result. Reward stays `null` unless Docker actually runs the package. The frozen `task_f67c2bb6c2` package later ran in CI Docker and earned reward `1.0`; the other 24 rewards remain `null`.
- Patch files must be written with LF line endings and read without trimming; otherwise git apply rejects context lines.
