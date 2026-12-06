from pathlib import Path
import argparse
import sys

from forge5_common import PINNED_COMMIT, copy_clean_source, verify_pinned_source

ROOT = Path(__file__).resolve().parent


def _resolve_target_dir() -> Path:
    parser = argparse.ArgumentParser(
        description="Materialize F003-F005 scaffolds into an isolated copy of vendor/jsoncpp."
    )
    parser.add_argument(
        "--target",
        required=True,
        help="Destination directory for an isolated copy of vendor/jsoncpp (must not be vendor/jsoncpp or repo).",
    )
    args = parser.parse_args()
    target = Path(args.target).resolve()
    forbidden = {(ROOT / "vendor" / "jsoncpp").resolve(), (ROOT / "repo").resolve()}
    if target in forbidden:
        raise SystemExit(f"Refusing to mutate protected directory: {target}")
    verify_pinned_source()
    copy_clean_source(target)
    return target


if __name__ != "__main__":
    raise RuntimeError("Run build_features_3_to_5.py as a CLI script with --target <dir>")

REPO = _resolve_target_dir()

FILES = {}

# F003: JSON Lines
FILES["include/json/json_lines.h"] = r'''
#ifndef JSON_JSON_LINES_H_INCLUDED
#define JSON_JSON_LINES_H_INCLUDED
#include "value.h"
namespace Json {
JSON_API bool parseJsonLines(const String& input, Value& records,
                             String* error = nullptr);
JSON_API bool writeJsonLines(const Value& records, String& output,
                             String* error = nullptr);
}
#endif
'''

FILES["src/lib_json/json_lines.cpp"] = r'''
#include "json/json_lines.h"
#include "json/reader.h"
#include "json/writer.h"
#include <memory>
#include <sstream>
#include <cctype>

namespace Json {
namespace {
bool failLines(String* error, const String& message) {
    if (error) *error = message;
    return false;
}
}

bool parseJsonLines(const String& input, Value& records, String* error) {
    if (error) error->clear();

    Value parsed(arrayValue);
    std::istringstream stream(input);
    String line;
    size_t lineNumber = 0;

    while (std::getline(stream, line)) {
        ++lineNumber;
        bool blank = true;
        for (size_t i = 0; i < line.size(); ++i) {
            if (!std::isspace(static_cast<unsigned char>(line[i]))) {
                blank = false;
                break;
            }
        }
        if (blank) continue;

        CharReaderBuilder builder;
        builder["allowComments"] = false;
        builder["collectComments"] = false;
        builder["failIfExtra"] = true;

        std::unique_ptr<CharReader> reader(builder.newCharReader());
        Value value;
        String errors;

        if (!reader->parse(line.data(), line.data() + line.size(),
                           &value, &errors)) {
            return failLines(error,
                "Invalid JSON on line " + std::to_string(lineNumber) +
                ": " + errors);
        }

        parsed.append(value);
    }

    records = parsed;
    return true;
}

bool writeJsonLines(const Value& records, String& output, String* error) {
    if (error) error->clear();
    if (!records.isArray())
        return failLines(error, "JSON Lines output requires an array");

    StreamWriterBuilder builder;
    builder["indentation"] = "";
    builder["commentStyle"] = "None";

    String generated;

    for (ArrayIndex i = 0; i < records.size(); ++i) {
        std::ostringstream stream;
        std::unique_ptr<StreamWriter> writer(builder.newStreamWriter());
        writer->write(records[i], &stream);
        generated += stream.str();
        generated += '\n';
    }

    output = generated;
    return true;
}
}
'''

FILES["src/test_lib_json/json_lines_test.cpp"] = r'''
#include "json/json_lines.h"
#include <fstream>
using namespace Json;

int main() {
    std::ofstream log("D:/Forge5/artifacts/f003_results.txt");
    if (!log) return 90;
    int passed = 0, failed = 0;
    #define CHECK(x,n) do { if (x) { ++passed; log << "[PASS] " << n << "\n"; } else { ++failed; log << "[FAIL] " << n << "\n"; } } while(0)

    Value records;
    String error;
    CHECK(parseJsonLines("{\"a\":1}\n[2,3]\n\"hello\"\n", records, &error) &&
          records.isArray() && records.size() == 3,
          "Parse object, array and string records");

    String encoded;
    CHECK(writeJsonLines(records, encoded, &error) &&
          encoded.find('\n') != String::npos,
          "Write newline-delimited records");

    Value roundTrip;
    CHECK(parseJsonLines(encoded, roundTrip, &error) && roundTrip == records,
          "Round-trip records");

    Value empty;
    CHECK(parseJsonLines("", empty, &error) && empty.isArray() &&
          empty.empty(), "Empty input produces empty array");

    Value invalid;
    CHECK(!parseJsonLines("{bad json}\n", invalid, &error) &&
          invalid.isNull(), "Reject malformed line without partial result");

    String unchanged = "sentinel";
    CHECK(!writeJsonLines(Value(3), unchanged, &error) &&
          unchanged == "sentinel", "Reject non-array writer input atomically");

    log << "\nF003 RESULTS\nPassed: " << passed
        << "\nFailed: " << failed << "\n";
    log.close();
    return failed == 0 ? 0 : 1;
}
'''

# F004: recursive object diff, arrays treated as atomic values
FILES["include/json/json_diff.h"] = r'''
#ifndef JSON_JSON_DIFF_H_INCLUDED
#define JSON_JSON_DIFF_H_INCLUDED
#include "value.h"
namespace Json {
JSON_API bool generateJsonDiff(const Value& source, const Value& target,
                               Value& changes, String* error = nullptr);
}
#endif
'''

FILES["src/lib_json/json_diff.cpp"] = r'''
#include "json/json_diff.h"

namespace Json {
namespace {
String escapeToken(const String& token) {
    String result;
    for (size_t i = 0; i < token.size(); ++i) {
        if (token[i] == '~') result += "~0";
        else if (token[i] == '/') result += "~1";
        else result += token[i];
    }
    return result;
}

void emit(Value& out, const String& op, const String& path,
          const Value* value) {
    Value item(objectValue);
    item["op"] = op;
    item["path"] = path;
    if (value) item["value"] = *value;
    out.append(item);
}

void compare(const Value& source, const Value& target,
             const String& path, Value& out) {
    if (source == target) return;

    if (source.isObject() && target.isObject()) {
        auto oldNames = source.getMemberNames();
        auto newNames = target.getMemberNames();

        for (auto it = newNames.begin(); it != newNames.end(); ++it) {
            const String& key = *it;
            String child = path + "/" + escapeToken(key);

            if (!source.isMember(key))
                emit(out, "add", child, &target[key]);
            else
                compare(source[key], target[key], child, out);
        }

        for (auto it = oldNames.begin(); it != oldNames.end(); ++it) {
            const String& key = *it;
            if (!target.isMember(key))
                emit(out, "remove", path + "/" + escapeToken(key), nullptr);
        }
        return;
    }

    // Arrays are deliberately treated as atomic values in this feature.
    emit(out, "replace", path, &target);
}
}

bool generateJsonDiff(const Value& source, const Value& target,
                      Value& changes, String* error) {
    if (error) error->clear();
    Value generated(arrayValue);
    compare(source, target, "", generated);
    changes = generated;
    return true;
}
}
'''

FILES["src/test_lib_json/json_diff_test.cpp"] = r'''
#include "json/json_diff.h"
#include <fstream>
using namespace Json;

int main() {
    std::ofstream log("D:/Forge5/artifacts/f004_results.txt");
    if (!log) return 90;
    int passed = 0, failed = 0;
    #define CHECK(x,n) do { if (x) { ++passed; log << "[PASS] " << n << "\n"; } else { ++failed; log << "[FAIL] " << n << "\n"; } } while(0)

    Value a(objectValue), b(objectValue), diff;
    a["name"] = "A"; a["age"] = 19; a["remove"] = true;
    b["name"] = "B"; b["age"] = 19; b["active"] = true;

    generateJsonDiff(a, b, diff);
    CHECK(diff.isArray() && diff.size() == 3, "Detect add, remove and replace");

    bool sawAdd = false, sawRemove = false, sawReplace = false;
    for (ArrayIndex i = 0; i < diff.size(); ++i) {
        String op = diff[i]["op"].asString();
        if (op == "add") sawAdd = true;
        if (op == "remove") sawRemove = true;
        if (op == "replace") sawReplace = true;
    }
    CHECK(sawAdd && sawRemove && sawReplace, "Emit correct operation names");

    Value x(objectValue), y(objectValue), nested;
    x["profile"]["city"] = "Pune";
    y["profile"]["city"] = "Sangli";
    generateJsonDiff(x, y, nested);
    CHECK(nested.size() == 1 &&
          nested[0]["path"].asString() == "/profile/city",
          "Report nested object path");

    Value arr1(arrayValue), arr2(arrayValue), arrayDiff;
    arr1.append(1); arr2.append(2);
    generateJsonDiff(arr1, arr2, arrayDiff);
    CHECK(arrayDiff.size() == 1 &&
          arrayDiff[0]["op"].asString() == "replace" &&
          arrayDiff[0]["path"].asString() == "",
          "Treat changed root arrays as atomic replacement");

    Value same;
    generateJsonDiff(a, a, same);
    CHECK(same.empty(), "Identical values produce empty diff");

    log << "\nF004 RESULTS\nPassed: " << passed
        << "\nFailed: " << failed << "\n";
    log.close();
    return failed == 0 ? 0 : 1;
}
'''

# F005: nested object projection using JSON Pointer paths
FILES["include/json/json_projection.h"] = r'''
#ifndef JSON_JSON_PROJECTION_H_INCLUDED
#define JSON_JSON_PROJECTION_H_INCLUDED
#include "value.h"
namespace Json {
JSON_API bool projectJsonValue(const Value& source, const Value& paths,
                               Value& result, String* error = nullptr);
}
#endif
'''

FILES["src/lib_json/json_projection.cpp"] = r'''
#include "json/json_projection.h"

namespace Json {
namespace {
bool failProjection(String* error, const String& message) {
    if (error) *error = message;
    return false;
}

bool decode(const String& path, std::vector<String>& tokens,
            String* error) {
    tokens.clear();
    if (path.empty()) return true;
    if (path[0] != '/')
        return failProjection(error, "Projection path must start with '/'");

    size_t start = 1;
    while (true) {
        size_t end = path.find('/', start);
        String token = path.substr(
            start, end == String::npos ? String::npos : end - start);
        String decoded;

        for (size_t i = 0; i < token.size(); ++i) {
            if (token[i] != '~') decoded += token[i];
            else {
                if (++i >= token.size())
                    return failProjection(error, "Invalid pointer escape");
                if (token[i] == '0') decoded += '~';
                else if (token[i] == '1') decoded += '/';
                else return failProjection(error, "Invalid pointer escape");
            }
        }
        tokens.push_back(decoded);
        if (end == String::npos) break;
        start = end + 1;
    }
    return true;
}
}

bool projectJsonValue(const Value& source, const Value& paths,
                      Value& result, String* error) {
    if (error) error->clear();
    if (!paths.isArray())
        return failProjection(error, "Projection paths must be an array");

    Value projected(objectValue);

    for (ArrayIndex i = 0; i < paths.size(); ++i) {
        if (!paths[i].isString())
            return failProjection(error, "Each projection path must be a string");

        std::vector<String> tokens;
        if (!decode(paths[i].asString(), tokens, error))
            return false;

        if (tokens.empty()) {
            result = source;
            return true;
        }

        const Value* current = &source;
        Value* destination = &projected;

        for (size_t j = 0; j < tokens.size(); ++j) {
            const String& key = tokens[j];

            if (!current->isObject() || !current->isMember(key))
                return failProjection(error, "Projection path does not exist");

            const Value& selected = (*current)[key];

            if (j + 1 == tokens.size()) {
                (*destination)[key] = selected;
            } else {
                if (!(*destination)[key].isObject())
                    (*destination)[key] = Value(objectValue);

                destination = &((*destination)[key]);
                current = &selected;
            }
        }
    }

    result = projected;
    return true;
}
}
'''

FILES["src/test_lib_json/json_projection_test.cpp"] = r'''
#include "json/json_projection.h"
#include <fstream>
using namespace Json;

int main() {
    std::ofstream log("D:/Forge5/artifacts/f005_results.txt");
    if (!log) return 90;
    int passed = 0, failed = 0;
    #define CHECK(x,n) do { if (x) { ++passed; log << "[PASS] " << n << "\n"; } else { ++failed; log << "[FAIL] " << n << "\n"; } } while(0)

    Value source(objectValue);
    source["id"] = 7;
    source["name"] = "Akshu";
    source["profile"]["city"] = "Pune";
    source["profile"]["course"] = "IT";
    source["secret"] = "hidden";

    Value paths(arrayValue);
    paths.append("/id");
    paths.append("/profile/city");

    Value projected;
    String error;
    bool ok = projectJsonValue(source, paths, projected, &error);

    CHECK(ok && projected["id"].asInt() == 7 &&
          projected["profile"]["city"].asString() == "Pune",
          "Project selected nested fields");

    CHECK(!projected.isMember("secret") &&
          !projected["profile"].isMember("course"),
          "Exclude unselected fields");

    Value rootPath(arrayValue);
    rootPath.append("");
    Value whole;
    CHECK(projectJsonValue(source, rootPath, whole, &error) &&
          whole == source, "Empty pointer selects entire document");

    Value badPath(arrayValue);
    badPath.append("/missing");
    Value unchanged(objectValue);
    unchanged["sentinel"] = true;
    CHECK(!projectJsonValue(source, badPath, unchanged, &error) &&
          unchanged["sentinel"].asBool(),
          "Missing path fails without partial result");

    Value escapedSource(objectValue);
    escapedSource["a/b"]["~key"] = 9;
    Value escapedPaths(arrayValue);
    escapedPaths.append("/a~1b/~0key");
    Value escapedResult;
    CHECK(projectJsonValue(escapedSource, escapedPaths, escapedResult, &error)
          && escapedResult["a/b"]["~key"].asInt() == 9,
          "Decode escaped pointer tokens");

    log << "\nF005 RESULTS\nPassed: " << passed
        << "\nFailed: " << failed << "\n";
    log.close();
    return failed == 0 ? 0 : 1;
}
'''

for name, content in FILES.items():
    path = REPO / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.lstrip(), encoding="utf-8")

# Register public headers and implementations in library CMake.
cmake = REPO / "src/lib_json/CMakeLists.txt"
s = cmake.read_text(encoding="utf-8")
header_anchor = "    ${JSONCPP_INCLUDE_DIR}/json/json_merge_patch.h"
for name in ("json_lines", "json_diff", "json_projection"):
    header = f"    ${{JSONCPP_INCLUDE_DIR}}/json/{name}.h"
    source = f"    {name}.cpp"
    if header not in s:
        s = s.replace(header_anchor, header_anchor + "\n" + header, 1)
    if source not in s:
        s = s.replace("    json_merge_patch.cpp",
                      "    json_merge_patch.cpp\n    " + source, 1)
cmake.write_text(s, encoding="utf-8")

# Register standalone feature test targets.
test_cmake = REPO / "src/test_lib_json/CMakeLists.txt"
s = test_cmake.read_text(encoding="utf-8")
for name, target in (
    ("json_lines", "jsoncpp_lines_test"),
    ("json_diff", "jsoncpp_diff_test"),
    ("json_projection", "jsoncpp_projection_test")
):
    if target in s:
        continue
    s += f'''
\n# Forge5: {target}
add_executable({target} {name}_test.cpp)
if(BUILD_SHARED_LIBS)
    target_link_libraries({target} jsoncpp_lib)
else()
    target_link_libraries({target} jsoncpp_static)
endif()
add_test(NAME {target} COMMAND $<TARGET_FILE:{target}>)
'''
test_cmake.write_text(s, encoding="utf-8")

# Use the verified pinned base commit instead of mutating vendor/jsoncpp.
commit = PINNED_COMMIT

tasks = {
    "task_03": ("F003", "JSON Lines Reader and Writer",
                "Read and write newline-delimited JSON records. Blank lines are ignored; malformed nonblank records fail the complete parse."),
    "task_04": ("F004", "JSON Value Difference Generator",
                "Generate add/remove/replace operations by recursively comparing objects. Arrays are treated as atomic values and replaced as a whole when changed."),
    "task_05": ("F005", "Selective JSON Object Projection",
                "Create a new object containing selected nested fields using JSON Pointer paths. Missing paths fail atomically. Array traversal is not supported in this initial scope.")
}

for folder, (task_id, name, description) in tasks.items():
    base = ROOT / "tasks" / folder
    for sub in ("solution", "tests", "environment"):
        (base / sub).mkdir(parents=True, exist_ok=True)
    (base / "instruction.md").write_text(
        f"# {task_id} — {name}\n\n{description}\n\n"
        "Implement the public API and tests in the corresponding repository files. "
        "Preserve original JsonCpp behaviour and provide regression evidence.\n",
        encoding="utf-8"
    )
    (base / "task.toml").write_text(
        f'[task]\nid = "{task_id}"\nname = "{name}"\n'
        'repository = "open-source-parsers/jsoncpp"\n'
        f'base_commit = "{commit}"\nlicense = "MIT"\n',
        encoding="utf-8"
    )

print("Created F003, F004 and F005 source, tests and task scaffolds.")
print("Base commit:", commit)
print("New source files:", len(FILES))
