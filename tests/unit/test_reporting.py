from pathlib import Path

from codeforge.config import load_settings
from codeforge.reporting import ReportService
from codeforge.state import StateStore


def _settings(tmp_path: Path):
    settings = load_settings()
    app = settings.app.model_copy(update={"data_dir": str(tmp_path / "state")})
    return settings.model_copy(update={"app": app, "project_root": tmp_path})


def test_report_csv_export_contains_task_and_gate_rows(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    store = StateStore(settings.path("data_dir") / "pipeline.json")
    store.update(lambda state: state.update({
        "tasks": [{"id": "task_demo", "title": "Demo", "status": "generated", "repository_id": "click", "candidate_id": "cand_demo"}],
        "references": {"task_demo": {"task_id": "task_demo", "checks": [], "tests": {"feature": [], "regression": [], "negative": []}}},
        "tests": {"task_demo": {"feature": [], "regression": [], "negative": []}},
        "validation": {"task_demo": []},
        "harbor_packages": [{"task_id": "task_demo", "lint_status": "passed", "execution_status": "not_run", "reward": None}],
    }) or None)

    service = ReportService(settings, store)
    record = service.generate("task_demo")
    csv_text = service.csv_for("task_demo")

    assert record["task_id"] == "task_demo"
    assert "task_demo" in csv_text
    assert "harbor" in csv_text
    assert "lint_status" in csv_text


def test_report_includes_baseline_and_status_counts(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    store = StateStore(settings.path("data_dir") / "pipeline.json")
    store.update(lambda state: state.update({
        "tasks": [{
            "id": "task_demo",
            "title": "Demo",
            "status": "generated",
            "repository_id": "click",
            "candidate_id": "cand_demo",
            "baseline_commit": "a" * 40,
            "instruction": "Fix it.",
            "acceptance_criteria": ["It works."],
        }],
        "references": {"task_demo": {"task_id": "task_demo", "checks": [], "tests": {}}},
        "tests": {
            "task_demo": {
                "feature": [{"id": "ft_one", "name": "test_one", "status": "passed", "duration_ms": 12}],
                "regression": [{"id": "rt_one", "name": "test_existing", "status": "timeout"}],
                "negative": [],
                "baseline": [{"id": "ft_one", "name": "test_one", "status": "failed", "failure_reason": "assertion"}],
            }
        },
        "harbor_packages": [],
    }) or None)

    service = ReportService(settings, store)
    record = service.generate("task_demo")
    summary = record["body"]["execution_summary"]
    csv_text = service.csv_for("task_demo")

    assert summary["feature"]["passed"] == 1
    assert summary["regression"]["timeout"] == 1
    assert summary["baseline"]["failed"] == 1
    assert summary["reference_total"]["timeout"] == 1
    assert "execution_summary,feature.passed,1" in csv_text
    assert "test:baseline,test_one,failed" in csv_text
