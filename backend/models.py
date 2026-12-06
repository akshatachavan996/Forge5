"""SQLAlchemy ORM models for pipeline runs and persisted task snapshots."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class PipelineRun(Base):
    """Persisted record of a real Forge5 CLI pipeline invocation."""

    __tablename__ = "pipeline_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    stage: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    command: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    exit_code: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    finished_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    duration_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    summary_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    logs: Mapped[str] = mapped_column(Text, default="", nullable=False)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    task_snapshots: Mapped[list["TaskSnapshot"]] = relationship(
        back_populates="run",
        cascade="all, delete-orphan",
        order_by="TaskSnapshot.task_id",
    )


class TaskSnapshot(Base):
    """Persisted task status captured after a pipeline check or build run."""

    __tablename__ = "task_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("pipeline_runs.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    task_id: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    folder: Mapped[str] = mapped_column(String(32), nullable=False)
    title: Mapped[str] = mapped_column(String(128), nullable=False)
    standard: Mapped[str] = mapped_column(String(128), nullable=False)
    base_commit: Mapped[str] = mapped_column(String(64), nullable=False)
    package_complete: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    patch_bytes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    patch_validated: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    tests_passed: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    tests_failed: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    build_status: Mapped[str] = mapped_column(String(32), default="not_run", nullable=False)
    ctest_status: Mapped[str] = mapped_column(String(32), default="not_run", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="unknown", nullable=False)
    details_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    run: Mapped[Optional[PipelineRun]] = relationship(back_populates="task_snapshots")
