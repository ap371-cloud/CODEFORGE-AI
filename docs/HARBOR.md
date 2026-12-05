# Harbor packaging

CodeForge AI emits Harbor `0.25.0` task packages. Package generation and static lint are verified on Windows. Docker-backed Oracle evidence is verified on GitHub Actions: the frozen `task_f67c2bb6c2` trial passed, and the full 25-package fixture matrix returned reward `1.0` for every package. The local Windows Docker daemon is still unavailable, so local trial execution remains opt-in and gated.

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
    ├── test.sh
    └── tests.patch
```

- `task.toml` uses schema `1.4`, a `<task_id>` name, deterministic metadata, 30-minute agent/verifier budgets, and Linux resources.
- The environment clones the configured repository and detaches at the task baseline commit. No untrusted repository URL is accepted from the package.
- `solution.patch` is the production half of the evidence diff; `tests.patch` is the test half.
- `solve.sh` applies `solution.patch`, then `tests.patch`, inside the Oracle container.
- `test.sh` restores the repository's `tests/` tree, applies the verifier-owned `tests/tests.patch`, and then runs only the extracted feature, negative, and regression pytest targets. Resetting tests prevents an agent from grading itself against modified tests; the test patch is uploaded by Harbor after the agent phase, so real agents never see it in advance. If no targets were extracted, it fails closed with reward `0` and an explicit message.
- `codeforge-manifest.json` records the task, repository, baseline/evidence commits, package status, and provenance for audit.

## Package integrity

The package record stores `package_hash` (SHA-256 over every file in `harbor_task/`), `combined_patch_sha256` (solution plus test patch bytes), and `verification_targets`. Lint and trial calls recompute the directory hash and refuse a package that changed after generation. Older records without these fields remain readable but are not covered by the new integrity check.

## Lint decisions

The first real lint run surfaced two findings. The unpinned dependency was fixed outright. `shared-verifier` is deliberately ignored per package with a documented mitigation:

| Finding | Decision |
| --- | --- |
| `unpinned-python-dependency` | Dockerfile installs `pytest==9.0.2` instead of unpinned `pytest` |
| `shared-verifier` | `[metadata.harbor.lint] ignore = ["shared-verifier"]`; the verifier must see the agent's workspace, so it runs shared and restores `tests/` from the verifier-owned patch before grading |

`environment_mode = "shared"` is required for this task shape. A separate verifier starts a fresh baseline container from `environment/Dockerfile`; it does not receive the agent's `/workspace/repo`, so it silently grades the unmodified baseline. The earlier separate-mode runs produced false rewards for that reason. The verifier now resets the repository test tree and applies `/tests/tests.patch`, which prevents test tampering and keeps the graded tests identical to the extracted plan.

The pinned pytest version matches the configured `pallets/click` lockfile. The image also installs `less` because the pager regression tests exercise both `cat` and `less`. Generated verifier scripts are mode-aware on Windows but run inside Linux containers.

## Verified lint

Command used by the service:

```text
harbor lint <package-dir> --json
```

Real batch result after the integrity regeneration on 2026-12-05:

- Packages regenerated: **25/25**
- Target-scoped verifier scripts, directory `package_hash`, and `verification_targets`: **25/25**
- `lint_status: "passed"`: **25/25**
- Findings: **0**
- Logs: `reports/harbor/<task_id>/lint.log` (gitignored)
- `execution_status` in stored pipeline state: **1 `passed` (`task_f67c2bb6c2`), 24 `not_run`**
- Reward in stored state: **`1.0` for `task_f67c2bb6c2`; `null` for the other 24**
- CI fixture matrix separately executed all 25 committed packages: **25/25 passed, reward `1.0` each**

The earlier 25 lint records were replaced intentionally by this regeneration so every stored package now exercises the target-scoped verifier and hash binding. Regeneration does not imply a trial: only the frozen `task_f67c2bb6c2` package has a persisted Docker/Oracle record. The CI matrix run exercises every committed package fixture without mutating local pipeline state.

Lint proves the packages satisfy Harbor's static rules. It does not prove the task is solvable, that tests pass, or that a reward was earned.

## Verified CI Docker trial

The frozen package at `tests/fixtures/harbor/task_f67c2bb6c2/` is byte-preserved with `.gitattributes` (`-text`) and matches package hash `7d4be9e6d751540e914c4ef2e93ec37ff557d7d99b9d0005f21b9147de0950b6`. GitHub Actions run [`47536882079`](https://github.com/ap371-cloud/CODEFORGE-AI/actions/runs/47536882079) executed:

```text
harbor run --config <job.yaml> --yes --quiet
```

The job used Harbor `0.25.0` and Docker server `29.4.2`. Results:

- Package hash: **matched**
- Trial: **1/1 completed**, `0` errored
- Oracle reward: **`1.0`**
- Started: `2026-12-05T15:34:03.280464+00:00`
- Finished: `2026-12-05T15:34:43.632610+00:00`
- Summary/logs: `reports/harbor/task_f67c2bb6c2/` and the `harbor-oracle-task_f67c2bb6c2` workflow artifact

The 25-package matrix job [`47536882057`](https://github.com/ap371-cloud/CODEFORGE-AI/actions/runs/47536882057) ran every committed package fixture in parallel containers with the same shared-verifier configuration. It completed `25/25` packages at reward `1.0`, including the new-test-file tasks and the pager task. A later `Full test matrix` run (`47538621462`) re-ran the isolated 269-row plan and reported `267/269` reference rows passing with zero infrastructure errors; the two remaining rows are test-module import-order failures described in `DEVELOPMENT_STATUS.md`, not Harbor failures.

Harbor `0.25` reports the reward under `stats.evals.*.reward_stats.reward` rather than a top-level `trial_results` array. `src/codeforge/harbor.py` parses that shape and rejects a trial unless exactly one reward of `1.0` is present with no eval errors or exceptions.

This is CI Docker evidence. It does not prove that local Docker is ready.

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
