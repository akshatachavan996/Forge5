"""Verify the pinned JsonCpp submodule at vendor/jsoncpp without mutating it."""

from __future__ import annotations

import json
import sys

from forge5_common import PINNED_COMMIT, verify_pinned_source


def main() -> int:
    try:
        info = verify_pinned_source()
    except Exception as exc:
        print(f"SETUP VERIFICATION FAILED: {exc}", file=sys.stderr)
        return 1

    print("JsonCpp pinned submodule verified (read-only check; no files modified):")
    print(json.dumps(info, indent=2))
    print(f"Pinned commit confirmed: {PINNED_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
