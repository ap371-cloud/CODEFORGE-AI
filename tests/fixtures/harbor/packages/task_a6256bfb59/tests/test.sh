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
  if python -m pytest -q --disable-warnings tests/test_termui.py::test_echo_via_pager_real_pager_handles_ansi tests/test_termui.py::test_pipepager_less_detection_matches_stem tests/test_termui.py::test_pipepager_less_detection_case_insensitive_on_windows tests/test_termui.py::test_pipepager_less_raw_mode_detection tests/test_termui.py::test_echo_via_pager_streams_each_write tests/test_termui.py::test_tempfile_pager_handles_ansi tests/test_termui.py::test_tempfile_pager_passes_pager_params tests/test_termui.py::test_tempfile_pager_closes_file_before_unlink tests/test_termui.py; then
    echo 1 > /logs/verifier/reward.txt
  fi
fi
exit 0
