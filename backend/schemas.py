"""Pydantic schemas for the Forge5 REST API."""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class ValidateRequest(BaseModel):
    include_builds: bool = Field(
        default=False,
        description="Run full CMake/CTest isolated builds for all five tasks in addition to package/patch checks.",
    )


class HealthResponse(BaseModel):
    status: str
    service: str
    database: str
    db_path: str
    repository: str
    source_path: str
    base_commit: str
    repository_pinned: bool
    repository_error: Optional[str] = None
    cmake_available: bool
    timestamp: str


class TaskSummary(BaseModel):
    id: str
    folder: str
    slug: str
    title: str
    standard: str
    description: str
    feature_test_target: str
    header: str
    source: str
    base_commit: str
    package_complete: bool
    missing_files: list[str]
    patch_path: str
    patch_bytes: int
    patch_validated: Optional[bool] = None
    changed_files: list[str]
    tests_passed: Optional[int] = None
    tests_failed: Optional[int] = None
    expected_tests: int
    test_log_path: Optional[str] = None
    build_status: str
    ctest_status: str
    status: str
    fail_to_pass: list[str]
    pass_to_pass: list[str]
    last_persisted_at: Optional[str] = None


class TaskDetail(TaskSummary):
    instruction_md: str
    package_status_md: str
    task_toml: str
    dockerfile: str
    patch_preview: str
    recent_snapshots: list[dict[str, Any]]


class PipelineRunResponse(BaseModel):
    id: int
    stage: str
    command: str
    status: str
    exit_code: Optional[int] = None
    started_at: str
    finished_at: Optional[str] = None
    duration_ms: Optional[int] = None
    summary: dict[str, Any]
    logs: str
    error_message: Optional[str] = None
    task_snapshots: list[dict[str, Any]] = Field(default_factory=list)
