"""Analyze the pinned JsonCpp repository at vendor/jsoncpp."""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone

from forge5_common import ARTIFACTS_DIR, SOURCE, run_git_source, verify_pinned_source


def main() -> int:
    try:
        info = verify_pinned_source()
    except Exception as exc:
        print(f"ANALYZER ERROR: {exc}", file=sys.stderr)
        return 1

    ARTIFACTS_DIR.mkdir(exist_ok=True)

    headers = sorted(
        p.relative_to(SOURCE).as_posix()
        for p in (SOURCE / "include" / "json").glob("*.h")
    )
    sources = sorted(
        p.relative_to(SOURCE).as_posix()
        for p in (SOURCE / "src" / "lib_json").glob("*.cpp")
    )
    tests = sorted(
        p.relative_to(SOURCE).as_posix()
        for p in (SOURCE / "test").rglob("*")
        if p.is_file() and p.suffix in {".cpp", ".h", ".py"}
    )

    if not headers or not sources:
        print(
            f"ANALYZER ERROR: Incomplete JsonCpp checkout in {SOURCE} "
            f"(headers={len(headers)}, sources={len(sources)})",
            file=sys.stderr,
        )
        return 1

    symbols = []
    pattern = re.compile(
        r"^\s*(?:class|struct)\s+JSON_API\s+(\w+)|"
        r"^\s*(?:[\w:*&<>]+\s+)+JSON_API\s+(\w+)\s*\(",
        re.MULTILINE,
    )

    for file in sorted((SOURCE / "include" / "json").glob("*.h")):
        content = file.read_text(encoding="utf-8", errors="ignore")
        for match in pattern.finditer(content):
            name = match.group(1) or match.group(2)
            symbols.append({
                "name": name,
                "file": file.relative_to(SOURCE).as_posix(),
            })

    report = {
        "project": "JsonCpp",
        "repository": info["repository"],
        "source_path": "vendor/jsoncpp",
        "base_commit": info["base_commit"],
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "working_tree": run_git_source("status", "--short") or "clean",
        "public_headers": headers,
        "implementation_sources": sources,
        "test_code_files": tests,
        "public_api_symbols": symbols,
        "counts": {
            "headers": len(headers),
            "sources": len(sources),
            "test_code_files": len(tests),
            "api_symbols": len(symbols),
        },
    }

    (ARTIFACTS_DIR / "repo_report.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )

    lines = [
        "# Forge5 Repository Analysis",
        "",
        f"- Repository: {report['project']} (`{report['repository']}`)",
        f"- Source checkout: `{report['source_path']}`",
        f"- Base commit: `{report['base_commit']}`",
        f"- Public headers: {len(headers)}",
        f"- Implementation sources: {len(sources)}",
        f"- Test code files: {len(tests)}",
        f"- Detected API symbols: {len(symbols)}",
        "",
        "## Public API",
    ]
    lines += [f"- `{s['name']}` — `{s['file']}`" for s in symbols]
    lines += ["", "## Existing test code"] + [f"- `{t}`" for t in tests]

    (ARTIFACTS_DIR / "repo_report.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )
    print("Forge5 analysis complete!")
    print(json.dumps(report["counts"], indent=2))
    print("Evidence: artifacts/repo_report.json")
    print("Report: artifacts/repo_report.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
