#!/usr/bin/env python3
"""Combine per-package Harbor trial summaries into one matrix report."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path


def load_summaries(artifacts_root: Path) -> list[dict]:
    records: dict[str, dict] = {}
    for path in sorted(artifacts_root.rglob("trial-summary.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        task_id = record.get("task_id")
        if not task_id:
            continue
        previous = records.get(task_id)
        if previous is None or record.get("finished_at", "") >= previous.get("finished_at", ""):
            records[task_id] = record
    return sorted(records.values(), key=lambda row: row["task_id"])


def markdown_table(rows: list[dict]) -> str:
    lines = [
        "# Harbor Oracle matrix",
        "",
        "| Task | Status | Reward | Package hash | Finished |",
        "| --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        reward = row.get("reward")
        reward_text = "—" if reward is None else f"{reward:.2f}"
        package_hash = (row.get("package_hash") or "")[:12]
        lines.append(
            f"| `{row['task_id']}` | {row.get('status', 'missing')} | "
            f"{reward_text} | `{package_hash}` | {row.get('finished_at', '')} |"
        )
    passed = sum(1 for row in rows if row.get("status") == "passed")
    lines.extend(
        [
            "",
            f"Passed: **{passed}/{len(rows)}**",
            "",
            "A trial is `passed` only when Harbor completed and the verifier reward was `1.0`.",
        ]
    )
    return "\n".join(lines) + "\n"


def write_csv(rows: list[dict], path: Path) -> None:
    fields = [
        "task_id",
        "status",
        "reward",
        "package_hash",
        "started_at",
        "finished_at",
        "harbor_version",
        "docker_server",
        "detail",
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifacts-root", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()

    rows = load_summaries(args.artifacts_root)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "matrix-summary.json").write_text(
        json.dumps(rows, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    write_csv(rows, args.output_dir / "matrix-summary.csv")
    report = markdown_table(rows)
    (args.output_dir / "matrix-summary.md").write_text(report, encoding="utf-8")
    print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
