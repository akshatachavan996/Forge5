"""Reference documentation helper for Forge5 (non-destructive)."""

from __future__ import annotations

from forge5_common import PINNED_COMMIT, REPO_NAME


def get_submission_summary() -> dict[str, str]:
    """Return canonical Forge5 metadata without overwriting project files."""
    return {
        "project": "Forge5 — Coding Task Factory",
        "repository": REPO_NAME,
        "source_path": "vendor/jsoncpp",
        "base_commit": PINNED_COMMIT,
    }


def main() -> int:
    info = get_submission_summary()
    print(
        f"{info['project']} ({info['repository']} @ {info['base_commit']} "
        f"in {info['source_path']})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
