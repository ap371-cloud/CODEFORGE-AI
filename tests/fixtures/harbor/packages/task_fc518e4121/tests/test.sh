#!/bin/sh
set -eu
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
cd /workspace/repo
if python -m pip install --no-cache-dir -e .; then
  if python -m pytest -q --disable-warnings tests/test_abort_interrupt.py::test_interrupt_while_reporting_abort tests/test_abort_interrupt.py::test_interrupt_while_reporting_error tests/test_abort_interrupt.py::test_interrupt_while_exiting_after_success tests/test_abort_interrupt.py::test_late_interrupt_with_disabled_standalone_mode tests/test_abort_interrupt.py; then
    echo 1 > /logs/verifier/reward.txt
  fi
fi
exit 0
