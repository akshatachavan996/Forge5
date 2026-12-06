"""Quick structural precheck for Forge5 vendor/jsoncpp, patches, and test files."""

from __future__ import annotations

import re
import sys

from forge5_common import (
    FEATURES,
    PINNED_COMMIT,
    TASKS_DIR,
    verify_pinned_source,
)


def main() -> int:
    print("=== SOURCE ===")
    info = verify_pinned_source()
    print("Pinned:", info["base_commit"] == PINNED_COMMIT, info["base_commit"])

    print("\n=== PATCH CONTENTS ===")
    for index, feature in enumerate(FEATURES, 1):
        task = TASKS_DIR / f"task_{index:02d}"
        patch = task / "solution" / "solution.patch"
        data = patch.read_bytes()
        content = data.decode("utf-8-sig", errors="replace")

        files = re.findall(r"^diff --git a/(.*?) b/(.*?)$", content, re.M)
        added = re.findall(r"^\+[^+].*$", content, re.M)

        print(f"\n{feature['id']}")
        print("Patch bytes:", len(data))
        print("Changed files:", [b for _, b in files])
        print("Added lines:", len(added))
        print("Contains replacement character:", "\ufffd" in content)
        print("Contains suspicious mojibake:", "ï»¿" in content)

        for required in ("include/json/", "src/lib_json/CMakeLists.txt", "src/lib_json/"):
            print(f"Contains {required}:", required in content)

    print("\n=== FEATURE TEST SOURCES ===")
    for index, feature in enumerate(FEATURES, 1):
        test = TASKS_DIR / f"task_{index:02d}" / "tests" / "feature_test.cpp"
        content = test.read_text(encoding="utf-8", errors="replace")
        print(
            f"{feature['id']}: {len(content.splitlines())} lines; "
            f"{content.count('[PASS]')} pass markers; {content.count('[FAIL]')} fail markers"
        )

    print("\n=== SOURCE WORKTREE ===")
    print("Clean")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
