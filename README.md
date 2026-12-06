# Forge5 — Evidence-Driven Coding Task Factory

Forge5 is a repository-grounded coding task factory for **JsonCpp** (`open-source-parsers/jsoncpp`), pinned to base commit `93acc7b155048f1a66c43235cc205519f1e7a6ea` under `vendor/jsoncpp`.

It provides:
- A fail-fast **Python pipeline** (`forge5.py`) for pinned submodule verification, repository analysis, feature discovery, keyword novelty screening, task packaging, and isolated patch/CMake validation.
- A **FastAPI + SQLite (SQLAlchemy)** backend (`backend/app.py`) exposing pipeline triggers, task package inspection, artifact serving, health checks, and persistent run logs.
- A responsive **2D animated React + TypeScript dashboard** (`frontend/`) connected live to the backend API.
- **Containerized deployment definitions** (`Dockerfile`, `frontend/Dockerfile`, `docker-compose.yml`).

---

## Task Set (F001–F005)

| ID | Folder | Feature | Standard / Contract | Feature Test Target |
|---|---|---|---|---|
| F001 | `tasks/task_01` | JSON Patch | RFC 6902 | `jsoncpp_patch_test` |
| F002 | `tasks/task_02` | JSON Merge Patch | RFC 7396 | `jsoncpp_merge_patch_test` |
| F003 | `tasks/task_03` | JSON Lines Reader & Writer | NDJSON | `jsoncpp_lines_test` |
| F004 | `tasks/task_04` | JSON Value Difference Generator | Forge5 object-diff contract | `jsoncpp_diff_test` |
| F005 | `tasks/task_05` | Selective JSON Object Projection | Forge5 JSON Pointer projection | `jsoncpp_projection_test` |

---

## Prerequisites

- **Git** with initialized submodule (`vendor/jsoncpp`)
- **Python 3.10+**
- **CMake 3.20+ & C++11 compiler** (MSVC 2022 Build Tools on Windows, or `build-essential` on Linux) for isolated C++ build/CTest validation
- **Node.js 20+ & npm** for building/running the frontend

---

## Quick Start (Local)

### 1. Clone and initialize submodule

```powershell
git submodule update --init --recursive
```

### 2. Install Python dependencies

```powershell
pip install -r requirements.txt
```

### 3. Run the entire Forge5 pipeline (single command)

```powershell
python forge5.py all
```

Available pipeline commands:
- `python forge5.py setup` — Verify `vendor/jsoncpp` matches `93acc7b155048f1a66c43235cc205519f1e7a6ea` and has a clean working tree (read-only; never clones over or mutates `vendor/jsoncpp`).
- `python forge5.py inspect` — Run `analyzer.py`, `feature_discovery.py`, and `novelty_checker.py` against `vendor/jsoncpp`.
- `python forge5.py package` — Verify all five preserved task bundles (`tasks/task_01`–`task_05`), validate each `solution.patch` against a clean copy of `vendor/jsoncpp`, and generate `artifacts/package_manifest.json`.
- `python forge5.py validate` — Run `validate_backend.py` (structure, pinned base commit, recorded logs, manifest consistency, and isolated `git apply --check --whitespace=error`).
- `python forge5.py validate-builds` — Run `validate_all_builds.py` to independently copy `vendor/jsoncpp`, apply each patch, compile with CMake, run each feature executable, and run CTest `jsoncpp_test`.
- `python forge5.py all --builds` — Run `setup`, `inspect`, `package`, `validate`, and `validate-builds` end-to-end.

### 4. Start the FastAPI Backend

Copy `.env.example` to `.env` if you wish to customize paths or origins, then run:

```powershell
uvicorn backend.app:app --host 127.0.0.1 --port 8000 --reload
```

API endpoints:
- `GET /api/health` — API, SQLite DB, pinned submodule, and CMake status
- `GET /api/dashboard` — Aggregated dashboard metrics, repository analysis, validation status, tasks, runs, and artifacts
- `GET /api/tasks` — List F001–F005 packages and status
- `GET /api/tasks/{task_id}` — Detailed task metadata, instruction, patch preview, and SQLite snapshots
- `POST /api/pipeline/inspect` — Run `inspect` stage, capture logs, persist run in SQLite
- `POST /api/pipeline/package` — Run `package` stage, capture logs, persist run in SQLite
- `POST /api/pipeline/validate` — Run `validate` stage (accepts `{"include_builds": true|false}`)
- `POST /api/pipeline/all` — Run full pipeline (accepts `{"include_builds": true|false}`)
- `GET /api/runs` / `GET /api/runs/{run_id}` — Retrieve persisted pipeline run history and logs
- `GET /api/artifacts/{name}` — Read generated artifact files safely

### 5. Start the Frontend Dashboard

```powershell
cd frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173`. Vite proxies `/api/*` requests to `VITE_API_PROXY_TARGET` (default `http://127.0.0.1:8000`).
For production builds:

```powershell
cd frontend
npm run build
```

When `frontend/dist` is present, FastAPI also serves the built SPA directly on `http://127.0.0.1:8000/`.

---

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `FORGE5_DB_PATH` | `./data/forge5.db` | SQLite database file path |
| `FORGE5_CORS_ORIGINS` | `http://localhost:5173,...` | Comma-separated allowed CORS origins |
| `VITE_API_BASE_URL` | `""` (relative `/api`) | Optional explicit API base URL for standalone frontend builds |
| `VITE_API_PROXY_TARGET` | `http://127.0.0.1:8000` | Vite dev server proxy target for `/api` |

---

## Container Deployment (Docker Compose)

`Dockerfile`, `frontend/Dockerfile`, and `docker-compose.yml` are provided for containerized local or server deployment with healthchecks and persistent SQLite volume storage:

```bash
docker compose up --build
```

- Frontend (Nginx + built React bundle): `http://localhost:5173`
- Backend (FastAPI + CMake + g++ + Git): `http://localhost:8000/api/health`

---

## Verification & Truthful Status

Run all verification checks locally:

```powershell
python -m py_compile forge5_common.py forge5.py setup_repo.py analyzer.py feature_discovery.py novelty_checker.py package_tasks.py validate_backend.py validate_all_builds.py finalize_submission.py backend/app.py backend/services.py backend/database.py backend/models.py backend/schemas.py backend/config.py
python forge5.py all
python -m unittest backend/tests/test_api.py -v
cd frontend; npm run build
```

- **Harbor 0.25.x NOP/Oracle validation**: Not executed in this environment (`not_run`).
- **Docker / Cloud runtime execution**: Container definitions are provided; Docker Engine is not installed on the local Windows host, so live container builds and cloud deployments are not claimed.
- **Existing task packages & legacy directories**: `tasks/task_01`–`tasks/task_05` reference patches and tests are preserved verbatim; the legacy `repo/` directory is left untouched.
