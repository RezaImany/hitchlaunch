# Contributing

Thanks for helping. Issues and pull requests are both welcome; for anything bigger than a
fix, open an issue first so we can agree on the approach.

## Run the tests

Everything runs offline: providers are mocked, state comes from fixtures, and the deploy
tests use a fake `ssh` and `docker`. No cloud account needed.

```bash
bin/hitchlaunch test        # every test suite, plus tests/cli.sh
bin/hitchlaunch fmt         # format HCL (CI runs: bin/hitchlaunch fmt -check)
git ls-files -z '*.sh' | xargs -0 shellcheck bin/hitchlaunch
```

`bin/hitchlaunch test providers/cloudflare deploy` runs only the suites under those folders
(`tests` is the CLI suite).

You need Terraform ≥ 1.7 or OpenTofu ≥ 1.8 (for `mock_provider`), `jq` and `bash`. The OCI
compute and Azure suites currently pass on Terraform only: they use mock features OpenTofu
handles differently. Porting them is a welcome contribution.

CI runs the configured Terraform and OpenTofu suites, checks HCL and shell formatting,
regenerates the provider catalog, and smoke-tests the Action and runner image. It also
lints workflows, scans for secrets, and validates the changelog.

## Add or implement a provider

Follow [docs/adding-a-provider.md](docs/adding-a-provider.md). In short:

1. Copy `providers/_template` to `providers/<name>/` and fill in `provider.yaml`. Every
   free-tier claim needs a source and a `last_verified` date.
2. For an implementation: small modules, a `stack/` with a `terraform.tfvars.example`,
   free-tier limits enforced with preconditions, and offline tests with `mock_provider`.
3. Run `bin/hitchlaunch catalog` and commit the README change with your PR.

## Pull requests

- Keep each PR to one change, and say how you tested it. If you applied it against a real
  account, mention the provider and the date.
- Defaults must stay inside the free tier. Anything billable needs an explicit
  `acknowledge_*` opt-in.
- Sign off every commit (`git commit -s`): that is the [Developer Certificate of Origin](https://developercertificate.org/),
  and says you wrote the change or have the right to submit it under Apache-2.0.
- Only copy code from compatibly licensed sources (MIT, Apache-2.0, BSD), keep their notice and add the source to
  [NOTICE](NOTICE). An MPL-2.0 file keeps its header and its licence and is listed there too. Never copy GPL or
  unlicensed code. HitchLaunch is Apache-2.0.
- Out of scope for now: LLM APIs and inference platforms, app-level SaaS such as auth or
  email, anything that automates account creation or dodges a provider's terms, and licence keys, a "pro" flag or an
  `ee/` folder.
- Add a line for your change under `## [Unreleased]` in `CHANGELOG.md`.

## Releases

See the [release checklist and maintenance schedule](docs/releasing.md).
