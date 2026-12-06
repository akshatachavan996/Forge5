from pathlib import Path
import subprocess
import tempfile
import os
import json

ROOT = Path.cwd()
REPO = ROOT / "repo"
TASKS = ROOT / "tasks"
ARTIFACTS = ROOT / "artifacts"

BASE_COMMIT = subprocess.check_output(
    ["git", "rev-parse", "HEAD"], cwd=REPO, text=True
).strip()

FEATURES = [
    {
        "id": "F001", "folder": "task_01", "slug": "json_patch",
        "title": "JSON Patch",
        "standard": "RFC 6902",
        "header": "include/json/json_patch.h",
        "source": "src/lib_json/json_patch.cpp",
        "test": "src/test_lib_json/json_patch_test.cpp",
        "target": "jsoncpp_patch_test",
        "description": "Apply add, remove, replace, move, copy and test operations using JSON Pointer paths.",
        "recorded": "10 passed, 0 failed in the initial feature-test log; repeatable execution remains unresolved."
    },
    {
        "id": "F002", "folder": "task_02", "slug": "json_merge_patch",
        "title": "JSON Merge Patch",
        "standard": "RFC 7396",
        "header": "include/json/json_merge_patch.h",
        "source": "src/lib_json/json_merge_patch.cpp",
        "test": "src/test_lib_json/json_merge_patch_test.cpp",
        "target": "jsoncpp_merge_patch_test",
        "description": "Recursively merge JSON objects, remove members using null, and replace non-object values.",
        "recorded": "9 passed, 0 failed; executable returned exit code 0."
    },
    {
        "id": "F003", "folder": "task_03", "slug": "json_lines",
        "title": "JSON Lines Reader and Writer",
        "standard": "NDJSON",
        "header": "include/json/json_lines.h",
        "source": "src/lib_json/json_lines.cpp",
        "test": "src/test_lib_json/json_lines_test.cpp",
        "target": "jsoncpp_lines_test",
        "description": "Parse and serialize multiple independent JSON values as newline-delimited records.",
        "recorded": "Execution result not yet confirmed."
    },
    {
        "id": "F004", "folder": "task_04", "slug": "json_diff",
        "title": "JSON Value Difference Generator",
        "standard": "Forge5 object-diff contract",
        "header": "include/json/json_diff.h",
        "source": "src/lib_json/json_diff.cpp",
        "test": "src/test_lib_json/json_diff_test.cpp",
        "target": "jsoncpp_diff_test",
        "description": "Recursively compare JSON objects and produce add, remove and replace descriptions. Arrays are atomic values.",
        "recorded": "Execution result not yet confirmed."
    },
    {
        "id": "F005", "folder": "task_05", "slug": "json_projection",
        "title": "Selective JSON Object Projection",
        "standard": "Forge5 JSON Pointer projection contract",
        "header": "include/json/json_projection.h",
        "source": "src/lib_json/json_projection.cpp",
        "test": "src/test_lib_json/json_projection_test.cpp",
        "target": "jsoncpp_projection_test",
        "description": "Select nested object fields using JSON Pointer paths. Array traversal is outside this initial scope.",
        "recorded": "Execution result not yet confirmed."
    }
]

def git(*args, env=None, input_data=None):
    return subprocess.run(
        ["git", *args], cwd=REPO, env=env,
        input=input_data, capture_output=True, check=True
    ).stdout

def make_isolated_patch(feature):
    required = [feature["header"], feature["source"]]
    for name in required:
        if not (REPO / name).is_file():
            raise FileNotFoundError(f"Missing implementation file: {name}")

    lib_cmake_path = "src/lib_json/CMakeLists.txt"
    lib_cmake = git("show", f"HEAD:{lib_cmake_path}").decode("utf-8")

    header_anchor = "    ${JSONCPP_INCLUDE_DIR}/json/assertions.h"
    if feature["header"].split("/")[-1] not in lib_cmake:
        lib_cmake = lib_cmake.replace(
            header_anchor,
            header_anchor + "\n    ${JSONCPP_INCLUDE_DIR}/json/"
            + feature["header"].split("/")[-1],
            1
        )

    source_anchor = "    json_writer.cpp"
    if feature["source"].split("/")[-1] not in lib_cmake:
        lib_cmake = lib_cmake.replace(
            source_anchor,
            source_anchor + "\n    " + feature["source"].split("/")[-1],
            1
        )

    fd, index_path = tempfile.mkstemp(prefix="forge5-index-")
    os.close(fd)
    os.unlink(index_path)

    env = os.environ.copy()
    env["GIT_INDEX_FILE"] = index_path

    try:
        git("read-tree", "HEAD", env=env)

        contents = {
            feature["header"]: (REPO / feature["header"]).read_bytes(),
            feature["source"]: (REPO / feature["source"]).read_bytes(),
            lib_cmake_path: lib_cmake.encode("utf-8")
        }

        for path, content in contents.items():
            oid = git("hash-object", "-w", "--stdin",
                      input_data=content).decode().strip()
            git("update-index", "--add", "--cacheinfo",
                f"100644,{oid},{path}", env=env)

        patch = git("diff", "--cached", "--binary", "HEAD", env=env)
        return patch
    finally:
        for suffix in ("", ".lock"):
            candidate = Path(index_path + suffix)
            if candidate.exists():
                candidate.unlink()

def write_task(feature):
    folder = TASKS / feature["folder"]
    solution = folder / "solution"
    tests = folder / "tests"
    environment = folder / "environment"

    for directory in (solution, tests, environment):
        directory.mkdir(parents=True, exist_ok=True)

    patch = make_isolated_patch(feature)
    (solution / "solution.patch").write_bytes(patch)

    test_path = REPO / feature["test"]
    test_source = test_path.read_text(encoding="utf-8")

    # Make test result files portable; never rely on a Windows drive path.
    test_source = test_source.replace(
        f'"D:/Forge5/artifacts/{feature["id"].lower()}_results.txt"',
        f'"{feature["id"].lower()}_results.txt"'
    )
    test_source = test_source.replace(
        f'"artifacts/{feature["id"].lower()}_results.txt"',
        f'"{feature["id"].lower()}_results.txt"'
    )
    test_source = test_source.replace(
        f'"D:/Forge5/artifacts/f{feature["id"][1:]}_results.txt"',
        f'"{feature["id"].lower()}_results.txt"'
    )

    (tests / "feature_test.cpp").write_text(
        test_source, encoding="utf-8"
    )

    (tests / "fail_to_pass.json").write_text(
        json.dumps([feature["target"]], indent=2) + "\n",
        encoding="utf-8"
    )
    (tests / "pass_to_pass.json").write_text(
        json.dumps([
            "jsoncpp_readerwriter",
            "jsoncpp_readerwriter_json_checker",
            "jsoncpp_test"
        ], indent=2) + "\n",
        encoding="utf-8"
    )

    task_toml = f'''[task]
id = "{feature["id"]}"
name = "{feature["title"]}"
repository = "open-source-parsers/jsoncpp"
base_commit = "{BASE_COMMIT}"
license = "MIT"
language = "C++"
feature_scope = "{feature["standard"]}"
feature_test_target = "{feature["target"]}"
'''
    (folder / "task.toml").write_text(task_toml, encoding="utf-8")

    instruction = f'''# {feature["id"]} — {feature["title"]}

## Objective

{feature["description"]}

## Repository

JsonCpp at the fixed base commit:

`{BASE_COMMIT}`

## Requirements

- Implement the public API described by the feature's header and this instruction.
- Keep the implementation compatible with the repository's C++11 requirement.
- Preserve existing JsonCpp functionality.
- Do not modify existing regression tests to hide failures.
- Add appropriate error handling and boundary tests.
- Ensure the original JsonCpp test suite continues to pass.

## Validation

The feature test target is `{feature["target"]}`.

The original regression tests are listed in `tests/pass_to_pass.json`.
The new feature test is listed in `tests/fail_to_pass.json`.

A successful reference solution must pass both groups.

## Scope note

The exact feature contract and initial limitations are represented by the
reference implementation and feature test. Review both before extending it.
'''
    (folder / "instruction.md").write_text(instruction, encoding="utf-8")

    dockerfile = f'''FROM ubuntu:22.04
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \\
    build-essential cmake git python3 ca-certificates \\
    && rm -rf /var/lib/apt/lists/*
ARG BASE_COMMIT={BASE_COMMIT}
WORKDIR /workspace
RUN git clone https://github.com/open-source-parsers/jsoncpp.git jsoncpp \\
    && git -C jsoncpp checkout "$BASE_COMMIT"
WORKDIR /workspace/jsoncpp
'''
    (environment / "Dockerfile").write_text(dockerfile, encoding="utf-8")

    runner = f'''#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="${{REPO_DIR:-/workspace/jsoncpp}}"
TASK_DIR="$(cd "$(dirname "$0")/.." && pwd)"
TEST_SOURCE="$TASK_DIR/tests/feature_test.cpp"

cp "$TEST_SOURCE" "$REPO_DIR/src/test_lib_json/forge5_feature_test.cpp"

cat >> "$REPO_DIR/src/test_lib_json/CMakeLists.txt" <<'CMAKE'

# Forge5 evaluation test
add_executable(forge5_feature_test forge5_feature_test.cpp)
if(BUILD_SHARED_LIBS)
  target_link_libraries(forge5_feature_test jsoncpp_lib)
else()
  target_link_libraries(forge5_feature_test jsoncpp_static)
endif()
add_test(NAME forge5_feature_test COMMAND $<TARGET_FILE:forge5_feature_test>)
CMAKE

cmake -S "$REPO_DIR" -B "$REPO_DIR/build-forge5-eval" \\
  -DJSONCPP_WITH_TESTS=ON -DJSONCPP_WITH_POST_BUILD_UNITTEST=OFF

cmake --build "$REPO_DIR/build-forge5-eval" --target forge5_feature_test jsoncpp_test -j2

(cd "$REPO_DIR" && "$REPO_DIR/build-forge5-eval/bin/forge5_feature_test")

ctest --test-dir "$REPO_DIR/build-forge5-eval" \\
  -R '^(jsoncpp_readerwriter|jsoncpp_readerwriter_json_checker|jsoncpp_test)$' \\
  --output-on-failure
'''
    (tests / "run_tests.sh").write_text(runner, encoding="utf-8")

    (folder / "PACKAGE_STATUS.md").write_text(
        f"# {feature['id']} package status\n\n"
        f"- Reference patch bytes: {len(patch)}\n"
        f"- Base commit: `{BASE_COMMIT}`\n"
        f"- Previously recorded evidence: {feature['recorded']}\n"
        "- Harbor execution: not yet verified.\n"
        "- Docker execution: not yet verified.\n",
        encoding="utf-8"
    )

    print(
        f'{feature["id"]}: patch={len(patch)} bytes; '
        f'test source={test_path.exists()}'
    )

def main():
    ARTIFACTS.mkdir(exist_ok=True)

    print("Forge5 package generation")
    print("Base commit:", BASE_COMMIT)

    results = []
    for feature in FEATURES:
        try:
            write_task(feature)
            results.append({
                "id": feature["id"],
                "package_generated": True,
                "patch": str(
                    TASKS / feature["folder"] / "solution" / "solution.patch"
                ),
                "recorded_evidence": feature["recorded"]
            })
        except Exception as exc:
            results.append({
                "id": feature["id"],
                "package_generated": False,
                "error": str(exc)
            })
            print("PACKAGE ERROR:", feature["id"], exc)

    (ARTIFACTS / "package_manifest.json").write_text(
        json.dumps({
            "repository": "open-source-parsers/jsoncpp",
            "base_commit": BASE_COMMIT,
            "tasks": results
        }, indent=2),
        encoding="utf-8"
    )

    print("\nPackage summary:")
    for result in results:
        print(result["id"], "READY" if result["package_generated"] else "INCOMPLETE")

if __name__ == "__main__":
    main()
