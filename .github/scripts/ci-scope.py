#!/usr/bin/env python3
"""Select CI checks from the files in a Dependabot pull request."""

import argparse
import os
from pathlib import PurePosixPath
import re
import subprocess


RUNNER_DOCKERFILE = "Dockerfile"
FIXTURE_DOCKERFILE = "tests/fixtures/live-render/Dockerfile"
PROVIDER_VERSIONS = re.compile(r"providers/[a-z0-9-]+/(?:stack|modules/[a-z0-9-]+)/versions[.]tf")


def classify(paths):
    if paths and paths <= {RUNNER_DOCKERFILE, FIXTURE_DOCKERFILE}:
        return {
            "profile": "docker",
            "runner": str(RUNNER_DOCKERFILE in paths).lower(),
            "fixture": str(FIXTURE_DOCKERFILE in paths).lower(),
        }
    if paths and all(PROVIDER_VERSIONS.fullmatch(path) for path in paths):
        return {
            "profile": "terraform",
            "provider-dirs": " ".join(sorted({str(PurePosixPath(path).parent) for path in paths})),
        }
    return {"profile": "all"}


def select_suites(engine, provider_dirs, full_suites):
    provider_roots = {PurePosixPath(*PurePosixPath(path).parts[:2]) for path in provider_dirs.split()}
    if engine == "terraform":
        return sorted(map(str, provider_roots))
    return [
        suite for suite in full_suites.split()
        if any(PurePosixPath(suite).is_relative_to(root) for root in provider_roots)
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    scope = commands.add_parser("classify")
    scope.add_argument("base")
    scope.add_argument("head")
    suites = commands.add_parser("suites")
    suites.add_argument("engine", choices=("terraform", "tofu"))
    suites.add_argument("provider_dirs")
    suites.add_argument("full_suites")
    args = parser.parse_args()
    if args.command == "suites":
        print(" ".join(select_suites(args.engine, args.provider_dirs, args.full_suites)))
        return
    changed = subprocess.check_output(["git", "diff", "--name-only", "--no-renames", "-z",
                                       f"{args.base}...{args.head}", "--"])
    outputs = classify(set(os.fsdecode(changed).split("\0")) - {""})
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
        for key, value in outputs.items():
            print(f"{key}={value}", file=output)


if __name__ == "__main__":
    main()
