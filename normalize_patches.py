from pathlib import Path

root = Path("tasks")
for i in range(1, 6):
    path = root / f"task_{i:02d}" / "solution" / "solution.patch"
    raw = path.read_bytes()

    # Normalize Windows and old-Mac line endings to LF.
    text = raw.decode("utf-8-sig")
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Remove trailing spaces only from added source lines.
    # Preserve diff headers, context lines, and removed lines.
    fixed = []
    for line in text.splitlines():
        if line.startswith("+") and not line.startswith("+++"):
            line = line.rstrip(" \t")
        fixed.append(line)

    path.write_text("\n".join(fixed) + "\n", encoding="utf-8", newline="\n")
    print(f"Normalized: {path}")
