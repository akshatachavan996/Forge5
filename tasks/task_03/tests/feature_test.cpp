#include "json/json_lines.h"
#include <fstream>
using namespace Json;

int main() {
    std::ofstream log("f003_results.txt");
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
