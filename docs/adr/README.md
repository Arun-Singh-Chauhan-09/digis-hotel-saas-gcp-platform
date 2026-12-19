# Architecture Decision Records

One file per significant decision: context, options, decision, consequences. A new ADR
is part of the pull request that implements it, so the reasoning is reviewed with the code.
Superseded ADRs stay, marked as superseded, so the history is never lost.

| # | Decision | Status |
|---|---|---|
| [0001](0001-zonal-gke-standard.md) | Zonal GKE Standard with a Spot pool, not Autopilot | Accepted |
| [0002](0002-pubsub-dead-lettering.md) | PMS events via Pub/Sub; the worker dead-letters, Pub/Sub's policy is the backstop | Accepted |
| [0003](0003-cloudsql-iam-auth.md) | Cloud SQL with IAM database auth through the Auth Proxy, no passwords | Accepted |
| [0004](0004-per-pod-rate-limiting.md) | Per-pod in-memory rate limiting per hotel, Redis only when needed | Accepted |
| [0005](0005-app-logs-in-loki.md) | Application logs in Loki; Cloud Logging for system components only | Accepted |

Template: [template.md](template.md)
