Repository workspace: /workspace/repo

The repository is checked out at the exact baseline commit recorded in task.toml metadata. Make the requested production-code change only. Do not modify tests or task infrastructure.

# Forwards all user's parameters set in `PAGER`

Work in the repository at baseline `61b69e967e525bd502f5bf42def4d551e761fe0e`.

Improve detection of raw mode by parsing the option tokens Fix detection of `less.exe` on Windows

## Files expected to change

- `src/click/_termui_impl.py`

## Requirements

- Implement the requested change: Forwards all user's parameters set in `PAGER`.
- Add `_less_uses_raw_mode` to `_pager_contextmanager` in `src/click/_termui_impl.py`.
- Preserve unrelated public behaviour and keep the diff limited to the production files listed above.
- Do not modify test files; they describe the expected behaviour and are read-only.

## Acceptance

- `tests/test_termui.py::test_pipepager_less_detection_matches_stem` passes.
- `tests/test_termui.py::test_pipepager_less_detection_case_insensitive_on_windows` passes.
- `tests/test_termui.py::test_pipepager_less_raw_mode_detection` passes.
- `tests/test_termui.py::test_tempfile_pager_passes_pager_params` passes.
- The existing test suite passes with no regressions.
- No test file is modified by the solution.

## Constraints

- Only production code may be modified.
- Do not add runtime dependencies.
- Follow the repository's existing Python and type-annotation conventions.
