"""Summarize package completeness and recorded test evidence into artifacts."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from forge5_common import (
    ARTIFACTS_DIR,
    FEATURES,
    REQUIRED_TASK_FILES,
    ROOT,
    TASKS_DIR,
    read_result_log,
)


def main() -> int:
    statuses: list[dict[str, Any]] = []

    for feature in FEATURES:
        fid = feature["id"]
        folder = feature["folder"]
        package = TASKS_DIR / folder
        log = read_result_log(ARTIFACTS_DIR / feature["log_name"])
        missing = [
            str((package / name).relative_to(ROOT)).replace("\\", "/")
            for name in REQUIRED_TASK_FILES
            if not (package / name).is_file()
        ]
        patch = package / "solution" / "solution.patch"
        patch_bytes = patch.stat().st_size if patch.is_file() else 0

        note = (
            f"recorded run ({log['passed']} passed, {log['failed']} failed)"
            if log
            else "no recorded feature test run"
        )
        statuses.append({
            "id": fid,
            "package_structure_complete": not missing,
            "patch_bytes": patch_bytes,
            "missing_files": missing,
            "test_evidence": log,
            "expected_test_count": feature["expected_tests"],
            "note": note,
        })

    build_val_path = ARTIFACTS_DIR / "build_validation.json"
    build_val = (
        json.loads(build_val_path.read_text(encoding="utf-8"))
        if build_val_path.is_file()
        else None
    )

    evidence = {
        "original_jsoncpp_regression": {
            "passed": 1 if (build_val and build_val.get("all_passed")) else 0,
            "total": 1,
            "status": (
                "observed_pass_isolated_ctest"
                if (build_val and build_val.get("all_passed"))
                else "see_recorded_logs"
            ),
        },
        "features": statuses,
        "build_validation": build_val,
        "harbor": "not_run",
        "docker": "not_confirmed",
        "mutation_testing": "not_run",
    }

    ARTIFACTS_DIR.mkdir(exist_ok=True)
    (ARTIFACTS_DIR / "evidence_status.json").write_text(
        json.dumps(evidence, indent=2), encoding="utf-8"
    )
    (ARTIFACTS_DIR / "submission_integrity.json").write_text(
        json.dumps({"tasks": statuses}, indent=2), encoding="utf-8"
    )

    for item in statuses:
        print(
            item["id"],
            "PACKAGE OK" if item["package_structure_complete"] else "MISSING FILES",
            "patch bytes:", item["patch_bytes"],
            "test log:", item["test_evidence"],
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
