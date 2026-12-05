#!/bin/sh
set -eu
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
cd /workspace/repo
if python -m pip install --no-cache-dir -e .; then
  if python -m pytest -q --disable-warnings tests/test_termui.py::test_tempfile_pager_accepts_text tests/test_termui.py::test_tempfile_pager_handles_ansi tests/test_termui.py::test_get_pager_file_flushes_stream_on_exception tests/test_termui.py::test_editor_unclosed_quote tests/test_termui.py; then
    echo 1 > /logs/verifier/reward.txt
  fi
fi
exit 0
