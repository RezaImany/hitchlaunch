#!/usr/bin/env python3
"""Validate stable SemVer headings and extract the newest changelog entry."""
import argparse
from datetime import date
from pathlib import Path
import re
import subprocess

VERSION = r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)"
RELEASE = re.compile(rf"## \[({VERSION})\] - ([0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}})")
TAG = re.compile(rf"v({VERSION})")


def semver(version):
    return tuple(map(int, version.split(".")))


def releases(changelog):
    headings = list(re.finditer(r"^## .+$", changelog, re.MULTILINE))
    if not headings or headings[0][0] != "## [Unreleased]":
        raise ValueError("the first level-two heading must be ## [Unreleased]")
    entries = []
    for index, heading in enumerate(headings[1:], start=1):
        match = RELEASE.fullmatch(heading[0])
        if not match:
            raise ValueError(f"invalid release heading: {heading[0]}")
        version, published = match.groups()
        date.fromisoformat(published)
        if entries and semver(version) >= semver(entries[-1][0]):
            raise ValueError(f"release {version} is out of order or duplicated")
        end = headings[index + 1].start() if index + 1 < len(headings) else len(changelog)
        notes = changelog[heading.end():end].strip()
        if not notes:
            raise ValueError(f"release {version} needs changelog notes")
        entries.append((version, notes))
    return entries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare", type=Path, help="write notes and print the candidate tag")
    args = parser.parse_args()
    try:
        entries = releases(Path("CHANGELOG.md").read_text(encoding="utf-8"))
        if args.prepare is None or not entries:
            return
        version, notes = entries[0]
        tags = subprocess.check_output(["git", "tag", "--list"], text=True).splitlines()
        if any(semver(match[1]) > semver(version) for tag in tags if (match := TAG.fullmatch(tag))):
            raise ValueError(f"release {version} is older than an existing tag")
        args.prepare.write_text(notes + "\n", encoding="utf-8")
        print(f"v{version}")
    except ValueError as error:
        parser.exit(1, f"CHANGELOG.md: {error}\n")


if __name__ == "__main__":
    main()
