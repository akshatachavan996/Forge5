# Forge5 — Evidence-Driven Coding Task Factory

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


## Recreate the source checkout

The nested JsonCpp checkout is intentionally excluded from this submission.
Run:

```powershell
python setup_repo.py
python forge5.py inspect
python forge5.py package
```

This restores the pinned JsonCpp commit before analysis and packaging.
