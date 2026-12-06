# Run HitchLaunch from CI

**This is the main way to run HitchLaunch.** Provisioning, CI and deploys run in GitHub Actions;
your machine is only needed once, to run the helper, and can stay off afterwards. Running
`apply` or `deploy` locally still works and is how you try things out, but nothing needs it.

For the complete check → build → publish → deploy pipeline, start with the
[guided CI/CD setup](getting-started.md#6-build-and-deploy-from-github-actions):
`hitchlaunch ci init --pipeline --state=git`. It also covers image naming, migrating existing
state and restoring app runtime secrets. The separate job workflows below are another option.

The short version, on a project with a `.hitchlaunch/` folder in a GitHub repository:

```bash
hitchlaunch ci init       # asks before it creates a state store, sets secrets or starts a run
git add -A && git commit -m "Configure HitchLaunch workflows" && git push
```

`ci init` creates the state store if you pick one (`--state=git` keeps it in a branch of the
repository), writes the workflows, says where to get each token and what it needs to be allowed
to do, and asks whether to set the secrets and variables in the repository with `gh` or print
the commands (`--set-secrets` and `--print-secrets` skip the question). For AWS, Google Cloud
and Azure, [`hitchlaunch ci oidc`](#keyless-sign-in-to-aws-google-cloud-and-azure) replaces stored
keys. Once the workflows are pushed, `hitchlaunch ci init --first-run` runs `doctor` in Actions, to
see that the secrets and tools are right; it only starts when GitHub has the workflows, and only
when you ask (or say yes when asked). The rest of this page is the detail.

Everything in the [walkthrough](deploy-a-container.md) runs on your machine, which is fine
until it has to stay on. Waiting for Oracle's Arm capacity can take days, and a laptop
sleeps when its lid closes: `caffeinate` keeps a Mac awake only while the lid is open, so a
wait left overnight makes a handful of attempts during the Mac's short maintenance wakes.
The same goes for deploying from somewhere else, like a CI job after each new image.

A project runs the same anywhere once three things can travel:

- **Its state**, which lives in `.hitchlaunch/<stack>/terraform.tfstate` and stays out of git.
  A [state store](#1-keep-the-state-in-a-store) keeps a copy that CI and your other
  machines reach, encrypted.
- **Config, which git has**: the tfvars (no secrets in them: `hitchlaunch doctor` refuses a file
  that has one) and `known_hosts` (public keys) are committed, so a checkout is the config.
- **Secrets, which GitHub has**, one each under the name the provider's own tools use
  (`NORTHFLANK_API_TOKEN`, `CLOUDFLARE_API_TOKEN`, `HITCHLAUNCH_STATE_PASSPHRASE`, ...). The
  workflow hands each to the one step that runs HitchLaunch; the files a secret can't be (the OCI
  profile and API key, the SSH key `deploy` signs in with) are secrets holding their text
  (`HITCHLAUNCH_OCI_CONFIG`, `HITCHLAUNCH_OCI_KEY`, `HITCHLAUNCH_SSH_PRIVATE_KEY`), which
  `hitchlaunch ci restore` writes back. `hitchlaunch ci init --bundle` keeps the older way instead:
  [`hitchlaunch ci secrets`](#3-the-secret) puts everything into one secret, `HITCHLAUNCH_BUNDLE`.
- **Your approval**, for the one thing CI does without asking: a wait for capacity. You
  review the plan here and [hand the wait over](#4-wait-for-capacity-in-github-actions);
  CI then applies only what that plan does.

This page sets it up on GitHub Actions. [GitLab](#gitlab-ci), [other CI
systems](#other-ci-systems) and [a machine of your own that stays on](#another-machine-that-stays-on)
come after.

## What you need

- The project in a GitHub repository, with HitchLaunch pinned as in the walkthrough.
- [gh](https://cli.github.com), signed in (`gh auth login`), on the machine you set this
  up from. It sets the secret and starts the workflows.
- OCI signing in with an **API key**. A session token from `oci session authenticate`
  ends hours after you sign in, and CI can't sign in again: `oci setup bootstrap
  --profile-name hitchlaunch` makes a key ([how](../providers/oci/README.md#prerequisites)).

## 1. Keep the state in a store

Pick a store. Each is free, and HitchLaunch talks to it through tofu/terraform's own
backends, so anything one of them supports works too.

| Store | Free | Card | `hitchlaunch state init` |
|---|---|---|---|
| **A branch of your own repository** (recommended: nothing to sign up for) | yes | no | `git`: the state, encrypted, in the branch `hitchlaunch-state`; the workflows get `contents: write` |
| **OCI Object Storage** (recommended with an OCI host) | 20 GB and 50,000 requests a month, Always Free | no new one | `oci`: makes the bucket and its key |
| Cloudflare R2 | 10 GB | R2 asks for a payment method before the first bucket | `r2`: writes the settings to fill in |
| Backblaze B2 | 10 GB | no | `b2`: writes the settings to fill in |
| GitLab | its own state for the project | no | `gitlab`: for a project on GitLab |

The branch needs OpenTofu (the state is encrypted before it reaches git, so a public repository
is fine), a git repository with a remote, and the passphrase in CI as `HITCHLAUNCH_STATE_PASSPHRASE`.
It is an orphan branch with one file per stack and none of your code:

```bash
hitchlaunch state init git
hitchlaunch state push
git add .hitchlaunch/state.git.tfbackend && git commit -m "Keep the hitchlaunch state in a branch"
```

With an OCI host, a bucket in your own tenancy is one command away too:

```bash
hitchlaunch state init oci
hitchlaunch state push          # copies each stack's state there; every command does from now on
git add .hitchlaunch/state.s3.tfbackend && git commit -m "Keep the hitchlaunch state in Object Storage"
```

`state init oci` uses the OCI CLI and the oci stack's profile to make a private bucket,
`<name_prefix>-hitchlaunch-state`, with versioning on, so every earlier copy of the state can
be brought back. It reaches the bucket through Object Storage's S3-compatible API, which
takes a Customer Secret Key: it makes one for your user (a user can have two) and puts it
in `.hitchlaunch/.env` as `HITCHLAUNCH_STATE_AWS_ACCESS_KEY_ID` and
`HITCHLAUNCH_STATE_AWS_SECRET_ACCESS_KEY`, with `HITCHLAUNCH_STATE_KEY_MADE`, when it made it.
A new key takes a few minutes to work on all of Object Storage's servers, and until then some
requests get a 403 `SignatureDoesNotMatch` and others don't. For 10 minutes after the key was
made, state runs try again every 15 seconds while that happens, and say "key not active yet".

The settings go in `.hitchlaunch/state.s3.tfbackend`, which you commit: the bucket, the
endpoint, and `{stack}`, which HitchLaunch fills in with the stack's name, so each stack's
state is a file of its own (`oci.tfstate`, `cloudflare.tfstate`). For R2, B2 and GitLab,
`state init` writes the same file with what to fill in, and says where to get the key. Any
other backend works the same way: a file named `state.<backend>.tfbackend`, with the
backend's settings and `{stack}` in the key or address.

### The passphrase

State holds secrets: the cloudflare stack's has the tunnel tokens and service token
secrets. So the copy in the store is encrypted, with OpenTofu's state encryption (AES-GCM,
with a key made from a passphrase). `state init` puts a random passphrase in `.hitchlaunch/.env`
as `HITCHLAUNCH_STATE_PASSPHRASE`. Keep a copy of it somewhere safe as well, such as your password
manager: without it, nobody can read the copies, you included. `.env` can name it instead of
holding it (`HITCHLAUNCH_STATE_PASSPHRASE=op://Private/hitchlaunch/passphrase`).

Terraform has no state encryption. With Terraform, `state init` sets
`HITCHLAUNCH_STATE_PASSPHRASE=none`, which keeps the copy as it is here; the store still keeps
it private. The files in `.hitchlaunch/` stay unencrypted either way, as they always were.

### How the copies stay in step

Every command that reads state (plan, apply, destroy, deploy, status, output, trust, hybrid
and inventory) first takes the store's copy of a stack when it is newer than the one here.
apply and destroy copy the stack back when they finish, failed or not, and a wait copies it
after each attempt that changed it, so a run that ends between two attempts loses nothing.
The store's credentials reach those runs only: `HITCHLAUNCH_STATE_AWS_ACCESS_KEY_ID` is
`AWS_ACCESS_KEY_ID` there and nowhere else, so it never gets mixed up with the aws stack's.

A copy only ever replaces an older one of the same stack: tofu/terraform refuse to push one
with a lower serial or another lineage. Two copies with the same lineage and serial are in
step, whichever tofu/terraform version wrote them. When two machines (or yours and CI)
changed the same stack since they last copied it, the next command that works on that stack
stops instead of choosing:

```
hitchlaunch: state: oci changed both here (serial 14) and in the store (serial 15) since
HitchLaunch last copied it, ...
```

Look at both, then keep one: `hitchlaunch state push oci --force` keeps this machine's,
`hitchlaunch state pull oci --force` takes the store's. A command that works on other stacks
only (`hitchlaunch deploy northflank` when oci is the one at odds) says so and goes on with the
copy here. `hitchlaunch state` shows where each stack stands, and `hitchlaunch doctor` checks the
store too.

## 2. The workflows

```bash
hitchlaunch ci init
```

This writes one workflow per job (`--jobs=provision,ci,cd` picks some):

- **Provision**, `.github/workflows/hitchlaunch-provision.yml`: `hitchlaunch plan all` on a pull
  request that changes `.hitchlaunch/`, `apply all` when it merges, and from the Actions tab
  (Run workflow) plan, apply, destroy or doctor. Destroy also needs the repository's name typed
  in. A pull request from a fork gets no secrets and never provisions: the job is skipped for
  it. It shares a concurrency group with the deploy, so the two never change the same state at
  once. `doctor` names the secrets that are missing and checks the ones that are there.
- **CI**, `.github/workflows/hitchlaunch-ci.yml`: `hitchlaunch check` on every pull request and
  push, read-only and with no secret. Building the image is the image workflow's job.
- **CD**, the two below.


- `.github/workflows/hitchlaunch-wait.yml` waits for capacity on a schedule. Each run makes an
  attempt in every availability domain with the plan you approved (in a public repository it keeps
  trying for 15 minutes, `HITCHLAUNCH_CAPACITY_TIMEOUT: "900"` in the workflow, since GitHub
  starts scheduled runs late; a private one makes a single round, to spare its minutes), and the workflow turns itself off once the host
  exists, or when there is nothing to wait for. It runs about every half hour in a private
  repository and every quarter of an hour in a public one, as GitHub finds room.
- `.github/workflows/hitchlaunch.yml` runs [`hitchlaunch up`](deploy-a-container.md#deploy-wherever-there-is-room-hitchlaunch-up)
  on every push to `main`, a merged pull request included, or, when the project has the image
  workflow (`hitchlaunch init --image-workflow`), after it has built the new image. `up` deploys
  to the first target that has room, so a push is all it takes. Any other command starts from
  the Actions tab or with `gh workflow run hitchlaunch.yml -f run="status"`.

The workflows use the [HitchLaunch action](../action.yml). It installs the configured
OpenTofu or Terraform version, restores credentials, and runs the command with the version
from `.hitchlaunch/version`.

If an existing workflow uses recursive checkout for a private HitchLaunch submodule,
switch that job to the workflow from `hitchlaunch ci init` and use a released HitchLaunch
tag. The generated checkout downloads the project, and the released action supplies
HitchLaunch. A private fork kept as a submodule needs credentials with read access to
that fork and a pinned commit that remains reachable.

`hitchlaunch upgrade` refuses while a wait for capacity is running in the project (`--force`
upgrades anyway): bash reads a script as it runs, so replacing HitchLaunch under a wait can break
it. This also holds for a project that keeps HitchLaunch as a submodule: do not update the
submodule while a wait runs on that machine, stop the wait first.
The pin is a release tag, or a full commit for a version that has no release yet
(`curl ... install.sh | bash -s <commit>`, or `hitchlaunch upgrade <commit>`); the workflows
never run a moving branch such as `main`, so a CI run is the code you tested. Commit and push both files.

### Putting the secrets in the repository

`ci init` ends with the secrets the workflows pass on. It asks whether to set them in the
repository now with `gh secret set`, or to print what to run yourself. `--set-secrets` and
`--print-secrets` skip the question, and with nobody to answer (a script, no terminal) it only
prints: it never sets a secret unasked. Each value comes from `.hitchlaunch/.env` or your shell and
reaches gh on its standard input, not a command line; a secret it has no value for is named so
you can set it later. The OCI profile, the OCI key and the SSH key are set from their files.

## 3. The secret

```bash
hitchlaunch ci secrets
```

This puts everything a job needs that git doesn't have into the repository secret
`HITCHLAUNCH_BUNDLE`, compressed, and lists what went in:

- each stack's `terraform.tfvars`, and the app env files `apps.tfvars` names;
- `.hitchlaunch/.env`, with the secrets that come from 1Password or the keychain read now,
  since CI has neither, and the variables the project uses that only your shell sets
  (`CLOUDFLARE_API_TOKEN`, for one);
- `.hitchlaunch/known_hosts`, the host keys you pinned;
- the OCI profile the oci stack signs in with, and its API key;
- the SSH key `deploy` signs in with: `HITCHLAUNCH_SSH_KEY`, or the `~/.ssh/id_*` key that
  `ssh_public_keys` has. A key with a passphrase stays out, as CI can't type it; make one
  without for CI, and add its `.pub` to `ssh_public_keys`.

State never goes in it: CI takes that from the store. Run `hitchlaunch ci secrets` again
after you change any of those files, so CI has the same as you. In a job, the values of the
env files are masked in the log.

With the GitHub bundle workflow, a repository secret named by a registry's `password_env`
overrides its bundled password. Rotate that credential with `gh secret set <name>`.
Existing bundle workflows need the environment entries emitted by `ci init --bundle`.
The restore step shows the bundle's age and the earliest expiry HitchLaunch found in
bundled JWTs or Cloudflare service-token state when it built the bundle. Opaque registry
tokens carry no expiry that HitchLaunch can read.

## 4. Wait for capacity in GitHub Actions

Review the plan here, then hand the wait over:

```bash
hitchlaunch plan oci --out .hitchlaunch/oci/reviewed.tfplan
hitchlaunch ci wait oci --plan .hitchlaunch/oci/reviewed.tfplan
```

`ci wait` copies the oci state to the store, so CI starts where you are, and approves what
the plan changes: `.hitchlaunch/oci/approved.json` lists each resource and action, with a
checksum of the tfvars the plan was made with. The approval goes into `HITCHLAUNCH_BUNDLE`,
and `ci wait` turns the wait workflow on and starts its first run.

Each run then makes one attempt. It plans, and applies the plan only when it destroys
nothing and makes no change the approval doesn't list; tfvars that changed since the plan
was approved stop it too. Every attempt is in the next availability domain, numbered after
the run. While OCI is out of capacity, a run passes and the next one goes on; when the host
exists, the run says so, `HITCHLAUNCH_NOTIFY` (ntfy, Discord or Slack, from `.env`) gets a
message, and the workflow turns itself off. A wait that stops for another reason fails the
run, so GitHub tells you. The workflow stays on, since what stopped one run may be gone by
the next, until three runs in a row have failed; then it turns itself off, and once you have
fixed the cause, `hitchlaunch ci wait oci` (without `--plan`, as the approval is still there)
turns it on again.

```bash
hitchlaunch status        # oci: waiting for capacity in CI since 2026-10-24T10:12:03Z (hitchlaunch ci wait) ...
gh run list --workflow hitchlaunch-wait.yml
hitchlaunch ci wait oci --cancel
```

While CI waits for a stack, HitchLaunch doesn't apply or destroy that stack here, since both
could make the host. Once the state shows the host, `hitchlaunch status` says the wait is
over, and the stack is yours again. `--cancel` turns the wait workflow off. The next
`ci wait` replaces the approval when it starts a new wait.

A run takes a minute or two. In a public repository GitHub runs them for free; a private
one on GitHub Free has 2,000 minutes a month, which lasts about 20 days of a run every half
hour. Change the `cron` line to wait less often. The schedule is a wish, not a promise:
GitHub starts scheduled runs when it has room, so a run can come an hour or two late, and
now and then not at all. Scheduled runs of a repository that sits idle have been seen
about every four hours, which makes 62 attempts a fortnight rather than 48 a day.
`ci init --wait-window=300` gives each run five minutes to retry. This also works for
private repositories, where a longer retry window uses more Actions minutes. A detached
wait on an always-on machine can keep trying between scheduled runs. See
`hitchlaunch apply --wait-for-capacity --detach`.

## 5. Deploy from GitHub Actions

With the image workflow, every new image of `main` is deployed by the HitchLaunch deploy workflow,
and `gh workflow run hitchlaunch.yml` deploys whenever you like. In CI, `deploy` only talks to
hosts whose key `.hitchlaunch/known_hosts` has (`HITCHLAUNCH_SSH_STRICT=1`, which the bundle sets),
since a job that trusted the first key it sees would trust a new one every run. Pin a new
host's keys here, with `hitchlaunch trust oci-main` or a first `deploy`, then run
`hitchlaunch ci secrets`.

A runner reaches your host the way you do: port 22 has to be open to it. With
`ssh_source_cidrs` narrowed to your own address, or closed for Tailscale, the runner needs a
way in, such as [Tailscale's GitHub Action](https://github.com/tailscale/github-action) in
the workflow before the HitchLaunch step. A container platform such as Northflank needs nothing
of the sort: `deploy` goes through its API with the token from `.env`.

## GitLab CI

```bash
hitchlaunch state init gitlab     # GitLab's own state for the project, or any store above
hitchlaunch ci init gitlab        # .gitlab-ci.yml, or .gitlab/hitchlaunch.yml to include
hitchlaunch ci secrets --print    # the value for the CI/CD variable HITCHLAUNCH_BUNDLE
```

The pipeline runs HitchLaunch in its runner image (`ghcr.io/rezaimany/hitchlaunch`), which has
OpenTofu, so the project should use OpenTofu too. Add `HITCHLAUNCH_BUNDLE` under *Settings >
CI/CD > Variables*, masked. A variable holds 10,000 characters, enough for a typical
project's bundle; `ci secrets --print` says how big yours is. Running the pipeline runs `hitchlaunch up` (`HITCHLAUNCH_RUN` sets the command). To wait for
capacity, add a pipeline schedule (*Build > Pipeline schedules*) every 30 minutes with the
variable `HITCHLAUNCH_RUN` set to `ci resume`, after `hitchlaunch ci wait`; GitLab can't turn the
schedule off from the job, so turn it off once the wait is over. With GitLab's own state,
the job signs in to it with its job token.

## Other CI systems

HitchLaunch writes a pipeline for these (`hitchlaunch ci init <name>`): [CircleCI](../providers/circleci/README.md),
[Bitbucket Pipelines](../providers/bitbucket/README.md), [Buildkite](../providers/buildkite/README.md),
[Azure DevOps](../providers/azure-devops/README.md) and [Codeberg](../providers/codeberg/README.md)
(Forgejo Actions), besides [GitLab](#gitlab-ci). Each is a template, `providers/<name>/pipeline.tpl`, that runs the
runner image, restores the bundle and runs a command you choose; it never runs on a push. They have
not run on a real account yet. For any other CI:

Any CI that runs a container can run the runner image the same way: the project's checkout
as the working directory, `HITCHLAUNCH_BUNDLE` from the CI's secrets in the environment, then

```bash
/opt/hitchlaunch/bin/hitchlaunch ci restore
/opt/hitchlaunch/bin/hitchlaunch deploy        # or ci resume, on a schedule, for a wait
```

`ci resume` makes one attempt for each approved wait. Out of capacity, it exits 0, for the
next scheduled run to go on; a wait that stopped for another reason exits 1. It numbers the
attempt after `GITHUB_RUN_NUMBER` or `CI_PIPELINE_IID`; elsewhere, set
`HITCHLAUNCH_WAIT_ATTEMPT` to a number that grows with every run, so each run tries the next
availability domain. `HITCHLAUNCH_CAPACITY_TIMEOUT` lets one run make more attempts, for that
many seconds.

## Another machine that stays on

A home server, a Raspberry Pi or a VM you already have can wait as well as CI, with no
schedule: give it the same files and the same store, then let it wait in the background.

```bash
# here
hitchlaunch ci secrets --print > bundle.txt        # copy it over, then delete it

# there, in a clone of the project
HITCHLAUNCH_BUNDLE="$(cat bundle.txt)" hitchlaunch ci restore && rm bundle.txt
hitchlaunch plan oci --out .hitchlaunch/oci/reviewed.tfplan
hitchlaunch apply oci --plan .hitchlaunch/oci/reviewed.tfplan --wait-for-capacity --detach
```

To keep it running across reboots, a systemd unit does it (`Restart=on-failure`; exit 75 only
means a paused wait, so let it end and start it again from a timer if you use `ci resume`):

```ini
[Service]
WorkingDirectory=/home/you/project
ExecStart=/usr/local/bin/hitchlaunch apply oci --plan .hitchlaunch/oci/reviewed.tfplan --wait-for-capacity
Restart=on-failure
```

When the host exists, it notifies you, and the state is in the store for your laptop's next
command. Outside CI, `ci restore` leaves a file alone that the machine has already and that
differs from the bundle's, such as its own `~/.oci/config`, and says so; `ci restore --force`
writes the bundle's.

## Other clouds

The bundle carries the OCI sign-in. GCP, AWS and Azure sign in with credentials on your
machine that HitchLaunch leaves out (a `gcloud` login, `~/.aws`, `az login`): give CI its own
through `.hitchlaunch/.env`, on one line each, then run `hitchlaunch ci secrets`. For GCP, a
service account key as `GOOGLE_CREDENTIALS` (`jq -c . key.json` puts it on one line); for
AWS, `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY`; for Azure, a service principal as
`ARM_CLIENT_ID`, `ARM_CLIENT_SECRET`, `ARM_TENANT_ID` and `ARM_SUBSCRIPTION_ID`.

### Keyless sign-in to AWS, Google Cloud and Azure

```bash
hitchlaunch ci oidc aws     # or gcp, or azure
```

Instead of a long-lived key in a secret, a workflow can ask GitHub for a short-lived token and
trade it for the cloud's credentials. That needs a trust set up once in your account, which
only this repository's `main` branch and its own pull requests (never a fork's) can use:

| Cloud | What gets made | Variables set on the repository |
|---|---|---|
| AWS | an IAM OIDC provider for GitHub, and a role | `AWS_ROLE_ARN`, `AWS_REGION` |
| Google Cloud | a Workload Identity pool and provider, a service account, and the binding between them | `GCP_WORKLOAD_IDENTITY_PROVIDER`, `GCP_SERVICE_ACCOUNT` |
| Azure | an app registration in Entra with two federated credentials, and its service principal | `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID` |

Each command asks whether to run the cloud's CLI against your account or print the commands
(`--run` and `--print` skip the question; with nobody to answer it prints, and anything that
exists already is reused, not made twice). The identity starts with **no permissions**: pass
`--policy-arn` (AWS) or `--role` (Google Cloud, Azure; repeatable) to grant some, or grant what
the stack needs yourself. How much of your account CI may change is your call, so HitchLaunch
doesn't default to something broad. The variables are not secrets (none of them is sensitive).
`.hitchlaunch/oidc` records which clouds the project signs in to this way. Run `hitchlaunch ci init`
again: the workflows get `id-token: write` and the cloud's sign-in step, and the AWS key
secrets disappear from the list. The CI check workflow never signs in.

## Notifications

`HITCHLAUNCH_NOTIFY` in `.hitchlaunch/.env` (or the CI's secrets) is where HitchLaunch says things when nobody is watching: an
[ntfy](https://ntfy.sh) topic URL, a Discord webhook or a Slack webhook (JSON is sent to the last two, text to the first),
and a desktop notification on a Mac or Linux machine. `HITCHLAUNCH_NOTIFY=off` sends nothing, and
`HITCHLAUNCH_NOTIFY_EVENTS` (a comma list, all of them by default) picks which kinds of event are sent:

| Event | When | The text |
|---|---|---|
| `wait` | a wait for capacity that had to retry ends, or was cancelled or killed | `oci: got the host on attempt 7 in UK-LONDON-1-AD-2 (1 OCPU, 6 GB): oci-main at 203.0.113.10` or `oci: stopped waiting for capacity: got SIGTERM ... after 24 attempts` |
| `deploy` | a `deploy` or `up` failed, in CI or with `HITCHLAUNCH_NOTIFY_DEPLOYS=1` | `<project>: deploy to <target> failed: <the first line of the reason>`. Never the log, and any secret in the line is replaced by `***` |
| `move` | an `up` put the app somewhere new (a new target, or a move to another host), same conditions | `<project>: now at https://api.example.com (on oci-main)` |
| `backup` | a backup of an app failed on the host, which posts to the URL itself | `backup of api on <host> failed: restic backup failed` |
| `watch`, `expiry` | what the watch job and the expiry check send | reserved for them |

A backup's failure is posted by the host, so deploy leaves the URL in `/opt/hitchlaunch/backup/notify.url` (mode 0600) when
`HITCHLAUNCH_NOTIFY` is a URL and `backup` is among the events, and removes it otherwise. What expires soon (service tokens, the
free-trial credits and free domains of `.hitchlaunch/billing.tfvars`, as `credit_expires_<provider>` and
`domain_expires_<name with dots as underscores> = "YYYY-MM-DD"`) is in `hitchlaunch status` and `hitchlaunch doctor`.

## Troubleshooting

| Symptom | Look at |
|---|---|
| `HITCHLAUNCH_STATE_PASSPHRASE is not set` | `.hitchlaunch/.env` lacks the passphrase, here or in the bundle. `state init` writes one; for a store you set up yourself, add one of 16 characters or more |
| `the store's copy isn't encrypted yet` | The passphrase came after the first copy. `hitchlaunch state push oci --force` replaces it with an encrypted one |
| `the store's copy doesn't open` | Check the passphrase in `.env` or the bundle and confirm that the original state's provider is named `freelunch` or `hitchlaunch` |
| `oci changed both here ... and in the store` | Two machines changed the stack at once. Compare both, then `state push --force` or `state pull --force` |
| `key not active yet` | The Customer Secret Key `state init oci` made is minutes old and doesn't work on all of the store's servers yet. HitchLaunch tries again for 10 minutes after it was made; after that, run the command again shortly |
| `the store turned down the key` | A key older than that is wrong or was deleted: compare `HITCHLAUNCH_STATE_AWS_ACCESS_KEY_ID` in `.hitchlaunch/.env` with Profile > Customer secret keys in the OCI console |
| `CI waits for capacity for this stack` | `hitchlaunch ci wait` handed it to CI. Wait for it, or `hitchlaunch ci wait oci --cancel` |
| `has changed since the plan was approved` | The tfvars in the bundle aren't the ones the plan was made with. Plan again, then `hitchlaunch ci wait` with the new plan |
| `its host key isn't pinned` (in CI) | Pin it here (`hitchlaunch trust <host>`), then `hitchlaunch ci secrets` |
| `couldn't turn hitchlaunch-wait.yml off` | Give the `wait` job `permissions: actions: write` or disable the workflow in the Actions tab |
| A run waits for minutes before it starts, or comes hours late | GitHub starts scheduled runs late when it is busy, now and then not at all; the next one goes on |
| `three runs in a row failed, so hitchlaunch-wait.yml is off` | Fix what the runs' logs show, then `hitchlaunch ci wait oci` turns it on again with the same approval |
| `encrypting state takes OpenTofu` | `HITCHLAUNCH_TF` isn't OpenTofu: the message says what its `version` printed. With Terraform, set `HITCHLAUNCH_STATE_PASSPHRASE=none` |

## Hardening

A workflow's secrets are readable by any code that runs in the job, so the pipeline limits
which code that is. `hitchlaunch harden` (needs `gh`, signed in as an admin of the repository)
makes a `production` environment that only `main` deploys from, with `--reviewer <login>` only
after that person approves, and writes `.github/CODEOWNERS` for the workflows and `.hitchlaunch/`.
Then, by hand: move each secret to that environment (Settings > Environments > production), and
turn on the ruleset that requires code-owner review for `main`. `hitchlaunch check`, which pull
requests run, fails a workflow that uses `pull_request_target` or `permissions: write-all` and
warns about third-party actions named by a tag instead of a commit.

## Registries

`hitchlaunch init --image-workflow` writes a GitHub Actions workflow that builds the project's image and
pushes it. By default that is GitHub's registry (`ghcr.io/<owner>/<repo>`, signed in with the job's own
token). `--registry <provider>` pushes to another instead; a provider is one when its `provider.yaml`
has a `registry:` host and the names of the secrets that sign in (`registry_user`, `registry_token`):

| Provider | Registry | Secrets (in the repository's Actions secrets) | Image |
|---|---|---|---|
| (default) | `ghcr.io` | none: the job's token | `ghcr.io/<owner>/<repo>` |
| `docker-hub` | `docker.io` | `DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN` | `docker.io/<you>/<repo>` |
| `codeberg` | `codeberg.org` | `CODEBERG_USERNAME`, `CODEBERG_TOKEN` | give `--registry-image codeberg.org/<owner>/<name>` |

The workflow's log line says what to add under `registries` in `apps.tfvars` so deploy can pull a
private image (a read-only token of its own). The workflow still runs on GitHub: a project on Codeberg
or GitLab that wants its own runner pushes from its own CI.
