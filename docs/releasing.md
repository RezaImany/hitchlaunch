# Releasing HitchLaunch

Releases use stable [Semantic Versioning](https://semver.org/). During initial development, use a minor bump to signal a breaking change. From 1.0, bump the major version for breaking changes, the minor version for compatible features, or the patch version for compatible fixes.

1. Move the entries you want to ship from `## [Unreleased]` in [CHANGELOG.md](../CHANGELOG.md) to a heading such as `## [0.1.0] - 2026-12-02`. Leave one `## [Unreleased]` heading at the top. Describe user action under `### Upgrading` when needed.
2. Open a release PR. CI validates the heading, date, version order and release notes alongside the normal checks.
3. Merge to `main`. The [release workflow](../.github/workflows/release.yml) requires passing
   results from the seven offline CI checks and the Render lifecycle for that commit. Approve the post-merge run in the `live`
   environment. During the manual rollout, dispatch the `verify` lifecycle on that commit while
   it is the tip of `main`, then rerun the failed release jobs. The release links the passing run.
   [Live-test guide](live-tests.md)
4. The release workflow builds the AMD64 and ARM64 runner, scans both platform digests and
   generates CycloneDX SBOMs. On public repositories, it also verifies the build provenance for
   the index digest and commit. The workflow then publishes the scanned digest under the version
   tags, pushes an annotated Git tag and creates the GitHub release. Review scan findings and SBOMs
   in the release run artifacts.

Use an exact runner image tag for reproducible deploys. Each release also updates its minor image alias, such as `0.1`. Releases from 1.0 also update their major image alias. The runner image is published as `ghcr.io/<repository-owner>/hitchlaunch`.

If publishing fails, re-run the failed jobs from the release commit in GitHub Actions. The workflow checks any existing tag against that commit and uses the checked-out changelog for the notes. Re-run an unfinished release before merging another version.

Public repositories publish a GitHub provenance attestation for the runner. A private repository with GitHub Enterprise Cloud can enable the same step by setting the Actions variable `ENABLE_ARTIFACT_ATTESTATIONS` to `true`.

## Routine maintenance

Pull requests and pushes limited to documentation or license files run maintenance, catalog,
and documentation checks. The Terraform, OpenTofu, macOS, Action, and runner image jobs
are skipped. An unpublished release listed in the changelog and manual CI runs get the full checks.

Dependabot opens weekly pull requests for GitHub Actions and Docker base images and checks
Terraform provider constraints monthly. Updates to the same Docker base image are grouped across
the runner and Render fixture, with one open Docker version-update PR at a time. Docker-only
Dependabot PRs run maintenance checks and build the affected images locally. Provider version
updates run the affected provider suites and validate changed Terraform modules that lack a suite.
GitHub's seven required check names report results, with unrelated jobs marked as skipped.

The maintenance workflow validates the changelog, lints
workflow files, scans Git history with Gitleaks, and lists provider entries whose verification
dates are at least 90 days old. The runner rescan uses the digest recorded in the latest release
and reports results for both architectures. [Maintenance workflow](../.github/workflows/maintenance.yml) ·
[Runner rescan](../.github/workflows/runner-rescan.yml)

The security pilots are scoped to the files they scan. Dependency Review runs on workflow and
Terraform dependency changes, CodeQL scans workflow changes, and Trivy scans Terraform and
OpenTofu changes. The initial repository
dependency graph listed Actions pins. Review Docker and Terraform coverage in actual PR diffs and
keep the targeted Dependabot checks while the pilot runs. The initial Terraform scan reported 17
findings with fixture paths included in the scan. Review findings by path and rule ID before making
either pilot blocking. Record the reason and review date for any exception. Have a maintainer review live and
release workflow edits, including action pins and job token permissions.
[Dependency Review](../.github/workflows/security-pilots.yml) · [CodeQL](../.github/workflows/workflow-analysis.yml) ·
[IaC analysis](../.github/workflows/infrastructure-analysis.yml)
