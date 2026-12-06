# Forge5 - Windows Build Validation

Base commit: 93acc7b155048f1a66c43235cc205519f1e7a6ea
Compiler: MSVC 19.44
Build configuration: Debug

| Task | Feature executable | JsonCpp regression |
|---|---|---|
| F001 JSON Patch | PASS | PASS |
| F002 JSON Merge Patch | PASS | PASS |
| F003 JSON Lines | PASS | PASS |
| F004 JSON Diff | PASS | PASS |
| F005 JSON Projection | PASS | PASS |

Total: 5/5 tasks passed.

Each task was independently cloned, checked out at the pinned
base commit, patched, compiled, and tested.
