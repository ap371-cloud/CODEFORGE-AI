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
  if python -m pytest -q --disable-warnings tests/test_termui.py::test_echo_via_pager_tty_pager_missing tests/test_termui.py::test_get_pager_file_nullpager_wraps_textio_stream tests/test_termui.py::test_get_pager_file_nullpager_keeps_stringio_stream tests/test_termui.py::test_get_pager_file_close_does_not_close_borrowed_stream tests/test_termui.py::test_tempfile_pager_accepts_text tests/test_termui.py::test_tempfile_pager_handles_ansi tests/test_termui.py::test_get_pager_file_flushes_stream_on_exception tests/test_utils/test_echo_via_pager.py::test_echo_via_pager_yields_before_exception tests/test_termui.py tests/test_utils/test_echo_via_pager.py; then
    echo 1 > /logs/verifier/reward.txt
  fi
fi
exit 0
