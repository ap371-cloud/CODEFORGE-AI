#!/bin/sh
set -eu
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
cd /workspace/repo
if python -m pip install --no-cache-dir -e .; then
  if python -m pytest -q --disable-warnings tests/test_utils/test_make_default_short_help.py::test_make_default_short_help tests/test_utils/test_make_default_short_help.py; then
    echo 1 > /logs/verifier/reward.txt
  fi
fi
exit 0
