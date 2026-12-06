#include "json/json_projection.h"
#include <fstream>
using namespace Json;

int main() {
    std::ofstream log("f005_results.txt");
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
