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
  if python -m pytest -q --disable-warnings tests/test_termui.py::test_tempfile_pager_accepts_text tests/test_termui.py::test_tempfile_pager_handles_ansi tests/test_termui.py::test_confirmation_prompt tests/test_termui.py::test_prompt_and_confirm_ansi_respects_color tests/test_termui.py::test_false_show_default_cause_no_default_display_in_prompt tests/test_testing.py::test_command_standalone_mode_returns_value tests/test_testing.py::test_context_settings_color tests/test_testing.py::test_context_settings_override_command tests/test_testing.py::test_file_stdin_attrs tests/test_testing.py::test_context_settings_duplicates_extra tests/test_termui.py tests/test_testing.py; then
    echo 1 > /logs/verifier/reward.txt
  fi
fi
exit 0
