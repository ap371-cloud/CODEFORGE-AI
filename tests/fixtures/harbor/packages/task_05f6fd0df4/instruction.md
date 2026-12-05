Repository workspace: /workspace/repo

The repository is checked out at the exact baseline commit recorded in task.toml metadata. Make the requested production-code change only. Do not modify tests or task infrastructure.

# Always return a help record for an `Argument`

Work in the repository at baseline `f25f697a439acc2b0d84aa8f5413330f4e2e75cf`.

Changes src/click/core.py with coverage in tests/test_arguments.py.

## Files expected to change

- `src/click/core.py`

## Requirements

- Implement the requested change: Always return a help record for an `Argument`.
- Update `Command`: add `get_help_record` and remove `get_help_record` in `src/click/core.py`.
- Preserve unrelated public behaviour and keep the diff limited to the production files listed above.
- Do not modify test files; they describe the expected behaviour and are read-only.

## Acceptance

- `tests/test_arguments.py::test_argument_get_help_record_never_none` passes.
- The existing test suite passes with no regressions.
- No test file is modified by the solution.

## Constraints

- Only production code may be modified.
- Do not add runtime dependencies.
- Follow the repository's existing Python and type-annotation conventions.
