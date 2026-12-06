# Forge5 Novelty Screening Report

- Commit: `93acc7b155048f1a66c43235cc205519f1e7a6ea`
- Working tree: modified
- Files scanned: 306
- Method: case-insensitive regex screening

> This is preliminary screening, not proof of novelty.

## F001 — RFC 6902 JSON Patch

Apply a sequence of standard JSON Patch operations, including add, remove, replace, move, copy and test.

- Status: `possible_overlap_review_required`
- Matches: 2

- `include\json\json_patch.h:9` — `* Applies an RFC 6902 JSON Patch document.`
- `src\test_lib_json\CMakeLists.txt:41` — `# Forge5: JSON Patch feature tests`

## F002 — RFC 7396 JSON Merge Patch

Apply a merge-patch document to a JSON value, including recursive object merging and null-based removal.

- Status: `possible_overlap_review_required`
- Matches: 13

- `include\json\json_merge_patch.h:8` — `JSON_API Value applyMergePatch(`
- `src\lib_json\json_merge_patch.cpp:37` — `Value applyMergePatch(const Value& target, const Value& patch) {`
- `src\test_lib_json\CMakeLists.txt:56` — `# Forge5: JSON Merge Patch feature tests`
- `src\test_lib_json\CMakeLists.txt:56` — `# Forge5: JSON Merge Patch feature tests`
- `src\test_lib_json\json_merge_patch_test.cpp:35` — `Value result = Json::applyMergePatch(target, patch);`
- `src\test_lib_json\json_merge_patch_test.cpp:53` — `Value result = Json::applyMergePatch(target, patch);`
- `src\test_lib_json\json_merge_patch_test.cpp:72` — `Value result = Json::applyMergePatch(target, patch);`
- `src\test_lib_json\json_merge_patch_test.cpp:92` — `Value result = Json::applyMergePatch(target, patch);`
- `src\test_lib_json\json_merge_patch_test.cpp:106` — `Value result = Json::applyMergePatch(target, patch);`
- `src\test_lib_json\json_merge_patch_test.cpp:118` — `Value result = Json::applyMergePatch(target, patch);`
- `src\test_lib_json\json_merge_patch_test.cpp:133` — `Value result = Json::applyMergePatch(target, patch);`
- `src\test_lib_json\json_merge_patch_test.cpp:150` — `Json::applyMergePatch(target, patch);`
- `src\test_lib_json\json_merge_patch_test.cpp:164` — `Value result = Json::applyMergePatch(target, patch);`

## F003 — JSON Lines reader and writer

Read and write newline-delimited JSON records, supporting multiple independent JSON values in one stream.

- Status: `possible_overlap_review_required`
- Matches: 1

- `src\lib_json\json_lines.cpp:61` — `return failLines(error, "JSON Lines output requires an array");`

## F004 — JSON value difference generator

Compare two Json::Value trees and produce a structured description of added, removed and changed values.

- Status: `no_direct_match_manual_review_required`
- Matches: 0

- No direct keyword matches found.

## F005 — Selective JSON object projection

Create a new JSON value containing only selected object members, with explicit handling of nested paths and missing keys.

- Status: `no_direct_match_manual_review_required`
- Matches: 0

- No direct keyword matches found.

## Limitations

- Text matching cannot prove feature absence.
- A match may be documentation or an unrelated use.
- Different names may describe equivalent functionality.
- Manual source, API and test review is required.