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

Set `execution.allow_local_execution: true` in `config/settings.yaml` or set `CODEFORGE_ALLOW_LOCAL_EXECUTION=true` in the environment. The local runner is not a sandbox and passes a reduced environment to pytest. Then call:

```text
POST /api/tasks/{task_id}/execute
```

Do not enable local execution for untrusted repositories or public deployments. Container/Harbor isolation is still required for that use case.

For Harbor, install the pinned CLI version and Docker, then set `execution.allow_harbor_execution: true` or `CODEFORGE_ALLOW_HARBOR_EXECUTION=true`. The API checks the CLI version and Docker daemon before a trial. `POST /api/harbor/packages/{task_id}` generates a package, `/lint` runs `harbor lint`, and `/run` runs one Oracle reference trial. Harbor execution is not exposed as enabled unless all runtime checks pass.

## Current limitations

Harbor task-package generation is implemented for the configured repository catalog. It writes a Harbor-compatible task directory with an instruction, pinned Docker environment, reference solution patch, evidence test patch, executable Oracle script, and reward-producing verifier script. The Harbor CLI must match the configured version before linting is allowed. Harbor trial execution is disabled by default and requires both explicit opt-in and a reachable Docker daemon.

The eight-gate validation snapshot and JSON report persistence are evidence-based. Extracting a test plan does not count as a test pass: unexecuted test rows remain `not_run`. The Harbor gate remains `not_run` until the package has actually passed both Harbor lint and a reference trial. A task is marked validated only after all eight gates pass.
