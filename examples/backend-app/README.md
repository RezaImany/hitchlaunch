# Example Compose backend

A minimal project that HitchLaunch deploys: one container on an Always Free Oracle Cloud VM,
served at `https://api.example.com` through a Cloudflare Tunnel. The only open port on the
VM is SSH.

| File | What it is |
|---|---|
| [`compose.yaml`](compose.yaml) | The app. Swap the image for your own backend. |
| [`.hitchlaunch/apps.tfvars`](.hitchlaunch/apps.tfvars) | Which app runs on which host |
| [`.hitchlaunch/oci/`](.hitchlaunch/oci/) | The OCI host: one Arm VM, no open ports |
| [`.hitchlaunch/cloudflare/`](.hitchlaunch/cloudflare/) | The tunnel and DNS record for `api.example.com` |
| `.hitchlaunch/.env` | Your Cloudflare token (and registry token), git-ignored |

In your own repository, `hitchlaunch init` creates the `.hitchlaunch/` folder. Here it is
already done.

## Before you start

- An OCI account with an API key in `~/.oci/config` (`oci setup bootstrap` creates one), or
  a session token from `oci session authenticate` (uncomment `oci_auth` and
  `oci_config_profile` in the OCI tfvars)
- A domain on Cloudflare and an API token for it (see
  [providers/cloudflare](../../providers/cloudflare/README.md#api-token)). A free name works:
  [docs/free-domains.md](../../docs/free-domains.md)
- An SSH key pair

Fill in the config:

```bash
cp .hitchlaunch/oci/terraform.tfvars.example .hitchlaunch/oci/terraform.tfvars
cp .hitchlaunch/cloudflare/terraform.tfvars.example .hitchlaunch/cloudflare/terraform.tfvars
cp .hitchlaunch/.env.example .hitchlaunch/.env
$EDITOR .hitchlaunch/oci/terraform.tfvars .hitchlaunch/cloudflare/terraform.tfvars .hitchlaunch/.env
```

## The five commands

`hitchlaunch` here is `../../bin/hitchlaunch`; in your own repository it is the installed
command or the runner image (see the [walkthrough](../../docs/deploy-a-container.md#1-install-hitchlaunch)).

```bash
hitchlaunch init                # creates .hitchlaunch/ (already done in this example)
hitchlaunch apply oci           # the VM, with Docker
hitchlaunch apply cloudflare    # tunnel + DNS for api.example.com
hitchlaunch deploy              # copies compose.yaml to the VM, starts it and cloudflared
hitchlaunch destroy all         # removes the tunnel, DNS record and VM
```

If `apply oci` stops at "Out of host capacity", run `hitchlaunch apply oci --wait-for-capacity`:
it tries again, in every availability domain, until OCI has room for the VM. With a plan you
reviewed (`plan oci --out`), it can wait in the background (`--detach`) and notify you, or
in GitHub Actions, which doesn't sleep like a laptop (`hitchlaunch ci wait`, see
[Run HitchLaunch from CI](../../docs/ci.md)). Or run the app on Northflank's free plan
instead, with no VM:
[switch to another provider](../../docs/deploy-a-container.md#switch-to-another-provider).

Then open `https://api.example.com`. To ship a new version, change the image tag in
`compose.yaml` and run `hitchlaunch deploy` again. The VM stays.

The [walkthrough](../../docs/deploy-a-container.md) covers private images, secrets,
persistent data and troubleshooting.
