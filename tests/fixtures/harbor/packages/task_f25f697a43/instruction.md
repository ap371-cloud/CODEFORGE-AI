Repository workspace: /workspace/repo

The repository is checked out at the exact baseline commit recorded in task.toml metadata. Make the requested production-code change only. Do not modify tests or task infrastructure.

# List every argument in the `Positional arguments` help section

Work in the repository at baseline `86949d19b930ef68a45566544cb4b9508d895d0d`.

Cloup already renders the section this way: https://github.com/janluke/cloup/issues/210

## Files expected to change

- `src/click/core.py`

## Requirements

- Implement the requested change: List every argument in the `Positional arguments` help section.
- Update the behaviour of `Command` in `src/click/core.py`.
- Preserve unrelated public behaviour and keep the diff limited to the production files listed above.
- Do not modify test files; they describe the expected behaviour and are read-only.

## Acceptance

- `tests/test_arguments.py::test_argument_help_lists_undocumented_arguments` passes.
- `tests/test_arguments.py::test_argument_help_undocumented_arguments_only_no_section` passes.
- `tests/test_arguments.py::test_argument_help_deprecated_without_help_lists_all` passes.
- `tests/test_arguments.py::test_argument_help_empty_string_lists_all` passes.
- The existing test suite passes with no regressions.
- No test file is modified by the solution.

## Constraints

- Only production code may be modified.
- Do not add runtime dependencies.
- Follow the repository's existing Python and type-annotation conventions.
