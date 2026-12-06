#include "json/json_patch.h"

#include <cstdlib>
#include <iostream>
#include <fstream>

using Json::Value;
using Json::String;

static int passed = 0;
static int failed = 0;

void check(bool condition, const char* description) {
    if (condition) {
        ++passed;
        std::cout << "[PASS] " << description << "\n";
    } else {
        ++failed;
        std::cout << "[FAIL] " << description << "\n";
    }
}

Value operation(const char* name, const char* path) {
    Value op(Json::objectValue);
    op["op"] = name;
    op["path"] = path;
    return op;
}

int main() {
    std::ofstream log("f001_results.txt");
    if (!log)
        return 99;

    std::streambuf* originalOut = std::cout.rdbuf(log.rdbuf());
    std::streambuf* originalErr = std::cerr.rdbuf(log.rdbuf());
    std::cerr << "F001 MAIN STARTED" << std::endl;
    String error;
    Value result;
    Value patch(Json::arrayValue);

    // 1. ADD
    {
        Value target(Json::objectValue);
        target["name"] = "Akshu";

        Value op = operation("add", "/age");
        op["value"] = 19;
        patch.clear();
        patch.append(op);

        Value expected = target;
        expected["age"] = 19;

        check(
            Json::applyJsonPatch(target, patch, result, &error)
                && result == expected,
            "Add object member"
        );
    }

    // 2. REMOVE
    {
        Value target(Json::objectValue);
        target["name"] = "Akshu";
        target["age"] = 19;

        Value op = operation("remove", "/age");
        patch.clear();
        patch.append(op);

        Value expected(Json::objectValue);
        expected["name"] = "Akshu";

        check(
            Json::applyJsonPatch(target, patch, result, &error)
                && result == expected,
            "Remove object member"
        );
    }

    // 3. REPLACE
    {
        Value target(Json::objectValue);
        target["age"] = 19;

        Value op = operation("replace", "/age");
        op["value"] = 20;
        patch.clear();
        patch.append(op);

        Value expected(Json::objectValue);
        expected["age"] = 20;

        check(
            Json::applyJsonPatch(target, patch, result, &error)
                && result == expected,
            "Replace object member"
        );
    }

    // 4. TEST - successful comparison
    {
        Value target(Json::objectValue);
        target["age"] = 19;

        Value op = operation("test", "/age");
        op["value"] = 19;
        patch.clear();
        patch.append(op);

        check(
            Json::applyJsonPatch(target, patch, result, &error)
                && result == target,
            "Test operation succeeds for equal values"
        );
    }

    // 5. COPY
    {
        Value target(Json::objectValue);
        target["name"] = "Akshu";

        Value op = operation("copy", "/copy");
        op["from"] = "/name";
        patch.clear();
        patch.append(op);

        Value expected = target;
        expected["copy"] = "Akshu";

        check(
            Json::applyJsonPatch(target, patch, result, &error)
                && result == expected,
            "Copy object member"
        );
    }

    // 6. MOVE
    {
        Value target(Json::objectValue);
        target["old"] = 42;

        Value op = operation("move", "/new");
        op["from"] = "/old";
        patch.clear();
        patch.append(op);

        Value expected(Json::objectValue);
        expected["new"] = 42;

        check(
            Json::applyJsonPatch(target, patch, result, &error)
                && result == expected,
            "Move object member"
        );
    }

    // 7. ARRAY INSERT
    {
        Value target(Json::arrayValue);
        target.append(1);
        target.append(3);

        Value op = operation("add", "/1");
        op["value"] = 2;
        patch.clear();
        patch.append(op);

        Value expected(Json::arrayValue);
        expected.append(1);
        expected.append(2);
        expected.append(3);

        check(
            Json::applyJsonPatch(target, patch, result, &error)
                && result == expected,
            "Insert array element at index"
        );
    }

    // 8. ESCAPED JSON POINTER
    {
        Value target(Json::objectValue);
        target["a/b"]["~key"] = 7;

        Value op = operation("test", "/a~1b/~0key");
        op["value"] = 7;
        patch.clear();
        patch.append(op);

        check(
            Json::applyJsonPatch(target, patch, result, &error),
            "Decode escaped JSON Pointer tokens"
        );
    }

    // 9. FAILED PATCH MUST NOT EXPOSE PARTIAL RESULT
    {
        Value target(Json::objectValue);
        target["a"] = 1;

        Value first = operation("add", "/b");
        first["value"] = 2;

        Value second = operation("remove", "/missing");

        patch.clear();
        patch.append(first);
        patch.append(second);

        Value sentinel(Json::objectValue);
        sentinel["unchanged"] = true;
        result = sentinel;

        bool success =
            Json::applyJsonPatch(target, patch, result, &error);

        check(
            !success && result == sentinel && target.size() == 1,
            "Failed patch preserves target and result"
        );
    }

    // 10. INVALID PATCH DOCUMENT
    {
        Value target(Json::objectValue);
        target["a"] = 1;

        Value invalid(Json::objectValue);

        check(
            !Json::applyJsonPatch(target, invalid, result, &error),
            "Reject non-array patch document"
        );
    }

    std::cout << "\n============================\n";
    std::cout << "F001 TEST RESULTS\n";
    std::cout << "Passed: " << passed << "\n";
    std::cout << "Failed: " << failed << "\n";
    std::cout << "============================\n";

    log.flush();
    std::cout.rdbuf(originalOut);
    std::cerr.rdbuf(originalErr);
    return failed == 0 ? EXIT_SUCCESS : EXIT_FAILURE;
}
