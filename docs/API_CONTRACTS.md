# API contracts

These contracts are written before endpoint implementation. The frontend prototype uses the same response shapes through an explicit `?demo=1` adapter, so switching to the real backend does not require rewriting the interface.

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
  "capabilities": {
    "pipeline": false,
    "repository_analysis": true,
    "discovery": true,
    "task_generation": true,
    "reference_solutions": true,
    "harbor_execution": false
  }
}
```

Capabilities report what is implemented in this build. `repository_analysis`, `discovery`, `task_generation`, and `reference_solutions` are true because clone, baseline pinning, AST analysis, history mining, deterministic task construction, and reference/test extraction are real; `pipeline` stays false until the eight validation gates and Harbor execution exist.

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
    "feature": [{ "id": string, "name": string, "file": string, "expected": string, "status": "not_run" }],
    "regression": [{ "id": string, "name": string, "file": string, "expected": string, "status": "not_run" }],
    "negative": [{ "id": string, "name": string, "file": string, "expected": string, "status": "not_run" }]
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

Local execution is **disabled by default** because repository tests execute arbitrary Python code and this runner is not a security sandbox. To opt in for trusted repositories only, set `execution.allow_local_execution: true` in `config/settings.yaml` or set `CODEFORGE_ALLOW_LOCAL_EXECUTION=true`. Keep the API bound to localhost. Do not enable this for public deployments or untrusted repositories. A successful reference test run is only one validation gate and does not mark the task validated.

`409 test_execution_unavailable` means local execution is disabled or the reference has no runnable test plan. `404 task_not_found` means the task does not exist; `409 reference_not_found` means reference extraction has not run. Test failures are returned as result rows with `status: "failed"` and are not represented as API transport errors.

### Validation and Harbor

`GET /api/validation/{task_id}` returns recorded validation steps with real `status`, `command`, `exit_code`, `duration_ms`, `log_path`, `started_at`, and `finished_at`. `POST /api/validation/{task_id}/run` records the current eight-gate snapshot. Missing evidence renders as `not_run`, never `passed`. `POST /api/validation/{task_id}/run` evaluates eight evidence-backed gates: task specification, reference artifacts, solution patch, test patch, evidence reconstruction, test plan, reference-test execution, and Harbor validation. Missing evidence remains `not_run`; the overall result is `passed` only when all eight gates pass. The endpoint persists the gate rows and a JSON report. A task is marked `validated` only after all gates pass.

`GET /api/harbor/packages` returns package name, schema version, lint status, execution status, reward, and log paths. Reward is `null` until Harbor actually executes the package.

`GET /api/reports` and `GET /api/reports/{task_id}` return JSON reports generated by the reporting module. Export downloads the exact report JSON.


### Local reference-test execution limits

Local execution reads the configured `timeout_sec`, `max_total_duration_sec`, `max_tests`, and `log_max_bytes` limits. A task with more tests than the configured maximum is rejected before a worktree is created. Each test receives no more than the remaining total time budget, and logs are truncated by UTF-8 byte size. A newline-only test patch is treated as empty and is not passed to `git apply`.

After local execution, the service rebuilds the complete eight-gate snapshot and refreshes the task's downloadable JSON report. A reference-test pass still does not mark the task as fully validated; the other gates remain authoritative.
