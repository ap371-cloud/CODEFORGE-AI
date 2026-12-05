Repository workspace: /workspace/repo

The repository is checked out at the exact baseline commit recorded in task.toml metadata. Make the requested production-code change only. Do not modify tests or task infrastructure.

# Warn when an argument name collide with other parameters

Work in the repository at baseline `8a4ce842564ae94ab050062db8525196ad476c19`.

Fix parsing when a parameter is named `help`, closing #2819

## Files expected to change

- `src/click/core.py`

## Requirements

- Implement the requested change: Warn when an argument name collide with other parameters.
- Update the behaviour of `Command` in `src/click/core.py`.
- Preserve unrelated public behaviour and keep the diff limited to the production files listed above.
- Do not modify test files; they describe the expected behaviour and are read-only.

## Acceptance

- `tests/test_basic.py::test_param_named_help` passes.
- `tests/test_basic.py::test_param_squatting_help_option_name` passes.
- `tests/test_basic.py::test_option_reusing_help_flag` passes.
- All tests in `tests/test_info_dict.py` pass.
- `tests/test_options.py::test_argument_sharing_param_name_warning` passes.
- `tests/test_options.py::test_options_sharing_name_no_warning` passes.
- The existing test suite passes with no regressions.
- No test file is modified by the solution.

## Constraints

- Only production code may be modified.
- Do not add runtime dependencies.
- Follow the repository's existing Python and type-annotation conventions.
