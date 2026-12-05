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
  if python -m pytest -q --disable-warnings tests/test_deprecations.py::test_stream_helper_deprecated tests/test_deprecations.py::test_utilities_deprecated tests/test_testing.py::test_runner tests/test_testing.py::test_echo_stdin_stream tests/test_testing.py::test_echo_stdin_prompts tests/test_testing.py::test_runner_with_stream tests/test_deprecations.py tests/test_testing.py; then
    echo 1 > /logs/verifier/reward.txt
  fi
fi
exit 0
