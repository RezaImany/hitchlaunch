#!/usr/bin/env python3
"""Select CI checks from the files changed in a pull request or push."""

import argparse
import os
from pathlib import PurePosixPath
import re
import subprocess

from release import releases


RUNNER_DOCKERFILE = "Dockerfile"
FIXTURE_DOCKERFILE = "tests/fixtures/live-render/Dockerfile"
PROVIDER_VERSIONS = re.compile(r"providers/[a-z0-9-]+/(?:stack|modules/[a-z0-9-]+)/versions[.]tf")
DOC_FILES = {"CHANGELOG.md", "CODE_OF_CONDUCT.md", "CONTRIBUTING.md", "LICENSE", "NOTICE",
             "README.md", "SECURITY.md", "STEWARDSHIP.md", "TRADEMARK.md"}


def classify(paths, *, dependency_update=False):
    if paths and all(path in DOC_FILES or (path.startswith("docs/") and path.endswith(".md"))
                     for path in paths):
        return {"profile": "docs"}
    if not dependency_update:
        return {"profile": "all"}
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


def change_scope(base, head, event, dependency_update=False):
    # Compare the PR to its merge base and a push to its previous tip.
    revision = f"{base}...{head}" if event == "pull_request" else f"{base}..{head}"
    diff = ["git", "diff", "--name-only", "--no-renames", "-z", revision, "--"]
    try:
        changed = subprocess.check_output(diff, stderr=subprocess.DEVNULL)
        outputs = classify(set(os.fsdecode(changed).split("\0")) - {""},
                           dependency_update=dependency_update)
        if outputs["profile"] == "docs":
            entries = releases(subprocess.check_output(["git", "show", f"{head}:CHANGELOG.md"], text=True))
            if entries and subprocess.run(
                ["git", "show-ref", "--verify", "--quiet", f"refs/tags/v{entries[0][0]}"]
            ).returncode:
                # Publishing requires a full successful CI run on the release commit.
                return {"profile": "all"}
    except (subprocess.CalledProcessError, ValueError):
        # Missing push history or an invalid changelog cannot establish a safe scope.
        return {"profile": "all"}
    return outputs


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
    scope.add_argument("--event", choices=("pull_request", "push"), default="pull_request")
    scope.add_argument("--dependency-update", choices=("true", "false"), default="false")
    suites = commands.add_parser("suites")
    suites.add_argument("engine", choices=("terraform", "tofu"))
    suites.add_argument("provider_dirs")
    suites.add_argument("full_suites")
    args = parser.parse_args()
    if args.command == "suites":
        print(" ".join(select_suites(args.engine, args.provider_dirs, args.full_suites)))
        return
    outputs = change_scope(args.base, args.head, args.event, args.dependency_update == "true")
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
        for key, value in outputs.items():
            print(f"{key}={value}", file=output)


if __name__ == "__main__":
    main()
