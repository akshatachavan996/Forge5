import json
import re
import subprocess
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path("repo")
OUT = Path("artifacts")
OUT.mkdir(exist_ok=True)

def git(*args):
    return subprocess.check_output(
        ["git", "-C", str(ROOT), *args], text=True
    ).strip()

headers = sorted(str(p.relative_to(ROOT)) for p in (ROOT / "include/json").glob("*.h"))
sources = sorted(str(p.relative_to(ROOT)) for p in (ROOT / "src/lib_json").glob("*.cpp"))
tests = sorted(
    str(p.relative_to(ROOT))
    for p in (ROOT / "test").rglob("*")
    if p.is_file() and p.suffix in {".cpp", ".h", ".py"}
)

symbols = []
pattern = re.compile(
    r"^\s*(?:class|struct)\s+JSON_API\s+(\w+)|"
    r"^\s*(?:[\w:*&<>]+\s+)+JSON_API\s+(\w+)\s*\(",
    re.MULTILINE
)

for file in (ROOT / "include/json").glob("*.h"):
    content = file.read_text(encoding="utf-8", errors="ignore")
    for match in pattern.finditer(content):
        name = match.group(1) or match.group(2)
        symbols.append({"name": name, "file": str(file.relative_to(ROOT))})

report = {
    "project": "JsonCpp",
    "base_commit": git("rev-parse", "HEAD"),
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "working_tree": git("status", "--short"),
    "public_headers": headers,
    "implementation_sources": sources,
    "test_code_files": tests,
    "public_api_symbols": symbols,
    "counts": {
        "headers": len(headers),
        "sources": len(sources),
        "test_code_files": len(tests),
        "api_symbols": len(symbols)
    }
}

(OUT / "repo_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

lines = [
    "# Forge5 Repository Analysis",
    "",
    f"- Repository: {report['project']}",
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

(OUT / "repo_report.md").write_text("\n".join(lines), encoding="utf-8")
print("Forge5 analysis complete!")
print(json.dumps(report["counts"], indent=2))
print("Evidence: artifacts/repo_report.json")
print("Report: artifacts/repo_report.md")
