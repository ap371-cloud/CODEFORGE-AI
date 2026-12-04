# Harbor packaging

CodeForge AI emits Harbor `0.25.0` task packages. Package generation and static lint are verified on Windows. A real Docker-backed Oracle trial for the frozen `task_f67c2bb6c2` package is verified on GitHub Actions; the local Windows Docker daemon is still unavailable, so local trial execution remains opt-in and gated.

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
- `test.sh` runs only the extracted feature, negative, and regression pytest targets. It never runs the whole repository suite as an Oracle substitute. If no targets were extracted, it fails closed with reward `0` and an explicit message.
- `codeforge-manifest.json` records the task, repository, baseline/evidence commits, package status, and provenance for audit.

## Package integrity

The package record stores `package_hash` (SHA-256 over every file in `harbor_task/`), `combined_patch_sha256` (solution plus test patch bytes), and `verification_targets`. Lint and trial calls recompute the directory hash and refuse a package that changed after generation. Older records without these fields remain readable but are not covered by the new integrity check.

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

Real batch result for the original 25 packages:

- Packages generated: **25/25**
- `lint_status: "passed"`: **25/25**
- Findings: **0**
- Logs: `reports/harbor/<task_id>/lint.log` (gitignored)
- `execution_status`: **`not_run` for the original 25 records**
- Reward: **`null` for the original 25 records**

Those packages predate target-scoped verifier scripts and package-hash fields, so they do not demonstrate the newer integrity checks. On 2026-12-05, `task_f67c2bb6c2` was regenerated with the current code and linted again: Harbor CLI `0.25.0` returned `passed` with 0 findings, the record contains `package_hash`, and `verification_targets` lists the extracted feature and regression targets. The remaining 24 stored packages must be regenerated before relying on target counts or hash binding.

Lint proves the packages satisfy Harbor's static rules. It does not prove the task is solvable, that tests pass, or that a reward was earned.

## Verified CI Docker trial

The frozen package at `tests/fixtures/harbor/task_f67c2bb6c2/` is byte-preserved with `.gitattributes` (`-text`) and matches package hash `0c837407794367860933b32f28465f62715e490b84752a4148c617f660919f55`. GitHub Actions run [`47418068805`](https://github.com/ap371-cloud/CODEFORGE-AI/actions/runs/47418068805) executed:

```text
harbor run --config <job.yaml> --yes --quiet
```

The job used Harbor `0.25.0` and Docker server `29.4.2`. Results:

- Package hash: **matched**
- Trial: **1/1 completed**, `0` errored
- Oracle reward: **`1.0`**
- Started: `2026-12-04T20:24:02.924607+00:00`
- Finished: `2026-12-04T20:24:59.946711+00:00`
- Summary/logs: `reports/harbor/task_f67c2bb6c2/github-actions-47418068805/` (gitignored runtime evidence)

Harbor `0.25` reports the reward under `stats.evals.*.reward_stats.reward` rather than a top-level `trial_results` array. `src/codeforge/harbor.py` parses that shape and rejects a trial unless exactly one reward of `1.0` is present with no eval errors or exceptions.

This is CI Docker evidence for one task, not proof that local Docker or the other 24 packages are ready.

## Trial execution

`POST /api/harbor/packages/{task_id}/run` is gated on all of the following:

1. A generated package.
2. A passed lint record.
3. Harbor CLI version `0.25.0`.
4. `execution.allow_harbor_execution: true` or `CODEFORGE_ALLOW_HARBOR_EXECUTION=true`.
5. A reachable Docker daemon (`docker info` succeeds).

The service writes a one-task Oracle job, runs one attempt, reads Harbor's `result.json`, and only records `passed` when exactly one trial completed with reward `1.0`. CLI exit code alone is never treated as success.

This Windows-only environment has no usable local Docker daemon without a reboot, so the local run path was not exercised here. The verified trial ran through the CI workflow above. To execute packages locally on a Docker-capable host:

```powershell
python -m pip install -e ".[test,harbor]"
$env:CODEFORGE_ALLOW_HARBOR_EXECUTION = "true"
python -m codeforge.main serve
```

Then generate and lint a package from the Harbor view before running it. Local `harbor_execution` and `pipeline` capabilities remain `false` until a local trial succeeds. `task_f67c2bb6c2` is the exception in the stored state: its Harbor gate is `passed` from the CI Docker trial, and its report says so.
