"""Validate Forge5 task packages, manifests, recorded logs, and patches independently."""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from typing import Any

from forge5_common import (
    ARTIFACTS_DIR,
    FEATURES,
    PINNED_COMMIT,
    REQUIRED_TASK_FILES,
    TASKS_DIR,
    read_result_log,
    validate_patch_isolated,
    verify_pinned_source,
)


def main() -> int:
    print("=== SOURCE REVISION ===")
    try:
        info = verify_pinned_source()
    except Exception as exc:
        print(f"VALIDATION ERROR: {exc}", file=sys.stderr)
        return 1

    print("Expected:", PINNED_COMMIT)
    print("Actual:  ", info["base_commit"])

    manifest_path = ARTIFACTS_DIR / "package_manifest.json"
    if not manifest_path.is_file():
        print(f"VALIDATION ERROR: Missing {manifest_path}", file=sys.stderr)
        return 1

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("base_commit") != PINNED_COMMIT:
        print(
            f"VALIDATION ERROR: Manifest base_commit is {manifest.get('base_commit')!r}, "
            f"expected {PINNED_COMMIT!r}",
            file=sys.stderr,
        )
        return 1

    manifest_tasks = {x["id"]: x for x in manifest.get("tasks", [])}
    failures: list[str] = []
    task_reports: list[dict[str, Any]] = []

    print("\n=== PACKAGE STRUCTURE, LOGS AND PATCH APPLICATION ===")

    for index, feature in enumerate(FEATURES, 1):
        task_id = feature["id"]
        folder = TASKS_DIR / f"task_{index:02d}"
        print(f"\n--- {task_id} ---")

        task_report: dict[str, Any] = {
            "id": task_id,
            "folder": feature["folder"],
            "structure_ok": False,
            "base_commit_ok": False,
            "log_ok": False,
            "manifest_ok": False,
            "patch_ok": False,
        }

        missing = [name for name in REQUIRED_TASK_FILES if not (folder / name).is_file()]
        if missing:
            failures.append(f"{task_id}: missing files: {missing}")
            print("MISSING:", missing)
            task_reports.append(task_report)
            continue
        task_report["structure_ok"] = True
        print("Package structure: OK")

        task_toml = (folder / "task.toml").read_text(encoding="utf-8")
        commit_match = re.search(r'^base_commit\s*=\s*"([^"]+)"', task_toml, re.MULTILINE)
        if not commit_match or commit_match.group(1) != PINNED_COMMIT:
            failures.append(f"{task_id}: task.toml base_commit mismatch")
        else:
            task_report["base_commit_ok"] = True

        log_path = ARTIFACTS_DIR / f"f{index:03d}_results.txt"
        log_info = read_result_log(log_path)
        if not log_info:
            failures.append(f"{task_id}: missing feature-test log {log_path.name}")
        else:
            passed = log_info["pass_lines"]
            failed = log_info["fail_lines"]
            print(f"Recorded log: {passed} passed, {failed} failed")
            task_report["recorded_passed"] = passed
            task_report["recorded_failed"] = failed
            if passed != feature["expected_tests"] or failed != 0:
                failures.append(
                    f"{task_id}: expected {feature['expected_tests']} pass lines and 0 fail lines"
                )
            else:
                task_report["log_ok"] = True

        item = manifest_tasks.get(task_id)
        if not item:
            failures.append(f"{task_id}: missing from package manifest")
            task_reports.append(task_report)
            continue

        manifest_patch = str(item.get("patch", "")).replace("\\", "/")
        expected_path = f"tasks/task_{index:02d}/solution/solution.patch"
        if not item.get("package_generated") or manifest_patch != expected_path:
            failures.append(
                f"{task_id}: invalid manifest entry (package_generated={item.get('package_generated')}, "
                f"patch={manifest_patch!r}, expected={expected_path!r})"
            )
        else:
            task_report["manifest_ok"] = True

        patch_path = folder / "solution" / "solution.patch"
        try:
            print("Applying patch in isolated clean checkout...")
            patch_res = validate_patch_isolated(patch_path, verify_whitespace=True)
            task_report["patch_ok"] = True
            task_report["patch_bytes"] = patch_res["patch_bytes"]
            task_report["changed_files"] = patch_res["changed_files"]
            print(f"Patch application: PASS ({len(patch_res['changed_files'])} files)")
        except Exception as exc:
            failures.append(f"{task_id}: patch validation failed: {exc}")
            print(f"Patch application: FAIL ({exc})")

        task_reports.append(task_report)

    validation_report = {
        "base_commit": PINNED_COMMIT,
        "source_path": "vendor/jsoncpp",
        "validated_at": datetime.now(timezone.utc).isoformat(),
        "passed": not failures,
        "failures": failures,
        "tasks": task_reports,
    }
    (ARTIFACTS_DIR / "validation_report.json").write_text(
        json.dumps(validation_report, indent=2), encoding="utf-8"
    )

    print("\n=== RESULT ===")
    if failures:
        print("VALIDATION FAILED:")
        for failure in failures:
            print("-", failure)
        return 1

    print("All five package structures, recorded logs, manifest paths,")
    print("and independent patch applications passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
