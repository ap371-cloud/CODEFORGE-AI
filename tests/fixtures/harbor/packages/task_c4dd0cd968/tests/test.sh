#!/bin/sh
set -eu
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
cd /workspace/repo
if python -m pip install --no-cache-dir -e .; then
  if python -m pytest -q --disable-warnings tests/test_commands.py::test_deprecated_empty_help_no_leading_space tests/test_commands.py::test_deprecated_help_text_is_not_translated tests/test_commands.py::test_deprecated_in_invocation tests/test_commands.py; then
    echo 1 > /logs/verifier/reward.txt
  fi
fi
exit 0
