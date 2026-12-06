"""Pilot isolated build and test runner for task_03 (F003 JSON Lines)."""

from __future__ import annotations

import sys

from forge5_common import FEATURES, find_cmake_tools, verify_pinned_source
from validate_all_builds import validate_task


def main() -> int:
    verify_pinned_source()
    cmake, ctest = find_cmake_tools()
    feature = next(f for f in FEATURES if f["id"] == "F003")
    log_lines: list[str] = []
    result = validate_task(feature, cmake, ctest, log_lines)
    print("\nF003 PILOT BUILD COMPLETED:", result)
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
