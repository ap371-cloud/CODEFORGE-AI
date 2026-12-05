from __future__ import annotations

from pathlib import Path

from codeforge.harbor import _directory_digest

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "harbor" / "task_f67c2bb6c2"
EXPECTED_HASH = "0c837407794367860933b32f28465f62715e490b84752a4148c617f660919f55"


def test_frozen_harbor_package_is_unchanged() -> None:
    assert _directory_digest(FIXTURE) == EXPECTED_HASH


def test_frozen_harbor_package_has_scoped_verifier() -> None:
    verifier = (FIXTURE / "tests" / "test.sh").read_text(encoding="utf-8")
    assert "tests/test_utils/test_make_default_short_help.py" in verifier
    assert "reward.txt" in verifier
