Repository workspace: /workspace/repo

The repository is checked out at the exact baseline commit recorded in task.toml metadata. Make the requested production-code change only. Do not modify tests or task infrastructure.

# `path_type` narrows the converted value's type for `convert` and `prompt`

Work in the repository at baseline `7944461a80b780d060899c8835acab3c273a04a6`.

Closes #3822

## Files expected to change

- `src/click/types.py`

## Requirements

- Implement the requested change: `path_type` narrows the converted value's type for `convert` and `prompt`.
- Update `PathInfoDict`: add `Path` and `coerce_path_result` and remove `Path` and `coerce_path_result` in `src/click/types.py`.
- Preserve unrelated public behaviour and keep the diff limited to the production files listed above.
- Do not modify test files; they describe the expected behaviour and are read-only.

## Acceptance

- `tests/test_types/test_Path.py::test_path_converted_type_parameter_at_runtime` passes.
- The existing test suite passes with no regressions.
- No test file is modified by the solution.

## Constraints

- Only production code may be modified.
- Do not add runtime dependencies.
- Follow the repository's existing Python and type-annotation conventions.
