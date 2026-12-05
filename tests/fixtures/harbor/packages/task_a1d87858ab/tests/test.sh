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
  if python -m pytest -q --disable-warnings tests/test_termui.py::test_fast_edit tests/test_termui.py::test_edit tests/test_termui.py::test_edit_pathlib tests/test_termui.py::test_getchar_windows_exceptions tests/test_termui.py; then
    echo 1 > /logs/verifier/reward.txt
  fi
fi
exit 0
