#!/usr/bin/env python3
"""Decide whether a push to main needs the Render lifecycle."""

import os
from pathlib import Path
import subprocess

from release import releases


RENDER_PATHS = ("bin/", "catalog/", "deploy/", "hybrid/", "shared/", "providers/render/",
                "tests/fixtures/live-render/", ".github/workflows/live", ".github/scripts/live-")
CI_FILES = {".github/workflows/ci.yml", ".github/workflows/release.yml", "action.yml"}


def latest_version(changelog):
    entries = releases(changelog)
    return entries[0][0] if entries else None


def needs_render(before, after):
    if not before.strip("0") or subprocess.run(
        ["git", "cat-file", "-e", before + "^{commit}"], stderr=subprocess.DEVNULL
    ).returncode:
        # A first push or an unreachable base cannot establish a docs-only change.
        return True
    paths = subprocess.check_output(["git", "diff", "--no-renames", "--name-only", "-z", before, after]).decode()
    for path in paths.rstrip("\0").split("\0"):
        if path in CI_FILES or (path.startswith(RENDER_PATHS) and not path.endswith(".md")):
            return True
        if path == "CHANGELOG.md":
            version = latest_version(Path(path).read_text(encoding="utf-8"))
            if version and subprocess.run(
                ["git", "show-ref", "--verify", "--quiet", f"refs/tags/v{version}"]
            ).returncode:
                return True
    return False


if __name__ == "__main__":
    selected = needs_render(os.environ["PUSH_BEFORE"], os.environ["GITHUB_SHA"])
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
        output.write(f"render={str(selected).lower()}\n")
