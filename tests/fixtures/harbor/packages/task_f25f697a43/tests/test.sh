#!/bin/sh
set -eu
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
cd /workspace/repo
if python -m pip install --no-cache-dir -e .; then
  if python -m pytest -q --disable-warnings tests/test_arguments.py::test_argument_help_options_only_no_arguments_section tests/test_arguments.py::test_argument_help_lists_undocumented_arguments tests/test_arguments.py::test_argument_help_undocumented_arguments_only_no_section tests/test_arguments.py::test_argument_help_deprecated_without_help_lists_all tests/test_arguments.py::test_argument_help_empty_string_lists_all tests/test_arguments.py::test_argument_help_optional_metavar tests/test_arguments.py; then
    echo 1 > /logs/verifier/reward.txt
  fi
fi
exit 0
