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
  if python -m pytest -q --disable-warnings tests/test_options.py::test_show_envvar_auto_prefix_dash_in_command tests/test_options.py::test_show_envvar_empty tests/test_options.py::test_custom_validation tests/test_options.py::test_missing_envvar tests/test_options.py::test_missing_envvar_sequence tests/test_options.py::test_case_insensitive_choice tests/test_options.py; then
    echo 1 > /logs/verifier/reward.txt
  fi
fi
exit 0
