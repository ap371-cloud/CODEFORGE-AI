Repository workspace: /workspace/repo

The repository is checked out at the exact baseline commit recorded in task.toml metadata. Make the requested production-code change only. Do not modify tests or task infrastructure.

# Strip all ANSI sequences

Work in the repository at baseline `8a4ce842564ae94ab050062db8525196ad476c19`.

Changes src/click/_compat.py with coverage in tests/test_compat.py, tests/test_formatting.py, tests/test_utils/test_style.py.

## Files expected to change

- `src/click/_compat.py`

## Requirements

- Implement the requested change: Strip all ANSI sequences.
- Update the behaviour implemented in `src/click/_compat.py`.
- Preserve unrelated public behaviour and keep the diff limited to the production files listed above.
- Do not modify test files; they describe the expected behaviour and are read-only.

## Acceptance

- `tests/test_compat.py::test_strip_ansi_removes_full_sequence` passes.
- `tests/test_compat.py::test_strip_ansi_is_superset_of_legacy` passes.
- `tests/test_compat.py::test_strip_ansi_mixed_content` passes.
- `tests/test_compat.py::test_strip_ansi_stops_at_final_byte` passes.
- `tests/test_compat.py::test_strip_ansi_leaves_plain_text` passes.
- `tests/test_compat.py::test_strip_ansi_leaves_incomplete_sequences` passes.
- `tests/test_compat.py::test_strip_ansi_is_idempotent` passes.
- `tests/test_compat.py::test_term_len` passes.
- `tests/test_compat.py::test_ansi_re_matches_whole_sequence` passes.
- `tests/test_compat.py::test_truncate_visible` passes.
- All tests in `tests/test_formatting.py` pass.
- All tests in `tests/test_utils/test_style.py` pass.
- The existing test suite passes with no regressions.
- No test file is modified by the solution.

## Constraints

- Only production code may be modified.
- Do not add runtime dependencies.
- Follow the repository's existing Python and type-annotation conventions.
