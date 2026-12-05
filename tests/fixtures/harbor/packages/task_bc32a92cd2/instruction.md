Repository workspace: /workspace/repo

The repository is checked out at the exact baseline commit recorded in task.toml metadata. Make the requested production-code change only. Do not modify tests or task infrastructure.

# Refactor pager stream handling; drop text/binary branching

Work in the repository at baseline `cbd7a4109da16ce58f54c2a618b4c986e3041fcf`.

Changes src/click/_compat.py, src/click/_termui_impl.py with coverage in tests/test_termui.py, tests/test_utils/test_echo_via_pager.py.

## Files expected to change

- `src/click/_compat.py`
- `src/click/_termui_impl.py`

## Requirements

- Implement the requested change: Refactor pager stream handling; drop text/binary branching.
- Update the behaviour of `should_strip_ansi` in `src/click/_compat.py`.
- Update `ProgressBar`: add `_PagerWriter`, `__init__`, `writelines`, `flush`, `close` and `__getattr__` and remove `_BufferedTextPagerStream`, `_has_binary_buffer`, `MaybeStripAnsi` and `__init__` in `src/click/_termui_impl.py`.
- Preserve unrelated public behaviour and keep the diff limited to the production files listed above.
- Do not modify test files; they describe the expected behaviour and are read-only.

## Acceptance

- `tests/test_termui.py::test_get_pager_file_close_does_not_close_borrowed_stream` passes.
- All tests in `tests/test_utils/test_echo_via_pager.py` pass.
- The existing test suite passes with no regressions.
- No test file is modified by the solution.

## Constraints

- Only production code may be modified.
- Do not add runtime dependencies.
- Follow the repository's existing Python and type-annotation conventions.
