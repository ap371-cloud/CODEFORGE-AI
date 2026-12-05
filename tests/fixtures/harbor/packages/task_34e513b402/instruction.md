Repository workspace: /workspace/repo

The repository is checked out at the exact baseline commit recorded in task.toml metadata. Make the requested production-code change only. Do not modify tests or task infrastructure.

# Drop `Sentinel.__copy__` and `__deepcopy__`, test its `object()` values

Work in the repository at baseline `884772088134d701385458a99bb6da0a5bb80d42`.

Changes src/click/_utils.py with coverage in tests/test_utils/test_sentinel.py.

## Files expected to change

- `src/click/_utils.py`

## Requirements

- Implement the requested change: Drop `Sentinel.__copy__` and `__deepcopy__`, test its `object()` values.
- Remove `__copy__` and `__deepcopy__` from `Sentinel` in `src/click/_utils.py`.
- Preserve unrelated public behaviour and keep the diff limited to the production files listed above.
- Do not modify test files; they describe the expected behaviour and are read-only.

## Acceptance

- `tests/test_utils/test_sentinel.py::test_sentinel_value_is_a_bare_object` passes.
- The existing test suite passes with no regressions.
- No test file is modified by the solution.

## Constraints

- Only production code may be modified.
- Do not add runtime dependencies.
- Follow the repository's existing Python and type-annotation conventions.
