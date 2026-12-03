# Move an existing HitchLaunch app to CI/CD

Keep the app's selected providers, persistent data and state while adding repeatable builds and deployment from its repository. The [HitchLaunch adoption skill](../skills/hitchlaunch/SKILL.md) is the maintained instruction set for a coding agent; this guide covers the migration-specific decisions.

Give your agent this request in the app's repository:

> Read https://raw.githubusercontent.com/rezaimany/hitchlaunch/main/skills/hitchlaunch/SKILL.md and migrate this existing HitchLaunch app to CI/CD. Preserve its providers, version pin, state backend, persistent data and existing app services. Prepare a reviewable patch and list the secrets and any one-time state migration needed. Keep automatic deployment gated until those prerequisites are ready. Do not deploy as part of preparing the integration.

## Inspect what already exists

Read the non-secret project configuration, Compose files, Dockerfiles and current workflows. Identify the app's images, start command, ports, health route, runtime secret names and volumes. Determine whether resources are already deployed and whether their state is local or in a shared store. Do not print or copy existing credential values into a patch or chat.

Keep the existing valid `.hitchlaunch/version` unless an upgrade is requested or a concrete compatibility issue requires one. Read the workflow template and provider requirements at that same release tag or full commit. A new project without a pin can resolve the newest stable release, or the upstream default branch's full commit before the first release. Every HitchLaunch action reference and the project pin must agree; never ship `@main` or an unresolved `HITCHLAUNCH_PIN`.

## Put existing state where CI can reach it

If a shared state backend already exists, keep it and its passphrase. For a Git-backed store, the definition is:

```hcl
# .hitchlaunch/state.git.tfbackend
branch = "hitchlaunch-state"
remote = "origin"
```

**Adding that file does not move existing state.** A person with the authoritative local state must configure its existing passphrase privately and push the current resources once, before the first CI deployment. When the backend definition above has already been prepared, use:

```bash
hitchlaunch state push
```

When no backend definition exists yet, let the initializer write it first:

```bash
hitchlaunch state init git
hitchlaunch state push
```

`state init git` refuses to overwrite a backend definition; do not run it again merely because CI is being added, or remove an established backend to bypass the error. The Git store needs OpenTofu encryption. Keep the passphrase that encrypts existing state; do not invent a replacement for it. A previously unencrypted state needs an explicit encryption migration before it can be kept in a public branch. The agent can prepare the files without installing or running HitchLaunch; these commands belong to the state holder's handoff.

Keep automatic deployment gated while state migration is pending. For example, extend the deploy job's existing `main`/event condition with `vars.HITCHLAUNCH_DEPLOY_READY == 'true'`; the unset repository variable prevents deployment until the person enables it. A production environment is also an option when its required-reviewer settings are actually configured; naming the environment alone does not gate anything. State exactly how the person enables deployment after migration, since a premature CI run can try to create the resources again.

## Prepare the pipeline around the app

Adapt `docs/workflow-template.yml` from the project's pin. Reuse existing image builds and Compose services when appropriate. For the standard single-image pipeline, use a lowercase GHCR repository and `image: ghcr.io/<owner>/<repo>:${IMAGE_TAG:-main}`. Adapt Dockerfile paths, build contexts and CPU architectures. An app with multiple images needs matching build outputs and deployment image references; keep its architecture intact.

Preserve the check/build/deploy job boundaries. Pull requests run configuration and build checks without deployment secrets. On `main`, publish the image, deploy and check the app's actual health route. Pass the project's provider and registry credentials to both deployment and previous-image recovery. Recovery is best effort and does not undo database migrations.

Additional database, bucket and service stacks need explicit provisioning before app deployment: `up` handles its selected compute target and Cloudflare routing, rather than every service stack. Preserve deployed services; if adding new ones, include their reviewed provisioning path in the handoff.

Remove duplicate deployment triggers while keeping unrelated CI. Commit non-secret provider configuration and trusted SSH host keys. Local state and runtime environment files stay ignored. For a VM, include the SSH private-key secret as well as cloud credentials, and arrange host-key trust before CI connects.

## Restore credentials and app runtime files

The skill lists provider credential sources and the exact handoff format. GitHub's entry page is `https://github.com/<owner>/<repo>/settings/secrets/actions/new`. Secret values belong in that page or the person's local secret store, never in chat, configuration files or workflow YAML.

A workflow using individual provider secrets does not automatically recreate an app's ignored runtime `env_file`. Add a deploy-job restore step for every such file, using a GitHub secret containing its contents. [Runtime secrets in CI](getting-started.md#restore-app-secrets-in-ci) has the example. If the app uses `HITCHLAUNCH_BUNDLE`, preserve its restore behavior or explicitly migrate all of its files and values.

## Verify and finish the handoff

Run the available app/configuration checks. If opening a pull request is authorized, inspect its config/build checks and fix reported errors. List pending checks honestly when credentials, pushed refs or infrastructure are unavailable.

Report the pin, preserved providers and state store, files changed, secret names and outstanding prerequisites. State migration, new service provisioning, trusted host keys and deployment readiness must be complete before automatic deployment is enabled. Follow existing authorization for merges, secret uploads and workflow runs; preparing this migration does not itself authorize deployment.

After an authorized deployment, read the run's summary and verification result before reporting the URL as working. For capacity errors, explain the failure and propose a later retry or an already-configured fallback. Avoid repeated automatic retries or new billed resources.

For a terminal-led migration, see [CI setup](ci.md). For production-environment approval and secret placement, see [Hardening](ci.md#hardening).
