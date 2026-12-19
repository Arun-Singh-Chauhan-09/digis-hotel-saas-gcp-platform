# 0005: Application logs in Loki; Cloud Logging for system components only

- Status: Accepted
- Date: 2026-12-19

## Context
Cloud Logging ingestion beyond the free allotment is billed per GiB, and chatty app logs
across 600 tenants grow quickly. We also want the same log tooling on kind and on GKE.

## Decision
GKE sends only `SYSTEM_COMPONENTS` to Cloud Logging/Monitoring. Application logs are JSON
on stdout, collected by Alloy and stored in Loki with 7-day retention. Labels are
low-cardinality (namespace, app, pod, container, level); `hotel_id` stays in the JSON body
and is queried with `| json | hotel_id="..."`.

## Consequences
- Predictable log cost, same queries locally and in the cloud.
- We run Loki ourselves. Production would move Loki to simple-scalable mode with a GCS
  bucket instead of a local disk.
- Audit-relevant logs (Cloud SQL pgaudit, IAM, GKE control plane) still go to Cloud
  Logging, where retention and access control are managed by GCP.
