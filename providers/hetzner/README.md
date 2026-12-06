# Hetzner Cloud

Use Hetzner as an opt-in paid fallback for a project with free targets. The stack provisions
one Ubuntu Docker VM and a firewall that allows SSH from the configured networks. HitchLaunch
identifies the VM as `hetzner-main`; Cloudflare Tunnel can provide public app access.

```sh
hitchlaunch init hetzner
```

Set `HCLOUD_TOKEN` in `.hitchlaunch/.env` or use the GitHub repository secret. In the
Hetzner stack configuration, choose the location and server type, add SSH public keys
and source CIDRs, and set `acknowledge_billable_resources = true`. Review the cost of
the server and public IPs with Hetzner before enabling it.

In `.hitchlaunch/billing.tfvars`, set the fallback and your estimate and cap in USD.

```hcl
paid_fallback             = "hetzner"
paid_fallback_after_days  = 7
paid_fallback_monthly_usd = 10
spend_cap_usd             = 15
```

These example amounts are user-supplied estimates. HitchLaunch uses them to decide whether
to provision the VM. Hetzner bills the VM until it is destroyed. The fallback clock starts
when `up` first exhausts the free targets and uses the project's state store if configured.

For strict SSH, pin a fingerprint from the provider console with
`hitchlaunch trust hetzner-main --fingerprint SHA256:...` before deploying.

[Hetzner server resource](https://registry.terraform.io/providers/hetznercloud/hcloud/latest/docs/resources/server)
