"""Screen candidate Forge5 features against vendor/jsoncpp for keyword overlap."""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from forge5_common import ARTIFACTS_DIR, SOURCE, verify_pinned_source

TEXT_EXTENSIONS = {
    ".h", ".hpp", ".cpp", ".cc", ".cxx",
    ".md", ".txt", ".cmake", ".py", ".json",
}

EXCLUDED_DIRS = {
    ".git", "build", "cmake-build-debug",
    "cmake-build-release", "node_modules",
}

CANDIDATES = [
    {
        "id": "F001",
        "name": "RFC 6902 JSON Patch",
        "description": (
            "Apply a sequence of standard JSON Patch operations, "
            "including add, remove, replace, move, copy and test."
        ),
        "search_patterns": [
            r"\bJsonPatch\b",
            r"\bJSON\s+Patch\b",
            r"\bPatchOperation\b",
            r"\bapplyPatch\b",
            r"\bpatch operation\b",
        ],
    },
    {
        "id": "F002",
        "name": "RFC 7396 JSON Merge Patch",
        "description": (
            "Apply a merge-patch document to a JSON value, "
            "including recursive object merging and null-based removal."
        ),
        "search_patterns": [
            r"\bMergePatch\b",
            r"\bJSON\s+Merge\s+Patch\b",
            r"\bmergePatch\b",
            r"\bapplyMergePatch\b",
            r"\bmerge.patch\b",
        ],
    },
    {
        "id": "F003",
        "name": "JSON Lines reader and writer",
        "description": (
            "Read and write newline-delimited JSON records, "
            "supporting multiple independent JSON values in one stream."
        ),
        "search_patterns": [
            r"\bJsonLines\b",
            r"\bJSON\s+Lines\b",
            r"\bNDJSON\b",
            r"\bJSONL\b",
            r"\bnewline.delimited\s+JSON\b",
        ],
    },
    {
        "id": "F004",
        "name": "JSON value difference generator",
        "description": (
            "Compare two Json::Value trees and produce a structured "
            "description of added, removed and changed values."
        ),
        "search_patterns": [
            r"\bJsonDiff\b",
            r"\bValueDiff\b",
            r"\bgenerateDiff\b",
            r"\bJSON\s+diff\b",
            r"\bvalue\s+difference\b",
        ],
    },
    {
        "id": "F005",
        "name": "Selective JSON object projection",
        "description": (
            "Create a new JSON value containing only selected object "
            "members, with explicit handling of nested paths and missing keys."
        ),
        "search_patterns": [
            r"\bJsonProjection\b",
            r"\bprojectValue\b",
            r"\bfield\s+projection\b",
            r"\bobject\s+projection\b",
            r"\bselectMembers\b",
        ],
    },
]


def source_files() -> list[Path]:
    files = []
    for path in SOURCE.rglob("*"):
        if not path.is_file():
            continue
        if any(part in EXCLUDED_DIRS for part in path.parts):
            continue
        if path.suffix.lower() in TEXT_EXTENSIONS:
            files.append(path)
    return sorted(files)


def scan_candidate(candidate: dict, files: list[Path]) -> list[dict]:
    compiled = [
        (pattern, re.compile(pattern, re.IGNORECASE))
        for pattern in candidate["search_patterns"]
    ]
    hits = []

    for path in files:
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue

        for line_number, line in enumerate(lines, 1):
            for pattern, regex in compiled:
                if regex.search(line):
                    hits.append({
                        "pattern": pattern,
                        "file": path.relative_to(SOURCE).as_posix(),
                        "line": line_number,
                        "excerpt": line.strip()[:180],
                    })

    return hits


def main() -> int:
    try:
        info = verify_pinned_source()
    except Exception as exc:
        print(f"NOVELTY CHECKER ERROR: {exc}", file=sys.stderr)
        return 1

    ARTIFACTS_DIR.mkdir(exist_ok=True)
    files = source_files()
    if not files:
        print("NOVELTY CHECKER ERROR: 0 files scanned in vendor/jsoncpp", file=sys.stderr)
        return 1

    results = []
    for candidate in CANDIDATES:
        hits = scan_candidate(candidate, files)
        results.append({
            **candidate,
            "status": (
                "possible_overlap_review_required"
                if hits
                else "no_direct_match_manual_review_required"
            ),
            "match_count": len(hits),
            "evidence": hits[:30],
            "manual_review_required": True,
        })

    report = {
        "project": "Forge5",
        "repository": info["repository"],
        "source_path": "vendor/jsoncpp",
        "base_commit": info["base_commit"],
        "working_tree": info["working_tree"],
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "scanned_file_count": len(files),
        "scan_scope": sorted(TEXT_EXTENSIONS),
        "method": "case-insensitive regex screening",
        "limitations": [
            "Text matching cannot prove feature absence.",
            "A match may be documentation or an unrelated use.",
            "Different names may describe equivalent functionality.",
            "Manual source, API and test review is required.",
        ],
        "candidates": results,
    }

    json_path = ARTIFACTS_DIR / "novelty_report.json"
    md_path = ARTIFACTS_DIR / "novelty_report.md"

    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    md = [
        "# Forge5 Novelty Screening Report",
        "",
        f"- Source checkout: `{report['source_path']}`",
        f"- Commit: `{report['base_commit']}`",
        f"- Working tree: {report['working_tree']}",
        f"- Files scanned: {len(files)}",
        "- Method: case-insensitive regex screening",
        "",
        "> This is preliminary screening, not proof of novelty.",
        "",
    ]

    for item in results:
        md.extend([
            f"## {item['id']} — {item['name']}",
            "",
            item["description"],
            "",
            f"- Status: `{item['status']}`",
            f"- Matches: {item['match_count']}",
            "",
        ])
        for hit in item["evidence"]:
            md.append(f"- `{hit['file']}:{hit['line']}` — `{hit['excerpt']}`")
        if not item["evidence"]:
            md.append("- No direct keyword matches found.")
        md.append("")

    md.extend([
        "## Limitations",
        "",
        *[f"- {item}" for item in report["limitations"]],
    ])

    md_path.write_text("\n".join(md) + "\n", encoding="utf-8")

    print("FORGE5 NOVELTY SCREENING COMPLETE")
    print(f"Files scanned: {len(files)}")
    for item in results:
        print(
            f"{item['id']} | {item['name']} | "
            f"{item['status']} | matches={item['match_count']}"
        )

    print("\nJSON: artifacts/novelty_report.json")
    print("REPORT: artifacts/novelty_report.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
