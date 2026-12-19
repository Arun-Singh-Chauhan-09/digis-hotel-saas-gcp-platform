# Hotel SaaS platform on GCP: GKE, Terraform, GitOps, SLOs, failure drills

A proof-of-work platform for a **multi-tenant hospitality SaaS**: hundreds of hotels
sending guest messages and bookings, with the bookings synced from each hotel's property
management system (PMS). It is built the way I would run it as a DevOps lead: GCP in
Terraform, GitOps with Argo CD, SLO-based alerting, security and cost controls in the
code, failure drills, and the team docs a lead writes.

> Personal portfolio project, built for a Lead DevOps Engineer application.
> **Not affiliated with Digis, Fiverr or any hotel software vendor.** All names, hotels
> and data are invented.

## What is real and what is not

| Part | Status |
|---|---|
| Three Python services, unit tests | Run in CI on every push |
| Helm chart, Argo CD apps, Kyverno policies | Rendered and schema-checked in CI (kubeconform, strict) |
| SLO alert rules | `promtool check` + promtool unit tests in CI |
| Local platform on kind (`make up`) | Written to run end to end; **not yet run by me on a live cluster** |
| GCP Terraform (GKE, Cloud SQL, Pub/Sub, IAM, ...) | `validate`, tflint and Checkov in CI; **not applied to a live GCP project** |
| Failure drills 01-04 | Scripted; results tables still empty until I run them |

## Architecture

```mermaid
flowchart LR
  PMS[Hotel PMS<br/>simulated locally] -- signed webhooks --> API
  Guests[Guests / hotel staff] -- API key per hotel --> API
  subgraph GKE["GKE (zonal, Spot app pool) / kind locally"]
    API[guest-api<br/>FastAPI, per-hotel rate limit]
    W[pms-sync-worker<br/>retry, backoff, dead-letter]
    OBS[Prometheus, Alertmanager,<br/>Grafana, Loki, Alloy]
    ARGO[Argo CD + Kyverno]
  end
  API -- publish --> PS[(Pub/Sub<br/>pms-events + DLQ)]
  PS -- pull --> W
  W -- fetch reservation --> PMS
  API --> DB[(Cloud SQL Postgres<br/>private IP, IAM auth)]
  W --> DB
```

**Request path.** A PMS webhook is verified (HMAC + timestamp), recorded for idempotency
and published to Pub/Sub; guest-api answers 202 only after Pub/Sub confirms. The worker
fetches the full reservation from the PMS, upserts it only if its version is newer,
retries with backoff when the PMS fails, and dead-letters after 5 attempts. A PMS outage
means delayed bookings, never lost ones.

**Locally**, the same Helm chart runs with Postgres and the Pub/Sub emulator in place of
Cloud SQL and Pub/Sub, plus a PMS simulator with a chaos switch for the drills.

## Failure drills (break it, fix it, write it up)

| Drill | What breaks | What the platform does | Write-up |
|---|---|---|---|
| 01 | A hotel's PMS returns 503 for everything | Webhooks still accepted; retries with backoff; DLQ; replay applies each event once | [drills/01](drills/01-pms-outage/README.md) |
| 02 | One hotel floods the API at 200 req/s | Per-hotel token bucket: the noisy hotel gets 429s, others are unaffected | [drills/02](drills/02-noisy-hotel/README.md) |
| 03 | A release adds 600 ms latency | Latency SLO burn-rate alert pages; rollback through GitOps | [drills/03](drills/03-bad-deploy/README.md) |
| 04 | Scale-out exhausts Postgres connections | Helm refuses to render an unsafe pool x replica combination; pools fail fast | [drills/04](drills/04-db-connections/README.md) |

Each failure path also has a unit test, so the logic is proven in CI even without a cluster.

## Found by the pipeline

The CI gates caught real problems while this repo was built. Each one was fixed, not
muted. See the commit history for details.

1. **Trivy: 48 HIGH CVEs in the base image.** All three images were built on
   `distroless/python3-debian12`, which carried known-fixed CVEs in glibc (a privilege
   escalation), expat and krb5. The Python dependencies themselves had no findings.
   Moving the builder and runtime to Debian 13 (`python:3.13-slim-trixie`,
   `distroless/python3-debian13`) cleared all 48 with no ignore rules.
2. **Checkov: 13 of 101 checks failed.** 7 were fixed in code and 6 are skipped, each
   with a written reason next to the resource:
   - *Fixed:* Cloud SQL now accepts only clients with a Cloud SQL-issued certificate,
     which in practice means only the Auth Proxy. Also fixed: `log_hostname` and
     `log_error_verbosity`, GKE RBAC through Google Groups, and an explicit logged
     deny-all ingress firewall.
   - *Skipped on purpose:* the legacy `network_policy` block (Dataplane V2 enforces
     NetworkPolicy natively), the metadata-server check on the removed default node pool,
     CMEK for Pub/Sub and Artifact Registry (no guest data in either), and `log_duration`
     (logs every statement: noise and cost).
3. **Checkov: the GitHub OIDC trust was matched on repository *name*.** A name can be
   registered again by someone else after a rename or deletion, so the Workload Identity
   provider now also checks GitHub's immutable numeric repository and owner IDs and the
   exact subject (`repo:...:ref:refs/heads/main`).
4. **Checkov: "use the latest Postgres major version" failed twice.** Moving to 17 was
   still flagged, so Cloud SQL and the local Postgres both run 18. That is a reminder to
   check the provider's current versions, not to rely on memory.

## Security, built in

- **No long-lived credentials anywhere.** CI publishes to Artifact Registry through GitHub
  OIDC and Workload Identity Federation, restricted to this repo's `main` branch. Pods
  reach GCP through Workload Identity. Cloud SQL uses IAM database auth through the Auth
  Proxy, so no database password exists ([ADR 0003](docs/adr/0003-cloudsql-iam-auth.md)).
- **Tenant isolation.** API keys are per hotel and stored only as SHA-256 hashes; every
  SQL query is scoped by `hotel_id`; an unknown hotel and a wrong key return the same 401.
- **Webhooks:** HMAC-SHA256 over timestamp + body, 5-minute replay window, 16 KB size limit.
- **Workloads:** distroless non-root images, read-only root filesystem, all capabilities
  dropped, Pod Security `restricted`, Kyverno (requests/limits, no `:latest`, registry
  allow-list, read-only rootfs), default-deny NetworkPolicies.
- **GCP:** private GKE nodes, control plane limited to named CIDRs (Terraform rejects
  `0.0.0.0/0`), shielded nodes, Binary Authorization, Cloud SQL private IP + TLS + pgaudit,
  Secret Manager values added out of band so they never enter Terraform state.
- **Pipeline:** gitleaks over the full history, Trivy image and config scans, Checkov,
  tflint, kubeconform, weekly scheduled scan for newly published CVEs, Dependabot.

## Cost, built in

Dev comes to **roughly $90-110 a month** at list prices: zonal cluster (control-plane fee
covered by the free tier), Spot app nodes that scale to zero at night, app logs in Loki
instead of Cloud Logging, registry cleanup policies, budget alerts. Details and where each
lever lives in the code: [docs/cost.md](docs/cost.md).

## Observability

- SLOs: guest-api availability 99.5% and latency 99% < 300 ms; PMS sync p95 lag < 5 min.
- Multi-window burn-rate alerts (page at 14.4x, ticket at 6x), each linking a
  [runbook](docs/runbooks/). Unit-tested with promtool.
- One Grafana dashboard as code; JSON logs to Loki with `hotel_id` kept out of labels to
  avoid a 600-value cardinality explosion.

## Leading the team

A lead's job is as much the system around the code as the code itself:
[docs/team/](docs/team/) has the onboarding plan, on-call policy, postmortem template,
ways of working (reviews, ADRs, error-budget policy) and a 30/60/90-day plan.
Decisions are recorded as [ADRs](docs/adr/).

## Run it locally

Requirements: Docker, kind ≥ 0.24, kubectl, Helm, make, about 8 GB RAM free for Docker.

```bash
make up          # kind cluster, secrets, Argo CD, images, app-of-apps
make status      # wait until all Argo CD apps are Healthy (first sync pulls large images)
make pf          # guest-api :8080, simulator :8081, Grafana :3000, Prometheus :9090
make drill-01    # ... drill-04
make down
```

Random API keys and the Grafana password are written to `.local/` (gitignored).
The Pub/Sub emulator image is large (over 1 GB), so the first start takes a while.

## Repository map

```
services/          guest-api, pms-sync-worker, pms-simulator (+ tests, Dockerfiles)
terraform/         modules/ (network, gke, cloudsql, pubsub, registry, iam, secrets, budget, platform)
                   envs/dev, envs/prod
deploy/helm/       hotel-platform chart (values for local, dev, prod), SLO rules, dashboard
deploy/argocd/     app-of-apps: base + overlays (local, dev)
deploy/observability/  kube-prometheus-stack, Loki, Alloy values; promtool tests
deploy/policies/   Kyverno policies
drills/            four scripted failure drills with write-ups
loadtest/k6/       load scripts used by the drills
docs/              ADRs, runbooks, cost, team
```

## Scope and honest limits

- Terraform has not been applied, so things that only show up on a real project (API
  enablement timing, org policy constraints, quota) have not been exercised.
- Per-pod rate limits are approximate across replicas (ADR 0004).
- Prod would move to a regional cluster and Loki on GCS; both are noted where relevant.
