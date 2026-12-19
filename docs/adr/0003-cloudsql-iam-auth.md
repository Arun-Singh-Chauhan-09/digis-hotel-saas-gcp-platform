# 0003: Cloud SQL with IAM database auth through the Auth Proxy, no passwords

- Status: Accepted
- Date: 2026-12-19

## Context
A database password is a long-lived secret that has to be generated, stored, rotated and
kept out of logs. In a regulated environment it is also audit evidence that someone must
produce.

## Decision
- Cloud SQL has a private IP only and requires TLS.
- Each workload's Kubernetes SA maps to its own Google SA (Workload Identity), and that
  GSA is a `CLOUD_IAM_SERVICE_ACCOUNT` database user.
- The Cloud SQL Auth Proxy runs as a native sidecar with `--auto-iam-authn`, so the app
  connects to `127.0.0.1:5432` and never sees a credential.
- pgaudit and connection logging are on (database flags in Terraform).

## Consequences
- No database password exists, so there is nothing to rotate or leak.
- Access is revoked by removing an IAM binding, and it shows up in Cloud Audit Logs.
- One more container per pod (about 25m CPU / 32Mi). Native sidecars (K8s 1.29+) make
  startup and shutdown ordering correct.
- Locally the chart uses plain Postgres with a random password from the bootstrap script;
  that path never reaches GCP.
