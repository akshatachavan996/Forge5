"""FastAPI application for the Forge5 Coding Task Factory."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Optional

from fastapi import Body, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import SQLAlchemyError

from backend import services
from backend.config import get_cors_origins, get_frontend_dist_dir
from backend.database import init_db
from backend.schemas import (
    HealthResponse,
    PipelineRunResponse,
    TaskDetail,
    TaskSummary,
    ValidateRequest,
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Forge5 Coding Task Factory API",
    version="1.0.0",
    description="API and SQLite persistence layer for the Forge5 repository-grounded task factory.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_cors_origins(),
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health", response_model=HealthResponse)
def health() -> dict:
    return services.get_health_status()


@app.get("/api/dashboard")
def dashboard() -> dict:
    try:
        return services.get_dashboard_data()
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail=f"Database error: {exc}") from exc


@app.get("/api/tasks", response_model=list[TaskSummary])
def list_tasks() -> list[dict]:
    try:
        return services.build_task_summaries()
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail=f"Database error: {exc}") from exc


@app.get("/api/tasks/{task_id}", response_model=TaskDetail)
def get_task(task_id: str) -> dict:
    try:
        detail = services.get_task_detail(task_id)
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail=f"Database error: {exc}") from exc
    if detail is None:
        raise HTTPException(status_code=404, detail=f"Task not found: {task_id}")
    return detail


@app.post("/api/pipeline/setup", response_model=PipelineRunResponse)
async def run_setup() -> dict:
    try:
        return await services.execute_pipeline_stage("setup")
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail=f"Database error: {exc}") from exc


@app.post("/api/pipeline/inspect", response_model=PipelineRunResponse)
async def run_inspect() -> dict:
    try:
        return await services.execute_pipeline_stage("inspect")
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail=f"Database error: {exc}") from exc


@app.post("/api/pipeline/package", response_model=PipelineRunResponse)
async def run_package() -> dict:
    try:
        return await services.execute_pipeline_stage("package")
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail=f"Database error: {exc}") from exc


@app.post("/api/pipeline/validate", response_model=PipelineRunResponse)
async def run_validate(payload: Optional[ValidateRequest] = Body(default=None)) -> dict:
    include_builds = bool(payload.include_builds) if payload else False
    try:
        return await services.execute_pipeline_stage(
            "validate", include_builds=include_builds
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail=f"Database error: {exc}") from exc


@app.post("/api/pipeline/all", response_model=PipelineRunResponse)
async def run_all(payload: Optional[ValidateRequest] = Body(default=None)) -> dict:
    include_builds = bool(payload.include_builds) if payload else False
    try:
        return await services.execute_pipeline_stage(
            "all", include_builds=include_builds
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail=f"Database error: {exc}") from exc


@app.get("/api/runs", response_model=list[PipelineRunResponse])
def get_runs(limit: int = 25) -> list[dict]:
    try:
        return services.list_runs(limit=limit)
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail=f"Database error: {exc}") from exc


@app.get("/api/runs/{run_id}", response_model=PipelineRunResponse)
def get_run(run_id: int) -> dict:
    try:
        run = services.get_run(run_id)
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail=f"Database error: {exc}") from exc
    if run is None:
        raise HTTPException(status_code=404, detail=f"Pipeline run not found: {run_id}")
    return run


@app.get("/api/artifacts/{artifact_name:path}")
def read_artifact(artifact_name: str):
    resolved = services.resolve_artifact_file(artifact_name)
    if resolved is None:
        raise HTTPException(status_code=404, detail=f"Artifact not found: {artifact_name}")
    media_type = "text/plain; charset=utf-8"
    if resolved.suffix == ".json":
        media_type = "application/json"
    elif resolved.suffix == ".md":
        media_type = "text/markdown; charset=utf-8"
    return FileResponse(resolved, media_type=media_type)


# Optional static frontend hosting when built frontend/dist exists
_frontend_dist = get_frontend_dist_dir()
if _frontend_dist.is_dir():
    assets_dir = _frontend_dist / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="API endpoint not found")
        candidate = (_frontend_dist / full_path).resolve()
        try:
            candidate.relative_to(_frontend_dist.resolve())
        except ValueError:
            raise HTTPException(status_code=404, detail="Invalid path")
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        index = _frontend_dist / "index.html"
        if index.is_file():
            return FileResponse(index)
        raise HTTPException(status_code=404, detail="Frontend build missing")
