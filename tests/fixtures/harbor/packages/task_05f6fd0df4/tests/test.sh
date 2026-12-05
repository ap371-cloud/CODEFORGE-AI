#!/bin/sh
set -eu
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
cd /workspace/repo
if python -m pip install --no-cache-dir -e .; then
  if python -m pytest -q --disable-warnings tests/test_arguments.py::test_argument_help_empty_string_lists_all tests/test_arguments.py::test_argument_get_help_record_never_none tests/test_arguments.py::test_argument_help_optional_metavar tests/test_arguments.py; then
    echo 1 > /logs/verifier/reward.txt
  fi
fi
exit 0
