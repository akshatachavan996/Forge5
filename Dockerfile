FROM python:3.11-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    FORGE5_DB_PATH=/app/data/forge5.db

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    cmake \
    git \
    && rm -rf /var/lib/apt/lists/* \
    && git config --global --add safe.directory '*'

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY forge5_common.py forge5.py setup_repo.py analyzer.py feature_discovery.py novelty_checker.py package_tasks.py validate_backend.py validate_all_builds.py finalize_submission.py precheck.py pilot_f003.py normalize_patches.py ./
COPY backend ./backend
COPY tasks ./tasks
COPY artifacts ./artifacts
COPY vendor ./vendor

RUN mkdir -p /app/data

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=4)"

CMD ["uvicorn", "backend.app:app", "--host", "0.0.0.0", "--port", "8000"]
