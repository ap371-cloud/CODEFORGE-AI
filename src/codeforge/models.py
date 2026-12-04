from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

AnalysisStatus = Literal[
    "not_analyzed", "analyzing", "analyzed", "failed"
]
TaskStatus = Literal["draft", "generated", "validated", "failed"]
StepStatus = Literal[
    "not_run", "running", "passed", "failed", "skipped", "timeout", "infrastructure_error"
]
ExecutionStatus = Literal[
    "not_run", "running", "passed", "failed", "skipped", "timeout", "infrastructure_error"
]


class ApiError(BaseModel):
    code: str
    message: str
    details: dict | None = None


class ErrorResponse(BaseModel):
    error: ApiError


class RepositoryRecord(BaseModel):
    id: str
    url: str
    name: str
    language: str = "unknown"
    analysis_status: AnalysisStatus = "not_analyzed"
    baseline_commit: str | None = None
    source_dirs: list[str] = Field(default_factory=list)
    test_dirs: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)
    analysis: dict = Field(default_factory=dict)
    local_path: str | None = None
    checked_at: datetime | None = None
    failure_reason: str | None = None


class CandidateRecord(BaseModel):
    id: str
    repository_id: str
    title: str
    summary: str
    category: str
    difficulty: Literal["easy", "medium", "hard"]
    evidence_commit: str
    base_commit: str | None = None
    duplicate_of: str | None = None
    evidence_paths: list[str] = Field(default_factory=list)
    evidence: dict = Field(default_factory=dict)
    checks: list[dict] = Field(default_factory=list)
    rejected_reason: str | None = None


class TaskRecord(BaseModel):
    id: str
    title: str
    status: TaskStatus = "draft"
    repository_id: str
    candidate_id: str
    baseline_commit: str
    evidence_commit: str = ""
    category: str = ""
    difficulty: str = ""
    requirements: list[str] = Field(default_factory=list)
    acceptance_criteria: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    expected_behaviour: str = ""
    instruction: str = ""
    technical_context: list[str] = Field(default_factory=list)
    changed_files: list[str] = Field(default_factory=list)
    test_files: list[str] = Field(default_factory=list)
    execution_status: str | None = None
    quality: dict = Field(default_factory=dict)
    generated_at: datetime | None = None


class ValidationStep(BaseModel):
    id: str
    title: str
    status: StepStatus = "not_run"
    command: str | None = None
    exit_code: int | None = None
    duration_ms: int | None = None
    log_path: str | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
    failure_reason: str | None = None


class HarborPackageRecord(BaseModel):
    task_id: str
    name: str
    schema_version: str
    lint_status: ExecutionStatus = "not_run"
    lint_details: list[str] = Field(default_factory=list)
    execution_status: ExecutionStatus = "not_run"
    reward: float | None = None
    logs: list[str] = Field(default_factory=list)
    package_path: str | None = None
    generated_at: datetime | None = None
    lint_findings: list[dict] = Field(default_factory=list)
    execution_summary: dict = Field(default_factory=dict)


class ReportRecord(BaseModel):
    task_id: str
    status: str = "not_generated"
    generated_at: datetime | None = None
    body: dict = Field(default_factory=dict)
