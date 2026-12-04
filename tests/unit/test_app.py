from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from codeforge.app import create_app
from codeforge.config import PROJECT_ROOT, load_settings
from codeforge.state import StateStore


@pytest.fixture
def client(tmp_path: Path) -> TestClient:
    settings = load_settings()
    app_settings = settings.app.model_copy(update={"data_dir": str(tmp_path / "state")})
    scoped = settings.model_copy(update={"app": app_settings})
    return TestClient(create_app(settings=scoped, store=StateStore(tmp_path / "state" / "pipeline.json")))


def test_index_serves_frontend(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert "CODEFORGE AI" in response.text


def test_meta_has_no_fabricated_capabilities(client: TestClient) -> None:
    body = client.get("/api/meta").json()
    runtime = body["runtime"]
    capabilities = body["capabilities"]
    assert body["demo_mode"] is False
    assert body["harbor_version"] == "0.25.0"
    assert capabilities == {
        "pipeline": False,
        "repository_analysis": True,
        "discovery": True,
        "task_generation": True,
        "reference_solutions": True,
        "test_execution": True,
        "local_test_execution_enabled": False,
        "eight_gate_validation": True,
        "harbor_package_generation": True,
        "harbor_lint": runtime["lint_ready"],
        "harbor_execution": runtime["execution_ready"],
    }
    assert capabilities["harbor_lint"] == (runtime["cli_installed"] and runtime["version_matches"])
    assert capabilities["harbor_execution"] == runtime["execution_ready"]


def test_health_reports_real_state(client: TestClient) -> None:
    body = client.get("/api/health").json()
    assert body["status"] == "ok"
    assert body["counts"]["repositories"] == 0


def test_collections_start_empty(client: TestClient) -> None:
    for path in ("/api/repositories", "/api/candidates", "/api/tasks", "/api/harbor/packages", "/api/reports"):
        body = client.get(path).json()
        assert body["items"] == []
        assert body["source"] == "pipeline"


def test_invalid_writes_are_explicit(client: TestClient) -> None:
    response = client.post("/api/tasks/generate", json={})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_request"

    response = client.post("/api/repositories", json={})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_repository_url"


def test_repository_registration_rejects_non_catalog_urls(client: TestClient) -> None:
    response = client.post("/api/repositories", json={"url": "http://github.com/pallets/click"})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_repository_url"

    response = client.post("/api/repositories", json={"url": "https://gitlab.com/pallets/click"})
    assert response.status_code == 400

    response = client.post("/api/repositories", json={"url": "https://github.com/other/project"})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "unsupported_repository"


def test_repository_registration_returns_service_record(tmp_path: Path) -> None:
    record = {
        "id": "click",
        "url": "https://github.com/pallets/click",
        "name": "pallets/click",
        "analysis_status": "analyzed",
        "baseline_commit": "a" * 40,
    }

    class StubService:
        def register(self, url: str) -> dict:
            assert url == record["url"]
            return record

    settings = load_settings()
    app_settings = settings.app.model_copy(update={"data_dir": str(tmp_path / "state")})
    scoped = settings.model_copy(update={"app": app_settings})
    client = TestClient(
        create_app(
            settings=scoped,
            store=StateStore(tmp_path / "state" / "pipeline.json"),
            service=StubService(),
        )
    )
    response = client.post("/api/repositories", json={"url": record["url"]})
    assert response.status_code == 200
    assert response.json()["baseline_commit"] == "a" * 40


def test_candidate_filters(client: TestClient) -> None:
    app = client.app
    store = app.state.store
    store.update(lambda state: state["candidates"].extend([
        {"id": "a", "repository_id": "click", "category": "validation", "title": "Range bounds", "summary": "Bounds"},
        {"id": "b", "repository_id": "zod", "category": "parsing", "title": "Date parse", "summary": "Dates"},
    ]))
    assert len(client.get("/api/candidates?repository_id=click").json()["items"]) == 1
    assert len(client.get("/api/candidates?category=parsing").json()["items"]) == 1
    assert len(client.get("/api/candidates?query=range").json()["items"]) == 1


def test_validation_and_report_missing_states(client: TestClient) -> None:
    assert client.get("/api/validation/task_001").json()["items"] == []
    assert client.get("/api/tests/task_001").json()["source"] == "pipeline"
    assert client.get("/api/reports/task_001").status_code == 404


def test_test_log_endpoint_only_serves_saved_logs_inside_generated_tasks(tmp_path: Path) -> None:
    (tmp_path / "frontend" / "assets").mkdir(parents=True)
    (tmp_path / "frontend" / "index.html").write_text("<html></html>", encoding="utf-8")
    log_file = tmp_path / "generated_tasks" / "task_demo" / "execution" / "001-feature.log"
    log_file.parent.mkdir(parents=True)
    log_file.write_text("2 passed in 0.10s\n", encoding="utf-8")

    settings = load_settings()
    app_settings = settings.app.model_copy(update={
        "data_dir": str(tmp_path / "state"),
        "generated_tasks_dir": "generated_tasks",
    })
    scoped = settings.model_copy(update={"app": app_settings, "project_root": tmp_path})
    store = StateStore(tmp_path / "state" / "pipeline.json")
    store.update(lambda state: state.update({
        "tests": {
            "task_demo": {
                "feature": [{"id": "ft_one", "status": "passed", "log_path": str(log_file)}],
                "baseline": [{"id": "ft_one", "status": "failed", "log_path": str(log_file)}],
            }
        }
    }) or None)
    client = TestClient(create_app(settings=scoped, store=store))

    response = client.get("/api/tasks/task_demo/logs/ft_one")
    assert response.status_code == 200
    assert "2 passed" in response.text

    assert client.get("/api/tasks/task_demo/logs/ft_one?phase=baseline").status_code == 200
    assert client.get("/api/tasks/task_demo/logs/ft_one?phase=other").status_code == 400
    assert client.get("/api/tasks/task_demo/logs/missing").status_code == 404


def test_corrupt_state_returns_structured_error(tmp_path: Path) -> None:
    state_path = tmp_path / "pipeline.json"
    state_path.write_text("{broken", encoding="utf-8")
    settings = load_settings()
    app_settings = settings.app.model_copy(update={"data_dir": str(tmp_path)})
    scoped = settings.model_copy(update={"app": app_settings})
    client = TestClient(create_app(settings=scoped, store=StateStore(state_path)))
    response = client.get("/api/repositories")
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "state_corrupt"


def test_discovery_requires_analyzed_repository(client: TestClient) -> None:
    response = client.post("/api/discovery", json={"repository_id": "click"})
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "repository_not_ready"


def test_generation_requires_analyzed_repository(client: TestClient) -> None:
    response = client.post(
        "/api/tasks/generate",
        json={"repository_id": "click", "candidate_ids": ["cand_1"]},
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "repository_not_ready"


def test_generation_returns_service_tasks(tmp_path: Path) -> None:
    task = {
        "id": "task_1",
        "title": "Fix greeting",
        "status": "generated",
        "repository_id": "click",
        "candidate_id": "cand_1",
        "baseline_commit": "b" * 40,
    }

    class StubGeneration:
        def run(self, repository_id: str, candidate_ids: list[str], limit=None) -> dict:
            assert repository_id == "click"
            assert candidate_ids == ["cand_1"]
            return {"items": [task], "source": "pipeline"}

    settings = load_settings()
    app_settings = settings.app.model_copy(update={"data_dir": str(tmp_path / "state")})
    scoped = settings.model_copy(update={"app": app_settings})
    client = TestClient(
        create_app(
            settings=scoped,
            store=StateStore(tmp_path / "state" / "pipeline.json"),
            generation=StubGeneration(),
        )
    )
    response = client.post(
        "/api/tasks/generate",
        json={"repository_id": "click", "candidate_ids": ["cand_1"]},
    )
    assert response.status_code == 200
    assert response.json()["items"][0]["id"] == "task_1"


def test_reference_endpoints_report_missing_state(client: TestClient) -> None:
    response = client.get("/api/tasks/task_1/reference")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "reference_not_found"

    response = client.post("/api/tasks/task_1/reference")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "task_not_found"


def test_reference_endpoints_delegate_to_service(tmp_path: Path) -> None:
    body = {
        "task_id": "task_1",
        "checks": [{"name": "solution_applies_at_base", "passed": True, "detail": "ok"}],
        "tests": {"feature": [], "regression": [], "negative": []},
    }

    class StubReference:
        def extract(self, task_id: str) -> dict:
            assert task_id == "task_1"
            return body

        def get(self, task_id: str) -> dict:
            assert task_id == "task_1"
            return body

    settings = load_settings()
    app_settings = settings.app.model_copy(update={"data_dir": str(tmp_path / "state")})
    scoped = settings.model_copy(update={"app": app_settings})
    client = TestClient(
        create_app(
            settings=scoped,
            store=StateStore(tmp_path / "state" / "pipeline.json"),
            reference=StubReference(),
        )
    )

    assert client.post("/api/tasks/task_1/reference").json()["task_id"] == "task_1"
    assert client.get("/api/tasks/task_1/reference").json()["task_id"] == "task_1"


def test_static_assets_are_served(client: TestClient) -> None:
    assert client.get("/assets/app.js").status_code == 200
    assert client.get("/assets/styles.css").status_code == 200
    assert (PROJECT_ROOT / "frontend" / "index.html").is_file()


def test_local_execution_is_disabled_by_default(client: TestClient) -> None:
    response = client.post("/api/tasks/task_1/execute")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "test_execution_unavailable"


def test_execution_route_returns_report_link(tmp_path: Path) -> None:
    (tmp_path / "frontend" / "assets").mkdir(parents=True)
    (tmp_path / "frontend" / "index.html").write_text("<html></html>", encoding="utf-8")
    class StubExecution:
        def run(self, task_id: str) -> dict:
            assert task_id == "task_demo"
            return {"task_id": task_id, "status": "passed", "summary": {"total": 1, "passed": 1, "failed": 0}}

    class StubReporting:
        def generate(self, task_id: str) -> dict:
            assert task_id == "task_demo"
            return {"download_url": "/api/reports/task_demo/download", "generated_at": "2026-12-03T00:00:00Z"}

    settings = load_settings()
    app_settings = settings.app.model_copy(update={"data_dir": str(tmp_path / "state")})
    scoped = settings.model_copy(update={"app": app_settings, "project_root": tmp_path})
    client = TestClient(create_app(
        settings=scoped,
        store=StateStore(tmp_path / "state" / "pipeline.json"),
        execution=StubExecution(),
        reporting=StubReporting(),
    ))
    response = client.post("/api/tasks/task_demo/execute")
    assert response.status_code == 200
    assert response.json()["report"]["download_url"] == "/api/reports/task_demo/download"
