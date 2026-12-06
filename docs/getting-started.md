# Getting started: assemble, deploy and operate your stack

Start with your app, choose where it can run, connect your accounts, and let CI ship changes from your repository. This guide takes you through that workflow and shows how to add the other building blocks afterward.

The [four-stage overview](../README.md#setup-and-usage-flow) introduces the first deployment. The [example architecture](../README.md#architecture) shows where requests go once the app is online.

HitchLaunch has a terminal setup wizard. The visual editor described in the [roadmap](../README.md#roadmap) is planned; today, you connect additional building blocks in the generated configuration files.

To have a coding agent prepare the integration instead, use the [adoption skill and copyable request](../README.md#adopt-with-your-ai-coding-agent). It prepares the files and credential handoff without a local CLI installation; the rest of this guide teaches the terminal path.

## Deployment lifecycle

Follow the local branch for an image you have already published, or the CI branch to build it in GitHub Actions. A single-container app can skip the optional service steps.

```mermaid
flowchart TD
    prepare["1. Prepare your app, Dockerfile and Compose file"]
    wizard["2. Run setup: choose compute targets and an optional domain"]
    credentials["3. Add account credentials and app secrets; run doctor"]
    blocks["4. Add optional providers with init; connect apps with needs"]
    review["5. Review plans and apply any added service stacks"]
    where{"6. Where will deployments run?"}
    local["Your machine: publish an image, then run up"]
    ci["CI: configure the pipeline, shared state and repository secrets"]
    push["Push code: check, build, publish, deploy and verify"]
    operate["7. Operate: status, logs, journey, monitoring and backups"]
    cleanup["8. When finished: preserve needed data and run down"]

    prepare --> wizard --> credentials --> blocks --> review --> where
    where --> local --> operate
    where --> ci --> push --> operate
    operate -.->|"Next code release in CI"| push
    operate -.->|"Add another building block"| blocks
    operate --> cleanup
```

## 1. Prepare your app

You need Bash, Git, jq, and OpenTofu or Terraform 1.6+. Use OpenTofu for the encrypted Git-backed state store shown below. VM deployments also need SSH and a key pair. Install HitchLaunch using the [installation guide](deploy-a-container.md#1-install-hitchlaunch), then open your app's repository:

```bash
export PATH="$HOME/.local/bin:$PATH"
cd /path/to/your-app
hitchlaunch version
```

### Upgrade a Freelunch project

Stop active Freelunch waits and switch off its deploy workflow before upgrading. Run
`hitchlaunch migrate-from-freelunch --dry-run` from the app repository, then run it again
without `--dry-run`. It moves the project to `.hitchlaunch` and converts the environment
keys. Keep the existing state bucket and keychain entries. OpenTofu reads states encrypted
with the old key-provider name. Future state writes use the HitchLaunch name.

On each VM with `/opt/freelunch/apps`, run `hitchlaunch migrate-from-freelunch --host <host>`
during a maintenance window. This stops the old Compose apps and moves their directory.
Run `hitchlaunch deploy <host>` to restart them. Generate the latest workflows and set the
HitchLaunch secrets, including a new `HITCHLAUNCH_BUNDLE` if you use bundle mode.

Your app needs a Compose file that names an image to run. On a VM, HitchLaunch deploys Compose over SSH; on a container platform it translates the supported settings into services through that provider's API. Check the target's provider guide for Compose limitations. An OCI Arm VM needs an Arm image; a fallback to an x86 platform needs an x86 build too.

If the app needs a Dockerfile, start with:

```bash
hitchlaunch build detect
hitchlaunch build init
```

`detect` reports the stack, port and start command it recognizes. `init` writes a starting Dockerfile if one does not already exist. Review its build and runtime settings. For an unrecognized app, `hitchlaunch build prompt` produces instructions you can give a coding agent.

Already have a published image? Put its name in Compose. Otherwise the [CI pipeline](#6-build-and-deploy-from-github-actions) can build and publish your app before the first deployment. HitchLaunch does not build images on the target VM.

Use `hitchlaunch fit` from the app's directory to compare compute targets. It checks declared memory limits, volumes and, by default, image architectures. Set `HITCHLAUNCH_CHECK_IMAGES=0` to skip registry lookups; an app with no declared memory limit gets an `unknown` memory fit.

## 2. Choose targets with the wizard

```bash
hitchlaunch setup --name myapp
```

The wizard asks **where the app may run**, most preferred first. Choose providers whose accounts you control. An existing deployment is reused; if a target cannot provide capacity or quota, `up` can try the next configured target. Authentication or configuration errors stop it so you can fix them.

Next it asks for a **domain on Cloudflare**, which you can skip. Enter a zone you control, such as `example.com`; review the generated route hostnames and port before deploying. To find and register a free name first, follow [Free domains](free-domains.md). Registration and any provider onboarding still belong to you.

The wizard then reads existing cloud settings where possible, including OCI profiles, SSH public keys, the gcloud project and the Azure subscription. It prompts for remaining account settings and provider tokens, writes the project files, and runs `doctor`. Missing values are listed under **Still to fill in**.

For repeatable choices, supply flags:

```bash
hitchlaunch setup --name myapp --targets oci,northflank --domain example.com
```

That example requires accounts for both targets and Cloudflare. Choose your own target list. You can run `setup` again to change the choices; it keeps values already filled in.

## 3. Connect your accounts and app secrets

The generated directory is the definition of your deployment:

```text
.hitchlaunch/
  apps.tfvars                         apps, targets and connections
  .env                                local provider credentials, ignored by Git
  <provider>/terraform.tfvars          account IDs and resource settings
  <provider>/terraform.tfvars.example  the provider's starting configuration
  version                             pinned HitchLaunch version, when installed
```

Read each selected provider's README for how to obtain credentials and the required permissions. Examples: [OCI signing profiles](../providers/oci/README.md#prerequisites), [Cloudflare API tokens](../providers/cloudflare/README.md#api-token), and [Northflank](../providers/northflank/).

Keep the three kinds of settings separate:

| Kind | Where to put it | Example |
| --- | --- | --- |
| Infrastructure settings | `.hitchlaunch/<provider>/terraform.tfvars` | Region, account ID, resource names, routes |
| Provider credentials | Your shell or `.hitchlaunch/.env` | `CLOUDFLARE_API_TOKEN`, `NORTHFLANK_API_TOKEN` |
| App runtime secrets | `.hitchlaunch/<app>.env`, referenced by the app's `env_file` | An application signing key or external API token |

The wizard can accept provider tokens at hidden prompts. You can leave a prompt empty and add the value to `.hitchlaunch/.env` afterward. Shell variables take precedence over the file. `.env` can also contain [1Password or macOS Keychain references](security.md#where-secrets-live).

For an app named `api`, add `env_file` to its existing entry in `.hitchlaunch/apps.tfvars`:

```hcl
apps = {
  api = {
    compose  = "../compose.yaml"
    env_file = "api.env"
  }
}
```

Use the app name the wizard generated, or rename that entry and update any routes that name it. Paths in `apps.tfvars` are relative to `.hitchlaunch/`.

On a VM, HitchLaunch writes the app's environment beside its deployed Compose file. Add this setting to the relevant Compose service so the container receives those variables:

```yaml
services:
  api:
    image: your-registry/your-app:your-tag
    env_file: .env
```

Create `.hitchlaunch/api.env` with the runtime values the app needs. On a container platform, HitchLaunch sets these values as the service's environment through its API. Provider credentials used to create resources are separate from the runtime credentials an app receives.

If the image is private, configure `registries` in `apps.tfvars` with a username and `password_env`, and keep the named token in `.hitchlaunch/.env`. [Private images](deploy-a-container.md#private-images) shows the full configuration.

Finish by checking the project:

```bash
hitchlaunch doctor
hitchlaunch next
hitchlaunch up --dry-run
```

`doctor` reports missing tools, credentials and settings. `next` suggests the next step for the project's current state. `up --dry-run` shows the target order and which deployed target would be used, without provisioning anything. Once the resources exist, `deploy --dry-run` previews the app deployment. Read each reported problem, fix it, and repeat the check.

Commit the non-secret project configuration, provider lock files and pinned version. The generated `.gitignore` excludes local credentials, app environment files and state. `doctor` checks files intended for Git for values that look like secrets.

## 4. Preview and deploy

For a published image, you can deploy locally first. To have CI build it before the first deployment, continue to [step 6](#6-build-and-deploy-from-github-actions) instead.

```bash
hitchlaunch plan oci       # replace oci with your chosen provider
hitchlaunch up --dry-run
hitchlaunch up
hitchlaunch status
```

`plan` previews a provider's infrastructure changes. `up` selects an eligible target, provisions it as needed, deploys the app and configured Cloudflare routing, and verifies any app addresses it can resolve. `deploy` updates apps on the configured targets without doing the target-selection and provisioning work of `up`.

On an OCI VM, follow [host-key verification](deploy-a-container.md#check-the-host-key). CI refuses an unpinned SSH host key. For another VM, establish its trusted host key before CI uses it.

Open the address printed by `up`. With a Cloudflare route, a VM app can listen only on localhost while `cloudflared` provides the public connection. Without a domain, see [No domain yet](deploy-a-container.md#no-domain-yet); an app listening on localhost is not automatically reachable on the VM's public IP.

To check your app's own health endpoint, replace the example URL and path:

```bash
hitchlaunch verify https://api.example.com --path /health
```

### What a tunnel connects

For a VM with a Cloudflare route, the request path is:

```mermaid
flowchart LR
    browser["HTTPS client"] --> edge["Cloudflare edge: DNS, TLS and optional Access"]
    subgraph host["Your Docker VM"]
        connector["cloudflared connector"]
        api["App on localhost:8080"]
        connector --> api
    end
    edge -->|"Tunnel traffic"| connector
    connector -.->|"Establishes outbound tunnel"| edge
    api -->|"Configured connection"| database["Optional managed database"]
    api -->|"Configured connection"| bucket["Optional object bucket"]
```

The connector runs beside your app and establishes an outbound tunnel to Cloudflare. On Northflank, it runs as a separate service and reaches the app by its private service name. Other platforms may use their own public URL instead. These are different deployment layouts; follow the selected provider's guide.

## 5. Add a database, storage and service connections

Add a provider to an existing project with `init`. It adds that provider's configuration template and keeps the project's other files. For example:

```bash
hitchlaunch init neon backblaze-b2
cp .hitchlaunch/neon/terraform.tfvars.example .hitchlaunch/neon/terraform.tfvars
cp .hitchlaunch/backblaze-b2/terraform.tfvars.example .hitchlaunch/backblaze-b2/terraform.tfvars
```

Review the resource settings. The examples create a Neon database named `main` and a B2 bucket named `results`. Put `NEON_API_KEY`, `B2_APPLICATION_KEY_ID` and `B2_APPLICATION_KEY` in your environment or `.hitchlaunch/.env`, using the [Neon](../providers/neon/) and [Backblaze B2](../providers/backblaze-b2/) credential instructions.

Preview and create the resources:

```bash
hitchlaunch doctor
hitchlaunch plan neon backblaze-b2
hitchlaunch apply neon backblaze-b2
```

`apply` creates infrastructure in provider-layer order. `up` handles the compute target and routing; add and apply service stacks such as databases and buckets explicitly before deploying apps that depend on them.

Connect the blocks by adding `needs` to your existing app entry:

```hcl
apps = {
  api = {
    compose  = "../compose.yaml"
    env_file = "api.env"
    needs    = ["neon-main", "backblaze-b2-results"]
  }
}
```

Node names use `<provider>-<resource-name>`. HitchLaunch checks dependencies and supplies settings for each declared connection:

| Connection | Variables supplied to the app |
| --- | --- |
| `needs = ["neon-main"]` | `NEON_MAIN_URL` |
| `needs = ["backblaze-b2-results"]` | `BACKBLAZE_B2_RESULTS_BUCKET`, `_ENDPOINT`, `_REGION`, `_ACCESS_KEY_ID`, `_SECRET_ACCESS_KEY` with the same prefix |
| `database = "neon-main"` | `DATABASE_URL`, as an alternative for apps expecting that name |
| `bucket = "backblaze-b2-results"` | `S3_BUCKET`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_REGION`, `AWS_ENDPOINT_URL_S3`, as an alternative for standard S3 clients |

Choose the form your app understands. HitchLaunch supplies connection settings; your application's code still needs to use the database or bucket. On a VM, keep `env_file: .env` on the Compose service. Connection secrets are omitted from dry-run output and logs.

```bash
hitchlaunch deploy --dry-run
hitchlaunch deploy
hitchlaunch graph
hitchlaunch journey
```

Neon and B2 are implemented and covered by offline tests; their provider guides state what has run live. Keep that distinction when choosing blocks for a production workload.

The same pattern extends to other apps and services. A `web` app can declare `needs = ["api"]`; give `api` a `port` and configure a reachable Docker network, platform network, mesh or HTTPS route. Messaging, observability and secrets services supply their service-specific environment variables. [App connections](graph.md#edges-needs) · [Networking between apps](graph.md#edge-media-how-a-need-becomes-reachable) · [Services](graph.md#services)

## 6. Build and deploy from GitHub Actions

Run this in your app's Git repository, with an `origin` on GitHub. You need `gh` signed in and permission to configure repository secrets. The Git-backed state example needs OpenTofu so state is encrypted before being pushed.

```bash
hitchlaunch ci init --pipeline --state=git
hitchlaunch state push
```

The helper writes a combined pipeline in `.github/workflows/deploy.yml`, plus a weekly watch workflow. It asks whether to upload available secrets with `gh` or print instructions, and names any values you still need to add. The shared state store lets CI manage the same resources as your machine. `state push` is essential when resources already exist locally.

Keep a safe copy of `HITCHLAUNCH_STATE_PASSPHRASE`: it is needed to read the encrypted state. Add it and the selected providers' credentials to **Settings → Secrets and variables → Actions** when the helper has not set them. File credentials, including OCI profiles and SSH private keys, have dedicated secret names listed by the helper. Never put their values in the workflow.

Update the Compose image to match the pipeline's GHCR repository, using a lowercase owner and repository:

```yaml
image: ghcr.io/owner/repo:${IMAGE_TAG:-main}
```

Review these before the first push:

1. **The build.** The pipeline expects a Dockerfile in the repository root. Review the build context and image architectures; include `linux/arm64` for Oracle Arm targets.
2. **Registry access.** If GHCR keeps the image private, supply the read-only pull credentials from [Private images](deploy-a-container.md#private-images).
3. **Infrastructure and state.** Apply additional database, bucket and service stacks first, then push their state. Confirm that account settings, routes and trusted SSH host keys are in the configuration CI receives.
4. **Secrets.** The generated deploy and recovery steps must pass each provider and runtime secret needed by the project. After adding a block, update repository secrets and review both steps' environment entries. Generators keep existing workflow files, so rerunning the helper does not overwrite your edits.
5. **Existing automation.** Remove or disable duplicate deployment triggers before enabling the combined pipeline. [Migrate an existing setup](adopt-in-ci.md) covers this case.

Run `hitchlaunch check`, review `git diff` and `git status`, then commit the Dockerfile, Compose file, workflows and non-secret `.hitchlaunch/` settings. Push or open a pull request using your normal repository workflow.

| Event | Pipeline behavior |
| --- | --- |
| Pull request | Check configuration and build the image; skip deployment |
| Push to `main` | Publish a commit-tagged image, deploy with `up`, and verify the app's address |
| Failed deployment or verification | Attempt the previous commit's image when available, and keep the run failed so you can investigate |
| Weekly watch | Report changed catalog entries, expiry dates and supported operational checks |

Read the Actions run's summary for the deployment address and any missing settings. For a strict application health check, set `HITCHLAUNCH_VERIFY_PATH` to your app's actual health route in the deploy and recovery steps. A previous image may not exist for an initial deployment, and recovery does not undo database migrations.

### Restore app secrets in CI

The generated combined pipeline passes provider credentials individually. It does not automatically recreate the ignored runtime `env_file` you added in step 3. If the app uses `.hitchlaunch/api.env`, store the entire file's contents in a GitHub Actions secret named `APP_API_ENV`. Add this step to the **deploy job**, after checkout and before the HitchLaunch `up` step:

```yaml
- name: Restore app runtime secrets
  shell: bash
  env:
    APP_API_ENV: ${{ secrets.APP_API_ENV }}
  run: |
    umask 077
    printf '%s\n' "$APP_API_ENV" > .hitchlaunch/api.env
```

Use the exact path from your app's `env_file` setting. The file then exists for both deployment and the previous-image recovery step in that job. Add corresponding steps for other app environment files, and update the GitHub secret when a value changes. Keep runtime secrets in the deploy job, where the pipeline already restricts execution to `main`.

### Other automation choices

- **Separate provisioning and deployment jobs:** `hitchlaunch ci init` writes plan/apply, config-check, deployment and capacity-wait workflows. Image building can be added with `hitchlaunch init --image-workflow`. `hitchlaunch setup --ci` is the wizard shortcut for shared state and these workflows.
- **GitLab and other CI providers:** generate the corresponding pipeline and provide its secrets as described in [CI](ci.md#gitlab-ci).
- **Cloud sign-in without stored account keys:** configure [OIDC for AWS, GCP or Azure](ci.md#keyless-sign-in-to-aws-google-cloud-and-azure).
- **Production approvals:** `hitchlaunch harden --reviewer <github-login>` configures a production environment and CODEOWNERS. Follow the [remaining repository settings](ci.md#hardening), including moving secrets to the environment and requiring code-owner review.
- **Coding-agent assistance:** use the [adoption skill](../skills/hitchlaunch/SKILL.md) directly, or generate project instructions with `hitchlaunch agent codex`, `cursor` or `copilot` when the CLI is installed. The [CI migration guide](adopt-in-ci.md) covers existing resources and state.

## 7. Operate and extend the deployment

Examples below use an app named `api`. Use the key from your own `apps.tfvars`.

| Goal | Start with | Configure or learn more |
| --- | --- | --- |
| See deployed apps and their addresses | `hitchlaunch status` | [Status and VM resources](deploy-a-container.md#day-two-logs-restart-shell-and-the-hosts-numbers) |
| Inspect health and the path to a dependency | `hitchlaunch check --json`, `hitchlaunch journey` | [Graph and health probes](graph.md); a `null` probe means it was not checked |
| Read logs | `hitchlaunch logs api --follow` | VM logs and Northflank's logs API; see [operations](deploy-a-container.md#day-two-logs-restart-shell-and-the-hosts-numbers) |
| Restart or open a container shell on a VM | `hitchlaunch restart api`, `hitchlaunch shell api` | Platform tools handle these operations on managed platforms |
| Run migrations and recurring work on a VM | Add `pre_deploy`, `post_deploy` and `jobs` in `apps.tfvars`; inspect with `hitchlaunch jobs` | [Hooks and scheduled jobs](../deploy/README.md#hooks-and-jobs-vm-hosts) |
| Back up VM data and recover it | Add the app's `backup` settings; run `hitchlaunch backup api` and `hitchlaunch backup list api` | [Backups and restore runbooks](backups.md); configure a bucket, passphrase and data to save first |
| Move VM data or recover onto a new host | `hitchlaunch up --move` or `hitchlaunch up --restore`, for the configured move or recovery | [Moving targets](deploy-a-container.md#deploy-wherever-there-is-room-hitchlaunch-up) · [Recovery](backups.md#runbook-the-vm-is-gone) |
| Share one VM across trusted projects | Join an existing host and set service memory limits; inspect with `hitchlaunch host` | [Shared-host setup](shared-host.md) |
| Watch public uptime | Configure UptimeRobot or StatusCake, then `hitchlaunch monitors sync --dry-run` | [Monitor setup](monitors.md) |
| Watch costs, expiry and changed free tiers | `hitchlaunch watch`; configure `billing.tfvars` and notifications as needed | [Watch checks and limits](watch.md) · [Notifications](ci.md#notifications) |
| Inspect or edit the stack as a graph | `hitchlaunch graph --config --json --out=graph.json`, then `hitchlaunch graph check graph.json` | [Graph edits and applying configuration](graph.md#what-the-project-declares-and-writing-a-drawing-back) |
| Preview a HitchLaunch upgrade | `hitchlaunch upgrade --dry-run` | [Version pins and upgrades](deploy-a-container.md#1-install-hitchlaunch) |

Free-tier checks enforce the limits the implementation knows about. Provider account terms, usage and billed resources still determine the bill. `watch` compares your providers with the newest HitchLaunch release's catalog; it does not independently refresh provider websites or impose a hard spending cap. [Guardrails](architecture.md#free-tier-guardrails)

## 8. Remove a deployment

```bash
hitchlaunch down
```

Review what will be removed. Teardown works in reverse provider-layer order, checks for data without a backup and for other projects sharing a host. Keep the state and required credentials until cleanup finishes; inspect the provider consoles for leftovers. For removing one provider at a time, use `hitchlaunch destroy <provider>` and follow that provider's cleanup notes.

Continue with the [provider catalog](../README.md#provider-checklist), [full deployment walkthrough](deploy-a-container.md), or [documentation index](README.md).
