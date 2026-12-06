from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent
REPO = ROOT / "repo"
COMMIT = "93acc7b155048f1a66c43235cc205519f1e7a6ea"
URL = "https://github.com/open-source-parsers/jsoncpp.git"

if not REPO.exists():
    subprocess.run(["git", "clone", URL, str(REPO)], check=True)

if not (REPO / ".git").exists():
    raise SystemExit("repo folder exists but is not a Git checkout")

current = subprocess.check_output(
    ["git", "rev-parse", "HEAD"], cwd=REPO, text=True
).strip()

if current != COMMIT:
    status = subprocess.check_output(
        ["git", "status", "--porcelain"], cwd=REPO, text=True
    )
    if status.strip():
        raise SystemExit(
            "Existing JsonCpp checkout has local changes. "
            "Preserve it and create a separate clean checkout."
        )
    subprocess.run(
        ["git", "checkout", "--detach", COMMIT],
        cwd=REPO, check=True
    )

print("JsonCpp checkout ready:", COMMIT)
