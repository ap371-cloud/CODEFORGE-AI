Repository workspace: /workspace/repo

The repository is checked out at the exact baseline commit recorded in task.toml metadata. Make the requested production-code change only. Do not modify tests or task infrastructure.

# Move common `help` argument from `Option` and `Argument` to `Parameter`

Work in the repository at baseline `86949d19b930ef68a45566544cb4b9508d895d0d`.

Changes src/click/core.py with coverage in tests/test_info_dict.py.

## Files expected to change

- `src/click/core.py`

## Requirements

- Implement the requested change: Move common `help` argument from `Option` and `Argument` to `Parameter`.
- Remove `to_info_dict` from `Parameter` in `src/click/core.py`.
- Preserve unrelated public behaviour and keep the diff limited to the production files listed above.
- Do not modify test files; they describe the expected behaviour and are read-only.

## Acceptance

- `tests/test_info_dict.py::test_param_to_info_dict_help` passes.
- `tests/test_info_dict.py::test_param_to_info_dict_deprecated_help` passes.
- The existing test suite passes with no regressions.
- No test file is modified by the solution.

## Constraints

- Only production code may be modified.
- Do not add runtime dependencies.
- Follow the repository's existing Python and type-annotation conventions.
