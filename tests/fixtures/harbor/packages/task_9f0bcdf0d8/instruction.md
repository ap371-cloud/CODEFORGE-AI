Repository workspace: /workspace/repo

The repository is checked out at the exact baseline commit recorded in task.toml metadata. Make the requested production-code change only. Do not modify tests or task infrastructure.

# Add `Parameter.spec` and deprecate `human_readable_name`

Work in the repository at baseline `06b2a678741131fd577ce170e23e5ca0aeba0309`.

Changes src/click/core.py with coverage in tests/test_arguments.py, tests/test_deprecations.py, tests/test_options.py.

## Files expected to change

- `src/click/core.py`

## Requirements

- Implement the requested change: Add `Parameter.spec` and deprecate `human_readable_name`.
- Update `_echo_aborted`: add `_outside_click_stacklevel`, `__init_subclass__`, `spec` and `get_help_spec` and remove `_outside_click_stacklevel` and `human_readable_name` in `src/click/core.py`.
- Preserve unrelated public behaviour and keep the diff limited to the production files listed above.
- Do not modify test files; they describe the expected behaviour and are read-only.

## Acceptance

- `tests/test_arguments.py::test_spec_and_help_spec` passes.
- `tests/test_arguments.py::test_help_spec_matches_help_record` passes.
- `tests/test_deprecations.py::test_parameter_human_readable_name_deprecated` passes.
- `tests/test_deprecations.py::test_parameter_human_readable_name_override_deprecated` passes.
- `tests/test_deprecations.py::test_parameter_subclass_without_override_is_silent` passes.
- `tests/test_options.py::test_spec` passes.
- `tests/test_options.py::test_spec_with_explicit_name` passes.
- The existing test suite passes with no regressions.
- No test file is modified by the solution.

## Constraints

- Only production code may be modified.
- Do not add runtime dependencies.
- Follow the repository's existing Python and type-annotation conventions.
