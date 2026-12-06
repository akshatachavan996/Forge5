#include "json/json_merge_patch.h"

#include <fstream>

using Json::Value;

static int passed = 0;
static int failed = 0;

void check(bool condition, const char* name, std::ofstream& log) {
    if (condition) {
        ++passed;
        log << "[PASS] " << name << "\n";
    } else {
        ++failed;
        log << "[FAIL] " << name << "\n";
    }
}

int main() {
    std::ofstream log("f002_results.txt");
    if (!log)
        return 90;

    // 1. Add and replace members.
    {
        Value target(Json::objectValue);
        target["name"] = "Akshu";
        target["age"] = 19;

        Value patch(Json::objectValue);
        patch["age"] = 20;
        patch["active"] = true;

        Value result = Json::applyMergePatch(target, patch);

        check(
            result["age"].asInt() == 20 &&
            result["active"].asBool(),
            "Add and replace object members", log
        );
    }

    // 2. Remove a member with null.
    {
        Value target(Json::objectValue);
        target["name"] = "Akshu";
        target["age"] = 19;

        Value patch(Json::objectValue);
        patch["age"] = Value();

        Value result = Json::applyMergePatch(target, patch);

        check(
            !result.isMember("age") &&
            result["name"].asString() == "Akshu",
            "Remove member using null", log
        );
    }

    // 3. Recursively merge nested objects.
    {
        Value target(Json::objectValue);
        target["profile"]["city"] = "Pune";
        target["profile"]["course"] = "IT";

        Value patch(Json::objectValue);
        patch["profile"]["city"] = "Mumbai";
        patch["profile"]["active"] = true;

        Value result = Json::applyMergePatch(target, patch);

        check(
            result["profile"]["city"].asString() == "Mumbai" &&
            result["profile"]["course"].asString() == "IT" &&
            result["profile"]["active"].asBool(),
            "Recursively merge nested objects", log
        );
    }

    // 4. Replace arrays as a whole.
    {
        Value target(Json::arrayValue);
        target.append(1);
        target.append(2);
        target.append(3);

        Value patch(Json::arrayValue);
        patch.append(9);

        Value result = Json::applyMergePatch(target, patch);

        check(
            result == patch && result.size() == 1,
            "Replace array as a whole", log
        );
    }

    // 5. A scalar patch replaces the target.
    {
        Value target(Json::objectValue);
        target["name"] = "Akshu";

        Value patch(42);
        Value result = Json::applyMergePatch(target, patch);

        check(result == patch, "Replace target with scalar", log);
    }

    // 6. Object patch replaces a scalar target with an object.
    {
        Value target(42);

        Value patch(Json::objectValue);
        patch["enabled"] = true;

        Value result = Json::applyMergePatch(target, patch);

        check(
            result.isObject() && result["enabled"].asBool(),
            "Replace scalar target with object", log
        );
    }

    // 7. Empty object patch preserves the target.
    {
        Value target(Json::objectValue);
        target["name"] = "Akshu";
        target["age"] = 19;

        Value patch(Json::objectValue);
        Value result = Json::applyMergePatch(target, patch);

        check(result == target, "Empty object patch", log);
    }

    // 8. Inputs remain unchanged.
    {
        Value target(Json::objectValue);
        target["name"] = "Akshu";

        Value originalTarget = target;

        Value patch(Json::objectValue);
        patch["age"] = 20;

        Value originalPatch = patch;

        Json::applyMergePatch(target, patch);

        check(
            target == originalTarget && patch == originalPatch,
            "Do not mutate input values", log
        );
    }

    // 9. Null patch replaces the entire target with null.
    {
        Value target(Json::objectValue);
        target["name"] = "Akshu";

        Value patch;
        Value result = Json::applyMergePatch(target, patch);

        check(result.isNull(), "Null patch replaces target", log);
    }

    log << "\nF002 RESULTS\n";
    log << "Passed: " << passed << "\n";
    log << "Failed: " << failed << "\n";
    log.close();

    return failed == 0 ? 0 : 1;
}
