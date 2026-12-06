import json
import re
import subprocess
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent
REPO = ROOT / "repo"
ARTIFACTS = ROOT / "artifacts"

PUBLIC_DIR = REPO / "include" / "json"
SOURCE_DIR = REPO / "src"
TEST_DIR = REPO / "src" / "test_lib_json"

def run_git(*args):
    result = subprocess.run(
        ["git", *args],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=True
    )
    return result.stdout.strip()

def read_files(folder, suffix):
    if not folder.exists():
        return []
    return sorted(
        p for p in folder.rglob("*")
        if p.is_file() and p.suffix in suffix
    )

def extract_matches(files, pattern):
    matches = []
    regex = re.compile(pattern)

    for file in files:
        try:
            content = file.read_text(
                encoding="utf-8",
                errors="replace"
            )
        except OSError:
            continue

        for number, line in enumerate(content.splitlines(), 1):
            if regex.search(line):
                matches.append({
                    "file": str(file.relative_to(REPO)),
                    "line": number,
                    "text": line.strip()
                })

    return matches

def main():
    ARTIFACTS.mkdir(exist_ok=True)

    headers = read_files(PUBLIC_DIR, {".h", ".hpp"})
    sources = read_files(SOURCE_DIR, {".cpp", ".cc", ".cxx"})
    test_sources = read_files(TEST_DIR, {".cpp", ".h", ".hpp"})
    cmake_files = list(REPO.rglob("CMakeLists.txt"))

    api_pattern = (
        r"\bJSON_API\b|\bclass\s+(?:JSON_API\s+)?\w+"
    )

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
        "repository": "open-source-parsers/jsoncpp",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "base_commit": run_git("rev-parse", "HEAD"),
        "working_tree": (
            "clean" if not run_git("status", "--porcelain")
            else "modified"
        ),
        "counts": {
            "public_headers": len(headers),
            "implementation_sources": len(sources),
            "test_source_files": len(test_sources),
            "api_declaration_matches": len(api_declarations),
            "setting_matches": len(settings),
            "cmake_test_configuration_matches": len(test_configuration)
        },
        "files": {
            "public_headers": [
                str(p.relative_to(REPO)) for p in headers
            ],
            "implementation_sources": [
                str(p.relative_to(REPO)) for p in sources
            ],
            "test_sources": [
                str(p.relative_to(REPO)) for p in test_sources
            ],
            "cmake_files": [
                str(p.relative_to(REPO)) for p in cmake_files
            ]
        },
        "api_declarations": api_declarations,
        "reader_writer_settings": settings,
        "test_configuration": test_configuration,
        "test_target": "jsoncpp_test",
        "test_source_directory": "src/test_lib_json"
    }

    json_path = ARTIFACTS / "feature_inventory.json"
    md_path = ARTIFACTS / "feature_inventory.md"

    json_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8"
    )

    md = [
        "# Forge5 Feature Inventory",
        "",
        f"- Repository: {report['repository']}",
        f"- Base commit: `{report['base_commit']}`",
        f"- Working tree: {report['working_tree']}",
        "",
        "## File counts",
        ""
    ]

    for key, value in report["counts"].items():
        md.append(f"- {key}: {value}")

    md += [
        "",
        "## Existing reader/writer settings",
        ""
    ]

    for item in settings:
        md.append(
            f"- `{item['text']}` — `{item['file']}:{item['line']}`"
        )

    md += [
        "",
        "## Test configuration",
        "",
        f"- Target: `{report['test_target']}`",
        f"- Test sources: `{report['test_source_directory']}`",
        ""
    ]

    for item in test_configuration:
        md.append(
            f"- `{item['text']}` — `{item['file']}:{item['line']}`"
        )

    md_path.write_text("\n".join(md), encoding="utf-8")

    print("FORGE5 FEATURE DISCOVERY COMPLETE")
    print(json.dumps(report["counts"], indent=2))
    print(f"\nJSON: {json_path}")
    print(f"REPORT: {md_path}")

if __name__ == "__main__":
    main()
