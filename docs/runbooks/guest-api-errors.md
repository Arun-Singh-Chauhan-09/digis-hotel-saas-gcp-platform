# Runbook: guest-api error budget burn

**Alerts:** `GuestApiErrorBudgetBurnFast` (page), `GuestApiErrorBudgetBurnSlow` (ticket)
**SLO:** 99.5% of guest-api requests are not 5xx over 30 days.
**Impact:** guests and hotel staff see failures sending messages or loading bookings.

## First 5 minutes
1. Acknowledge, and post in the incident channel: "Investigating guest-api 5xx".
2. Grafana, "Hotel platform overview": is it one route or all of them? Did it start at a deploy?
3. Recent deploys: `kubectl -n argocd get application hotel-platform -o jsonpath='{.status.history[-3:]}'`
4. Logs: in Grafana Explore (Loki), `{namespace="hotel", app="guest-api", level="error"}`
5. Pods: `kubectl -n hotel get pods -l app.kubernetes.io/name=guest-api`

## Common causes
| Signal | Likely cause | Action |
|---|---|---|
| Started right after a sync | Bad release | Roll back: `git revert` the change, or Argo CD history |
| `database error` / 503 in logs | DB unreachable or pool exhausted | See [db-connections.md](db-connections.md) |
| `publish failed` on webhooks | Pub/Sub or emulator down | Check Pub/Sub status; PMS will retry, no data lost |
| Only `/v1/pms/...` failing | One PMS sending bad payloads | Check `guest_api_pms_events_total` by result |

## After
Fast burn = postmortem ([template](../team/postmortem-template.md)) within 5 working days.
