# Harbor packaging

CodeForge AI emits Harbor `0.25.0` task packages. Package generation and static lint are verified on Windows. Docker-backed trial execution is supported but intentionally requires explicit opt-in, a matching Harbor CLI, and a reachable Docker daemon.

## Package layout

```text
generated_tasks/<task_id>/harbor_task/
├── task.toml
├── instruction.md
├── codeforge-manifest.json
├── environment/
│   └── Dockerfile
├── solution/
│   ├── solution.patch
│   ├── solve.sh
│   └── tests.patch
└── tests/
    └── test.sh
```

- `task.toml` uses schema `1.4`, a `<task_id>` name, deterministic metadata, 30-minute agent/verifier budgets, and Linux resources.
- The environment clones the configured repository and detaches at the task baseline commit. No untrusted repository URL is accepted from the package.
- `solution.patch` is the production half of the evidence diff; `tests.patch` is the test half.
- `solve.sh` applies `solution.patch`, then `tests.patch`, inside the container.
- `test.sh` runs the extracted pytest targets and writes the reward under `/logs/verifier/reward.txt`.
- `codeforge-manifest.json` records the task, repository, baseline/evidence commits, package status, and provenance for audit.

## Lint decisions

The first real lint run surfaced two findings, both fixed in package generation:

| Finding | Fix |
| --- | --- |
| `unpinned-python-dependency` | Dockerfile installs `pytest==9.0.2` instead of unpinned `pytest` |
| `shared-verifier` | `[verifier]` sets `environment_mode = "separate"` |

The pinned pytest version matches the configured `pallets/click` lockfile. Generated verifier scripts are mode-aware on Windows but run inside Linux containers.

## Verified lint

Command used by the service:

```text
harbor lint <package-dir> --json
```

Real batch result:

- Packages generated: **25/25**
- `lint_status: "passed"`: **25/25**
- Findings: **0**
- Logs: `reports/harbor/<task_id>/lint.log` (gitignored)
- `execution_status`: **`not_run` for all 25**
- Reward: **`null` for all 25**

Lint proves the packages satisfy Harbor's static rules. It does not prove the task is solvable, that tests pass, or that a reward was earned.

## Trial execution

`POST /api/harbor/packages/{task_id}/run` is gated on all of the following:

1. A generated package.
2. A passed lint record.
3. Harbor CLI version `0.25.0`.
4. `execution.allow_harbor_execution: true` or `CODEFORGE_ALLOW_HARBOR_EXECUTION=true`.
5. A reachable Docker daemon (`docker info` succeeds).

The service writes a one-task Oracle job, runs one attempt, reads Harbor's `result.json`, and only records `passed` when exactly one trial completed with reward `1.0`. CLI exit code alone is never treated as success.

This Windows-only environment has no usable Docker daemon, so no trial was run. To execute the packages, use a Docker-capable environment:

```powershell
python -m pip install -e ".[test,harbor]"
$env:CODEFORGE_ALLOW_HARBOR_EXECUTION = "true"
python -m codeforge.main serve
```

Then generate and lint a package from the Harbor view before running it. The `pipeline` capability remains `false` until a real trial succeeds; the per-task validator stays `not_run` for the Harbor gate.
