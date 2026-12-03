# CODEFORGE-AI

Evidence-driven coding task generation and validation platform.

## Current capabilities

- Register and analyze supported GitHub repositories at pinned commits.
- Discover evidence-backed task candidates from repository history.
- Generate deterministic task specifications.
- Extract reference solution and test patches and verify that they reconstruct the evidence tree.
- Optionally execute extracted tests in a disposable local Git worktree for trusted repositories.

## Quick start

Requires Python 3.12+, Git, and the project dependencies.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[test]"
python -m codeforge.main init-state
python -m codeforge.main serve
```

Open http://127.0.0.1:8000.

## Local test execution safety

Local test execution is disabled by default. Repository tests execute arbitrary code; the local subprocess runner is **not a security sandbox**. Only enable it for repositories you trust, and keep the API bound to localhost.

Set `execution.allow_local_execution: true` in `config/settings.yaml` or set `CODEFORGE_ALLOW_LOCAL_EXECUTION=true` in the environment. Then call:

```text
POST /api/tasks/{task_id}/execute
```

Do not enable local execution for untrusted repositories or public deployments. Container/Harbor isolation is still required for that use case.

## Current limitations

The eight-gate validation snapshot and JSON report persistence are implemented. Harbor package generation, linting, and isolated execution remain incomplete; the Harbor gate stays `not_run` until real execution evidence is available. A successful reference-test run alone never marks a task as fully validated. Run `POST /api/validation/{task_id}/run` to record the eight-gate snapshot; the task is marked validated only when every gate has passed.
