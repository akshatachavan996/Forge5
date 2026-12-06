#include "json/json_diff.h"
#include <fstream>
using namespace Json;

int main() {
    std::ofstream log("f004_results.txt");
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
