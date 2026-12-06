import json
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "vendor" / "jsoncpp"
BASE = "93acc7b155048f1a66c43235cc205519f1e7a6ea"

REQUIRED = [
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

EXPECTED = {
    "F001": 10,
    "F002": 9,
    "F003": 6,
    "F004": 5,
    "F005": 5,
}

def run(args, cwd=None):
    p = subprocess.run(
        args, cwd=cwd, text=True,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT
    )
    if p.stdout:
        print(p.stdout.rstrip())
    if p.returncode:
        raise RuntimeError(f"Command failed ({p.returncode}): {' '.join(map(str,args))}")
    return p.stdout

def main():
    print("=== SOURCE REVISION ===")
    actual = run(["git", "rev-parse", "HEAD"], cwd=SOURCE).strip()
    print("Expected:", BASE)
    print("Actual:  ", actual)
    if actual != BASE:
        raise RuntimeError("JsonCpp submodule is not at the required base commit.")

    if run(["git", "status", "--porcelain"], cwd=SOURCE).strip():
        raise RuntimeError("The pinned JsonCpp submodule has local modifications.")

    manifest_path = ROOT / "artifacts" / "package_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest_tasks = {x["id"]: x for x in manifest["tasks"]}

    failures = []
    print("\n=== PACKAGE STRUCTURE, LOGS AND PATCH APPLICATION ===")

    with tempfile.TemporaryDirectory(prefix="forge5-validate-") as temp:
        for index in range(1, 6):
            task_id = f"F{index:03d}"
            folder = ROOT / "tasks" / f"task_{index:02d}"
            print(f"\n--- {task_id} ---")

            missing = [name for name in REQUIRED if not (folder / name).is_file()]
            if missing:
                failures.append(f"{task_id}: missing files: {missing}")
                print("MISSING:", missing)
                continue
            print("Package structure: OK")

            log = ROOT / "artifacts" / f"f{index:03d}_results.txt"
            if not log.is_file():
                failures.append(f"{task_id}: missing feature-test log")
            else:
                content = log.read_text(encoding="utf-8", errors="replace")
                passed = len(re.findall(r"^\[PASS\]", content, re.MULTILINE))
                failed = len(re.findall(r"^\[FAIL\]", content, re.MULTILINE))
                print(f"Recorded log: {passed} passed, {failed} failed")
                if passed != EXPECTED[task_id] or failed != 0:
                    failures.append(
                        f"{task_id}: expected {EXPECTED[task_id]} pass lines and 0 fail lines"
                    )

            item = manifest_tasks.get(task_id)
            if not item:
                failures.append(f"{task_id}: missing from package manifest")
                continue

            patch = folder / "solution" / "solution.patch"
            manifest_patch = item.get("patch", "").replace("\\", "/")
            expected_path = f"tasks/task_{index:02d}/solution/solution.patch"
            if manifest_patch != expected_path:
                failures.append(
                    f"{task_id}: manifest patch path is {manifest_patch!r}, expected {expected_path!r}"
                )

            worktree = Path(temp) / task_id
            print("Creating clean worktree...")
            run(
                ["git", "worktree", "add", "--detach", str(worktree), BASE],
                cwd=SOURCE
            )

            try:
                print("Checking patch...")
                run(
                    ["git", "apply", "--check", "--whitespace=error", str(patch)],
                    cwd=worktree
                )
                print("Applying patch...")
                run(["git", "apply", "--whitespace=error", str(patch)], cwd=worktree)
                print("Patch application: PASS")
                diff = run(["git", "diff", "--stat"], cwd=worktree)
                if not diff.strip():
                    failures.append(f"{task_id}: patch applied but produced no changes")
            except Exception as exc:
                failures.append(f"{task_id}: patch validation failed: {exc}")
            finally:
                subprocess.run(
                    ["git", "worktree", "remove", "--force", str(worktree)],
                    cwd=SOURCE, text=True,
                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT
                )

    print("\n=== RESULT ===")
    if failures:
        print("VALIDATION FAILED:")
        for failure in failures:
            print("-", failure)
        raise SystemExit(1)

    print("All five package structures, recorded logs, manifest paths,")
    print("and independent patch applications passed.")
    print("This does not yet mean Docker/Harbor NOP or Oracle validation passed.")

if __name__ == "__main__":
    main()
