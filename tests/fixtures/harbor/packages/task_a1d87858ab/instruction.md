Repository workspace: /workspace/repo

The repository is checked out at the exact baseline commit recorded in task.toml metadata. Make the requested production-code change only. Do not modify tests or task infrastructure.

# Add support of `pathlib.Path` to `edit`

Work in the repository at baseline `2103e157683c5e4cadc8ee1838df526a54bde9a4`.

Closes #2869

## Files expected to change

- `src/click/_termui_impl.py`
- `src/click/termui.py`

## Requirements

- Implement the requested change: Add support of `pathlib.Path` to `edit`.
- Update `Editor`: add `edit_files` and remove `edit_files` in `src/click/_termui_impl.py`.
- Update the behaviour of `edit` in `src/click/termui.py`.
- Preserve unrelated public behaviour and keep the diff limited to the production files listed above.
- Do not modify test files; they describe the expected behaviour and are read-only.

## Acceptance

- `tests/test_termui.py::test_edit_pathlib` passes.
- The existing test suite passes with no regressions.
- No test file is modified by the solution.

## Constraints

- Only production code may be modified.
- Do not add runtime dependencies.
- Follow the repository's existing Python and type-annotation conventions.
