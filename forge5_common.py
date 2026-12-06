"""Shared constants and git/patch/build utilities for the Forge5 pipeline."""

from __future__ import annotations

import os
import re
import shutil
import stat
import subprocess
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "vendor" / "jsoncpp"
TASKS_DIR = ROOT / "tasks"
ARTIFACTS_DIR = ROOT / "artifacts"
TMP_DIR = ROOT / ".forge5_tmp"

REPO_NAME = "open-source-parsers/jsoncpp"
PINNED_COMMIT = "93acc7b155048f1a66c43235cc205519f1e7a6ea"

REGRESSION_TARGETS = [
    "jsoncpp_readerwriter",
    "jsoncpp_readerwriter_json_checker",
    "jsoncpp_test",
]

FEATURES: list[dict[str, Any]] = [
    {
        "id": "F001",
        "folder": "task_01",
        "slug": "json_patch",
        "title": "JSON Patch",
        "standard": "RFC 6902",
        "header": "include/json/json_patch.h",
        "source": "src/lib_json/json_patch.cpp",
        "test": "src/test_lib_json/json_patch_test.cpp",
        "target": "jsoncpp_patch_test",
        "description": (
            "Apply add, remove, replace, move, copy and test operations "
            "using JSON Pointer paths."
        ),
        "expected_tests": 10,
        "log_name": "f001_results.txt",
    },
    {
        "id": "F002",
        "folder": "task_02",
        "slug": "json_merge_patch",
        "title": "JSON Merge Patch",
        "standard": "RFC 7396",
        "header": "include/json/json_merge_patch.h",
        "source": "src/lib_json/json_merge_patch.cpp",
        "test": "src/test_lib_json/json_merge_patch_test.cpp",
        "target": "jsoncpp_merge_patch_test",
        "description": (
            "Recursively merge JSON objects, remove members using null, "
            "and replace non-object values."
        ),
        "expected_tests": 9,
        "log_name": "f002_results.txt",
    },
    {
        "id": "F003",
        "folder": "task_03",
        "slug": "json_lines",
        "title": "JSON Lines Reader and Writer",
        "standard": "NDJSON",
        "header": "include/json/json_lines.h",
        "source": "src/lib_json/json_lines.cpp",
        "test": "src/test_lib_json/json_lines_test.cpp",
        "target": "jsoncpp_lines_test",
        "description": (
            "Parse and serialize multiple independent JSON values as "
            "newline-delimited records."
        ),
        "expected_tests": 6,
        "log_name": "f003_results.txt",
    },
    {
        "id": "F004",
        "folder": "task_04",
        "slug": "json_diff",
        "title": "JSON Value Difference Generator",
        "standard": "Forge5 object-diff contract",
        "header": "include/json/json_diff.h",
        "source": "src/lib_json/json_diff.cpp",
        "test": "src/test_lib_json/json_diff_test.cpp",
        "target": "jsoncpp_diff_test",
        "description": (
            "Recursively compare JSON objects and produce add, remove and "
            "replace descriptions. Arrays are atomic values."
        ),
        "expected_tests": 5,
        "log_name": "f004_results.txt",
    },
    {
        "id": "F005",
        "folder": "task_05",
        "slug": "json_projection",
        "title": "Selective JSON Object Projection",
        "standard": "Forge5 JSON Pointer projection contract",
        "header": "include/json/json_projection.h",
        "source": "src/lib_json/json_projection.cpp",
        "test": "src/test_lib_json/json_projection_test.cpp",
        "target": "jsoncpp_projection_test",
        "description": (
            "Select nested object fields using JSON Pointer paths. "
            "Array traversal is outside this initial scope."
        ),
        "expected_tests": 5,
        "log_name": "f005_results.txt",
    },
]

REQUIRED_TASK_FILES = [
    "instruction.md",
    "PACKAGE_STATUS.md",
    "task.toml",
    "environment/Dockerfile",
    "solution/solution.patch",
    "tests/fail_to_pass.json",
    "tests/feature_test.cpp",
    "tests/pass_to_pass.json",
    "tests/run_tests.sh",
]


def _resolve_git_base_cmd(repo_dir: Path) -> list[str]:
    """Return a git command prefix for repo_dir, handling submodule gitfiles safely."""
    dot_git = repo_dir / ".git"
    if dot_git.is_file():
        content = dot_git.read_text(encoding="utf-8", errors="replace").strip()
        if content.startswith("gitdir:"):
            raw_gitdir = content.split(":", 1)[1].strip()
            gitdir = Path(raw_gitdir)
            if not gitdir.is_absolute():
                gitdir = (repo_dir / gitdir).resolve()
            return ["git", f"--git-dir={gitdir}", f"--work-tree={repo_dir}"]
    return ["git", "-C", str(repo_dir)]


def run_git_source(*args: str) -> str:
    """Execute a git command against the pinned vendor/jsoncpp checkout."""
    cmd = [*_resolve_git_base_cmd(SOURCE), *args]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        err = (res.stderr or res.stdout).strip()
        raise RuntimeError(f"git {' '.join(args)} failed: {err}")
    return res.stdout.strip()


def verify_pinned_source() -> dict[str, Any]:
    """Verify vendor/jsoncpp exists, is clean, and matches PINNED_COMMIT without mutating it."""
    if not SOURCE.is_dir():
        raise RuntimeError(
            f"Pinned JsonCpp submodule directory missing: {SOURCE}. "
            "Run: git submodule update --init --recursive"
        )

    expected_markers = [
        SOURCE / "CMakeLists.txt",
        SOURCE / "include" / "json" / "value.h",
        SOURCE / "src" / "lib_json" / "json_value.cpp",
    ]
    missing_markers = [str(p.relative_to(ROOT)) for p in expected_markers if not p.is_file()]
    if missing_markers:
        raise RuntimeError(
            f"vendor/jsoncpp appears incomplete; missing: {', '.join(missing_markers)}"
        )

    dot_git = SOURCE / ".git"
    if not dot_git.exists():
        raise RuntimeError(f"{SOURCE} exists but is not a Git submodule checkout (.git missing)")

    actual_commit = run_git_source("rev-parse", "HEAD")
    if actual_commit != PINNED_COMMIT:
        raise RuntimeError(
            f"vendor/jsoncpp commit mismatch: expected {PINNED_COMMIT}, found {actual_commit}"
        )

    dirty = run_git_source("status", "--porcelain")
    if dirty:
        raise RuntimeError(
            "vendor/jsoncpp has uncommitted local modifications:\n" + dirty
        )

    return {
        "repository": REPO_NAME,
        "source_path": str(SOURCE),
        "base_commit": actual_commit,
        "working_tree": "clean",
    }


def _handle_remove_readonly(func: Any, path: str, exc_info: Any) -> None:
    os.chmod(path, stat.S_IWRITE)
    func(path)


def rmtree_force(path: Path) -> None:
    """Recursively remove a directory on Windows/POSIX including read-only files."""
    if path.exists():
        shutil.rmtree(path, onerror=_handle_remove_readonly)


def copy_clean_source(dest: Path) -> None:
    """Copy vendor/jsoncpp without .git metadata into dest for isolated validation/builds."""
    if dest.exists():
        rmtree_force(dest)
    shutil.copytree(
        SOURCE,
        dest,
        ignore=shutil.ignore_patterns(".git", "build*", "cmake-build*"),
    )


def parse_patch_files(patch_text: str) -> list[str]:
    """Return target file paths modified/created by a unified git diff."""
    return [b for _, b in re.findall(r"^diff --git a/(.*?) b/(.*?)$", patch_text, re.MULTILINE)]


def validate_patch_isolated(patch_path: Path, verify_whitespace: bool = True) -> dict[str, Any]:
    """Apply patch_path onto an isolated clean copy of vendor/jsoncpp and verify changes."""
    if not patch_path.is_file():
        raise FileNotFoundError(f"Missing patch file: {patch_path}")

    raw = patch_path.read_bytes()
    if not raw.strip():
        raise ValueError(f"Patch file is empty: {patch_path}")

    text = raw.decode("utf-8-sig", errors="replace")
    changed_files = parse_patch_files(text)
    if not changed_files:
        raise ValueError(f"No diff --git file headers found in {patch_path}")

    TMP_DIR.mkdir(parents=True, exist_ok=True)
    temp_root = Path(tempfile.mkdtemp(prefix="patch-", dir=TMP_DIR))
    work = temp_root / "jsoncpp"
    try:
        copy_clean_source(work)
        env = os.environ.copy()
        env["GIT_CEILING_DIRECTORIES"] = str(temp_root)

        check_cmd = ["git", "apply", "--check"]
        apply_cmd = ["git", "apply"]
        if verify_whitespace:
            check_cmd.append("--whitespace=error")
            apply_cmd.append("--whitespace=error")
        check_cmd.append(str(patch_path.resolve()))
        apply_cmd.append(str(patch_path.resolve()))

        check_res = subprocess.run(check_cmd, cwd=work, env=env, capture_output=True, text=True)
        if check_res.returncode != 0:
            raise RuntimeError(
                f"git apply --check failed for {patch_path}: "
                f"{(check_res.stderr or check_res.stdout).strip()}"
            )

        apply_res = subprocess.run(apply_cmd, cwd=work, env=env, capture_output=True, text=True)
        if apply_res.returncode != 0:
            raise RuntimeError(
                f"git apply failed for {patch_path}: "
                f"{(apply_res.stderr or apply_res.stdout).strip()}"
            )

        missing_targets = [f for f in changed_files if not (work / f).is_file()]
        if missing_targets:
            raise RuntimeError(
                f"Patched files missing after apply: {', '.join(missing_targets)}"
            )

        return {
            "valid": True,
            "patch_bytes": len(raw),
            "changed_files": changed_files,
        }
    finally:
        rmtree_force(temp_root)


def find_cmake_tools() -> tuple[str, str]:
    """Locate cmake and ctest executables on PATH or standard Windows install paths."""
    cmake = shutil.which("cmake")
    ctest = shutil.which("ctest")
    candidates = [
        Path(r"C:\Program Files\CMake\bin"),
        Path(r"C:\Program Files (x86)\CMake\bin"),
    ]
    if not cmake:
        for base in candidates:
            p = base / "cmake.exe"
            if p.is_file():
                cmake = str(p)
                break
    if not ctest:
        for base in candidates:
            p = base / "ctest.exe"
            if p.is_file():
                ctest = str(p)
                break
    if not cmake or not ctest:
        raise FileNotFoundError(
            "CMake/CTest not found on PATH or in C:\\Program Files\\CMake\\bin"
        )
    return cmake, ctest


def read_result_log(log_path: Path) -> dict[str, Any] | None:
    """Parse [PASS]/[FAIL] and summary counts from an actual feature test result file."""
    if not log_path.is_file():
        return None
    text = log_path.read_text(encoding="utf-8", errors="replace")
    pass_lines = len(re.findall(r"^\[PASS\]", text, re.MULTILINE))
    fail_lines = len(re.findall(r"^\[FAIL\]", text, re.MULTILINE))
    passed_match = re.search(r"Passed:\s*(\d+)", text)
    failed_match = re.search(r"Failed:\s*(\d+)", text)
    passed = int(passed_match.group(1)) if passed_match else pass_lines
    failed = int(failed_match.group(1)) if failed_match else fail_lines
    return {
        "passed": passed,
        "failed": failed,
        "pass_lines": pass_lines,
        "fail_lines": fail_lines,
        "log": str(log_path.relative_to(ROOT)).replace("\\", "/"),
    }
