#!/bin/sh
set -eu
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
cd /workspace/repo
if python -m pip install --no-cache-dir -e .; then
  if python -m pytest -q --disable-warnings tests/test_types/test_Path.py::test_path_type tests/test_types/test_Path.py::test_path_converted_type_parameter_at_runtime tests/test_types/test_Path.py; then
    echo 1 > /logs/verifier/reward.txt
  fi
fi
exit 0
