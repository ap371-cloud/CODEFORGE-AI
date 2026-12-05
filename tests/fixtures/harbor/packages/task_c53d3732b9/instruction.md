Repository workspace: /workspace/repo

The repository is checked out at the exact baseline commit recorded in task.toml metadata. Make the requested production-code change only. Do not modify tests or task infrastructure.

# Fix `show_envvar` output for a sequence or an empty `envvar`

Work in the repository at baseline `bb695aaecdef95832d167fc1d508921745aa824e`.

Changes src/click/core.py with coverage in tests/test_options.py.

## Files expected to change

- `src/click/core.py`

## Requirements

- Implement the requested change: Fix `show_envvar` output for a sequence or an empty `envvar`.
- Update the behaviour of `Option` in `src/click/core.py`.
- Preserve unrelated public behaviour and keep the diff limited to the production files listed above.
- Do not modify test files; they describe the expected behaviour and are read-only.

## Acceptance

- `tests/test_options.py::test_show_envvar_empty` passes.
- `tests/test_options.py::test_missing_envvar_sequence` passes.
- The existing test suite passes with no regressions.
- No test file is modified by the solution.

## Constraints

- Only production code may be modified.
- Do not add runtime dependencies.
- Follow the repository's existing Python and type-annotation conventions.
