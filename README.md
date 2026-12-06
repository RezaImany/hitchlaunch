<h1 align="center"><img src="assets/hitchlaunch-logo.png" alt="HitchLaunch" width="540"></h1>

Have a Docker Compose app on your laptop and a hosting budget close to zero? **HitchLaunch compares hosting options for your app and deploys it in your own cloud accounts.**

Your Compose file describes what to run. Infrastructure settings live beside it in `.hitchlaunch/`. Hosting can be free when your usage fits the allowances for your accounts and regions.

**Pre-release** · [Features](#features) · [Quick start](#quick-start) · [Use a coding agent](#adopt-with-your-ai-coding-agent) · [Provider catalog](#provider-checklist) · [Documentation](docs/) · [Get help](SUPPORT.md)

<a id="what-you-can-build"></a>

## Features

- **Find a free-tier host.** `hitchlaunch fit` compares your Compose app with provider limits. [Try the 512 MB example](#find-a-home-for-your-app)
- **Deploy with a fallback.** If your first target runs out of capacity or quota, HitchLaunch can try the next one you chose. [Quick start](#quick-start)
- **Share one VM.** Run a website, webhook and nightly job on the same host. [Shared hosts](docs/shared-host.md)
- **Mix providers.** Connect an API on Oracle to Postgres on Neon and file storage on Backblaze B2. [Architecture](#architecture)
- **Ship from Git.** Build on pull requests and deploy on pushes to `main`. [GitHub Actions](#ship-from-your-repository)

[Trace a request](docs/graph.md#journeys) · [Monitor uptime](docs/monitors.md) · [Track expiring credits](docs/watch.md) · [Restore a backup](docs/backups.md)

## Setup and usage flow

```mermaid
flowchart LR
    fit["1. Check which targets fit"] --> setup["2. Connect your accounts"]
    setup --> plan["3. Review the plan"]
    plan --> deploy["4. Deploy and check status"]
```

### Find a home for your app

Try `hitchlaunch fit` on the sample HTTP service, which declares a 512 MB memory limit. Clone the repository, then run the comparison offline with Bash and standard Unix tools. Turning off image checks skips registry lookups.

```bash
git clone https://github.com/rezaimany/hitchlaunch.git
cd hitchlaunch
HITCHLAUNCH_CHECK_IMAGES=0 ./bin/hitchlaunch fit examples/backend-app
```

Selected rows from the result, with spacing shortened for readability.

```text
provider    layer     fits     always on   card  verified  why
northflank  platform  fits     always on   no    live
oci         host      fits     always on   yes   live
aws         host      unknown  always on   yes   -         how much memory a free workload gets there isn't recorded
```

Both Northflank and Oracle match the example's declared requirements in the catalog. For AWS, the catalog lacks the memory figure needed to decide. Run the command again with the path to your own app. A Compose memory limit makes the comparison more informative. Check image architecture, current capacity and billing terms before choosing a host. [Example Compose file](examples/backend-app/compose.yaml) · [Provider catalog](#provider-checklist)

## Quick start

### Connect your accounts

For a local deployment, you need Bash, Git, jq, OpenTofu or Terraform 1.6+, and credentials for the provider you choose. A VM also needs SSH and a key pair. Your Compose file should name a published image the target can pull. If you want CI to build the image first, follow the [GitHub Actions setup](#ship-from-your-repository).

```bash
curl -fsSL https://raw.githubusercontent.com/rezaimany/hitchlaunch/main/install.sh | bash
export PATH="$HOME/.local/bin:$PATH"
cd /path/to/your-app
hitchlaunch setup --name myapp
```

The wizard asks where the app may run, in your order of preference, and whether you want a domain on Cloudflare. It writes `.hitchlaunch/`, checks your configuration and lists any credentials or settings still to fill in. Review the target order, hostname and port. HitchLaunch can try your next configured target when the first runs out of capacity or quota. [Installation options](docs/deploy-a-container.md#1-install-hitchlaunch) · [Credentials and app secrets](docs/getting-started.md#3-connect-your-accounts-and-app-secrets)

### Review the plan

```bash
hitchlaunch doctor
hitchlaunch up --dry-run
hitchlaunch plan northflank
```

Resolve anything `doctor` reports. The dry run shows target order. The plan shows the infrastructure changes for one provider. Replace `northflank` with your chosen provider and review each stack you intend to use. For an OCI VM, follow the host-key instructions before the first SSH deployment. [OCI host-key verification](docs/deploy-a-container.md#check-the-host-key)

### Deploy and check status

```bash
hitchlaunch up
hitchlaunch status
```

`up` provisions the selected target as needed, deploys the app and prints an address when one is available. Open that address to check the response. A VM app bound to localhost needs a tunnel or another route for access from outside the host. When you finish experimenting, preserve any data you need and run `hitchlaunch down` to review and remove the deployment. [Access without a domain](docs/deploy-a-container.md#no-domain-yet) · [Cleanup](docs/getting-started.md#8-remove-a-deployment)

## Architecture

**Where does a request go?** Here is one deployment for an API that accepts uploads. The API runs on an Oracle VM. Cloudflare supplies its public address, Neon stores its records and Backblaze B2 stores its files.

```mermaid
flowchart LR
    client["Browser"] -->|HTTPS| edge["Cloudflare edge"]
    subgraph host["Oracle Cloud VM"]
        tunnel["cloudflared"] -->|"localhost:8080"| api["API container"]
    end
    edge -->|"Cloudflare Tunnel"| tunnel
    api -->|Postgres| db[("Neon database")]
    api -->|"S3 API"| files[("Backblaze B2 bucket")]
```

The arrows follow the request. The connector on the VM opens an outbound tunnel to Cloudflare. The API uses its own connections to the database and bucket. HitchLaunch runs during setup and deployment, while these services keep serving requests in their respective accounts.

To build this example, configure the Cloudflare route, provision the database and bucket, then declare `needs = ["neon-main", "backblaze-b2-results"]` on the API in `.hitchlaunch/apps.tfvars`. HitchLaunch supplies connection settings for those named resources. The API reads them through its database and S3 clients. [Connect a database and bucket](docs/getting-started.md#5-add-a-database-storage-and-service-connections) · [Project architecture](docs/architecture.md)

## Ship from your repository

From your app's Git repository, generate the GitHub Actions pipeline. This example uses an authenticated `gh` CLI, a GitHub remote, and OpenTofu for encrypted shared state.

```bash
hitchlaunch ci init --pipeline --state=git
hitchlaunch state push
```

The helper lists the repository secrets it needs. Set any missing values, keep a copy of the state passphrase, and point Compose at `ghcr.io/owner/repo:${IMAGE_TAG:-main}` using your lowercase repository name. Review the generated workflow, Dockerfile and image architectures before pushing. If your app uses a runtime env file, restore it in the deploy job. [Pipeline walkthrough and secrets](docs/getting-started.md#6-build-and-deploy-from-github-actions)

A pull request checks the configuration and builds the image. A push to `main` publishes a commit-tagged image, deploys it and verifies the address when available. If you already deploy from CI, follow the migration guide to hand over state and avoid duplicate deploys. [Migrate an existing deployment](docs/adopt-in-ci.md)

## Adopt with your AI coding agent

Open your app's repository in your coding agent and give it this request. You can start here before installing the CLI.

> Read https://raw.githubusercontent.com/rezaimany/hitchlaunch/main/skills/hitchlaunch/SKILL.md and prepare this app for HitchLaunch. Inspect its Compose file and existing deployment. Help me choose a target and preserve the services, state and data I already use. Prepare the configuration and CI changes for review, run the available offline checks, and list any credentials or migration steps I must handle. Keep secret values out of chat and Git. Stop before provisioning or deploying.

[Adoption skill](skills/hitchlaunch/SKILL.md) · [Generated agent instructions](agent/hitchlaunch.md)

## Provider checklist

A checked entry in the catalog means HitchLaunch implements that integration. For live verification, read the operations recorded against an actual account. The project has published these runs from November 9, 2026.

| Provider | Operations exercised |
| --- | --- |
| [Oracle Cloud](providers/oci/README.md#live-runs) | Capacity waiting, plan review, VM resize, deployment and state storage |
| [Northflank](providers/northflank/README.md#live-runs) | Container deployment and redeployment during rollback |
| [Cloudflare](providers/cloudflare/README.md#live-runs) | Tunnels, DNS routes and Access in front of an app |

<details>
<summary>Browse all providers, allowances and implementation status</summary>

<!-- BEGIN PROVIDER CHECKLIST -->
<!-- Generated by `bin/hitchlaunch catalog` from providers/*/provider.yaml. Edit those files, not this block. -->
**54 of 121 providers implemented** · 98 can be managed with a maintained Terraform/OpenTofu provider

**Legend:** checked = implemented in HitchLaunch · **recommended** = the one to start with where a section has several ·
🟢 official/partner Terraform provider · 🟡 community provider · 🟠 provider exists but is stale · ⚪ no Terraform provider (API/CLI only) ·
♾️ always free · 🔁 monthly credit · ⏳ trial credit · 🎓 startup/research programs · 💲 paid only ·
⚙️ the engine that runs an implemented provider (`tofu`, `api`, `cli`, `guided`; [how they differ](docs/engines.md)), the jobs it supports, and `verified: fake-api` (only a test double has run it) or `live`

### Hyperscalers (4/8)

Large public clouds. Only OCI and GCP give always-free VMs; Azure gives new accounts 12 months of small VMs, and AWS a 6-month credit.

- [ ] **[Alibaba Cloud](providers/alibaba-cloud/)** 🟢 `aliyun/alicloud` · ⏳ Free trials of selected products for new accounts; startup credit programs
- [x] **[Amazon Web Services](providers/aws/)** 🟢 `hashicorp/aws` · ⏳ New accounts (since 2025-07-15): up to $200 credit on the Free plan, which ends after 6 months; always-free Lambda 1M requests/month, DynamoDB 25 GB, CloudFront 1 TB egress · 🟢 always on · ⚙️ `tofu`
- [x] **[Google Cloud](providers/gcp/)** 🟢 `hashicorp/google` · ♾️ 1 e2-micro VM (us-west1, us-central1 or us-east1) with 30 GB standard disk, 5 GB Cloud Storage, Cloud Run 2M requests + 180k vCPU-s/month; $300 trial credit for 90 days · 🟢 always on · ⚙️ `tofu`
- [ ] **[Huawei Cloud](providers/huawei-cloud/)** 🟡 `huaweicloud/huaweicloud` · ⏳ Free trial packages for new accounts; free DNS hosting; startup program
- [ ] **[IBM Cloud](providers/ibm-cloud/)** 🟢 `IBM-Cloud/ibm` · ♾️ Lite plans: Cloudant 1 GB, Db2 100 MB, API Connect 50k calls/month, Log Analysis 500 MB/day
- [x] **[Microsoft Azure](providers/azure/)** 🟢 `hashicorp/azurerm` · ⏳ $200 credit for 30 days; 12 months: 750 h each of B1s, B2pts v2 (Arm) and B2ats v2 (AMD) VMs, 2 × 64 GB P6 SSD disks; always free: App Service F1 (10 apps), Functions 1M requests, Container Apps 180k vCPU-s + 2M requests, Cosmos DB 25 GB · 🟢 always on · ⚙️ `tofu`
- [x] **[Oracle Cloud (OCI)](providers/oci/)** 🟢 `oracle/oci` · ♾️ 2 Arm A1 OCPUs + 12 GB RAM, 2 AMD micro VMs, 200 GB block storage, 10 TB egress/month, 2 VCNs, 1 flexible load balancer, 20 GB object storage; home region only · 🟢 always on · ⚙️ `tofu` · verified: live
- [ ] **[Tencent Cloud](providers/tencent-cloud/)** 🟢 `tencentcloudstack/tencentcloud` · ⏳ Free trial packages for new accounts; startup program

### VPS & cloud credits (1/10)

Developer clouds with trial credits or low-cost VMs: secondary hosts while credits last, and paid fallbacks.

- [ ] **[Akamai Cloud (Linode)](providers/linode/)** 🟢 `linode/linode` · ⏳ $100 trial credit for new customers; Rise startup program
- [ ] **[Civo](providers/civo/)** 🟢 `civo/civo` · ⏳ $250 trial credit; managed k3s clusters
- [ ] **[Contabo](providers/contabo/)** 🟡 `contabo/contabo` · 💲 No free tier; low-cost VPS
- [ ] **[DigitalOcean](providers/digitalocean/)** 🟢 `digitalocean/digitalocean` · ⏳ $200 credit for 60 days for new users; App Platform: 3 static sites free; open-source credits program
- [ ] **[Exoscale](providers/exoscale/)** 🟢 `exoscale/exoscale` · 💲 No free tier found during research; paid European cloud
- [x] **[Hetzner Cloud](providers/hetzner/)** 🟢 `hetznercloud/hcloud` · 💲 No free compute; low-cost Arm and x86 VMs; free DNS zones (managed by the same provider via hcloud_zone) · ⚙️ `tofu`
- [ ] **[IONOS Cloud](providers/ionos/)** 🟢 `ionos-cloud/ionoscloud` · ⏳ Time-limited trial for new accounts
- [ ] **[OVHcloud](providers/ovhcloud/)** 🟢 `ovh/ovh` · 🎓 No always-free compute; Startup Program (up to EUR 100K for EU scale-ups)
- [ ] **[UpCloud](providers/upcloud/)** 🟢 `UpCloudLtd/upcloud` · ⏳ Time-limited free trial for new accounts
- [ ] **[Vultr](providers/vultr/)** 🟢 `vultr/vultr` · ⏳ $250 free credit program for new accounts (time-limited)

### GPU compute (0/11)

GPU VMs and clusters. Almost none are free; access comes through startup or research programs or per-second billing. Catalogued so GPU capacity can join a hybrid setup the same way as CPU hosts.

- [ ] **[CoreWeave](providers/coreweave/)** 🟢 `coreweave/coreweave` · 💲 No free tier; GPU Kubernetes clusters with sales-led onboarding
- [ ] **[Crusoe Cloud](providers/crusoe/)** 🟡 `crusoecloud/crusoe` · 💲 No free tier; no egress fees
- [ ] **[Genesis Cloud](providers/genesis-cloud/)** 🟢 `genesiscloud/genesiscloud` · 💲 No free tier found during research
- [ ] **[Hyperstack](providers/hyperstack/)** 🟡 `NexGenCloud/hyperstack` · 💲 No free tier found during research
- [ ] **[Lambda](providers/lambda/)** 🟡 `elct9620/lambdalabs` · 🎓 No free tier; research grants up to $5K
- [ ] **[Modal](providers/modal/)** ⚪ · 🔁 $30/month compute credit on the Starter plan (CPU and GPU, serverless containers); no card required
- [ ] **[Nebius AI Cloud](providers/nebius/)** 🟡 `nebius/nebius` · 🎓 No free tier; Nebius AI Lift up to $150K credits for NVIDIA Inception members
- [ ] **[Paperspace (DigitalOcean)](providers/paperspace/)** 🟠 `paperspace/paperspace` · ♾️ Gradient free plan: public projects, 5 GB storage, basic instances
- [ ] **[RunPod](providers/runpod/)** 🟡 `runpod/runpod` · 🎓 No self-serve free credit; startup tier up to $1,000 by application; per-second GPU billing
- [ ] **[Vast.ai](providers/vast-ai/)** ⚪ · 🎓 GPU marketplace, no free tier; startup program up to $2,500 (launched Feb 2026)
- [ ] **[Verda (formerly DataCrunch)](providers/verda/)** 🟡 `verda-cloud/verda` · 💲 No free tier found during research; renamed from DataCrunch in Nov 2025

### Containers & PaaS (5/11)

Run a container without managing a VM. Free tiers usually sleep when idle.

- [ ] **[Appwrite Cloud](providers/appwrite/)** 🟢 `appwrite/appwrite` · ♾️ Unlimited projects with no pausing; per project: 1 database, 3 buckets, 5 functions
- [ ] **[Back4App Containers](providers/back4app/)** ⚪ · ♾️ 1 container, 256 MB RAM, 100 GB transfer
- [ ] **[Clever Cloud](providers/clever-cloud/)** 🟡 `CleverCloud/clevercloud` · ⏳ EUR 20 credit at sign-up; DEV plan with free MySQL and PostgreSQL
- [x] **[Google Cloud Run](providers/cloud-run/)** 🟢 `hashicorp/google` · ♾️ With request-based billing, per billing account and month: 2M requests, 180,000 vCPU-seconds and 360,000 GB-seconds; scales to zero between requests · 💤 sleeps when idle · ⚙️ `tofu`
- [ ] **[Leapcell](providers/leapcell/)** ⚪ · ♾️ Hobby plan: 20 projects, 100k serverless invocations/month, 3 GB-hours compute, 2 GB transfer
- [x] **[Northflank](providers/northflank/)** ⚪ · ♾️ Sandbox: 2 services, 2 jobs and 1 database, always on with no sleeping, plans up to nf-compute-20 (0.2 vCPU, 512 MB) and up to $20/month of resources; no card · 🟢 always on · ⚙️ `guided` · verified: live · **recommended**
- [x] **[Oracle Kubernetes Engine (OKE)](providers/oke/)** 🟢 `oracle/oci` · ♾️ Basic cluster with no control-plane fee; worker nodes on the Always Free Arm cores (2 OCPUs and 12 GB since June 2026 on new accounts, 4 and 24 on older ones), shared with the oci stack's VMs; 200 GB block storage, 1 flexible load balancer · ⚙️ `tofu`
- [ ] **[Railway](providers/railway/)** 🟡 `terraform-community-providers/railway` · 🔁 $5 trial credit for 30 days, then the Free plan: $1 of usage credit a month, up to 1 vCPU and 0.5 GB RAM per service, 0.5 GB volume
- [x] **[Render](providers/render/)** 🟢 `render-oss/render` · ♾️ Free web services: 750 instance-hours/month, 512 MB / 0.1 CPU, spin down after 15 min idle; free Postgres expires after 30 days; 5 GB/month bandwidth · 💤 sleeps after 15 min · ⚙️ `tofu` · verified: live
- [x] **[Scaleway](providers/scaleway/)** ⚪ · ♾️ Serverless Containers: 400,000 GB-s of memory and 200,000 vCPU-s per account and month, enough for one 128 MB container all month or bigger ones that scale to zero; no free VMs; Startup Program for EU companies (up to EUR 36K) · ⚙️ `guided`
- [ ] **[SnapDeploy](providers/snapdeploy/)** ⚪ · ♾️ 4 containers, 100 container-hours/month, 512 MB / 0.25 vCPU; sleeps after 15 min idle

### Static, edge & serverless (2/6)

Static sites, edge functions and CDN in front of the hosts.

- [ ] **[bunny.net](providers/bunny-net/)** 🟡 `BunnyWay/bunnynet` · ⏳ 14-day trial with $20 credit (no card), plus $30 when billing details are added; then pay-as-you-go CDN from $0.01/GB in Europe and North America
- [x] **[Cloudflare](providers/cloudflare/)** 🟢 `cloudflare/cloudflare` · ♾️ DNS for unlimited domains, CDN/SSL/WAF basics, Tunnel, Zero Trust (50 users), Workers 100k requests/day, Pages (unlimited sites and bandwidth), R2 10 GB with no egress fees, D1 5 GB, KV, Queues · ⚙️ `tofu` · verified: live
- [x] **[Deno Deploy](providers/deno-deploy/)** 🟠 `denoland/deno` · ♾️ 1M requests/month, 20 GiB egress/month, 1 GiB KV (about 10 CPU-hours/month); personal use · 🚧 hard cap, no billing · ⚙️ `api` · jobs: provision, cd · verified: fake-api
- [ ] **[Fastly](providers/fastly/)** 🟢 `fastly/fastly` · ♾️ Monthly: CDN 100 GB per region + 1M requests, Compute 10M requests + 100M vCPU-ms, 5 GB object storage, 1 GB KV store, 5 TLS domains
- [ ] **[Netlify](providers/netlify/)** 🟢 `netlify/netlify` · ♾️ 300 credits/month (hard limit; credit-based since Sep 2025)
- [ ] **[Vercel](providers/vercel/)** 🟢 `vercel/vercel` · ♾️ Hobby (non-commercial only): 100 GB transfer, 1M edge requests, 1M function invocations; only the 3 latest production deployments kept

### Managed databases (14/23)

Keep state off free VMs, which can be reclaimed: managed Postgres, MySQL, Redis, document and analytics databases.

- [x] **[Aiven](providers/aiven/)** 🟢 `aiven/aiven` · ♾️ Free PostgreSQL and Valkey: one service of each type per organisation, single node, 1 CPU, 1 GB RAM, 1 GB disk (PostgreSQL, max_connections 20), powered off after inactivity · ⚙️ `tofu`
- [ ] **[ClickHouse Cloud](providers/clickhouse/)** 🟢 `ClickHouse/clickhouse` · ⏳ Trial credit for new accounts
- [x] **[CockroachDB Cloud](providers/cockroachdb/)** 🟢 `cockroachdb/cockroach` · ⏳ New organisations (created on or after 2026-09-15) get a 30-day, $400 trial and no free plan; Basic clusters in older organisations keep $15 of usage a month (50M request units + 10 GiB storage), card on file · 💤 scales to zero · ⚙️ `tofu`
- [x] **[Couchbase Capella](providers/couchbase-capella/)** 🟢 `couchbasecloud/couchbase-capella` · ♾️ One free Capella operational cluster per organisation, no time limit, no card; deleted after 30 days without activity. Storage figure unverified (the pricing page said 8 GB, a third party said 1 GB) · ⚙️ `tofu`
- [ ] **[CrateDB Cloud](providers/crate/)** ⚪ · ♾️ 1 node with 2 CPUs, 2 GiB memory, 8 GiB storage; no payment method needed
- [x] **[DataStax Astra DB](providers/datastax-astra/)** 🟢 `datastax/astra` · ♾️ Free plan: up to 5 serverless databases, fixed monthly credits (amount unpublished), hibernated after 48 hours idle and deleted after 30 days hibernated · ⚙️ `tofu`
- [ ] **[Elastic Cloud](providers/elastic-cloud/)** 🟢 `elastic/ec` · ⏳ Free trial for new accounts
- [ ] **[InfluxDB Cloud](providers/influxdb/)** ⚪ · ♾️ Writes up to 3 MB/5 min, reads 30 MB/5 min, 10,000 series cardinality
- [x] **[MongoDB Atlas](providers/mongodb-atlas/)** 🟢 `mongodb/mongodbatlas` · ♾️ Free (M0) cluster: 512 MB storage, 500 connections, 100 ops/sec, 10 GB in and out per 7 days; one per project; paused after 30 days without a connection · ⏸️ pauses when unused · ⚙️ `tofu`
- [x] **[MotherDuck](providers/motherduck/)** 🟡 `motherduckdb/motherduck` · ♾️ Lite plan: 10 GB storage, 10 Pulse compute-hours/month, 3 users and 2 service accounts, 1 day snapshot retention; serverless DuckDB for analytics · ⚙️ `tofu`
- [x] **[Neo4j AuraDB](providers/neo4j-aura/)** 🟡 `neo4j-labs/neo4jaura` · ♾️ AuraDB Free: 1 database, 200k nodes, 400k relationships, 1 GB storage; pauses after 72 h idle, deleted after 30 days paused · ⚙️ `tofu`
- [x] **[Neon](providers/neon/)** 🟡 `kislerdm/neon` · ♾️ 100 projects, each with 1 GB Postgres storage (20 GB total) and 100 CU-hours/month; scales to zero after 5 min; 10 branches per project · 💤 scales to zero · ⚙️ `tofu`
- [ ] **[Nile](providers/nile/)** ⚪ · ♾️ Unlimited databases, 1 GB storage total, 50M query tokens
- [ ] **[Prisma Postgres](providers/prisma-postgres/)** ⚪ · ♾️ 1.01 GB storage, 200k operations/month, 50 databases; no card
- [x] **[Redis Cloud](providers/redis-cloud/)** 🟢 `RedisLabs/rediscloud` · ♾️ One free 30 MB database (Redis Cloud Essentials free plan), shared cloud, best-effort SLA, community support · ⚙️ `tofu`
- [ ] **[SingleStore Helios](providers/singlestore/)** 🟢 `singlestore-labs/singlestoredb` · ♾️ Managed Shared edition: 1 free workspace (shared), for evaluation and non-production; storage and compute caps unverified
- [x] **[Supabase](providers/supabase/)** 🟡 `supabase/supabase` · ♾️ 2 active projects, 500 MB database, 1 GB file storage; free projects pause after a week of inactivity · ⏸️ pauses when unused · ⚙️ `tofu`
- [x] **[TiDB Cloud](providers/tidb-cloud/)** 🟢 `tidbcloud/tidbcloud` · ♾️ 5 free Starter clusters per organisation, each with 5 GiB row storage, 5 GiB columnar storage and 50M request units/month; MySQL-compatible · 💤 scales to zero · ⚙️ `tofu`
- [ ] **[Tiger Data (Timescale)](providers/timescale/)** 🟢 `timescale/timescale` · ⏳ Free trial for new accounts
- [ ] **[Tinybird](providers/tinybird/)** ⚪ · ♾️ 10 GB storage + 1,000 API requests/day
- [x] **[Turso](providers/turso/)** 🟠 `celest-dev/turso` · ♾️ 9 GB total storage, up to 500 databases, 1B row reads/month · ⚙️ `cli` · verified: fake-api
- [x] **[Upstash](providers/upstash/)** 🟡 `upstash/upstash` · ♾️ Redis: 1 free database with 250 MB data, 500K commands/month and 10 GB bandwidth/month · 🟢 always on · ⚙️ `tofu`
- [x] **[YugabyteDB Aeon](providers/yugabyte/)** 🟡 `yugabyte/ybm` · ♾️ Sandbox cluster: 1 per account, single node up to 2 vCPUs / 4 GB RAM / 10 GB, 15 connections, 500 tables or 12.5M rows, no backups; paused after 10 days idle, deleted after 15 · ⚙️ `tofu`

### Object storage (1/2)

S3-compatible buckets for backups and assets. Cloudflare R2 is listed under Cloudflare.

- [x] **[Backblaze B2](providers/backblaze-b2/)** 🟢 `Backblaze/b2` · ♾️ 10 GB S3-compatible storage, always free; downloads free up to 3x the average stored · ⚙️ `tofu` · **recommended**
- [ ] **[Filebase](providers/filebase/)** ⚪ · ♾️ 5 GB S3-compatible storage

### Networking & tunnels (2/7)

Private mesh networks and tunnels that join hosts across clouds into one network.

- [ ] **[Defined Networking (Managed Nebula)](providers/defined-networking/)** 🟡 `sendsmaily/definednet` · ♾️ Managed Nebula mesh: up to 100 hosts, managed lighthouse, SSO and 2 routes; then $1/host/month
- [ ] **[Firezone](providers/firezone/)** 🟡 `firezone/firezone` · ♾️ Starter: up to 6 users, 1 admin, 10 service accounts, 10 sites, unlimited clients; WireGuard-based zero-trust access
- [x] **[NetBird](providers/netbird/)** 🟡 `netbirdio/netbird` · ♾️ Free cloud plan for small teams · ⚙️ `tofu`
- [ ] **[ngrok](providers/ngrok/)** 🟢 `ngrok/ngrok` · ♾️ Free plan with limited endpoints and bandwidth
- [x] **[Tailscale](providers/tailscale/)** 🟡 `tailscale/tailscale` · ♾️ Personal plan: 3 users, 100 devices · ⚙️ `tofu`
- [ ] **[Twingate](providers/twingate/)** 🟡 `Twingate/twingate` · ♾️ Free Starter plan for small teams
- [ ] **[ZeroTier](providers/zerotier/)** 🟢 `zerotier/zerotier` · ♾️ Unlimited networks, 25 clients

### Free domains (3/3)

Free names to use instead of a paid domain. Each can be delegated to Cloudflare, so the cloudflare stack serves your apps on it. `hitchlaunch domain suggest` checks which names are still free.

- [x] **[DigitalPlat FreeDomain](providers/digitalplat/)** ⚪ · ♾️ One free name per account under dpdns.org, qzz.io, us.kg or xx.kg, ready in minutes; the dashboard shows which suffixes take new names · ⚙️ `guided` · **recommended**
- [x] **[EU.org](providers/eu-org/)** ⚪ · ♾️ Free names under eu.org or a country subdomain such as de.eu.org, with no expiry; requests are checked by hand and can take months · ⚙️ `guided`
- [x] **[pp.ua](providers/pp-ua/)** ⚪ · ♾️ Free names under pp.ua, renewed every year for free with a phone check by SMS or Telegram · ⚙️ `guided`

### DNS (4/5)

Free DNS hosting with an API. Cloudflare and Hetzner DNS are covered by their own providers.

- [x] **[ClouDNS](providers/cloudns/)** 🟡 `ClouDNS/cloudns` · ♾️ 1 domain with 50 records · ⚙️ `tofu`
- [x] **[deSEC](providers/desec/)** 🟡 `Valodim/desec` · ♾️ Free DNS hosting with API and DNSSEC · ⚙️ `dns` · verified: fake-api
- [x] **[Duck DNS](providers/duckdns/)** ⚪ · ♾️ Free dynamic DNS, up to 5 subdomains · ⚙️ `dns` · verified: fake-api
- [x] **[Gcore](providers/gcore/)** 🟢 `G-Core/gcore` · ♾️ Free managed DNS: unlimited zones and queries, anycast across 210+ PoPs, 1 dynamic (GeoDNS/failover) record set per zone; CDN and edge cloud are pay-as-you-go · ⚙️ `tofu`
- [ ] **[Namecheap FreeDNS](providers/namecheap/)** 🟡 `namecheap/namecheap` · ♾️ Free DNS with no domain limit

### Observability (7/14)

Metrics, logs, uptime and alerting for every host and service.

- [x] **[Axiom](providers/axiom/)** 🟡 `axiomhq/axiom` · ♾️ 0.5 TB logs with 30-day retention · ⚙️ `tofu`
- [x] **[Better Stack](providers/better-stack/)** 🟢 `BetterStackHQ/better-uptime` · ♾️ 10 monitors with 3-min checks, status page; logs via the BetterStackHQ/logtail provider · ⚙️ `tofu`
- [ ] **[Checkly](providers/checkly/)** 🟢 `checkly/checkly` · ♾️ 1 user; each month 10,000 API and network check runs and 1,500 browser check runs
- [ ] **[Datadog](providers/datadog/)** 🟢 `DataDog/datadog` · ♾️ Free for up to 5 hosts (short retention)
- [ ] **[Grafana Cloud](providers/grafana-cloud/)** 🟢 `grafana/grafana` · ♾️ 3 users, 10 dashboards, 100 alerts, 10k metric series, 50 GB logs, 14-day retention
- [x] **[Healthchecks.io](providers/healthchecks-io/)** 🟡 `kristofferahl/healthchecksio` · ♾️ 20 cron/heartbeat checks · ⚙️ `tofu`
- [ ] **[Honeycomb](providers/honeycomb/)** 🟢 `honeycombio/honeycombio` · ♾️ Free plan with a monthly event allowance
- [ ] **[Netdata Cloud](providers/netdata/)** 🟡 `netdata/netdata` · ♾️ Community plan: 5 active connected nodes, 1 custom dashboard per room; personal, non-commercial use only
- [x] **[New Relic](providers/new-relic/)** 🟢 `newrelic/newrelic` · ♾️ 100 GB/month data ingest, 1 full platform user · ⚙️ `tofu`
- [ ] **[PagerDuty](providers/pagerduty/)** 🟢 `PagerDuty/pagerduty` · ♾️ Free plan for small teams
- [x] **[Sentry](providers/sentry/)** 🟡 `jianyuan/sentry` · ♾️ 5k errors/month, 1 user · ⚙️ `tofu`
- [ ] **[Site24x7](providers/site24x7/)** 🟢 `site24x7/site24x7` · ♾️ Free forever plan: uptime monitoring for up to 50 resources with email alerts; 30-day full trial without a card
- [x] **[StatusCake](providers/statuscake/)** 🟠 `StatusCakeDev/statuscake` · ♾️ 10 uptime monitors at 5-min intervals, 1 page speed, 1 domain and 1 SSL monitor · ⚙️ `api` · verified: fake-api
- [x] **[UptimeRobot](providers/uptimerobot/)** 🟠 `louy/uptimerobot` · ♾️ 50 monitors with 5-min interval · ⚙️ `api` · verified: fake-api

### Secrets (1/5)

Secret stores that keep credentials out of cloud-init and state.

- [ ] **[Akeyless](providers/akeyless/)** 🟡 `akeyless-community/akeyless` · ♾️ 5 clients, 500 static secrets, 5 dynamic and 5 rotated secrets, 1 gateway
- [ ] **[Bitwarden Secrets Manager](providers/bitwarden-secrets/)** 🟡 `bitwarden/bitwarden-secrets` · ♾️ Free plan for individuals
- [x] **[Doppler](providers/doppler/)** 🟡 `DopplerHQ/doppler` · ♾️ Free for 5 users · ⚙️ `tofu`
- [ ] **[Infisical](providers/infisical/)** 🟡 `Infisical/infisical` · ♾️ Free for up to 5 developers; open source and self-hostable
- [ ] **[Phase](providers/phase/)** 🟠 `phasehq/phase` · ♾️ 5 users or service accounts, 3 apps, 3 environments; open source and self-hostable

### Messaging & queues (2/5)

Managed brokers and queues. Upstash QStash is listed under Upstash.

- [x] **[Ably](providers/ably/)** 🟢 `ably/ably` · ♾️ 6M messages/month, 200 concurrent connections, 200 concurrent channels, 500 messages/s; realtime pub/sub over WebSockets · ⚙️ `tofu`
- [x] **[CloudAMQP](providers/cloudamqp/)** 🟡 `cloudamqp/cloudamqp` · ♾️ Little Lemur RabbitMQ: 1M messages/month, 20 connections, 100 queues · ⚙️ `tofu`
- [ ] **[Confluent Cloud](providers/confluent/)** 🟢 `confluentinc/confluent` · ⏳ Trial credit for new accounts
- [ ] **[Redpanda Cloud](providers/redpanda/)** 🟡 `redpanda-data/redpanda` · ⏳ Serverless: $100 credit for the first 30 days, no card; then pay-as-you-go; Kafka API compatible
- [ ] **[Synadia Cloud (NATS)](providers/synadia-cloud/)** 🟡 `nats-io/jetstream` · ♾️ Personal plan: 10 connections, 100 subscriptions, 10 GB data transfer and 5 GB JetStream storage, 2 accounts, 1 MB max message

### IaC state, CI & registries (8/11)

Remote state, pipelines and container registries for running HitchLaunch itself.

- [x] **[Azure DevOps](providers/azure-devops/)** 🟢 `microsoft/azuredevops` · ♾️ 5 Basic users; 1 Microsoft-hosted parallel job with 1,800 minutes/month; 1 self-hosted parallel job with unlimited minutes · ⚙️ `ci`
- [x] **[Bitbucket Cloud](providers/bitbucket/)** 🟡 `DrFaust92/bitbucket` · ♾️ Free for 5 users: unlimited private repos, 50 Pipelines build minutes/month, 1 GB LFS, 1 GB storage per repository · ⚙️ `ci`
- [x] **[Buildkite](providers/buildkite/)** 🟢 `buildkite/buildkite` · ♾️ Free plan: 5 users, 10 concurrent jobs, 2,000 hosted Linux vCPU-minutes/month, 30-day build retention, 250k test executions/month · ⚙️ `ci`
- [x] **[CircleCI](providers/circleci/)** 🟡 `CircleCI-Public/circleci` · ♾️ 30,000 credits/month (about 6,000 small Docker minutes), 5 active users, 30 concurrent jobs, 2 GB storage · ⚙️ `ci`
- [x] **[Codeberg](providers/codeberg/)** 🟡 `svalabs/forgejo` · ♾️ Free Forgejo hosting for free/libre-licensed projects: Git repos, Forgejo Actions runners, package and container registry · ⚙️ `ci`
- [x] **[Docker Hub](providers/docker-hub/)** 🟡 `docker/docker` · ♾️ 1 private repository, unlimited public repositories · ⚙️ `registry`
- [x] **[GitHub](providers/github/)** 🟢 `integrations/github` · ♾️ Pages (1 GB site, 100 GB/month soft bandwidth, public repos on Free), Actions minutes, GHCR for public images · ⚙️ `ci`
- [x] **[GitLab](providers/gitlab/)** 🟢 `gitlabhq/gitlab` · ♾️ Unlimited repos with up to 5 collaborators; CI/CD minutes, Pages, Container Registry · ⚙️ `ci`
- [ ] **[HCP Terraform](providers/hcp-terraform/)** 🟢 `hashicorp/tfe` · ♾️ Free tier capped at 500 managed resources (legacy free plan ended 2026-03-31)
- [ ] **[Scalr](providers/scalr/)** 🟡 `scalr/scalr` · ♾️ All features; 50 runs/month free
- [ ] **[Spacelift](providers/spacelift/)** 🟡 `spacelift-io/spacelift` · ♾️ Free plan: 200 minutes a month on public worker pools

### Excluded

Catalogued so they don't get re-proposed. Details are in each folder.

- ~~[ElephantSQL](providers/elephantsql/)~~: Shut down on 2025-01-27 (previously a free 20 MB Postgres)
- ~~[Equinix Metal](providers/equinix-metal/)~~: Bare-metal service sunset on 2026-06-30; resources removed on 2026-07-01
- ~~[Fauna](providers/fauna/)~~: Shut down on 2025-05-30; accounts and data deleted
- ~~[Fly.io](providers/fly-io/)~~: No free allowance since 2024-10-07; trial of 2 machine-hours or 7 days
- ~~[Freenom](providers/freenom/)~~: Stopped registrations in March 2023 and left the domain business in February 2024 (previously free .tk, .ml, .ga, .cf and .gq names)
- ~~[Glitch](providers/glitch/)~~: Project hosting ended on 2025-07-08
- ~~[HCP Vault Secrets](providers/hcp-vault-secrets/)~~: End of sale 2025-06-30, end of life 2026-07-01; applications deleted
- ~~[Heroku](providers/heroku/)~~: No free tier since 2022-11-28; Eco dynos from $5/month
- ~~[is-a.dev](providers/is-a-dev/)~~: Free name.is-a.dev subdomains, but no NS delegation to DNS hosts such as Cloudflare, so they can't be a zone for the cloudflare stack
- ~~[Koyeb](providers/koyeb/)~~: Legacy accounts only: 1 free web service (512 MB, 0.1 vCPU), scales to zero; new signups are sent to a paid plan; free Postgres with 5 compute-hours/month
- ~~[OpenObserve Cloud](providers/openobserve/)~~: Cloud free tier discontinued in June 2025; 14-day trial, then pay-as-you-go
- ~~[Opsgenie](providers/opsgenie/)~~: End of sale 2025-06-04 (no new sign-ups); shut off on 2027-04-05
- ~~[PlanetScale](providers/planetscale/)~~: No free tier since the Hobby plan was removed in 2024
- ~~[Storj](providers/storj/)~~: Free tier replaced by a 30-day trial on 2025-07-01; $5/month minimum after the trial
- ~~[Tebi](providers/tebi/)~~: Shut down on 2026-03-31 (previously 25 GB S3-compatible storage free)
<!-- END PROVIDER CHECKLIST -->

</details>

## Roadmap

Today you can export, validate and edit a project's dependency graph through the CLI. A visual editor for placing and connecting services is planned. [Graph interface](docs/graph.md) · [Changelog](CHANGELOG.md)

## Contributing

Reza Imany maintains HitchLaunch.

If you've tried HitchLaunch on a real account, a short report helps the next person choose a target. Include the provider, region, commit, operations attempted and anything left after cleanup. Provider fixes and offline tests are welcome too. [Live-test guide](docs/live-tests.md) · [Contribution guide](CONTRIBUTING.md) · [Documentation index](docs/)

## Acknowledgments

The Oracle capacity workflow and provider catalog draw on work by the authors of [oci-arm-host-capacity](https://github.com/hitrov/oci-arm-host-capacity), [terraform-oci-free-tier](https://github.com/filippolmt/terraform-oci-free-tier), [k3s-oci-always-free](https://github.com/dorukgezici/k3s-oci-always-free), [free-for-dev](https://github.com/ripienaar/free-for-dev) and [cloudcredits.io](https://github.com/t3-sh/cloudcredits.io).

## License

HitchLaunch is copyright © 2026 Reza Imany and licensed under the GNU Affero General Public License, version 3 only (`AGPL-3.0-only`). Provider names and marks belong to their owners. [License](LICENSE) · [Notices](NOTICE) · [Trademark policy](TRADEMARK.md) · [Stewardship](STEWARDSHIP.md)
