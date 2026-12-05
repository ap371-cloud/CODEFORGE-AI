Repository workspace: /workspace/repo

The repository is checked out at the exact baseline commit recorded in task.toml metadata. Make the requested production-code change only. Do not modify tests or task infrastructure.

# Open the pager temp file in text mode

Work in the repository at baseline `9c4dfdaebe0e6b2aabc566eb81f6f10eb5cd6ea1`.

Changes src/click/_termui_impl.py with coverage in tests/test_termui.py.

## Files expected to change

- `src/click/_termui_impl.py`

## Requirements

- Implement the requested change: Open the pager temp file in text mode.
- Update the behaviour of `_tempfilepager` in `src/click/_termui_impl.py`.
- Preserve unrelated public behaviour and keep the diff limited to the production files listed above.
- Do not modify test files; they describe the expected behaviour and are read-only.

## Acceptance

- `tests/test_termui.py::test_tempfile_pager_accepts_text` passes.
- `tests/test_termui.py::test_tempfile_pager_handles_ansi` passes.
- The existing test suite passes with no regressions.
- No test file is modified by the solution.

## Constraints

- Only production code may be modified.
- Do not add runtime dependencies.
- Follow the repository's existing Python and type-annotation conventions.
