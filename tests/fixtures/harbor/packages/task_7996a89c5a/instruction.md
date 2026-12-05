Repository workspace: /workspace/repo

The repository is checked out at the exact baseline commit recorded in task.toml metadata. Make the requested production-code change only. Do not modify tests or task infrastructure.

# Help pages no longer break a line within a hyphenated word

Work in the repository at baseline `8abb77a8432e03ed14a95f972b44f905279415a7`.

Closes #3362, reverts part of #3420.

## Files expected to change

- `src/click/_textwrap.py`
- `src/click/formatting.py`

## Requirements

- Implement the requested change: Help pages no longer break a line within a hyphenated word.
- Remove `_truncate_visible` and `_handle_long_word` from `TextWrapper` in `src/click/_textwrap.py`.
- Update the behaviour of `wrap_text` in `src/click/formatting.py`.
- Preserve unrelated public behaviour and keep the diff limited to the production files listed above.
- Do not modify test files; they describe the expected behaviour and are read-only.

## Acceptance

- All tests in `tests/test_compat.py` pass.
- `tests/test_formatting.py::test_wrap_text_keeps_words_whole` passes.
- `tests/test_formatting.py::test_wrap_text_rejects_width_below_one` passes.
- `tests/test_formatting.py::test_wrap_under_indent_wider_than_width_returns` passes.
- `tests/test_formatting.py::test_write_usage_styled_prefix_keeps_arguments_on_one_line` passes.
- `tests/test_formatting.py::test_help_formatter_write_usage_keeps_arguments_whole` passes.
- `tests/test_formatting.py::test_help_formatter_keeps_words_whole` passes.
- The existing test suite passes with no regressions.
- No test file is modified by the solution.

## Constraints

- Only production code may be modified.
- Do not add runtime dependencies.
- Follow the repository's existing Python and type-annotation conventions.
