---
name: hitchlaunch
description: Prepare an application repository for deployment with HitchLaunch, or move an existing HitchLaunch app to CI/CD. Inspect the app, preserve its architecture, configure selected providers and connections, and prepare deployment files with a credential handoff. Use for app adoption, not for developing HitchLaunch itself.
---

# Adopt HitchLaunch for an application

Prepare reviewable changes so the app can build and deploy from its own repository. Support both a new adoption and an existing `.hitchlaunch/` project. The person may have only a browser: the default preparation path writes files and uses GitHub Actions to run HitchLaunch later.

Apply these instructions when asked to adopt HitchLaunch or change its deployment integration. For other app work, follow the project's existing instructions.

## Scope and execution

- **Do not install or run HitchLaunch, OpenTofu or Terraform for this preparation task.** Reading source, provider examples and templates is fine. Run the app's existing local checks when available. Use a separately authorized workflow if the person also requests a live deployment.
- Keep existing app code, Dockerfiles, Compose services, targets, regions and state settings unless adoption requires a specific change. Preserve unrelated agent instructions and workflows.
- Keep actual credential values out of repository changes, logs and chat. Describe secret names and where the person enters them. Existing local credential files need not be opened to prepare the patch.
- Prepare independent app changes while resolving missing requirements. Ask about provider accounts, persistent data or domains when the answer affects deployment. Suggest suitable options when none is chosen, then obtain the person's choice before binding the deployment to a provider. Do not assume a free plan or no-card signup is still available.
- Preparing a patch does not authorize merging, starting workflows, applying infrastructure or retrying a deployment. Follow the person's existing authorization for those actions.

## Inspect the app and resolve the source version

Read the app's instructions, build/start commands, health route, Dockerfile, Compose files, CI and non-secret `.hitchlaunch/` configuration. Identify images, CPU architectures, runtime secret names, persistent volumes and dependencies. For an existing project, check its state backend and existing deployment automation.

Use the person's requested HitchLaunch pin, or preserve the existing valid project pin. For a new project without one, resolve the latest published stable release, or the full 40-character upstream default-branch commit if no release exists. A `git ls-remote` or GitHub API read can resolve refs without installing HitchLaunch. Do not select a version by lexical tag order. Do not silently upgrade an existing project.

Read the workflow template, selected provider metadata, stack examples and engine requirements from that **same pin**. In a supplied HitchLaunch checkout those files are under `docs/`, `providers/` and `bin/`; remotely use `https://raw.githubusercontent.com/rezaimany/hitchlaunch/<pin>/<path>`. Keep the action reference and `.hitchlaunch/version` on the same validated release tag or full commit. Never ship `@main` or an unresolved version placeholder.

## Prepare the app and selected building blocks

Reuse the existing build and runtime layout. Add a Dockerfile only when needed, using the actual production start command and port. Review target-specific Compose limitations before adapting a multi-service app. Do not collapse services or replace existing published images merely to fit the single-image example.

For a new single-image GitHub deployment, the standard image is `ghcr.io/<owner>/<repo>:${IMAGE_TAG:-main}`, with lowercase owner/repository. The combined pipeline builds a Dockerfile at its configured context, publishes a commit-tagged image and passes `IMAGE_TAG` to deployment. Adapt the context, Dockerfile path, image and architectures to the app. Multi-image projects need corresponding build outputs and image selection for each app.

Prepare these files as needed:

| File | Purpose |
| --- | --- |
| `Dockerfile`, Compose file(s) | Reuse or adapt the app's build and runtime configuration |
| `.hitchlaunch/version` | Validated release tag or full commit |
| `.hitchlaunch/apps.tfvars` | Apps, Compose paths, selected targets, runtime `env_file` references and `needs` connections |
| `.hitchlaunch/<provider>/terraform.tfvars` | Non-secret account/resource settings, adapted from the provider's example |
| `.hitchlaunch/state.<backend>.tfbackend` | Preserve existing shared state, or define a new compatible store |
| `.hitchlaunch/.gitignore` | Exclude state, `.terraform/`, `.env`, `*.env`, saved plans, inventory and local backups; keep non-secret config and trusted host keys available to CI |
| `.github/workflows/deploy.yml` | The combined pipeline, adapted from the pinned template |

`targets` is an ordered fallback list for apps without an explicit `host`. Apps pinned to different hosts require those hosts to exist; listing several targets does not provision all of them. Add database, bucket and service stacks only when needed. Declare matching `needs`, `database` or `bucket` references and configure the app to consume the supplied variables. On a VM, a Compose service uses `env_file: .env` to receive HitchLaunch's generated environment. Configure any required Docker network, mesh or HTTPS route too.

**Additional service stacks need a provisioning path.** `up` provisions its selected compute target and configured Cloudflare routing; it does not apply every database or bucket stack. Identify how added service resources will be planned and applied before app deployment. Prepare a separately reviewed provisioning workflow or document a person-run `plan`/`apply` path. Do not leave the pipeline silently assuming a service already exists.

## Preserve state and existing deployments

Keep an existing shared backend and its passphrase. A new Git-backed store uses OpenTofu encryption and this configuration:

```hcl
# .hitchlaunch/state.git.tfbackend
branch = "hitchlaunch-state"
remote = "origin"
```

For resources already deployed from local state, **writing this file alone does not migrate them**. The state holder must configure the store's passphrase and push the existing state. If no backend definition exists, document `hitchlaunch state init git` followed by `hitchlaunch state push`. If the patch already supplies `state.git.tfbackend`, initialization refuses to overwrite it: keep that definition, configure `HITCHLAUNCH_STATE_PASSPHRASE` privately, and use `hitchlaunch state push` directly. Preserve the existing phrase where applicable; do not run these commands during file preparation or remove an established backend to bypass an error. Existing shared state needs no migration merely because CI is added. Unencrypted state needs an explicit encryption migration before it can go into a public Git branch.

Preserve persistent data and volume placement. Do not move the app, recreate resources or remove the old deployment as a side effect of adoption. When state migration, service provisioning or trusted SSH keys are incomplete, report those prerequisites and **keep automatic deployment gated until they are ready**. The [CI migration guide](https://github.com/rezaimany/hitchlaunch/blob/main/docs/adopt-in-ci.md) covers that handoff.

An explicit deploy-job readiness condition such as `vars.HITCHLAUNCH_DEPLOY_READY == 'true'`, combined with the template's existing `main`/event restrictions, stays closed while the repository variable is unset. A named production environment alone is not an approval gate: it only gates deployment after its required-reviewer settings are actually configured. Describe exactly how the person enables the chosen gate after the prerequisites are complete.

## Adapt the CI/CD template

Use `docs/workflow-template.yml` from the selected pin. The template below is embedded when `hitchlaunch agent` generates project instructions; when reading the skill directly, fetch it from the pinned source.

<!-- workflow-template -->

Preserve the separation of config checks, image build and deployment. Pull requests check and build; deployment runs on `main`. Keep `permissions: {}` at workflow level and only the permissions each job needs. Never use `pull_request_target` or expose deployment secrets to pull-request jobs. Adapt permissions to the state backend and registry rather than adding `write-all`.

Replace the pin, build settings and both deploy/recovery environment blocks. Pass every credential required by the selected providers, state backend, private registries and configured operations; remove unrelated example credentials. Read `provider.yaml` (`secrets`) and engine requirements for the complete list. This table is a starting point:

| Need | Secret or configuration |
| --- | --- |
| Encrypted shared state | `HITCHLAUNCH_STATE_PASSPHRASE`: existing phrase for existing state; new random phrase for a new store |
| Northflank | `NORTHFLANK_API_TOKEN` |
| Cloudflare routing | `CLOUDFLARE_API_TOKEN` with the required zone/account permissions |
| OCI | `HITCHLAUNCH_OCI_CONFIG`, `HITCHLAUNCH_OCI_KEY`, plus `HITCHLAUNCH_SSH_PRIVATE_KEY` and trusted host keys for VM deployment |
| Other VM targets | Account credentials or documented OIDC setup, plus an SSH deployment key and trusted host keys |
| Cloud Run | Prefer documented CI sign-in; a copied `CLOUD_RUN_ACCESS_TOKEN` expires and is not durable unattended authentication |
| Scaleway | `SCW_SECRET_KEY` and the account/project settings its stack requires |
| Neon / B2 / Axiom | `NEON_API_KEY` / `B2_APPLICATION_KEY_ID` and `B2_APPLICATION_KEY` / `TF_VAR_api_token` |
| Private image | The read-only token named by `registries.<registry>.password_env` |
| VM backups / notifications | `HITCHLAUNCH_BACKUP_PASSPHRASE` / `HITCHLAUNCH_NOTIFY` when configured |

**App runtime files need a restore step.** Individual provider secrets do not recreate an app's ignored `env_file`. Store its contents as a GitHub secret, for example `APP_API_ENV`, and add this step in the deploy job after checkout and before `up`:

```yaml
- name: Restore app runtime secrets
  shell: bash
  env:
    APP_API_ENV: ${{ secrets.APP_API_ENV }}
  run: |
    umask 077
    printf '%s\n' "$APP_API_ENV" > .hitchlaunch/api.env
```

Match the path to the actual `env_file` and handle every referenced app file. Deployment and recovery in that job can then read it. Do not restore these files in pull-request jobs. Preserve an existing credential bundle's restore behavior or migrate every required file/value explicitly.

Set `HITCHLAUNCH_VERIFY_PATH` to the actual app health route when available, in both deploy and recovery. Previous-image recovery is best effort: an earlier image may not exist, and image recovery does not undo data migrations. Keep the failed run visible.

Prevent duplicate deployment triggers while preserving unrelated CI. Prepare a local patch or authorized pull request; leave merging, secret uploads and workflow runs within the person's requested scope. Explain remaining production-environment secret/reviewer settings without claiming they are configured.

## Verify and hand off

Validate the app with available local tools and inspect the generated workflow and references. If a pull request is authorized and available, read its secret-free config/build checks and fix file errors. Mark checks pending when credentials, network access, a pushed ref or human setup are required.

Return:

- The selected providers and how the app's blocks connect.
- Files changed, checks run, the HitchLaunch pin and compatibility limits.
- Exact secret names, what each contains and where to obtain it. The entry page is `https://github.com/<owner>/<repo>/settings/secrets/actions/new`; values go into GitHub or the person's local secret store, never into chat.
- Remaining state migration, provisioning, host-key trust and deployment-gate actions in order.

Only report a live URL as verified after an authorized run succeeds. For capacity errors, preserve the current deployment and explain the reported error; propose another configured target or a later retry. Do not loop retries, add a new provider or opt into billed resources without authorization.
