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
  if python -m pytest -q --disable-warnings tests/test_basic.py::test_basic_functionality tests/test_basic.py::test_param_named_help tests/test_basic.py::test_param_squatting_help_option_name tests/test_basic.py::test_option_reusing_help_flag tests/test_basic.py::test_repr tests/test_options.py::test_flag_group_competition_duplicate_option_name tests/test_options.py::test_argument_sharing_param_name_warning tests/test_options.py::test_options_sharing_name_no_warning tests/test_basic.py tests/test_info_dict.py tests/test_options.py; then
    echo 1 > /logs/verifier/reward.txt
  fi
fi
exit 0
