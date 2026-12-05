Repository workspace: /workspace/repo

The repository is checked out at the exact baseline commit recorded in task.toml metadata. Make the requested production-code change only. Do not modify tests or task infrastructure.

# Stop passing a deprecated command's help text through `gettext`

Work in the repository at baseline `5e7cf6b6db197de4259e91b299bd4313beb481b4`.

Changes src/click/core.py with coverage in tests/test_commands.py.

## Files expected to change

- `src/click/core.py`

## Requirements

- Implement the requested change: Stop passing a deprecated command's help text through `gettext`.
- Update the behaviour of `Command` in `src/click/core.py`.
- Preserve unrelated public behaviour and keep the diff limited to the production files listed above.
- Do not modify test files; they describe the expected behaviour and are read-only.

## Acceptance

- `tests/test_commands.py::test_deprecated_help_text_is_not_translated` passes.
- The existing test suite passes with no regressions.
- No test file is modified by the solution.

## Constraints

- Only production code may be modified.
- Do not add runtime dependencies.
- Follow the repository's existing Python and type-annotation conventions.
