#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="${REPO_DIR:-/workspace/jsoncpp}"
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

cmake -S "$REPO_DIR" -B "$REPO_DIR/build-forge5-eval" \
  -DJSONCPP_WITH_TESTS=ON -DJSONCPP_WITH_POST_BUILD_UNITTEST=OFF

cmake --build "$REPO_DIR/build-forge5-eval" --target forge5_feature_test jsoncpp_test -j2

(cd "$REPO_DIR" && "$REPO_DIR/build-forge5-eval/bin/forge5_feature_test")

ctest --test-dir "$REPO_DIR/build-forge5-eval" \
  -R '^(jsoncpp_readerwriter|jsoncpp_readerwriter_json_checker|jsoncpp_test)$' \
  --output-on-failure
