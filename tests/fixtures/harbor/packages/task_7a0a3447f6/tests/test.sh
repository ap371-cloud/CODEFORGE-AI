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
  if python -m pytest -q --disable-warnings tests/test_testing.py::test_runner tests/test_testing.py::test_echo_stdin_stream tests/test_testing.py::test_echo_stdin_prompts tests/test_testing.py::test_runner_with_stream tests/test_utils/test_KeepOpenFile.py::test_iter_keepopenfile tests/test_utils/test_LazyFile.py::test_iter_lazyfile tests/test_utils/test_make_default_short_help.py::test_make_default_short_help tests/test_testing.py tests/test_utils/test_KeepOpenFile.py tests/test_utils/test_LazyFile.py tests/test_utils/test_make_default_short_help.py; then
    echo 1 > /logs/verifier/reward.txt
  fi
fi
exit 0
