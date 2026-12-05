from __future__ import annotations

from pathlib import Path

from fastapi import Body, FastAPI, HTTPException, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import __version__
from .config import Settings, load_settings
from .execution import TestExecutionError, TestExecutionUnavailable
from .execution_service import ExecutionReferenceMissing, ExecutionTaskNotFound, TestExecutionService
from .harbor import (
    HarborExecutionDisabled,
    HarborPackageError,
    HarborPackageMissing,
    HarborReferenceMissing,
    HarborService,
    HarborTaskNotFound,
    HarborUnavailable,
)
from .logging import configure_logging, get_logger
from .repository import InvalidRepositoryUrl, RepositoryDirty, RepositoryError, UnsupportedRepository
from .service import (
    DiscoveryNotReady,
    DiscoveryService,
    GenerationNotReady,
    NoCandidates,
    ReferenceService,
    RepositoryService,
    TaskGenerationService,
    TaskNotFound,
    UnknownCandidates,
)
from .solutions import (
    ReferenceArtifactMissing,
    ReferenceNotFound,
    ReferenceUnavailable,
)
from .state import StateCorruptError, StateStore
from .validation import build_validation
from .reporting import ReportService, ReportTaskNotFound

logger = get_logger("codeforge.api")


def _error(code: str, message: str, status_code: int = 400, details: dict | None = None) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message, "details": details}},
    )


def create_app(
    settings: Settings | None = None,
    store: StateStore | None = None,
    service: RepositoryService | None = None,
    discovery: DiscoveryService | None = None,
    generation: TaskGenerationService | None = None,
    reference: ReferenceService | None = None,
    execution: TestExecutionService | None = None,
    harbor_service: HarborService | None = None,
    reporting: ReportService | None = None,
) -> FastAPI:
    settings = settings or load_settings()
    configure_logging(settings.logging, settings.path("data_dir") / "codeforge.log")
    store = store or StateStore(settings.path("data_dir") / "pipeline.json")
    service = service or RepositoryService(settings, store)
    discovery = discovery or DiscoveryService(settings, store)
    generation = generation or TaskGenerationService(settings, store)
    reference = reference or ReferenceService(settings, store)
    execution = execution or TestExecutionService(settings, store)
    harbor_service = harbor_service or HarborService(settings, store)
    reporting = reporting or ReportService(settings, store)

    app = FastAPI(title=settings.app.name, version=__version__)
    app.state.settings = settings
    app.state.store = store
    app.state.service = service
    app.state.discovery = discovery
    app.state.generation = generation
    app.state.reference = reference
    app.state.execution = execution
    app.state.harbor_service = harbor_service
    app.state.reporting = reporting

    frontend_dir = settings.project_root / "frontend"
    app.mount("/assets", StaticFiles(directory=frontend_dir / "assets"), name="assets")

    @app.exception_handler(StateCorruptError)
    async def state_corrupt_handler(_request, exc: StateCorruptError) -> JSONResponse:
        logger.error("state file rejected", extra={"context": {"path": str(exc.path)}})
        return _error("state_corrupt", str(exc), 500, {"path": str(exc.path)})

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        return FileResponse(frontend_dir / "index.html")

    @app.get("/api/health")
    def health() -> dict:
        state = store.load()
        return {
            "status": "ok",
            "state_file": str(store.path),
            "counts": {
                "repositories": len(state["repositories"]),
                "candidates": len(state["candidates"]),
                "tasks": len(state["tasks"]),
            },
        }

    @app.get("/api/meta")
    def meta() -> dict:
        harbor_runtime = harbor_service.runtime_status()
        return {
            "product": settings.app.name,
            "version": __version__,
            "harbor_version": settings.harbor.version,
            "demo_mode": False,
            "runtime": harbor_runtime,
            "capabilities": {
                "pipeline": False,
                "repository_analysis": True,
                "discovery": True,
                "task_generation": True,
                "reference_solutions": True,
                "test_execution": True,
                "local_test_execution_enabled": settings.execution.allow_local_execution,
                "eight_gate_validation": True,
                "harbor_package_generation": True,
                "harbor_lint": harbor_runtime["lint_ready"],
                "harbor_execution": harbor_runtime["execution_ready"],
            },
        }

    @app.get("/api/repositories")
    def repositories() -> dict:
        return {"items": store.load()["repositories"], "source": "pipeline"}

    @app.post("/api/repositories")
    def register_repository(payload: dict = Body(...)) -> JSONResponse:
        url = payload.get("url")
        if not isinstance(url, str) or not url.strip():
            return _error("invalid_repository_url", "Body must contain a non-empty url", 400)
        try:
            record = service.register(url.strip())
        except InvalidRepositoryUrl as exc:
            return _error(exc.code, str(exc), 400)
        except UnsupportedRepository as exc:
            return _error(exc.code, str(exc), 400)
        except RepositoryDirty as exc:
            return _error(exc.code, str(exc), 409)
        except RepositoryError as exc:
            return _error(exc.code, str(exc), 502)
        return JSONResponse(record)

    @app.post("/api/discovery")
    def run_discovery(payload: dict | None = Body(default=None)) -> JSONResponse:
        payload = payload or {}
        repository_id = payload.get("repository_id", "click")
        if not isinstance(repository_id, str) or not repository_id.strip():
            return _error("invalid_request", "repository_id must be a non-empty string", 400)
        try:
            limit = int(payload.get("limit", 25))
        except (TypeError, ValueError):
            return _error("invalid_request", "limit must be an integer", 400)
        limit = max(1, min(limit, 100))
        try:
            result = discovery.run(repository_id.strip(), limit)
        except DiscoveryNotReady as exc:
            return _error(exc.code, str(exc), 409)
        except RepositoryError as exc:
            return _error(exc.code, str(exc), 502)
        return JSONResponse(result)

    @app.get("/api/candidates")
    def candidates(
        repository_id: str | None = None,
        category: str | None = None,
        query: str | None = None,
    ) -> dict:
        items = store.load()["candidates"]
        if repository_id:
            items = [item for item in items if item.get("repository_id") == repository_id]
        if category:
            items = [item for item in items if item.get("category") == category]
        if query:
            needle = query.casefold()
            items = [
                item
                for item in items
                if needle in f"{item.get('title', '')} {item.get('summary', '')} {item.get('category', '')}".casefold()
            ]
        return {"items": items, "source": "pipeline"}

    @app.get("/api/tasks")
    def tasks() -> dict:
        return {"items": store.load()["tasks"], "source": "pipeline"}

    @app.post("/api/tasks/generate")
    def generate_tasks(payload: dict | None = Body(default=None)) -> JSONResponse:
        payload = payload or {}
        repository_id = payload.get("repository_id", "click")
        if not isinstance(repository_id, str) or not repository_id.strip():
            return _error("invalid_request", "repository_id must be a non-empty string", 400)
        candidate_ids = payload.get("candidate_ids")
        if (
            not isinstance(candidate_ids, list)
            or not candidate_ids
            or not all(isinstance(item, str) and item.strip() for item in candidate_ids)
        ):
            return _error("invalid_request", "candidate_ids must be a non-empty list of strings", 400)
        try:
            result = generation.run(repository_id.strip(), [item.strip() for item in candidate_ids])
        except GenerationNotReady as exc:
            return _error(exc.code, str(exc), 409)
        except UnknownCandidates as exc:
            return _error(exc.code, str(exc), 404, {"missing": exc.ids})
        except NoCandidates as exc:
            return _error(exc.code, str(exc), 409)
        except RepositoryError as exc:
            return _error(exc.code, str(exc), 502)
        return JSONResponse(result)

    @app.get("/api/tasks/{task_id}/reference")
    def get_reference(task_id: str) -> JSONResponse:
        try:
            return JSONResponse(reference.get(task_id))
        except ReferenceNotFound as exc:
            return _error(exc.code, str(exc), 404)
        except ReferenceArtifactMissing as exc:
            return _error(exc.code, str(exc), 500)

    @app.post("/api/tasks/{task_id}/reference")
    def extract_reference(task_id: str) -> JSONResponse:
        try:
            return JSONResponse(reference.extract(task_id))
        except TaskNotFound as exc:
            return _error(exc.code, str(exc), 404)
        except ReferenceUnavailable as exc:
            return _error(exc.code, str(exc), 409)
        except ReferenceArtifactMissing as exc:
            return _error(exc.code, str(exc), 500)
        except RepositoryError as exc:
            return _error(exc.code, str(exc), 502)

    @app.post("/api/tasks/{task_id}/execute")
    def execute_tests(task_id: str) -> JSONResponse:
        try:
            result = execution.run(task_id)
            report_record = reporting.generate(task_id)
            return JSONResponse({
                **result,
                "report": {
                    "download_url": report_record["download_url"],
                    "generated_at": report_record["generated_at"],
                },
            })
        except ExecutionTaskNotFound as exc:
            return _error(exc.code, str(exc), 404)
        except ExecutionReferenceMissing as exc:
            return _error(exc.code, str(exc), 409)
        except TestExecutionUnavailable as exc:
            return _error(exc.code, str(exc), 409)
        except ReportTaskNotFound as exc:
            return _error(exc.code, str(exc), 404)
        except TestExecutionError as exc:
            logger.exception("test execution failed", extra={"context": {"task": task_id}})
            return _error(exc.code, str(exc), 500)

    @app.get("/api/validation/{task_id}")
    def validation(task_id: str) -> dict:
        state = store.load()
        report = next((item for item in state["reports"] if item.get("task_id") == task_id), None)
        return {
            "items": state["validation"].get(task_id, []),
            "status": report.get("status", "not_run") if report else "not_run",
            "source": "pipeline",
        }

    @app.post("/api/validation/{task_id}/run")
    def run_validation(task_id: str) -> JSONResponse:
        state = store.load()
        if not any(item.get("id") == task_id for item in state["tasks"]):
            return _error("task_not_found", f"No task named {task_id}", 404)
        snapshot = build_validation(state, task_id)

        def persist(current: dict) -> None:
            current["validation"][task_id] = snapshot["items"]
            gate_status = next(
                (item["status"] for item in snapshot["items"] if item["id"] == "reference_tests"),
                "not_run",
            )
            for task in current["tasks"]:
                if task.get("id") == task_id:
                    task["status"] = (
                        "validated" if snapshot["status"] == "passed"
                        else "failed" if snapshot["status"] == "failed"
                        else "generated"
                    )
                    task["execution_status"] = gate_status
            report = {
                "task_id": task_id,
                "status": snapshot["status"],
                "generated_at": snapshot["generated_at"],
                "body": snapshot,
            }
            current["reports"] = [
                item for item in current["reports"] if item.get("task_id") != task_id
            ]
            current["reports"].append(report)

        store.update(persist)
        report_record = reporting.generate(task_id)
        return JSONResponse({
            **snapshot,
            "report": {
                "download_url": report_record["download_url"],
                "generated_at": report_record["generated_at"],
            },
        })

    @app.get("/api/tests/{task_id}")
    def tests(task_id: str) -> dict:
        return {**store.load()["tests"].get(task_id, {}), "source": "pipeline"}

    @app.get("/api/tasks/{task_id}/logs/{test_id}")
    def test_log(task_id: str, test_id: str, phase: str = "reference") -> Response:
        if phase not in {"reference", "baseline"}:
            return _error("invalid_phase", "Supported log phases: reference, baseline", 400)
        groups = ("feature", "regression", "negative") if phase == "reference" else ("baseline",)
        record = store.load()["tests"].get(task_id) or {}
        rows = [row for group in groups for row in record.get(group, [])]
        row = next((item for item in rows if item.get("id") == test_id), None)
        if row is None or not row.get("log_path"):
            return _error("log_not_found", f"No saved log for {test_id}", 404)
        log_path = Path(row["log_path"]).resolve()
        log_root = settings.path("generated_tasks_dir").resolve()
        if not log_path.is_file() or not log_path.is_relative_to(log_root):
            return _error("log_not_found", f"No saved log for {test_id}", 404)
        return Response(content=log_path.read_text(encoding="utf-8", errors="replace"), media_type="text/plain; charset=utf-8")

    @app.get("/api/harbor/packages")
    def harbor_packages() -> dict:
        return {"items": store.load()["harbor_packages"], "source": "pipeline"}

    @app.post("/api/harbor/packages/{task_id}")
    def generate_harbor_package(task_id: str) -> JSONResponse:
        try:
            return JSONResponse(harbor_service.generate(task_id))
        except HarborTaskNotFound as exc:
            return _error(exc.code, str(exc), 404)
        except HarborReferenceMissing as exc:
            return _error(exc.code, str(exc), 409)
        except HarborPackageError as exc:
            return _error(exc.code, str(exc), 409)
        except (OSError, ValueError) as exc:
            logger.exception("Harbor package generation failed", extra={"context": {"task": task_id}})
            return _error("harbor_package_error", str(exc), 500)

    @app.post("/api/harbor/packages/{task_id}/lint")
    def lint_harbor_package(task_id: str) -> JSONResponse:
        try:
            return JSONResponse(harbor_service.lint(task_id))
        except HarborPackageMissing as exc:
            return _error(exc.code, str(exc), 404)
        except HarborUnavailable as exc:
            return _error(exc.code, str(exc), 409)
        except HarborPackageError as exc:
            return _error(exc.code, str(exc), 409)

    @app.post("/api/harbor/packages/{task_id}/run")
    def run_harbor_package(task_id: str) -> JSONResponse:
        try:
            return JSONResponse(harbor_service.run(task_id))
        except HarborPackageMissing as exc:
            return _error(exc.code, str(exc), 404)
        except (HarborUnavailable, HarborExecutionDisabled, HarborPackageError) as exc:
            return _error(exc.code, str(exc), 409)

    @app.get("/api/reports")
    def reports() -> dict:
        return {"items": store.load()["reports"], "source": "pipeline"}

    @app.post("/api/reports/{task_id}/generate")
    def generate_report(task_id: str) -> JSONResponse:
        try:
            return JSONResponse(reporting.generate(task_id))
        except ReportTaskNotFound as exc:
            return _error(exc.code, str(exc), 404)

    @app.get("/api/reports/{task_id}")
    def report(task_id: str) -> JSONResponse:
        for record in store.load()["reports"]:
            if record.get("task_id") == task_id:
                return JSONResponse(record.get("body", record))
        return _error("report_not_found", f"No report for {task_id}", 404)

    @app.get("/api/reports/{task_id}/download")
    def download_report(task_id: str, format: str = "json") -> Response:
        fmt = (format or "json").lower()
        if fmt not in {"json", "csv"}:
            return _error("invalid_format", "Supported report formats: json, csv", 400)
        try:
            path = reporting.path_for(task_id)
            if fmt == "csv":
                body = reporting.csv_for(task_id)
                return Response(
                    content=body,
                    media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="codeforge-{task_id}-report.csv"'},
                )
        except ReportTaskNotFound as exc:
            return _error(exc.code, str(exc), 404)
        if not path.is_file():
            return _error("report_not_found", f"No downloadable report for {task_id}", 404)
        return FileResponse(
            path,
            media_type="application/json",
            filename=f"codeforge-{task_id}-report.json",
        )

    return app
