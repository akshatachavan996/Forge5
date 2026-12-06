"""Package and independently validate the five Forge5 task bundles."""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from forge5_common import (
    ARTIFACTS_DIR,
    FEATURES,
    PINNED_COMMIT,
    REPO_NAME,
    REQUIRED_TASK_FILES,
    ROOT,
    TASKS_DIR,
    read_result_log,
    validate_patch_isolated,
    verify_pinned_source,
)


def _check_pinned_commit_refs(folder: Path, feature: dict[str, Any]) -> None:
    """Verify task.toml and Dockerfile preserve the pinned base commit."""
    task_toml = (folder / "task.toml").read_text(encoding="utf-8")
    commit_match = re.search(r'^base_commit\s*=\s*"([^"]+)"', task_toml, re.MULTILINE)
    if not commit_match or commit_match.group(1) != PINNED_COMMIT:
        raise ValueError(
            f"{feature['id']}: task.toml base_commit mismatch "
            f"(expected {PINNED_COMMIT})"
        )

    dockerfile = (folder / "environment" / "Dockerfile").read_text(encoding="utf-8")
    if PINNED_COMMIT not in dockerfile:
        raise ValueError(
            f"{feature['id']}: environment/Dockerfile missing pinned commit {PINNED_COMMIT}"
        )


def package_task(feature: dict[str, Any]) -> dict[str, Any]:
    """Verify preserved task assets, validate solution.patch independently, and update status."""
    folder = TASKS_DIR / feature["folder"]
    missing = [name for name in REQUIRED_TASK_FILES if not (folder / name).is_file()]
    if missing:
        raise FileNotFoundError(f"Missing required task files: {', '.join(missing)}")

    _check_pinned_commit_refs(folder, feature)

    patch_path = folder / "solution" / "solution.patch"
    patch_result = validate_patch_isolated(patch_path, verify_whitespace=True)
    changed_files = patch_result["changed_files"]

    expected_targets = {
        feature["header"],
        feature["source"],
        "src/lib_json/CMakeLists.txt",
    }
    missing_targets = sorted(expected_targets - set(changed_files))
    if missing_targets:
        raise ValueError(
            f"{feature['id']}: solution.patch missing expected files: {', '.join(missing_targets)}"
        )

    log_info = read_result_log(ARTIFACTS_DIR / feature["log_name"])
    if log_info:
        recorded_evidence = (
            f"{log_info['passed']} passed, {log_info['failed']} failed; "
            f"see {log_info['log']}."
        )
    else:
        recorded_evidence = "No feature test result log recorded yet."

    rel_patch = patch_path.relative_to(ROOT).as_posix()

    status_lines = [
        f"# {feature['id']} package status",
        "",
        "- Package structure complete: True",
        f"- Reference patch bytes: {patch_result['patch_bytes']}",
        f"- Base commit: `{PINNED_COMMIT}`",
        f"- Independent patch check: PASS ({len(changed_files)} files changed)",
        f"- Recorded feature tests: {log_info if log_info else 'none'}",
        "- Harbor NOP/Oracle validation: not yet verified.",
        "- Docker execution: not yet verified.",
    ]
    (folder / "PACKAGE_STATUS.md").write_text(
        "\n".join(status_lines) + "\n", encoding="utf-8"
    )

    print(
        f"{feature['id']}: patch={patch_result['patch_bytes']} bytes; "
        f"patch_valid=True; files={len(changed_files)}"
    )

    return {
        "id": feature["id"],
        "folder": feature["folder"],
        "title": feature["title"],
        "standard": feature["standard"],
        "feature_test_target": feature["target"],
        "base_commit": PINNED_COMMIT,
        "package_generated": True,
        "patch": rel_patch,
        "patch_bytes": patch_result["patch_bytes"],
        "patch_validated": True,
        "changed_files": changed_files,
        "recorded_evidence": recorded_evidence,
        "test_evidence": log_info,
    }


def main() -> int:
    try:
        info = verify_pinned_source()
    except Exception as exc:
        print(f"PACKAGE ERROR: {exc}", file=sys.stderr)
        return 1

    ARTIFACTS_DIR.mkdir(exist_ok=True)
    print("Forge5 package verification & manifest generation")
    print("Source checkout: vendor/jsoncpp")
    print("Base commit:", info["base_commit"])

    results: list[dict[str, Any]] = []
    failures: list[str] = []

    for feature in FEATURES:
        try:
            results.append(package_task(feature))
        except Exception as exc:
            failures.append(f"{feature['id']}: {exc}")
            results.append({
                "id": feature["id"],
                "folder": feature["folder"],
                "title": feature["title"],
                "standard": feature["standard"],
                "base_commit": PINNED_COMMIT,
                "package_generated": False,
                "patch_validated": False,
                "error": str(exc),
            })
            print(f"PACKAGE ERROR: {feature['id']}: {exc}", file=sys.stderr)

    manifest = {
        "repository": REPO_NAME,
        "source_path": "vendor/jsoncpp",
        "base_commit": info["base_commit"],
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "tasks": results,
    }
    (ARTIFACTS_DIR / "package_manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )

    print("\nPackage summary:")
    for result in results:
        print(
            result["id"],
            "READY" if result.get("package_generated") else "INCOMPLETE",
        )

    if failures:
        print("\nPackaging failed:", file=sys.stderr)
        for msg in failures:
            print(f"- {msg}", file=sys.stderr)
        return 1

    print("Manifest: artifacts/package_manifest.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
