"""Integration tests for Forge5 FastAPI endpoints and SQLite persistence."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fastapi.testclient import TestClient

from backend.app import app
from backend.database import dispose_engine, init_db
from forge5_common import PINNED_COMMIT


class Forge5ApiTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="forge5-api-test-")
        self.db_path = Path(self._tmp.name) / "test_forge5.db"
        self._env_patch = mock.patch.dict(
            os.environ,
            {"FORGE5_DB_PATH": str(self.db_path)},
        )
        self._env_patch.start()
        init_db(self.db_path)
        self.client_ctx = TestClient(app)
        self.client = self.client_ctx.__enter__()

    def tearDown(self) -> None:
        self.client_ctx.__exit__(None, None, None)
        dispose_engine(self.db_path)
        self._env_patch.stop()
        self._tmp.cleanup()

    def test_health_and_dashboard(self) -> None:
        resp = self.client.get("/api/health")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["database"], "connected")
        self.assertTrue(data["repository_pinned"])
        self.assertEqual(data["base_commit"], PINNED_COMMIT)

        dash = self.client.get("/api/dashboard")
        self.assertEqual(dash.status_code, 200)
        ddata = dash.json()
        self.assertEqual(len(ddata["tasks"]), 5)
        self.assertEqual(ddata["metrics"]["tasks_total"], 5)

    def test_tasks_endpoints(self) -> None:
        resp = self.client.get("/api/tasks")
        self.assertEqual(resp.status_code, 200)
        tasks = resp.json()
        self.assertEqual([t["id"] for t in tasks], ["F001", "F002", "F003", "F004", "F005"])
        for t in tasks:
            self.assertEqual(t["base_commit"], PINNED_COMMIT)
            self.assertTrue(t["package_complete"])
            self.assertGreater(t["patch_bytes"], 0)

        detail = self.client.get("/api/tasks/F001")
        self.assertEqual(detail.status_code, 200)
        d = detail.json()
        self.assertEqual(d["id"], "F001")
        self.assertIn("applyJsonPatch", d["patch_preview"])

        missing = self.client.get("/api/tasks/F999")
        self.assertEqual(missing.status_code, 404)

    def test_pipeline_inspect_package_validate_and_runs_persistence(self) -> None:
        for endpoint, stage in (
            ("/api/pipeline/inspect", "inspect"),
            ("/api/pipeline/package", "package"),
            ("/api/pipeline/validate", "validate"),
        ):
            res = self.client.post(endpoint)
            self.assertEqual(res.status_code, 200, res.text)
            payload = res.json()
            self.assertEqual(payload["stage"], stage)
            self.assertEqual(payload["status"], "passed")
            self.assertEqual(payload["exit_code"], 0)
            self.assertIsNotNone(payload["finished_at"])
            self.assertEqual(len(payload["task_snapshots"]), 5)
            self.assertTrue(payload["logs"])

        runs = self.client.get("/api/runs")
        self.assertEqual(runs.status_code, 200)
        run_list = runs.json()
        self.assertEqual(len(run_list), 3)
        self.assertEqual([r["stage"] for r in run_list], ["validate", "package", "inspect"])

        latest_id = run_list[0]["id"]
        run_detail = self.client.get(f"/api/runs/{latest_id}")
        self.assertEqual(run_detail.status_code, 200)
        self.assertEqual(run_detail.json()["id"], latest_id)

        missing_run = self.client.get("/api/runs/999999")
        self.assertEqual(missing_run.status_code, 404)

    def test_pipeline_failure_persists_failed_status(self) -> None:
        with mock.patch(
            "backend.services._execute_subprocess_sync",
            return_value=(2, "Simulated failure output"),
        ):
            res = self.client.post("/api/pipeline/validate")
        self.assertEqual(res.status_code, 200)
        payload = res.json()
        self.assertEqual(payload["status"], "failed")
        self.assertEqual(payload["exit_code"], 2)
        self.assertIn("Simulated failure output", payload["logs"])

        persisted = self.client.get(f"/api/runs/{payload['id']}").json()
        self.assertEqual(persisted["status"], "failed")
        self.assertEqual(persisted["exit_code"], 2)

    def test_artifact_endpoint_blocks_traversal(self) -> None:
        ok = self.client.get("/api/artifacts/package_manifest.json")
        self.assertEqual(ok.status_code, 200)

        bad = self.client.get("/api/artifacts/../forge5.py")
        self.assertEqual(bad.status_code, 404)


if __name__ == "__main__":
    unittest.main(verbosity=2)
