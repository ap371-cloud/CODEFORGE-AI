Repository workspace: /workspace/repo

The repository is checked out at the exact baseline commit recorded in task.toml metadata. Make the requested production-code change only. Do not modify tests or task infrastructure.

# Print `\x04` and `\x1a` input bytes as `^D` and `^Z` in `CliRunner`

Work in the repository at baseline `2247b35ea1c47c727d7a06e51fa280e12a863ff6`.

Changes src/click/testing.py with coverage in tests/test_testing.py.

## Files expected to change

- `src/click/testing.py`

## Requirements

- Implement the requested change: Print `\x04` and `\x1a` input bytes as `^D` and `^Z` in `CliRunner`.
- Update the behaviour of `EchoingStdin` in `src/click/testing.py`.
- Preserve unrelated public behaviour and keep the diff limited to the production files listed above.
- Do not modify test files; they describe the expected behaviour and are read-only.

## Acceptance

- `tests/test_testing.py::test_echo_stdin_control_bytes` passes.
- `tests/test_testing.py::test_echo_stdin_control_byte_is_not_a_line` passes.
- The existing test suite passes with no regressions.
- No test file is modified by the solution.

## Constraints

- Only production code may be modified.
- Do not add runtime dependencies.
- Follow the repository's existing Python and type-annotation conventions.
