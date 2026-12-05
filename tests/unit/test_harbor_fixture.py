from __future__ import annotations

from pathlib import Path

from codeforge.harbor import _directory_digest

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "harbor" / "task_f67c2bb6c2"
EXPECTED_HASH = "7d4be9e6d751540e914c4ef2e93ec37ff557d7d99b9d0005f21b9147de0950b6"


def test_frozen_harbor_package_is_unchanged() -> None:
    assert _directory_digest(FIXTURE) == EXPECTED_HASH


def test_frozen_harbor_package_has_scoped_verifier() -> None:
    verifier = (FIXTURE / "tests" / "test.sh").read_text(encoding="utf-8")
    assert "tests/test_utils/test_make_default_short_help.py" in verifier
    assert "reward.txt" in verifier
