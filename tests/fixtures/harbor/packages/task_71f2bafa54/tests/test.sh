#!/bin/sh
set -eu
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
cd /workspace/repo
git checkout -- tests 2>/dev/null || true
if [ -d tests ]; then git clean -fdxq tests; fi
if [ -f /tests/tests.patch ] && grep -q '^diff --git ' /tests/tests.patch; then
  git apply --whitespace=nowarn /tests/tests.patch
fi
if python -m pip install --no-cache-dir -e .; then
  if python -m pytest -q --disable-warnings tests/test_compat.py::test_is_jupyter_kernel_output tests/test_compat.py::test_should_strip_ansi tests/test_compat.py::test_strip_ansi_removes_full_sequence tests/test_compat.py::test_strip_ansi_is_superset_of_legacy tests/test_compat.py::test_strip_ansi_mixed_content tests/test_compat.py::test_strip_ansi_stops_at_final_byte tests/test_compat.py::test_strip_ansi_leaves_plain_text tests/test_compat.py::test_strip_ansi_leaves_incomplete_sequences tests/test_compat.py::test_strip_ansi_is_idempotent tests/test_compat.py::test_term_len tests/test_compat.py::test_ansi_re_matches_whole_sequence tests/test_compat.py::test_truncate_visible tests/test_formatting.py::test_help_formatter_write_text tests/test_formatting.py::test_wrap_text_visible_width tests/test_utils/test_style.py::test_unstyle_other_ansi tests/test_utils/test_style.py::test_styling_invalid_color tests/test_compat.py tests/test_formatting.py tests/test_utils/test_style.py; then
    echo 1 > /logs/verifier/reward.txt
  fi
fi
exit 0
