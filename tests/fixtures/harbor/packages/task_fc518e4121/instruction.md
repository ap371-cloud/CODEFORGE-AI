Repository workspace: /workspace/repo

The repository is checked out at the exact baseline commit recorded in task.toml metadata. Make the requested production-code change only. Do not modify tests or task infrastructure.

# Fix race condition on `KeyboardInterrupt` arriving in `Command.main()`

Work in the repository at baseline `08a7bc6d2a2af02268b09b3b5fd8079546c81c03`.

Closes #3802

## Files expected to change

- `src/click/core.py`

## Requirements

- Implement the requested change: Fix race condition on `KeyboardInterrupt` arriving in `Command.main()`.
- Add `_echo_aborted` to `_check_nested_chain` in `src/click/core.py`.
- Preserve unrelated public behaviour and keep the diff limited to the production files listed above.
- Do not modify test files; they describe the expected behaviour and are read-only.

## Acceptance

- `tests/test_abort_interrupt.py::test_interrupt_while_reporting_abort` passes.
- `tests/test_abort_interrupt.py::test_interrupt_while_reporting_error` passes.
- `tests/test_abort_interrupt.py::test_late_interrupt_with_disabled_standalone_mode` passes.
- `tests/test_abort_interrupt.py::test_interrupt_while_exiting_after_success` passes.
- The existing test suite passes with no regressions.
- No test file is modified by the solution.

## Constraints

- Only production code may be modified.
- Do not add runtime dependencies.
- Follow the repository's existing Python and type-annotation conventions.
