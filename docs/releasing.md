# Releasing HitchLaunch

Releases use stable [Semantic Versioning](https://semver.org/). During initial development, use a minor bump to signal a breaking change. From 1.0, bump the major version for breaking changes, the minor version for compatible features, or the patch version for compatible fixes.

1. Move the entries you want to ship from `## [Unreleased]` in [CHANGELOG.md](../CHANGELOG.md) to a heading such as `## [0.1.0] - 2026-12-02`. Leave one `## [Unreleased]` heading at the top. Describe user action under `### Upgrading` when needed.
2. Open a release PR. CI validates the heading, date, version order and release notes alongside the normal checks.
3. Merge to `main`. The [release workflow](../.github/workflows/release.yml) runs CI for that commit, publishes the AMD64 and ARM64 runner, pushes an annotated tag such as `v0.1.0`, and creates the GitHub release from the changelog entry.

Use an exact runner image tag for reproducible deploys. Each release also updates its minor image alias, such as `0.1`. Releases from 1.0 also update their major image alias. The runner image is published as `ghcr.io/<repository-owner>/hitchlaunch`.

If publishing fails, re-run the failed jobs from the release commit in GitHub Actions. The workflow checks any existing tag against that commit and uses the checked-out changelog for the notes. Re-run an unfinished release before merging another version.

Public repositories publish a GitHub provenance attestation for the runner. A private repository with GitHub Enterprise Cloud can enable the same step by setting the Actions variable `ENABLE_ARTIFACT_ATTESTATIONS` to `true`.

## Routine maintenance

Dependabot opens weekly pull requests for GitHub Actions and Docker base images, and checks Terraform provider constraints monthly. Review the changes and CI results before merging. The [maintenance workflow](../.github/workflows/maintenance.yml) validates the changelog, lints GitHub Actions workflows, and scans Git history for secrets on CI runs and weekly.
