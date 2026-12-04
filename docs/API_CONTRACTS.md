# API contracts

These contracts describe the live API. The frontend uses the same response shapes through an explicit `?demo=1` adapter, so sample mode does not require a second backend implementation.

## Conventions

- Base path: `/api`
- Content type: `application/json`
- Errors: `{ "error": { "code": string, "message": string, "details": object|null } }`
- Every collection response contains `items` and `source`.
- `source` is `"pipeline"` for real results. Prototype fixtures are served only when the page URL contains `?demo=1`; they are labelled `source: "sample"`.
- Timestamps are ISO 8601 UTC strings. Unknown values are `null`, never invented.

## Core shapes

### Meta

`GET /api/meta`

```json
{
  "product": "CodeForge AI",
  "version": "0.1.0",
  "harbor_version": "0.25.0",
  "demo_mode": false,
  "runtime": {
    "cli_installed": true,
    "cli_version": "0.25.0",
    "version_matches": true,
    "lint_ready": true,
    "docker_installed": false,
    "docker_ready": false,
    "execution_enabled": false,
    "execution_ready": false,
    "required_version": "0.25.0"
  },
  "capabilities": {
    "pipeline": false,
    "repository_analysis": true,
    "discovery": true,
    "task_generation": true,
    "reference_solutions": true,
    "test_execution": true,
    "local_test_execution_enabled": false,
    "eight_gate_validation": true,
    "harbor_package_generation": true,
    "harbor_lint": true,
    "harbor_execution": false
  }
}
```

Capabilities report what is implemented in this build. `repository_analysis`, `discovery`, `task_generation`, `reference_solutions`, `test_execution`, `eight_gate_validation`, and `harbor_package_generation` are true because those code paths are real. `local_test_execution_enabled`, `harbor_lint`, and `harbor_execution` report runtime readiness, not implementation intent. On this machine `harbor_lint` is true because Harbor CLI `0.25.0` is installed; `harbor_execution` stays false until the operator opts in and a local Docker daemon is reachable. `pipeline` stays false in the local runtime for the same reason. A real Oracle trial has been recorded for `task_f67c2bb6c2` from CI Docker, but that does not make local Docker ready.

### Repository

`GET /api/repositories`

```json
{
  "items": [
    {
      "id": "click",
      "url": "https://github.com/pallets/click",
      "name": "pallets/click",
      "analysis_status": "not_analyzed|analyzing|analyzed|failed",
      "baseline_commit": null,
      "source_dirs": [],
      "test_dirs": [],
      "dependencies": [],
      "analysis": {},
      "local_path": null,
      "checked_at": null
    }
  ],
  "source": "pipeline"
}
```

`POST /api/repositories` body: `{ "url": string }`. The URL must be HTTPS on an allowed host and must match an entry in `config/repository.yaml`; arbitrary repositories are rejected before any network work.

The call is synchronous: it clones if the checkout is missing, verifies `origin`, detaches at the pinned baseline commit, re-checks the working tree, and analyzes the result. Response: the repository object above.

| Case | Status | `error.code` |
| --- | --- | --- |
| Missing body or URL | 400 | `invalid_repository_url` |
| Non-HTTPS or unapproved host | 400 | `invalid_repository_url` |
| Valid GitHub URL not in the catalog | 400 | `unsupported_repository` |
| Pinned checkout has tracked changes | 409 | `repository_dirty` |
| Git clone/checkout/identity failure | 502 | `git_failed` |

`analysis` is a summary produced by the AST/scan pass:

```json
{
  "module_count": 91,
  "class_count": 178,
  "function_count": 1915,
  "source_module_count": 31,
  "source_class_count": 91,
  "source_function_count": 671,
  "primary_source_dir": "src/click",
  "files_seen": 179,
  "files_parsed": 91,
  "files_skipped": 88,
  "truncated": false,
  "third_party_imports": ["typing_extensions"],
  "dependency_groups": {"tests": ["pytest"], "dev": ["ruff"]},
  "entry_points": [],
  "test_command": "python -m pytest",
  "syntax_errors": [],
  "metadata_errors": []
}
```

Counts include test and example modules; the `source_*` fields exclude test files and `docs/`. `baseline_commit` is always the SHA that `git rev-parse HEAD` returned after checkout, never a branch name.

### Candidates

`GET /api/candidates?repository_id=click&category=&query=`

```json
{
  "items": [
    {
      "id": "task_001",
      "repository_id": "click",
      "title": string,
      "summary": string,
      "category": string,
      "difficulty": "easy|medium|hard",
      "evidence_commit": string,
      "base_commit": string,
      "duplicate_of": null,
      "evidence_paths": string[],
      "evidence": {
        "commit_date": string,
        "subject": string,
        "source_files": string[],
        "test_files": string[],
        "source_additions": number,
        "source_deletions": number,
        "test_additions": number,
        "test_deletions": number,
        "source_churn": number,
        "test_churn": number
      },
      "checks": [{ "name": string, "passed": boolean, "detail": string }],
      "selection_state": "unselected|selected"
    }
  ],
  "source": "pipeline"
}
```

`evidence_commit` is the real commit that introduced the tested behaviour, and `base_commit` is its parent, i.e. the baseline a generated task would start from. `evidence_paths` lists the changed production and test files. `checks` records the structural checks that passed before the candidate was accepted.

### Discovery

`POST /api/discovery` body: `{ "repository_id": "click", "limit": 25 }`. `limit` is clamped to 1–100 and defaults to 25. The repository must already be registered and analyzed.

Discovery runs synchronously: it verifies the pinned checkout, re-analyzes the tree, walks the baseline history, and replaces that repository's candidate set. Response:

```json
{
  "items": [ ...candidate objects... ],
  "stats": {
    "commits_scanned": 529,
    "accepted": 25,
    "duplicates": 1,
    "skipped": {
      "no_source_change": 309,
      "no_test_change": 89,
      "excluded_message": 12,
      "too_large_or_deletion_only": 16,
      "too_small": 3
    }
  },
  "source": "pipeline"
}
```

Unknown or unanalyzed repository returns `409 repository_not_ready`. Git failures return `502 git_failed`.

`POST /api/candidates/selection` body: `{ "ids": string[] }`. Response: `{ "selected": string[] }`.

### Tasks

`GET /api/tasks`

```json
{
  "items": [
    {
      "id": "task_34e513b402",
      "title": string,
      "status": "draft|generated|validated|failed",
      "repository_id": "click",
      "candidate_id": "cand_34e513b402",
      "baseline_commit": string,
      "evidence_commit": string,
      "category": string,
      "difficulty": "easy|medium|hard",
      "requirements": string[],
      "acceptance_criteria": string[],
      "constraints": string[],
      "expected_behaviour": string,
      "instruction": string,
      "technical_context": string[],
      "changed_files": string[],
      "test_files": string[],
      "execution_status": "passed|failed|timeout|infrastructure_error|not_run|skipped",
      "quality": {
        "classification": "strong|weak|rejected",
        "quality_score": number,
        "evidence_completeness": number,
        "diversity_score": number,
        "specificity_score": number,
        "changed_symbols": string[],
        "test_targets": string[],
        "feature_tests": number,
        "negative_tests": number,
        "baseline_passed": string[],
        "duplicate_of": string|null,
        "duplicate_similarity": number|null,
        "rejection_reasons": string[],
        "assessed_from": "git_diff_and_test_plan"
      },
      "generated_at": string
    }
  ],
  "source": "pipeline"
}
```

`POST /api/tasks/generate` body: `{ "repository_id": "click", "candidate_ids": string[] }`. `candidate_ids` must be non-empty and contain known candidate ids. Generation is deterministic and idempotent per candidate: an existing task for the same candidate is replaced, and its validation/test records are cleared.

| Case | Status | `error.code` |
| --- | --- | --- |
| Empty or malformed `candidate_ids` | 400 | `invalid_request` |
| Repository not analyzed | 409 | `repository_not_ready` |
| Unknown candidate id | 404 | `candidate_not_found` (`details.missing`) |
| No candidates discovered yet | 409 | `no_candidates` |
| Git read failure | 502 | `git_failed` |

Response: `{ "items": [ ...task objects... ], "source": "pipeline" }`. Generation does not execute tests and never sets `status: "validated"`.

### Reference solutions and tests

`POST /api/tasks/{task_id}/reference` extracts the oracle from the task's evidence diff. It writes `generated_tasks/<task_id>/solution.patch`, `tests.patch`, and `metadata.json`, applies both patches in a disposable worktree, and verifies that the patched files match the evidence commit. Response:

```json
{
  "task_id": "task_34e513b402",
  "repository_id": "click",
  "baseline_commit": string,
  "evidence_commit": string,
  "changed_files": string[],
  "test_files": string[],
  "artifacts": {
    "solution_patch": string,
    "tests_patch": string,
    "metadata": string
  },
  "checks": [{ "name": string, "passed": boolean, "detail": string }],
  "prepared_at": string,
  "patch": string,
  "tests": {
    "feature": [{ "id": string, "name": string, "file": string, "class_name": string|null, "expected": string, "status": "not_run", "changed_symbols": string[], "mixed_assertions": boolean }],
    "regression": [{ "id": string, "name": string, "file": string, "expected": string, "status": "not_run" }],
    "negative": [{ "id": string, "name": string, "file": string, "class_name": string|null, "expected": string, "status": "not_run" }],
    "diagnostics": {
      "context_only": string[],
      "docstring_only": string[],
      "removed_tests": string[],
      "not_collectable": string[],
      "missing_targets": string[],
      "unmapped_tests": string[]
    },
    "source": "pipeline",
    "prepared_at": string
  }
}
```

`GET /api/tasks/{task_id}/reference` returns the stored reference and its current test plan without re-extracting. Extraction proves patch applicability and tree identity; it does not execute tests. Every test row starts as `not_run`.

| Case | Status | `error.code` |
| --- | --- | --- |
| Unknown task on `POST` | 404 | `task_not_found` |
| No extractable source/test files, or empty solution patch | 409 | `reference_unavailable` |
| Patch does not apply or patched tree drifts from evidence | 409 | `reference_unavailable` |
| Git checkout/worktree failure | 502 | `git_failed` |
| No stored reference on `GET` | 404 | `reference_not_found` |
| Stored patch file missing on `GET` | 500 | `reference_artifact_missing` |

### Reference test execution

`POST /api/tasks/{task_id}/execute` runs extracted feature, regression, and negative test entries in a disposable Git worktree and records per-test exit codes, durations, timestamps, and bounded log files. It updates `/api/tests/{task_id}` and `/api/validation/{task_id}`.

When baseline capture is enabled, the same feature and negative test targets run once on the unfixed baseline before the solution patch is applied. Baseline rows are stored separately under `tests[task_id].baseline` so a baseline failure cannot be mistaken for a reference failure. The execution metadata is stored under `tests[task_id].execution` (`status`, `execution_mode`, `started_at`, `finished_at`, `summary`, `security_note`).

Local execution is **disabled by default** because repository tests execute arbitrary Python code and this runner is not a security sandbox. To opt in for trusted repositories only, set `execution.allow_local_execution: true` in `config/settings.yaml` or set `CODEFORGE_ALLOW_LOCAL_EXECUTION=true`. Baseline capture is controlled by `execution.capture_baseline` (default `true`) or `CODEFORGE_CAPTURE_BASELINE`. Keep the API bound to localhost. Do not enable this for public deployments or untrusted repositories. A successful reference test run is only one validation gate and does not mark the task validated.

Per-row statuses are `passed`, `failed`, `timeout`, `not_run`, `skipped`, and `infrastructure_error`. A timeout or environment failure is recorded as its own status and is never rewritten as an assertion failure. Tests skipped because the run budget was exhausted stay `not_run`. Only one local execution runs at a time; a concurrent request returns `409 test_execution_unavailable`.

`409 test_execution_unavailable` also means local execution is disabled, another execution holds the lock, or the reference has no runnable test plan. `404 task_not_found` means the task does not exist; `409 reference_not_found` means reference extraction has not run. Test failures are returned as result rows with `status: "failed"` and are not represented as API transport errors.

`GET /api/tasks/{task_id}/logs/{test_id}?phase=reference|baseline` returns the saved `text/plain` log for a row. `phase` defaults to `reference`. Baseline logs are only addressable with `phase=baseline`. Unknown rows, missing log files, and paths outside `generated_tasks/` return `404 log_not_found`; any other phase returns `400 invalid_phase`.

### Validation

`GET /api/validation/{task_id}` returns the last recorded snapshot:

```json
{
  "items": [
    {
      "id": "task_specification",
      "title": "Task specification",
      "status": "passed|failed|not_run",
      "command": null,
      "exit_code": null,
      "duration_ms": null,
      "log_path": null,
      "started_at": null,
      "finished_at": null,
      "failure_reason": null,
      "detail": string
    }
  ],
  "status": "passed|failed|not_run",
  "source": "pipeline"
}
```

`POST /api/validation/{task_id}/run` rebuilds the eight-gate snapshot from stored evidence, persists the gate rows, updates the task status, and writes a JSON report. Response: the snapshot above plus `report: { "download_url": string, "generated_at": string }`.

The eight gates are `task_specification`, `reference_artifacts`, `solution_patch`, `test_patch`, `evidence_reconstruction`, `test_plan`, `reference_tests`, and `harbor_validation`. Missing evidence stays `not_run`; one failed gate makes the overall status `failed`; only eight passes make it `passed` and set the task to `validated`. `404 task_not_found` means the task does not exist.

Gate 7 (`reference_tests`) requires both a complete, passing reference run and baseline evidence. A reference pass with no baseline rows stays `not_run`. If the extracted feature tests also pass on the unfixed baseline, the gate is `failed` because those tests do not demonstrate the missing behaviour. Baseline timeouts and infrastructure errors fail the gate; an incomplete baseline comparison stays `not_run`.

`GET /api/tests/{task_id}` returns the stored test plan with `feature`, `regression`, `negative`, `baseline`, `execution`, `prepared_at`, and `source`. `baseline` and `execution` are absent until execution has recorded them.

### Harbor packages

`POST /api/harbor/packages/{task_id}` generates a Harbor v0.25.0 task tree under `generated_tasks/<task_id>/harbor_task/` from the task specification and reference patches. Response is the package record:

```json
{
  "task_id": string,
  "name": "codeforge/<task_id>",
  "schema_version": "1.4",
  "package_path": string,
  "package_hash": string,
  "combined_patch_sha256": string,
  "verification_targets": string[],
  "generated_at": string,
  "lint_status": "not_run|passed|failed",
  "lint_findings": [],
  "execution_status": "not_run|passed|failed",
  "reward": number|null,
  "execution_summary": object|null,
  "execution_detail": string|null,
  "execution_environment": string|null,
  "run_id": string|null,
  "execution_url": string|null,
  "trial_started_at": string|null,
  "trial_finished_at": string|null,
  "executed_at": string|null,
  "command": string|null,
  "logs": []
}
```

`POST /api/harbor/packages/{task_id}/lint` runs `harbor lint --json` only when the installed CLI matches the configured version; it stores findings and a lint log. Lint and trial calls verify `package_hash` before running, so a package modified after generation is rejected with `409 harbor_package_error`. `verification_targets` lists the exact pytest targets the verifier will run; an empty list fails closed with reward `0`. `POST /api/harbor/packages/{task_id}/run` is opt-in and requires both a passed lint and a reachable local Docker daemon; it runs the Oracle agent and stores the real reward, summary, command, timestamps, and logs. The CI Docker trial for `task_f67c2bb6c2` is recorded in the same fields with `execution_environment` and `run_id`. Reward stays `null` until a real trial result exists.

| Case | Status | `error.code` |
| --- | --- | --- |
| Unknown task or package | 404 | `task_not_found` / `harbor_package_not_found` |
| Reference patches missing | 409 | `reference_not_found` |
| Harbor CLI missing or version mismatch | 409 | `harbor_unavailable` |
| Execution disabled by configuration | 409 | `harbor_execution_disabled` |
| Lint not passed or package invalid | 409 | `harbor_package_error` |
| Unexpected packaging failure | 500 | `harbor_package_error` |

`GET /api/harbor/packages` returns `{ "items": [...package records...], "source": "pipeline" }`.

### Reports

`GET /api/reports` returns stored report records. `POST /api/reports/{task_id}/generate` rebuilds the report body from current state. `GET /api/reports/{task_id}` returns that JSON body. `GET /api/reports/{task_id}/download?format=json|csv` returns the persisted JSON report (`json`, default) or a flattened CSV export (`csv`).

Report bodies contain `report_schema_version`, `product`, `task_id`, `generated_at`, `status`, `task`, `repository`, `candidate`, `reference`, `tests`, `execution_summary`, `validation`, and `harbor_packages`. Missing tasks return `404 task_not_found`; a missing persisted file returns `404 report_not_found`.

`execution_summary` counts every status for `feature`, `regression`, `negative`, `baseline`, and `reference` (the combined reference groups). The CSV export includes report/task/repository fields, every execution-summary counter, each gate's status/detail/command/duration/failure reason, and one row per test with its status, failure reason, and duration for both reference and baseline phases.


### Local reference-test execution limits

Local execution reads the configured `timeout_sec`, `max_total_duration_sec`, `max_tests`, and `log_max_bytes` limits. A task with more tests than the configured maximum is rejected before a worktree is created. Each test receives no more than the remaining total time budget, and logs are truncated by UTF-8 byte size. A newline-only test patch is treated as empty and is not passed to `git apply`.

After local execution, the service rebuilds the complete eight-gate snapshot and refreshes the task's downloadable JSON report. A reference-test pass still does not mark the task as fully validated; the other gates remain authoritative.
