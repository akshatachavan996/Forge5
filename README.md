<div align="center">

# FORGE5

### THE EVIDENCE-DRIVEN CODING TASK FACTORY

**From a real codebase to five reproducible engineering challenges.**

<br/>

[![Repository](https://img.shields.io/badge/GitHub-Forge5-181717?style=for-the-badge&logo=github)](https://github.com/akshatachavan996/Forge5)
[![Tasks](https://img.shields.io/badge/TASKS-05-6C5CE7?style=for-the-badge)](#-the-task-portfolio)
[![Baseline](https://img.shields.io/badge/BASELINE-PINNED-00A88F?style=for-the-badge)](#-reproducibility-by-design)

<br/>

**A coding task should be more than a prompt. It should be a complete, testable engineering unit.**

</div>

---

## 01 — The idea

Open-source repositories contain real engineering opportunities—but turning those opportunities into useful coding tasks takes structure, context, implementation references, and validation.

**Forge5** is a repository-grounded Coding Task Factory built around [JsonCpp](https://github.com/open-source-parsers/jsoncpp). It organizes a workflow for inspecting a pinned codebase and packaging five implementation-focused tasks with the materials needed to understand, implement, and verify each one.

Every task package is designed to be reviewable and reproducible against the same upstream starting point.

> **The principle:** make the task explicit, the patch inspectable, and the validation evidence measurable.

## 02 — At a glance

| | |
|---|---|
| **Project** | Forge5 — Coding Task Factory |
| **Upstream codebase** | `open-source-parsers/jsoncpp` |
| **Pinned baseline** | `93acc7b155048f1a66c43235cc205519f1e7a6ea` |
| **Task portfolio** | 5 packages · F001–F005 |
| **Backend** | Python · FastAPI · SQLAlchemy · SQLite |
| **Dashboard** | React · TypeScript · Vite |
| **Build & test** | C++ · CMake · CTest |
| **Repository** | [akshatachavan996/Forge5](https://github.com/akshatachavan996/Forge5) |

## 03 — The task portfolio

Five distinct tasks, one pinned upstream baseline.

| ID | Engineering task | Specification |
|:--:|---|---|
| **F001** | JSON Patch | RFC 6902 |
| **F002** | JSON Merge Patch | RFC 7396 |
| **F003** | JSON Lines reader & writer | NDJSON |
| **F004** | JSON value difference generator | Forge5 object-diff contract |
| **F005** | Selective JSON object projection | Forge5 JSON Pointer projection contract |

Each package is stored under `tasks/task_01` through `tasks/task_05` and includes task instructions, metadata, a reference patch, feature tests, regression tests, a Dockerfile, and validation notes.

**Standards note:** F001 and F002 target the named IETF RFCs. F003 uses the NDJSON convention. F004 and F005 are explicitly Forge5-defined contracts, not claimed as IETF standards.

## 04 — How the factory works

```text
                  ┌────────────────────────────┐
                  │       REACT DASHBOARD      │
                  │       TypeScript / Vite    │
                  └─────────────┬──────────────┘
                                │  /api/*
                  ┌─────────────▼──────────────┐
                  │        FASTAPI API        │
                  │      SQLAlchemy layer     │
                  └─────────┬─────────┬───────┘
                            │         │
                   ┌────────▼───┐ ┌───▼──────────────┐
                   │   SQLite   │ │  FORGE5 PIPELINE │
                   │ Run history│ │ setup · inspect  │
                   │            │ │ package · validate│
                   └────────────┘ └────────┬─────────┘
                                           │
                                ┌──────────▼──────────┐
                                │   PINNED JSONCPP    │
                                │   vendor/jsoncpp    │
                                └─────────────────────┘
```

### Pipeline stages

| Stage | What happens |
|---|---|
| **SETUP** | Verify the JsonCpp submodule against the recorded baseline. |
| **INSPECT** | Analyze repository headers and API symbols. |
| **DISCOVER** | Identify candidate feature areas and apply keyword-based novelty screening. |
| **PACKAGE** | Check and prepare the five task bundles and package manifest. |
| **VALIDATE** | Check patch applicability and run the configured validation workflow. |
| **REVIEW** | Inspect dashboard status, artifacts, logs, and persisted run history. |

The dashboard surfaces pipeline state and recorded evidence; it is not a substitute for the underlying build and test results.

## 05 — Validation evidence

The project dashboard and recorded validation results report:

| Recorded check | Result |
|---|:---:|
| Task bundles packaged | **5 / 5** |
| Patches validated for clean application | **5 / 5** |
| Isolated task build and feature-test checks | **5 / 5 passed** |
| Existing JsonCpp CTest regression runs | **5 / 5 passed** |
| Recorded assertions | **35 passed · 0 failed** |

The isolated C++ validation was performed on Windows using Visual Studio 2022 / MSVC and CMake. Each task patch was checked and validated against a clean copy of the pinned JsonCpp baseline.

### Validation boundaries — stated honestly

- **Docker:** Dockerfiles and Docker Compose configuration are included. Live Docker image builds and container execution were not confirmed in the recorded environment.
- **Harbor 0.25.x NOP/Oracle:** integration validation was not executed.
- **Cloud deployment:** no live cloud deployment is claimed.
- The results above describe the recorded project evidence. They do not imply that Docker, Harbor, or a cloud runtime was exercised.

## 06 — Technology

| Layer | Technologies |
|---|---|
| **Frontend** | React · TypeScript · Vite |
| **Backend** | Python · FastAPI · SQLAlchemy |
| **Persistence** | SQLite |
| **Codebase analysis** | Python tooling · Git submodules |
| **Native validation** | C++ · CMake · CTest · MSVC |
| **Packaging** | Dockerfiles · Docker Compose configuration |

## 07 — Run it locally

### Prerequisites

- Git with submodule support
- Python 3.10+
- CMake 3.20+
- A C++11-capable compiler
- Node.js 20+ and npm (for the dashboard)

### 1. Clone the repository

```bash
git clone --recurse-submodules https://github.com/akshatachavan996/Forge5.git
cd Forge5
```

If the repository was cloned without submodules:

```bash
git submodule update --init --recursive
```

### 2. Install backend dependencies

```bash
pip install -r requirements.txt
```

### 3. Run the pipeline

```bash
python forge5.py all
```

Useful pipeline commands:

```bash
python forge5.py setup
python forge5.py inspect
python forge5.py package
python forge5.py validate
python forge5.py validate-builds
python forge5.py all --builds
```

- `setup` verifies the pinned submodule and working tree.
- `inspect` runs repository analysis, feature discovery, and novelty screening.
- `package` checks task bundles, patch applicability, and creates the package manifest.
- `validate` checks package structure, baseline, recorded logs, manifest consistency, and patch application.
- `validate-builds` independently applies each patch, builds with CMake, runs the feature executable, and runs the JsonCpp CTest regression test.
- `all --builds` runs the pipeline including isolated build validation.

### 4. Start the API

From the repository root:

```bash
uvicorn backend.app:app --host 127.0.0.1 --port 8000 --reload
```

Useful endpoints:

| Endpoint | Purpose |
|---|---|
| `GET /api/health` | API, SQLite, submodule, and CMake status |
| `GET /api/dashboard` | Aggregated dashboard metrics and task/run information |
| `GET /api/tasks` | List F001–F005 |
| `GET /api/tasks/{task_id}` | Task details, instructions, patch preview, and snapshots |
| `POST /api/pipeline/inspect` | Run inspection |
| `POST /api/pipeline/package` | Run packaging |
| `POST /api/pipeline/validate` | Run validation (`include_builds` optional) |
| `POST /api/pipeline/all` | Run the complete pipeline (`include_builds` optional) |
| `GET /api/runs` | Persisted run history |
| `GET /api/runs/{run_id}` | A run and its logs |
| `GET /api/artifacts/{name}` | Read a generated artifact |

### 5. Start the dashboard

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open [http://127.0.0.1:5173](http://127.0.0.1:5173).

The Vite development server proxies `/api/*` to `VITE_API_PROXY_TARGET`, which defaults to `http://127.0.0.1:8000`.

To build the frontend:

```bash
npm run build
```

When `frontend/dist` exists, the FastAPI application can also serve the built single-page application at [http://127.0.0.1:8000/](http://127.0.0.1:8000/).

## 08 — Configuration

| Variable | Default | Description |
|---|---|---|
| `FORGE5_DB_PATH` | `./data/forge5.db` | SQLite database file path |
| `FORGE5_CORS_ORIGINS` | Local development origins | Comma-separated allowed CORS origins |
| `VITE_API_BASE_URL` | Empty (relative `/api`) | Optional explicit API base URL for standalone frontend builds |
| `VITE_API_PROXY_TARGET` | `http://127.0.0.1:8000` | Vite development proxy target |

See `.env.example` for the configuration template.

## 09 — Container configuration

The repository includes a root `Dockerfile`, `frontend/Dockerfile`, and `docker-compose.yml`.

```bash
docker compose up --build
```

The Compose configuration is intended to expose:

- **Frontend:** `http://localhost:5173`
- **Backend health:** `http://localhost:8000/api/health`

These are configured local endpoints, not claims of a successful cloud deployment. See the validation boundaries above.

## 10 — Repository map

```text
Forge5/
├── backend/             # FastAPI application and API tests
├── frontend/            # React + TypeScript dashboard
├── tasks/
│   ├── task_01/         # F001 — JSON Patch
│   ├── task_02/         # F002 — JSON Merge Patch
│   ├── task_03/         # F003 — JSON Lines
│   ├── task_04/         # F004 — JSON Diff
│   └── task_05/         # F005 — JSON Projection
├── vendor/jsoncpp/      # Pinned JsonCpp submodule
├── artifacts/           # Generated manifests and evidence
├── forge5.py            # Pipeline entry point
├── Dockerfile
├── docker-compose.yml
└── README.md
```

## Project links

- **Forge5 repository:** [github.com/akshatachavan996/Forge5](https://github.com/akshatachavan996/Forge5)
- **Upstream JsonCpp:** [github.com/open-source-parsers/jsoncpp](https://github.com/open-source-parsers/jsoncpp)

---

<div align="center">

### FORGE5

**Real code. Structured tasks. Verifiable engineering.**

*Built to make software task generation more reproducible, inspectable, and testable.*

</div>
