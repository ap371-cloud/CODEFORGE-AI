from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from codeforge.harbor import _directory_digest

ROOT = Path(__file__).resolve().parents[2]
PACKAGES = ROOT / "tests" / "fixtures" / "harbor" / "packages"
MANIFEST = ROOT / "tests" / "fixtures" / "harbor" / "packages.json"


def test_committed_harbor_packages_match_manifest() -> None:
    entries = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert len(entries) == 25
    by_task = {entry["task_id"]: entry["package_hash"] for entry in entries}
    assert set(by_task) == {path.name for path in PACKAGES.iterdir() if path.is_dir()}
    for task_id, expected_hash in by_task.items():
        assert _directory_digest(PACKAGES / task_id) == expected_hash


def test_matrix_summary_combines_trial_records(tmp_path: Path) -> None:
    artifacts = tmp_path / "artifacts"
    for task_id, status, reward in [
        ("task_ok", "passed", 1.0),
        ("task_fail", "failed", None),
    ]:
        package_dir = artifacts / f"harbor-oracle-{task_id}"
        package_dir.mkdir(parents=True)
        (package_dir / "trial-summary.json").write_text(
            json.dumps(
                {
                    "task_id": task_id,
                    "status": status,
                    "reward": reward,
                    "package_hash": "a" * 64,
                    "finished_at": "2026-12-05T00:00:00+00:00",
                }
            ),
            encoding="utf-8",
        )

    output_dir = tmp_path / "report"
    subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "harbor_matrix_summary.py"),
            "--artifacts-root",
            str(artifacts),
            "--output-dir",
            str(output_dir),
        ],
        check=True,
        capture_output=True,
        text=True,
    )

    rows = json.loads((output_dir / "matrix-summary.json").read_text(encoding="utf-8"))
    assert [row["task_id"] for row in rows] == ["task_fail", "task_ok"]
    report = (output_dir / "matrix-summary.md").read_text(encoding="utf-8")
    assert "Passed: **1/2**" in report
    assert "| `task_fail` | failed | — |" in report
