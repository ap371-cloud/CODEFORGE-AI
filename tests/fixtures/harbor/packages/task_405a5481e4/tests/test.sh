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
  if python -m pytest -q --disable-warnings tests/test_info_dict.py::test_paramtype_no_name tests/test_info_dict.py::test_param_to_info_dict_help tests/test_info_dict.py::test_param_to_info_dict_deprecated_help tests/test_info_dict.py::test_argument_to_info_dict_nargs tests/test_info_dict.py; then
    echo 1 > /logs/verifier/reward.txt
  fi
fi
exit 0
