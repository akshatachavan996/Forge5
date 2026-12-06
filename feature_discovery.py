"""Discover JsonCpp extension points, settings, and CMake test configuration."""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from forge5_common import ARTIFACTS_DIR, SOURCE, verify_pinned_source

PUBLIC_DIR = SOURCE / "include" / "json"
SOURCE_DIR = SOURCE / "src"
TEST_DIR = SOURCE / "src" / "test_lib_json"


def read_files(folder: Path, suffix: set[str]) -> list[Path]:
    if not folder.exists():
        return []
    return sorted(
        p for p in folder.rglob("*")
        if p.is_file() and p.suffix in suffix
    )


def extract_matches(files: list[Path], pattern: str) -> list[dict]:
    matches = []
    regex = re.compile(pattern)

    for file in files:
        try:
            content = file.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue

        for number, line in enumerate(content.splitlines(), 1):
            if regex.search(line):
                matches.append({
                    "file": file.relative_to(SOURCE).as_posix(),
                    "line": number,
                    "text": line.strip(),
                })

    return matches


def main() -> int:
    try:
        info = verify_pinned_source()
    except Exception as exc:
        print(f"FEATURE DISCOVERY ERROR: {exc}", file=sys.stderr)
        return 1

    ARTIFACTS_DIR.mkdir(exist_ok=True)

    headers = read_files(PUBLIC_DIR, {".h", ".hpp"})
    sources = read_files(SOURCE_DIR, {".cpp", ".cc", ".cxx"})
    test_sources = read_files(TEST_DIR, {".cpp", ".h", ".hpp"})
    cmake_files = sorted(SOURCE.rglob("CMakeLists.txt"))

    if not headers or not sources:
        print("FEATURE DISCOVERY ERROR: No headers or sources found in vendor/jsoncpp", file=sys.stderr)
        return 1

    api_pattern = r"\bJSON_API\b|\bclass\s+(?:JSON_API\s+)?\w+"
    setting_pattern = (
        r"allowComments|stackLimit|failIfExtra|"
        r"collectComments|indentation|commentStyle|"
        r"emitUTF8|precision|dropNullPlaceholders|"
        r"useSpecialFloats"
    )
    test_pattern = (
        r"add_test\s*\(|add_executable\s*\(|"
        r"enable_testing\s*\(|JSONCPP_WITH_TESTS"
    )

    api_declarations = extract_matches(headers, api_pattern)
    settings = extract_matches(headers + sources, setting_pattern)
    test_configuration = extract_matches(cmake_files, test_pattern)

    report = {
        "project": "Forge5",
        "repository": info["repository"],
        "source_path": "vendor/jsoncpp",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "base_commit": info["base_commit"],
        "working_tree": info["working_tree"],
        "counts": {
            "public_headers": len(headers),
            "implementation_sources": len(sources),
            "test_source_files": len(test_sources),
            "api_declaration_matches": len(api_declarations),
            "setting_matches": len(settings),
            "cmake_test_configuration_matches": len(test_configuration),
        },
        "files": {
            "public_headers": [p.relative_to(SOURCE).as_posix() for p in headers],
            "implementation_sources": [p.relative_to(SOURCE).as_posix() for p in sources],
            "test_sources": [p.relative_to(SOURCE).as_posix() for p in test_sources],
            "cmake_files": [p.relative_to(SOURCE).as_posix() for p in cmake_files],
        },
        "api_declarations": api_declarations,
        "reader_writer_settings": settings,
        "test_configuration": test_configuration,
        "test_target": "jsoncpp_test",
        "test_source_directory": "src/test_lib_json",
    }

    json_path = ARTIFACTS_DIR / "feature_inventory.json"
    md_path = ARTIFACTS_DIR / "feature_inventory.md"

    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    md = [
        "# Forge5 Feature Inventory",
        "",
        f"- Repository: {report['repository']}",
        f"- Source checkout: `{report['source_path']}`",
        f"- Base commit: `{report['base_commit']}`",
        f"- Working tree: {report['working_tree']}",
        "",
        "## File counts",
        "",
    ]
    for key, value in report["counts"].items():
        md.append(f"- {key}: {value}")

    md += ["", "## Existing reader/writer settings", ""]
    for item in settings:
        md.append(f"- `{item['text']}` — `{item['file']}:{item['line']}`")

    md += [
        "",
        "## Test configuration",
        "",
        f"- Target: `{report['test_target']}`",
        f"- Test sources: `{report['test_source_directory']}`",
        "",
    ]
    for item in test_configuration:
        md.append(f"- `{item['text']}` — `{item['file']}:{item['line']}`")

    md_path.write_text("\n".join(md) + "\n", encoding="utf-8")

    print("FORGE5 FEATURE DISCOVERY COMPLETE")
    print(json.dumps(report["counts"], indent=2))
    print("\nJSON: artifacts/feature_inventory.json")
    print("REPORT: artifacts/feature_inventory.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
