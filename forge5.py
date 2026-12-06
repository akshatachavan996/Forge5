"""Unified CLI entrypoint for the Forge5 Coding Task Factory pipeline."""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PYTHON = sys.executable

PIPELINE_STEPS: dict[str, list[list[str]]] = {
    "setup": [[PYTHON, "setup_repo.py"]],
    "inspect": [
        [PYTHON, "analyzer.py"],
        [PYTHON, "feature_discovery.py"],
        [PYTHON, "novelty_checker.py"],
    ],
    "package": [[PYTHON, "package_tasks.py"]],
    "validate": [[PYTHON, "validate_backend.py"]],
    "validate-builds": [[PYTHON, "validate_all_builds.py"]],
}


def run_step(command: list[str]) -> None:
    print("\n>>>", " ".join(command), flush=True)
    started = time.monotonic()
    res = subprocess.run(command, cwd=ROOT)
    elapsed = time.monotonic() - started
    if res.returncode != 0:
        print(
            f"\n[FAIL] Step failed (exit={res.returncode}, {elapsed:.2f}s): {' '.join(command)}",
            file=sys.stderr,
            flush=True,
        )
        raise SystemExit(res.returncode)
    print(f"[OK] Completed in {elapsed:.2f}s", flush=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="forge5.py",
        description="Forge5 Coding Task Factory pipeline CLI",
    )
    parser.add_argument(
        "command",
        choices=["setup", "inspect", "package", "validate", "validate-builds", "all"],
        help="Pipeline stage to execute",
    )
    parser.add_argument(
        "--builds",
        action="store_true",
        help="Include full CMake/CTest isolated build validation (for validate or all)",
    )

    args = parser.parse_args(argv)

    if args.command == "all":
        steps = [
            *PIPELINE_STEPS["setup"],
            *PIPELINE_STEPS["inspect"],
            *PIPELINE_STEPS["package"],
            *PIPELINE_STEPS["validate"],
        ]
        if args.builds:
            steps.extend(PIPELINE_STEPS["validate-builds"])
    elif args.command == "validate":
        steps = list(PIPELINE_STEPS["validate"])
        if args.builds:
            steps.extend(PIPELINE_STEPS["validate-builds"])
    else:
        steps = list(PIPELINE_STEPS[args.command])

    total_start = time.monotonic()
    for step in steps:
        run_step(step)

    total_elapsed = time.monotonic() - total_start
    print(f"\nForge5 '{args.command}' completed successfully in {total_elapsed:.2f}s.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
