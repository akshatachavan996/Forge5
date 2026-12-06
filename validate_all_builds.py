"""Independently copy, patch, compile, and test all five Forge5 tasks with CMake/CTest."""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from forge5_common import (
    ARTIFACTS_DIR,
    FEATURES,
    PINNED_COMMIT,
    ROOT,
    TASKS_DIR,
    TMP_DIR,
    copy_clean_source,
    find_cmake_tools,
    read_result_log,
    rmtree_force,
    verify_pinned_source,
)


def _run_logged(
    args: list[str],
    cwd: Path,
    log_lines: list[str],
    env: dict[str, str] | None = None,
) -> None:
    cmd_str = " ".join(map(str, args))
    header = f"\n> {cmd_str}"
    print(header, flush=True)
    log_lines.append(header)
    proc = subprocess.run(
        args,
        cwd=cwd,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    if proc.stdout:
        print(proc.stdout.rstrip(), flush=True)
        log_lines.append(proc.stdout.rstrip())
    if proc.returncode != 0:
        raise RuntimeError(f"Command failed ({proc.returncode}): {cmd_str}")


def _find_feature_executable(build_dir: Path) -> Path:
    candidates = [
        build_dir / "bin" / "Debug" / "forge5_feature_test.exe",
        build_dir / "bin" / "Release" / "forge5_feature_test.exe",
        build_dir / "bin" / "forge5_feature_test.exe",
        build_dir / "bin" / "forge5_feature_test",
    ]
    for path in candidates:
        if path.is_file():
            return path
    raise RuntimeError(f"Feature test executable missing under {build_dir / 'bin'}")


def validate_task(feature: dict[str, Any], cmake: str, ctest: str, log_lines: list[str]) -> dict[str, Any]:
    task_id = feature["id"]
    task_name = feature["folder"]
    task_dir = TASKS_DIR / task_name

    banner = f"\n{'=' * 65}\nVALIDATING {task_id} ({task_name})\n{'=' * 65}"
    print(banner, flush=True)
    log_lines.append(banner)

    TMP_DIR.mkdir(parents=True, exist_ok=True)
    temp_root = Path(tempfile.mkdtemp(prefix=f"build-{task_name}-", dir=TMP_DIR))
    work = temp_root / "jsoncpp"

    try:
        copy_clean_source(work)
        env = os.environ.copy()
        env["GIT_CEILING_DIRECTORIES"] = str(temp_root)

        patch = task_dir / "solution" / "solution.patch"
        _run_logged(["git", "apply", "--check", "--whitespace=error", str(patch)], work, log_lines, env=env)
        _run_logged(["git", "apply", "--whitespace=error", str(patch)], work, log_lines, env=env)

        test_source = task_dir / "tests" / "feature_test.cpp"
        destination = work / "src" / "test_lib_json" / "forge5_feature_test.cpp"
        shutil.copy2(test_source, destination)

        cmake_file = work / "src" / "test_lib_json" / "CMakeLists.txt"
        with cmake_file.open("a", encoding="utf-8") as f:
            f.write(
                "\n\n# Forge5 isolated feature test\n"
                "add_executable(forge5_feature_test forge5_feature_test.cpp)\n"
                "if(BUILD_SHARED_LIBS)\n"
                "  target_link_libraries(forge5_feature_test jsoncpp_lib)\n"
                "else()\n"
                "  target_link_libraries(forge5_feature_test jsoncpp_static)\n"
                "endif()\n"
            )

        build = work / "build-forge5"
        _run_logged(
            [
                cmake,
                "-S",
                str(work),
                "-B",
                str(build),
                "-DJSONCPP_WITH_TESTS=ON",
                "-DJSONCPP_WITH_POST_BUILD_UNITTEST=OFF",
            ],
            work,
            log_lines,
        )

        is_windows = platform.system() == "Windows"
        build_cmd = [
            cmake,
            "--build",
            str(build),
            "--target",
            "forge5_feature_test",
            "jsoncpp_test",
            "--parallel",
            "2",
        ]
        if is_windows:
            build_cmd.extend(["--config", "Debug"])
        _run_logged(build_cmd, work, log_lines)

        exe = _find_feature_executable(build)
        _run_logged([str(exe)], work, log_lines)

        work_result_file = work / feature["log_name"]
        parsed = read_result_log(work_result_file) if work_result_file.is_file() else None
        if parsed:
            log_lines.append(
                f"Feature output ({feature['log_name']}): "
                f"passed={parsed['passed']}, failed={parsed['failed']}"
            )
            if parsed["failed"] != 0 or parsed["passed"] != feature["expected_tests"]:
                raise RuntimeError(
                    f"{task_id}: unexpected test result counts in {feature['log_name']}: {parsed}"
                )

        ctest_cmd = [
            ctest,
            "--test-dir",
            str(build),
            "-R",
            "jsoncpp_test",
            "--output-on-failure",
        ]
        if is_windows:
            ctest_cmd.extend(["-C", "Debug"])
        _run_logged(ctest_cmd, work, log_lines)

        print(f"\n{task_id}: ALL CHECKS PASSED", flush=True)
        log_lines.append(f"\n{task_id}: ALL CHECKS PASSED")
        return {
            "id": task_id,
            "folder": task_name,
            "title": feature["title"],
            "status": "PASS",
            "feature_executable": "PASS",
            "jsoncpp_regression": "PASS",
            "tests_passed": parsed["passed"] if parsed else feature["expected_tests"],
            "tests_failed": parsed["failed"] if parsed else 0,
        }
    finally:
        rmtree_force(temp_root)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build and test Forge5 tasks in isolation")
    parser.add_argument(
        "--tasks",
        nargs="*",
        help="Optional list of task IDs (e.g. F001 F002) or folders (task_01)",
    )
    args = parser.parse_args()

    ARTIFACTS_DIR.mkdir(exist_ok=True)
    log_lines: list[str] = []

    try:
        verify_pinned_source()
        cmake, ctest = find_cmake_tools()
    except Exception as exc:
        print(f"BUILD VALIDATION SETUP ERROR: {exc}", file=sys.stderr)
        return 1

    selected = FEATURES
    if args.tasks:
        wanted = {t.upper() for t in args.tasks}
        selected = [
            f for f in FEATURES
            if f["id"].upper() in wanted or f["folder"].upper() in wanted
        ]
        if not selected:
            print(f"No matching tasks for: {args.tasks}", file=sys.stderr)
            return 2

    results: list[dict[str, Any]] = []
    for feature in selected:
        try:
            results.append(validate_task(feature, cmake, ctest, log_lines))
        except Exception as exc:
            err = f"\n{feature['id']}: FAILED\n{exc}"
            print(err, file=sys.stderr, flush=True)
            log_lines.append(err)
            results.append({
                "id": feature["id"],
                "folder": feature["folder"],
                "title": feature["title"],
                "status": "FAIL",
                "feature_executable": "FAIL",
                "jsoncpp_regression": "FAIL",
                "error": str(exc),
            })

    summary_lines = [
        "",
        "=" * 65,
        "FORGE5 BUILD VALIDATION SUMMARY",
        "=" * 65,
    ]
    for item in results:
        summary_lines.append(f"{item['id']} ({item['folder']}): {item['status']}")

    passed = sum(1 for item in results if item["status"] == "PASS")
    summary_lines.append(f"\nTOTAL: {passed}/{len(results)} passed")
    summary_text = "\n".join(summary_lines)
    print(summary_text, flush=True)
    log_lines.append(summary_text)

    (ARTIFACTS_DIR / "windows_build_validation.log").write_text(
        "\n".join(log_lines) + "\n", encoding="utf-8"
    )

    build_report = {
        "base_commit": PINNED_COMMIT,
        "platform": platform.system(),
        "validated_at": datetime.now(timezone.utc).isoformat(),
        "passed_count": passed,
        "total_count": len(results),
        "all_passed": passed == len(results),
        "tasks": results,
    }
    (ARTIFACTS_DIR / "build_validation.json").write_text(
        json.dumps(build_report, indent=2), encoding="utf-8"
    )

    if passed == len(selected) and len(selected) == len(FEATURES):
        md_rows = [
            f"| {item['id']} {item['title']} | {item['feature_executable']} | {item['jsoncpp_regression']} |"
            for item in results
        ]
        summary_md = "\n".join([
            "# Forge5 - Build Validation",
            "",
            f"Base commit: {PINNED_COMMIT}",
            f"Platform: {platform.system()}",
            f"Verified at: {build_report['validated_at']}",
            "",
            "| Task | Feature executable | JsonCpp regression |",
            "|---|---|---|",
            *md_rows,
            "",
            f"Total: {passed}/{len(results)} tasks passed.",
            "",
            "Each task was independently copied from vendor/jsoncpp, patched,",
            "compiled, and tested in isolation.",
            "",
        ])
        (ARTIFACTS_DIR / "windows_build_validation_summary.md").write_text(
            summary_md, encoding="utf-8"
        )

    if passed != len(results):
        return 1

    print("\nALL SELECTED TASKS VALIDATED SUCCESSFULLY.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
