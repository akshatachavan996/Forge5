import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PYTHON = sys.executable

COMMANDS = {
    "setup": [[PYTHON, "setup_repo.py"]],
    "inspect": [
        [PYTHON, "analyzer.py"],
        [PYTHON, "feature_discovery.py"],
        [PYTHON, "novelty_checker.py"]
    ],
    "package": [
        [PYTHON, "package_tasks.py"]
    ]
}

def main():
    if len(sys.argv) != 2 or sys.argv[1] not in COMMANDS:
        print("Usage: python forge5.py [inspect|package]")
        raise SystemExit(2)

    for command in COMMANDS[sys.argv[1]]:
        print("\n>>>", " ".join(command), flush=True)
        subprocess.run(command, cwd=ROOT, check=True)

    print("\nForge5 command completed.")

if __name__ == "__main__":
    main()
