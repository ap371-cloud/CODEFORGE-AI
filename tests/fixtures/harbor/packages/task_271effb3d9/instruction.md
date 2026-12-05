Repository workspace: /workspace/repo

The repository is checked out at the exact baseline commit recorded in task.toml metadata. Make the requested production-code change only. Do not modify tests or task infrastructure.

# Add `Option.get_help_spec` to return the option's help left part

Work in the repository at baseline `be13b152cf5949a362926322c835fa76019cc6fe`.

Follows up on: #2516, #2517

## Files expected to change

- `src/click/core.py`

## Requirements

- Implement the requested change: Add `Option.get_help_spec` to return the option's help left part.
- Update `Option`: add `get_help_spec` and `get_help_record` and remove `get_help_record` in `src/click/core.py`.
- Preserve unrelated public behaviour and keep the diff limited to the production files listed above.
- Do not modify test files; they describe the expected behaviour and are read-only.

## Acceptance

- `tests/test_options.py::test_help_spec` passes.
- The existing test suite passes with no regressions.
- No test file is modified by the solution.

## Constraints

- Only production code may be modified.
- Do not add runtime dependencies.
- Follow the repository's existing Python and type-annotation conventions.
