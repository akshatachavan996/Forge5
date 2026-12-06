from pathlib import Path
import json
import re

ROOT = Path.cwd()
ARTIFACTS = ROOT / "artifacts"
TASKS = ROOT / "tasks"

FEATURES = [
    ("F001", "task_01", 10, "f001_results.txt", "initial recorded run; repeatability unresolved"),
    ("F002", "task_02", 9, "f002_results.txt", "direct run returned exit code 0"),
    ("F003", "task_03", 6, "f003_results.txt", "direct run returned exit code 0"),
    ("F004", "task_04", 5, "f004_results.txt", "direct run returned exit code 0"),
    ("F005", "task_05", 5, "f005_results.txt", "direct run returned exit code 0")
]

def read_log(name):
    path = ARTIFACTS / name
    if not path.exists():
        return None
    text = path.read_text(encoding="utf-8", errors="replace")
    passed = re.search(r"Passed:\s*(\d+)", text)
    failed = re.search(r"Failed:\s*(\d+)", text)
    if not passed or not failed:
        return None
    return {
        "passed": int(passed.group(1)),
        "failed": int(failed.group(1)),
        "log": str(path.relative_to(ROOT))
    }

statuses = []
for fid, folder, expected, log_name, note in FEATURES:
    log = read_log(log_name)
    package = TASKS / folder
    required = [
        package / "instruction.md",
        package / "task.toml",
        package / "solution" / "solution.patch",
        package / "tests" / "feature_test.cpp",
        package / "tests" / "fail_to_pass.json",
        package / "tests" / "pass_to_pass.json",
        package / "tests" / "run_tests.sh",
        package / "environment" / "Dockerfile"
    ]
    missing = [str(p) for p in required if not p.exists()]
    patch = package / "solution" / "solution.patch"

    statuses.append({
        "id": fid,
        "package_structure_complete": not missing,
        "patch_bytes": patch.stat().st_size if patch.exists() else 0,
        "missing_files": missing,
        "test_evidence": log,
        "expected_test_count": expected,
        "note": note
    })

    (package / "PACKAGE_STATUS.md").write_text(
        f"# {fid} package status\n\n"
        f"- Package structure complete: {not missing}\n"
        f"- Reference patch bytes: {patch.stat().st_size if patch.exists() else 0}\n"
        f"- Recorded feature tests: {log}\n"
        f"- Note: {note}\n"
        "- Harbor NOP/Oracle validation: not yet verified.\n",
        encoding="utf-8"
    )

evidence = {
    "original_jsoncpp_regression": {
        "passed": 3,
        "total": 3,
        "status": "observed_pass_after_F003_to_F005"
    },
    "features": statuses,
    "harbor": "not_run",
    "docker": "not_confirmed",
    "mutation_testing": "not_run"
}

ARTIFACTS.mkdir(exist_ok=True)
(ARTIFACTS / "evidence_status.json").write_text(
    json.dumps(evidence, indent=2), encoding="utf-8"
)
(ARTIFACTS / "submission_integrity.json").write_text(
    json.dumps({"tasks": statuses}, indent=2), encoding="utf-8"
)

for item in statuses:
    print(
        item["id"],
        "PACKAGE OK" if item["package_structure_complete"] else "MISSING FILES",
        "patch bytes:", item["patch_bytes"],
        "test log:", item["test_evidence"]
    )
