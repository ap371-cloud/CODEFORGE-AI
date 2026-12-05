Repository workspace: /workspace/repo

The repository is checked out at the exact baseline commit recorded in task.toml metadata. Make the requested production-code change only. Do not modify tests or task infrastructure.

# Add `context_settings` parameter to `CliRunner.invoke`

Work in the repository at baseline `ac0e297ec2d7d78455a7d18ce306996e668c4a85`.

Closes #2110

## Files expected to change

- `src/click/testing.py`

## Requirements

- Implement the requested change: Add `context_settings` parameter to `CliRunner.invoke`.
- Update the behaviour of `CliRunner` in `src/click/testing.py`.
- Preserve unrelated public behaviour and keep the diff limited to the production files listed above.
- Do not modify test files; they describe the expected behaviour and are read-only.

## Acceptance

- `tests/test_termui.py::test_tempfile_pager_handles_ansi` passes.
- `tests/test_testing.py::test_context_settings_color` passes.
- `tests/test_testing.py::test_context_settings_override_command` passes.
- `tests/test_testing.py::test_context_settings_duplicates_extra` passes.
- The existing test suite passes with no regressions.
- No test file is modified by the solution.

## Constraints

- Only production code may be modified.
- Do not add runtime dependencies.
- Follow the repository's existing Python and type-annotation conventions.
