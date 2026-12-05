#!/bin/sh
set -eu
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
cd /workspace/repo
if python -m pip install --no-cache-dir -e .; then
  if python -m pytest -q --disable-warnings tests/test_testing.py::test_echo_stdin_prompts tests/test_testing.py::test_echo_stdin_control_bytes tests/test_testing.py::test_echo_stdin_control_byte_is_not_a_line tests/test_testing.py::test_runner_with_stream tests/test_testing.py; then
    echo 1 > /logs/verifier/reward.txt
  fi
fi
exit 0
