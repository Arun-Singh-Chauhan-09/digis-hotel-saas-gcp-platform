# Cost

Approximate monthly list prices for **europe-west1**, before taxes and committed-use
discounts. They are estimates to compare options, not a quote: check them in the
[Google Cloud pricing calculator](https://cloud.google.com/products/calculator) before
relying on them.

## dev (as defined in `terraform/envs/dev`)
| Item | Shape | Approx. / month |
|---|---|---|
| GKE control plane | 1 zonal cluster | ~0 (free tier credit covers one zonal cluster) |
| System node pool | 1 x e2-standard-2, on-demand | ~$50 |
| App node pool | e2-standard-4 **Spot**, 0-3 nodes, scaled to zero nights and weekends | ~$10-25 |
| Cloud SQL | db-f1-micro, zonal, 10 GB SSD | ~$10-12 |
| Cloud NAT | 1 gateway, low traffic | ~$5 |
| Persistent disks | node boot disks + Prometheus/Loki volumes | ~$12 |
| Pub/Sub, Artifact Registry, Secret Manager | low volume | ~$1-3 |
| Cloud Logging / Monitoring | system components only | within free allotment |
| **Total** | | **roughly $90-110** (budget alert set at 200 EUR) |

## What keeps it low, and where it is in the code
| Lever | Where |
|---|---|
| Zonal cluster, control-plane fee covered | `terraform/modules/gke`, ADR 0001 |
| Spot nodes for apps; PDBs and graceful shutdown make eviction harmless | `envs/dev/main.tf`, chart PDBs |
| App pool scales to zero; nightly CronJob scales workloads to zero | `nightlyScaleDown` in `values-dev.yaml` |
| Only system logs to Cloud Logging; app logs in Loki, 7-day retention | `gke` logging_config, ADR 0005 |
| Artifact Registry cleanup: keep 10 versions, drop untagged after 7 days | `terraform/modules/registry` |
| Smallest Cloud SQL tier in dev; HA + PITR only in prod | `envs/*/main.tf` |
| Right-sized requests (enforced by Kyverno) so the autoscaler can bin-pack | `deploy/policies` |
| Budget alerts at 50 / 90 / 100% and on forecast | `terraform/modules/budget` |

## prod (rough)
On-demand app nodes (2-8 x e2-standard-4), regional Cloud SQL `db-custom-2-7680` with
PITR, more NAT and egress. Expect several hundred dollars a month before traffic-driven
costs. The first prod review would look at committed-use discounts once usage is stable.
