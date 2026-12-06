"""Business logic for Forge5 API: repository/task state, pipeline execution, and persistence."""

from __future__ import annotations

import asyncio
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from sqlalchemy import desc, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import selectinload

from backend.config import (
    ARTIFACTS_DIR,
    PINNED_COMMIT,
    REPO_NAME,
    ROOT,
    TASKS_DIR,
    get_db_path,
)
from backend.database import check_db_health, session_scope
from backend.models import PipelineRun, TaskSnapshot
from forge5_common import (
    FEATURES,
    REQUIRED_TASK_FILES,
    find_cmake_tools,
    parse_patch_files,
    read_result_log,
    verify_pinned_source,
)

PIPELINE_LOCK = asyncio.Lock()

STAGE_COMMANDS: dict[str, list[str]] = {
    "setup": [sys.executable, "forge5.py", "setup"],
    "inspect": [sys.executable, "forge5.py", "inspect"],
    "package": [sys.executable, "forge5.py", "package"],
    "validate": [sys.executable, "forge5.py", "validate"],
    "validate-builds": [sys.executable, "forge5.py", "validate-builds"],
    "all": [sys.executable, "forge5.py", "all"],
}


def _load_json(path: Path, default: Any = None) -> Any:
    try:
        if path.is_file():
            return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass
    return default


def _load_text(path: Path, default: str = "") -> str:
    try:
        if path.is_file():
            return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        pass
    return default


def _format_dt(dt: Optional[datetime]) -> Optional[str]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()


def get_health_status(db_path: Path | None = None) -> dict[str, Any]:
    """Check SQLite DB connectivity, pinned submodule health, and CMake availability."""
    resolved_db = (db_path or get_db_path()).resolve()
    db_ok = False
    db_error: Optional[str] = None
    try:
        db_ok = check_db_health(resolved_db)
    except Exception as exc:
        db_error = str(exc)

    repo_pinned = False
    repo_commit = PINNED_COMMIT
    repo_error: Optional[str] = None
    try:
        info = verify_pinned_source()
        repo_pinned = True
        repo_commit = info["base_commit"]
    except Exception as exc:
        repo_error = str(exc)

    cmake_available = False
    try:
        find_cmake_tools()
        cmake_available = True
    except Exception:
        cmake_available = False

    overall = "ok" if (db_ok and repo_pinned) else "degraded"
    combined_error = "; ".join(err for err in (db_error, repo_error) if err) or None

    return {
        "status": overall,
        "service": "forge5-api",
        "database": "connected" if db_ok else f"error: {db_error}",
        "db_path": str(resolved_db),
        "repository": REPO_NAME,
        "source_path": "vendor/jsoncpp",
        "base_commit": repo_commit,
        "repository_pinned": repo_pinned,
        "repository_error": combined_error,
        "cmake_available": cmake_available,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def _find_feature(task_id: str) -> Optional[dict[str, Any]]:
    needle = task_id.strip().lower()
    for feature in FEATURES:
        if (
            feature["id"].lower() == needle
            or feature["folder"].lower() == needle
            or feature["slug"].lower() == needle
        ):
            return feature
    return None


def _latest_snapshots_by_task(db_path: Path | None = None) -> dict[str, TaskSnapshot]:
    try:
        with session_scope(db_path) as session:
            stmt = select(TaskSnapshot).order_by(desc(TaskSnapshot.updated_at), desc(TaskSnapshot.id))
            rows = session.scalars(stmt).all()
            latest: dict[str, TaskSnapshot] = {}
            for row in rows:
                if row.task_id not in latest:
                    latest[row.task_id] = row
            return latest
    except SQLAlchemyError:
        return {}


def build_task_summaries(db_path: Path | None = None) -> list[dict[str, Any]]:
    """Build current truthful summaries for all five tasks from real files + latest DB snapshots."""
    manifest = _load_json(ARTIFACTS_DIR / "package_manifest.json", {}) or {}
    manifest_map = {t["id"]: t for t in manifest.get("tasks", []) if isinstance(t, dict) and "id" in t}

    val_report = _load_json(ARTIFACTS_DIR / "validation_report.json", {}) or {}
    val_map = {t["id"]: t for t in val_report.get("tasks", []) if isinstance(t, dict) and "id" in t}

    build_report = _load_json(ARTIFACTS_DIR / "build_validation.json", {}) or {}
    build_map = {t["id"]: t for t in build_report.get("tasks", []) if isinstance(t, dict) and "id" in t}

    latest_snaps = _latest_snapshots_by_task(db_path)

    tasks: list[dict[str, Any]] = []
    for feature in FEATURES:
        fid = feature["id"]
        folder_name = feature["folder"]
        task_dir = TASKS_DIR / folder_name

        missing = [name for name in REQUIRED_TASK_FILES if not (task_dir / name).is_file()]
        patch_path = task_dir / "solution" / "solution.patch"
        patch_bytes = patch_path.stat().st_size if patch_path.is_file() else 0
        patch_text = _load_text(patch_path)
        changed_files = parse_patch_files(patch_text) if patch_text else []

        fail_to_pass = _load_json(task_dir / "tests" / "fail_to_pass.json", []) or []
        pass_to_pass = _load_json(task_dir / "tests" / "pass_to_pass.json", []) or []

        log_info = read_result_log(ARTIFACTS_DIR / feature["log_name"])
        tests_passed = log_info["passed"] if log_info else None
        tests_failed = log_info["failed"] if log_info else None
        test_log_path = log_info["log"] if log_info else None

        m_item = manifest_map.get(fid, {})
        v_item = val_map.get(fid, {})
        b_item = build_map.get(fid, {})
        snap = latest_snaps.get(fid)

        patch_validated: Optional[bool] = None
        if "patch_ok" in v_item:
            patch_validated = bool(v_item["patch_ok"])
        elif "patch_validated" in m_item:
            patch_validated = bool(m_item["patch_validated"])
        elif snap is not None:
            patch_validated = snap.patch_validated

        if b_item:
            build_status = "passed" if b_item.get("feature_executable") == "PASS" else "failed"
            ctest_status = "passed" if b_item.get("jsoncpp_regression") == "PASS" else "failed"
        else:
            build_status = "not_run"
            ctest_status = "not_run"

        if missing:
            status = "incomplete"
        elif build_status == "failed" or ctest_status == "failed" or patch_validated is False:
            status = "failed"
        elif build_status == "passed" and ctest_status == "passed" and patch_validated is True:
            status = "verified"
        elif patch_validated is True:
            status = "patch_validated"
        elif m_item.get("package_generated"):
            status = "packaged"
        else:
            status = "pending"

        base_commit = m_item.get("base_commit") or PINNED_COMMIT

        tasks.append({
            "id": fid,
            "folder": folder_name,
            "slug": feature["slug"],
            "title": feature["title"],
            "standard": feature["standard"],
            "description": feature["description"],
            "feature_test_target": feature["target"],
            "header": feature["header"],
            "source": feature["source"],
            "base_commit": base_commit,
            "package_complete": not missing,
            "missing_files": missing,
            "patch_path": f"tasks/{folder_name}/solution/solution.patch",
            "patch_bytes": patch_bytes,
            "patch_validated": patch_validated,
            "changed_files": changed_files,
            "tests_passed": tests_passed,
            "tests_failed": tests_failed,
            "expected_tests": feature["expected_tests"],
            "test_log_path": test_log_path,
            "build_status": build_status,
            "ctest_status": ctest_status,
            "status": status,
            "fail_to_pass": fail_to_pass,
            "pass_to_pass": pass_to_pass,
            "last_persisted_at": _format_dt(snap.updated_at) if snap else None,
        })
    return tasks


def get_task_detail(task_id: str, db_path: Path | None = None) -> Optional[dict[str, Any]]:
    """Return full task detail and recent persisted SQLite snapshots for task_id."""
    feature = _find_feature(task_id)
    if not feature:
        return None

    summaries = {t["id"]: t for t in build_task_summaries(db_path)}
    summary = summaries[feature["id"]]
    task_dir = TASKS_DIR / feature["folder"]

    patch_text = _load_text(task_dir / "solution" / "solution.patch")
    patch_lines = patch_text.splitlines()
    if len(patch_lines) > 120:
        patch_preview = "\n".join(patch_lines[:120]) + f"\n... ({len(patch_lines) - 120} more lines)"
    else:
        patch_preview = patch_text

    recent_snaps: list[dict[str, Any]] = []
    with session_scope(db_path) as session:
        stmt = (
            select(TaskSnapshot)
            .where(TaskSnapshot.task_id == feature["id"])
            .order_by(desc(TaskSnapshot.updated_at), desc(TaskSnapshot.id))
            .limit(10)
        )
        for row in session.scalars(stmt).all():
            recent_snaps.append({
                "id": row.id,
                "run_id": row.run_id,
                "status": row.status,
                "patch_validated": row.patch_validated,
                "build_status": row.build_status,
                "ctest_status": row.ctest_status,
                "tests_passed": row.tests_passed,
                "tests_failed": row.tests_failed,
                "updated_at": _format_dt(row.updated_at),
            })

    return {
        **summary,
        "instruction_md": _load_text(task_dir / "instruction.md"),
        "package_status_md": _load_text(task_dir / "PACKAGE_STATUS.md"),
        "task_toml": _load_text(task_dir / "task.toml"),
        "dockerfile": _load_text(task_dir / "environment" / "Dockerfile"),
        "patch_preview": patch_preview,
        "recent_snapshots": recent_snaps,
    }


def _run_to_dict(run: PipelineRun, include_snapshots: bool = False) -> dict[str, Any]:
    try:
        summary = json.loads(run.summary_json) if run.summary_json else {}
    except ValueError:
        summary = {}
    payload: dict[str, Any] = {
        "id": run.id,
        "stage": run.stage,
        "command": run.command,
        "status": run.status,
        "exit_code": run.exit_code,
        "started_at": _format_dt(run.started_at),
        "finished_at": _format_dt(run.finished_at),
        "duration_ms": run.duration_ms,
        "summary": summary,
        "logs": run.logs,
        "error_message": run.error_message,
        "task_snapshots": [],
    }
    if include_snapshots:
        payload["task_snapshots"] = [
            {
                "id": s.id,
                "task_id": s.task_id,
                "folder": s.folder,
                "status": s.status,
                "package_complete": s.package_complete,
                "patch_bytes": s.patch_bytes,
                "patch_validated": s.patch_validated,
                "tests_passed": s.tests_passed,
                "tests_failed": s.tests_failed,
                "build_status": s.build_status,
                "ctest_status": s.ctest_status,
                "updated_at": _format_dt(s.updated_at),
            }
            for s in run.task_snapshots
        ]
    return payload


def list_runs(limit: int = 25, db_path: Path | None = None) -> list[dict[str, Any]]:
    """List persisted pipeline runs ordered newest first."""
    with session_scope(db_path) as session:
        stmt = (
            select(PipelineRun)
            .options(selectinload(PipelineRun.task_snapshots))
            .order_by(desc(PipelineRun.id))
            .limit(max(1, min(limit, 100)))
        )
        rows = session.scalars(stmt).all()
        return [_run_to_dict(r, include_snapshots=True) for r in rows]


def get_run(run_id: int, db_path: Path | None = None) -> Optional[dict[str, Any]]:
    """Fetch a single persisted pipeline run by ID."""
    with session_scope(db_path) as session:
        stmt = (
            select(PipelineRun)
            .options(selectinload(PipelineRun.task_snapshots))
            .where(PipelineRun.id == run_id)
        )
        run = session.scalar(stmt)
        if not run:
            return None
        return _run_to_dict(run, include_snapshots=True)


def list_artifacts() -> list[dict[str, Any]]:
    """Return real artifact files under artifacts/ with sizes and API links."""
    if not ARTIFACTS_DIR.is_dir():
        return []
    items: list[dict[str, Any]] = []
    for path in sorted(ARTIFACTS_DIR.iterdir(), key=lambda p: p.name.lower()):
        if not path.is_file():
            continue
        stat = path.stat()
        items.append({
            "name": path.name,
            "path": f"artifacts/{path.name}",
            "size_bytes": stat.st_size,
            "modified_at": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
            "url": f"/api/artifacts/{path.name}",
        })
    return items


def resolve_artifact_file(artifact_name: str) -> Optional[Path]:
    """Safely resolve a file inside artifacts/, rejecting directory traversal."""
    base = ARTIFACTS_DIR.resolve()
    candidate = (base / artifact_name).resolve()
    try:
        candidate.relative_to(base)
    except ValueError:
        return None
    if not candidate.is_file():
        return None
    return candidate


def _summarize_stage_artifacts(stage: str) -> dict[str, Any]:
    """Read real artifact files generated by the completed stage."""
    summary: dict[str, Any] = {"stage": stage}
    if stage in {"inspect", "all"}:
        repo_rep = _load_json(ARTIFACTS_DIR / "repo_report.json", {}) or {}
        inv_rep = _load_json(ARTIFACTS_DIR / "feature_inventory.json", {}) or {}
        nov_rep = _load_json(ARTIFACTS_DIR / "novelty_report.json", {}) or {}
        summary["repo_counts"] = repo_rep.get("counts")
        summary["feature_counts"] = inv_rep.get("counts")
        summary["scanned_files"] = nov_rep.get("scanned_file_count")
    if stage in {"package", "all"}:
        manifest = _load_json(ARTIFACTS_DIR / "package_manifest.json", {}) or {}
        tasks = manifest.get("tasks", [])
        summary["packaged_count"] = sum(1 for t in tasks if t.get("package_generated"))
        summary["total_tasks"] = len(tasks)
    if stage in {"validate", "validate-builds", "all"}:
        val_rep = _load_json(ARTIFACTS_DIR / "validation_report.json", {}) or {}
        build_rep = _load_json(ARTIFACTS_DIR / "build_validation.json", {}) or {}
        if val_rep:
            summary["patch_validation_passed"] = val_rep.get("passed")
        if build_rep:
            summary["build_validation_passed"] = build_rep.get("all_passed")
            summary["build_passed_count"] = build_rep.get("passed_count")
            summary["build_total_count"] = build_rep.get("total_count")
    return summary


def _execute_subprocess_sync(cmd: list[str]) -> tuple[int, str]:
    proc = subprocess.run(
        cmd,
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return proc.returncode, proc.stdout or ""


async def execute_pipeline_stage(
    stage: str,
    include_builds: bool = False,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Execute a real pipeline CLI command synchronously inside async lock and persist results."""
    if stage not in STAGE_COMMANDS:
        raise ValueError(f"Unsupported pipeline stage: {stage}")

    cmd = list(STAGE_COMMANDS[stage])
    if include_builds and stage in {"validate", "all"}:
        cmd.append("--builds")
        effective_stage = f"{stage}+builds"
    else:
        effective_stage = stage

    cmd_display = " ".join(cmd)

    async with PIPELINE_LOCK:
        started_at = datetime.now(timezone.utc)
        t0 = time.monotonic()

        with session_scope(db_path) as session:
            run = PipelineRun(
                stage=effective_stage,
                command=cmd_display,
                status="running",
                started_at=started_at,
                logs="",
                summary_json="{}",
            )
            session.add(run)
            session.flush()
            run_id = run.id

        try:
            exit_code, output = await asyncio.to_thread(_execute_subprocess_sync, cmd)
            error_msg = None if exit_code == 0 else f"Pipeline exited with code {exit_code}"
        except Exception as exc:
            exit_code = -1
            output = str(exc)
            error_msg = str(exc)

        finished_at = datetime.now(timezone.utc)
        duration_ms = int((time.monotonic() - t0) * 1000)
        final_status = "passed" if exit_code == 0 else "failed"
        summary = _summarize_stage_artifacts(stage)
        task_summaries = build_task_summaries(db_path)

        with session_scope(db_path) as session:
            run_row = session.get(PipelineRun, run_id)
            if run_row is None:
                raise RuntimeError(f"Persisted run {run_id} disappeared during execution")
            run_row.status = final_status
            run_row.exit_code = exit_code
            run_row.finished_at = finished_at
            run_row.duration_ms = duration_ms
            run_row.logs = output
            run_row.error_message = error_msg
            run_row.summary_json = json.dumps(summary)

            for t in task_summaries:
                session.add(
                    TaskSnapshot(
                        run_id=run_id,
                        task_id=t["id"],
                        folder=t["folder"],
                        title=t["title"],
                        standard=t["standard"],
                        base_commit=t["base_commit"],
                        package_complete=t["package_complete"],
                        patch_bytes=t["patch_bytes"],
                        patch_validated=t["patch_validated"],
                        tests_passed=t["tests_passed"],
                        tests_failed=t["tests_failed"],
                        build_status=t["build_status"],
                        ctest_status=t["ctest_status"],
                        status=t["status"],
                        details_json=json.dumps({
                            "changed_files": t["changed_files"],
                            "missing_files": t["missing_files"],
                        }),
                        updated_at=finished_at,
                    )
                )

        persisted = get_run(run_id, db_path)
        if persisted is None:
            raise RuntimeError(f"Failed to reload persisted run {run_id}")
        return persisted


def get_dashboard_data(db_path: Path | None = None) -> dict[str, Any]:
    """Assemble full dashboard payload strictly from real backend/filesystem/SQLite state."""
    health = get_health_status(db_path)
    tasks = build_task_summaries(db_path)
    runs = list_runs(limit=15, db_path=db_path)
    artifacts = list_artifacts()

    repo_report = _load_json(ARTIFACTS_DIR / "repo_report.json")
    feature_inv = _load_json(ARTIFACTS_DIR / "feature_inventory.json")
    novelty_rep = _load_json(ARTIFACTS_DIR / "novelty_report.json")
    val_rep = _load_json(ARTIFACTS_DIR / "validation_report.json")
    build_rep = _load_json(ARTIFACTS_DIR / "build_validation.json")
    evidence_status = _load_json(ARTIFACTS_DIR / "evidence_status.json", {}) or {}

    packaged_count = sum(1 for t in tasks if t["package_complete"] and t["patch_bytes"] > 0)
    patch_valid_count = sum(1 for t in tasks if t["patch_validated"] is True)
    total_tests_passed = sum(t["tests_passed"] or 0 for t in tasks)
    total_tests_failed = sum(t["tests_failed"] or 0 for t in tasks)
    total_patch_bytes = sum(t["patch_bytes"] for t in tasks)

    validation_status = {
        "repository_verified": health["repository_pinned"],
        "patch_validation": {
            "status": (
                "passed"
                if val_rep and val_rep.get("passed")
                else ("failed" if val_rep else "not_run")
            ),
            "validated_at": val_rep.get("validated_at") if val_rep else None,
            "passed_count": patch_valid_count,
            "total_count": len(tasks),
        },
        "isolated_builds": {
            "status": (
                "passed"
                if build_rep and build_rep.get("all_passed")
                else ("failed" if build_rep else "not_run")
            ),
            "platform": build_rep.get("platform") if build_rep else None,
            "validated_at": build_rep.get("validated_at") if build_rep else None,
            "passed_count": build_rep.get("passed_count", 0) if build_rep else 0,
            "total_count": build_rep.get("total_count", len(tasks)) if build_rep else len(tasks),
        },
        "harbor": evidence_status.get("harbor", "not_run"),
        "docker": evidence_status.get("docker", "not_confirmed"),
    }

    return {
        "health": health,
        "metrics": {
            "tasks_packaged": packaged_count,
            "tasks_total": len(tasks),
            "patches_validated": patch_valid_count,
            "tests_passed": total_tests_passed,
            "tests_failed": total_tests_failed,
            "total_patch_bytes": total_patch_bytes,
            "total_runs": len(runs),
        },
        "repository_analysis": repo_report,
        "feature_inventory": feature_inv,
        "novelty_screening": novelty_rep,
        "validation_status": validation_status,
        "tasks": tasks,
        "recent_runs": runs,
        "artifacts": artifacts,
    }
