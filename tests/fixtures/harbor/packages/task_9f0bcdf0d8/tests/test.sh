#!/bin/sh
set -eu
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
cd /workspace/repo
if python -m pip install --no-cache-dir -e .; then
  if python -m pytest -q --disable-warnings tests/test_arguments.py::test_deprecated_usage_help_record_without_help tests/test_arguments.py::test_spec_and_help_spec tests/test_arguments.py::test_help_spec_matches_help_record tests/test_deprecations.py::test_context_protected_args_deprecated tests/test_deprecations.py::test_parameter_human_readable_name_deprecated tests/test_deprecations.py::test_parameter_human_readable_name_override_deprecated tests/test_deprecations.py::test_parameter_subclass_without_override_is_silent tests/test_deprecations.py::test_isolated_filesystem_deprecated tests/test_options.py::test_help_spec tests/test_options.py::test_spec tests/test_options.py::test_spec_with_explicit_name tests/test_options.py::test_deprecated_warning tests/test_arguments.py tests/test_deprecations.py tests/test_options.py; then
    echo 1 > /logs/verifier/reward.txt
  fi
fi
exit 0
