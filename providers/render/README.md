# Render

| | |
|---|---|
| **Status** | ✅ Implemented and verified live |
| **Category** | Containers & PaaS |
| **Layer** | `platform`: runs your apps' images without a VM; deploy goes through its API |
| **Free tier** | ♾️ Always free (within limits), asleep when idle |
| **Card required** | no |
| **Terraform provider** | None needed: HitchLaunch talks to the [Render API](https://api-docs.render.com/reference/introduction) (a `render-oss/render` provider exists, but the platform contract deploys through the API like Northflank) |
| **Last verified** | 2026-11-08 |

## What's free

A workspace gets **750 instance-hours a month** on the free plan: enough for one web service
awake all month, or several that sleep. A free web service has 512 MB and 0.1 CPU, sleeps after
**15 minutes without a request**, and takes about a minute to wake. Bandwidth is 5 GB a month
(cut from 100 GB in April 2026). A free Postgres on Render expires after 30 days, so keep state
elsewhere (see [Neon](../neon/) and [Supabase](../supabase/)).

The stack refuses any plan except `free` unless you set `acknowledge_billable_resources = true`.
Free tiers change, so check the [pricing page](https://render.com/pricing).

## API key

Make an API key (Account settings > API Keys) and put it in `.hitchlaunch/.env`. The workspace ID
(`usr-...` or `tea-...`) is in the workspace settings.

```bash
RENDER_API_KEY=...
# RENDER_API_KEY=op://Private/Render/api-key
```

## Usage

```bash
hitchlaunch init render
cp .hitchlaunch/render/terraform.tfvars.example .hitchlaunch/render/terraform.tfvars   # set owner_id
hitchlaunch apply render        # checks that the key reaches the workspace
hitchlaunch deploy              # a web service per app, then waits until each deploy is live
```

The target is `render-main`; point an app at it in `.hitchlaunch/apps.tfvars`. Services are named
`<name_prefix>-<app>` and are public at `https://<name>.onrender.com`.

## What carries over from the Compose file

The image (pinned to its digest), `command` (as Render's Docker command), `environment` and the
app's `env_file`, a bucket from `apps.tfvars`, and the first port, which `deploy` hands the app as
`PORT`. A login for `ghcr.io`, `docker.io`, `registry.gitlab.com` or a Google registry in
`registries` is saved at Render (named `hitchlaunch <name_prefix> <registry>`) so it can pull
private images; give it a read-only token.

HitchLaunch marks what it makes with the variable `HITCHLAUNCH_MANAGED`. A service with the same
name that lacks it stops the deploy, and `destroy` leaves it alone.

## What doesn't

- No Cloudflare Tunnel (a free service sleeps), no volumes (the free plan has no disks) and no
  healthcheck command.
- Cold starts of about a minute after 15 idle minutes.
- `entrypoint` can't be replaced, only `command`; the deploy stops before sending anything.

## Tests

`stack/tests/plan.tftest.hcl` runs offline with `tofu test`; `tests/cli.sh render` covers apply,
deploy, update, status, private logins, foreign services and failed deploys against a fake API.

## Live runs

On December 5, 2026, HitchLaunch verified one Free web service in Oregon from commit
`e9f5fae5b3a27effa8040ac8da36cc44c431bc56`. Both images returned their expected response at
`https://hl-47568706909-1-web.onrender.com`. The redeploy kept the same service ID,
`srv-dca82o7lk1mc739cg5n0`. After teardown, the Render API confirmed that the service was absent.
[GitHub Actions run](https://github.com/RezaImany/hitchlaunch/actions/runs/47568706909)

| HTTPS response | Image digest |
| --- | --- |
| `hitchlaunch-live-v1` | `sha256:3d5a373360ef98dc92a649a5b224a09372843f4547e7d1786e84838241f7edb1` |
| `hitchlaunch-live-v2` | `sha256:5783ee917b072dea0b07ed0d20e2101f44447bf1296d8cee58c96c0b4f744dd1` |

An earlier approved run created a service and hit an HTTP 403 reading its environment variables.
After the key scope was corrected, the cleanup-only workflow verified removal of that service.
[Recovery run](https://github.com/RezaImany/hitchlaunch/actions/runs/47519491823) ·
[Live-test guide](../../docs/live-tests.md)
