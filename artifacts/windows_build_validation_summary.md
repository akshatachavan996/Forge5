# Forge5 - Build Validation

Base commit: 93acc7b155048f1a66c43235cc205519f1e7a6ea
Platform: Windows
Verified at: 2026-12-06T17:21:41.159318+00:00

| Task | Feature executable | JsonCpp regression |
|---|---|---|
| F001 JSON Patch | PASS | PASS |
| F002 JSON Merge Patch | PASS | PASS |
| F003 JSON Lines Reader and Writer | PASS | PASS |
| F004 JSON Value Difference Generator | PASS | PASS |
| F005 Selective JSON Object Projection | PASS | PASS |

Total: 5/5 tasks passed.

Each task was independently copied from vendor/jsoncpp, patched,
compiled, and tested in isolation.
