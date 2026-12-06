"""Configuration settings for the Forge5 backend API."""

from __future__ import annotations

import os
from pathlib import Path

from forge5_common import ARTIFACTS_DIR, PINNED_COMMIT, REPO_NAME, ROOT, SOURCE, TASKS_DIR


def get_db_path() -> Path:
    raw = os.environ.get("FORGE5_DB_PATH")
    if raw:
        return Path(raw).resolve()
    return (ROOT / "data" / "forge5.db").resolve()


def get_cors_origins() -> list[str]:
    raw = os.environ.get("FORGE5_CORS_ORIGINS", "")
    if raw.strip():
        return [origin.strip() for origin in raw.split(",") if origin.strip()]
    return [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "http://localhost:8080",
        "http://127.0.0.1:8080",
    ]


def get_frontend_dist_dir() -> Path:
    raw = os.environ.get("FORGE5_FRONTEND_DIST")
    if raw:
        return Path(raw).resolve()
    return (ROOT / "frontend" / "dist").resolve()


__all__ = [
    "ARTIFACTS_DIR",
    "PINNED_COMMIT",
    "REPO_NAME",
    "ROOT",
    "SOURCE",
    "TASKS_DIR",
    "get_cors_origins",
    "get_db_path",
    "get_frontend_dist_dir",
]
