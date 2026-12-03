# Ably

| | |
|---|---|
| **Status** | ✅ Implemented (not yet run against a real account) |
| **Category** | Messaging |
| **Layer** | `service` |
| **Engine** | `tofu` |
| **Free tier** | 6M messages a month, 200 concurrent connections, 200 channels |
| **Card required** | no |

A **service** of the graph ([service contract](../../docs/architecture.md#service-contract)): an app
that lists it in `needs` gets `ABLY_API_KEY`, a key limited to the capabilities you give it in its environment, and `hitchlaunch check` asks whether it answers
where it can.

```bash
hitchlaunch init ably
cp .hitchlaunch/ably/terraform.tfvars.example .hitchlaunch/ably/terraform.tfvars
# .hitchlaunch/.env: ABLY_ACCOUNT_TOKEN=...    (Ably dashboard > account > Control API tokens)
hitchlaunch apply ably
```

```hcl
# apps.tfvars
apps = { api = { host = "oci-main", compose = "../compose.yaml", needs = ["ably-main"] } }
```

The key may publish and subscribe on every channel unless `capabilities` says otherwise (`{ "chat:*" = ["publish", "subscribe", "presence"] }`). Ably's SDKs choose its endpoints, so there is no address for `hitchlaunch check` to ask: the service is known to exist.
