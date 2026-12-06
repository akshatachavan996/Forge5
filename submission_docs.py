from pathlib import Path
import json
import subprocess
import sys

root = Path(__file__).resolve().parent

readme = """# Forge5 — Evidence-Driven Coding Task Factory

Forge5 is a repository-grounded coding-task factory prototype for JsonCpp.

It analyses a fixed source repository, screens feature proposals for likely
overlap, packages feature-development tasks, and records validation evidence.

## Selected challenge

Innodata AI Hackathon 2026 — Challenge 01: Coding Task Factory.

## Repository snapshot

- Repository: open-source-parsers/jsoncpp
- Base commit: `93acc7b155048f1a66c43235cc205519f1e7a6ea`
- Pipeline language: Python
- Feature language: C++
- Build system: CMake
- Test framework: CTest and JsonCpp's existing unit-test executable

## Proposed task set

| ID | Feature | Contract |
|---|---|---|
| F001 | JSON Patch | RFC 6902-inspired operation engine |
| F002 | JSON Merge Patch | RFC 7396 |
| F003 | JSON Lines | NDJSON record reader/writer |
| F004 | JSON Diff | Recursive object diff; arrays treated atomically |
| F005 | JSON Projection | Nested object projection using JSON Pointer |

## Setup

Python 3.10+, Git, CMake, a C++ compiler and JsonCpp source are required.

The local repository snapshot should be available in `./repo`.

Run:

```powershell
python forge5.py inspect
python forge5.py package
```

## Project structure

```text
Forge5/
  analyzer.py
  feature_discovery.py
  novelty_checker.py
  package_tasks.py
  forge5.py
  repo/
  artifacts/
  tasks/
    task_01/
    task_02/
    task_03/
    task_04/
    task_05/
```

## Evidence and limitations

The original JsonCpp regression suite was observed passing 3/3 test groups
on the local Windows build.

F001's first recorded feature-test log reported 10 passed and 0 failed.
A repeatable executable/CTest run remains unresolved.

F002's feature-test log reported 9 passed and 0 failed, with process exit
code 0.

F003–F005 have source and test scaffolds. Their build and test status must
be taken from actual logs; package generation does not establish that they
compile or pass.

The keyword novelty screen found no direct matches for the five proposed
feature names across 168 scanned files. This is preliminary evidence only:
it does not prove semantic novelty.

Harbor 0.25.x validation, Docker execution, NOP/Oracle results and mutation
testing must be completed before claiming full challenge compliance.

## Reproducibility

Each task package records the same base commit and has a reference patch,
instruction, feature test source, task metadata, test manifests and
a Docker build definition.

See each task's `PACKAGE_STATUS.md` for its evidence state.

## License

The JsonCpp repository is MIT-licensed. Review its license and preserve
attribution when distributing modified source.
"""
(root / "README.md").write_text(readme, encoding="utf-8")

factory = r'''
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PYTHON = sys.executable

COMMANDS = {
    "inspect": [
        [PYTHON, "analyzer.py"],
        [PYTHON, "feature_discovery.py"],
        [PYTHON, "novelty_checker.py"]
    ],
    "package": [
        [PYTHON, "package_tasks.py"]
    ]
}

def main():
    if len(sys.argv) != 2 or sys.argv[1] not in COMMANDS:
        print("Usage: python forge5.py [inspect|package]")
        raise SystemExit(2)

    for command in COMMANDS[sys.argv[1]]:
        print("\n>>>", " ".join(command), flush=True)
        subprocess.run(command, cwd=ROOT, check=True)

    print("\nForge5 command completed.")

if __name__ == "__main__":
    main()
'''
(root / "forge5.py").write_text(factory.lstrip(), encoding="utf-8")

gitignore = """__pycache__/
*.pyc
.venv/
repo/build*/
repo/cmake-build*/
*.log
.DS_Store
"""
(root / ".gitignore").write_text(gitignore, encoding="utf-8")

evidence = {
    "original_regression_tests": {
        "passed": 3,
        "total": 3,
        "status": "observed_pass"
    },
    "F001": {
        "recorded_passed": 10,
        "recorded_failed": 0,
        "status": "initial_log_only_repeat_run_unresolved"
    },
    "F002": {
        "recorded_passed": 9,
        "recorded_failed": 0,
        "status": "log_and_exit_code_0_observed"
    },
    "F003": {"status": "not_confirmed"},
    "F004": {"status": "not_confirmed"},
    "F005": {"status": "not_confirmed"},
    "harbor": {"status": "not_run"},
    "docker": {"status": "not_confirmed"},
    "mutation_testing": {"status": "not_run"}
}
(root / "artifacts" / "evidence_status.json").write_text(
    json.dumps(evidence, indent=2),
    encoding="utf-8"
)

print("Created README.md, forge5.py, .gitignore and evidence_status.json")
