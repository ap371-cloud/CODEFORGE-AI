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
  if python -m pytest -q --disable-warnings tests/test_compat.py::test_ansi_re_matches_whole_sequence tests/test_formatting.py::test_help_formatter_write_text tests/test_formatting.py::test_wrap_text_visible_width tests/test_formatting.py::test_wrap_text_keeps_words_whole tests/test_formatting.py::test_wrap_under_indent_wider_than_width_returns tests/test_formatting.py::test_write_usage_styled_prefix_keeps_arguments_on_one_line tests/test_formatting.py::test_help_formatter_write_usage_without_args_styled_prefix tests/test_formatting.py::test_help_formatter_write_usage_keeps_arguments_whole tests/test_formatting.py::test_help_formatter_keeps_words_whole tests/test_formatting.py::test_wrap_text_rejects_width_below_one tests/test_compat.py tests/test_formatting.py; then
    echo 1 > /logs/verifier/reward.txt
  fi
fi
exit 0
