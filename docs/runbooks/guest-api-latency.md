# Runbook: guest-api latency budget burn

**Alerts:** `GuestApiLatencyBudgetBurnFast` (page), `GuestApiLatencyBudgetBurnSlow` (ticket)
**SLO:** 99% of requests finish in under 300 ms over 30 days.

## First 5 minutes
1. Did it start at a deploy? Check Argo CD history. A latency regression right after a
   sync is a rollback first, investigation second (drill 03).
2. CPU throttling or HPA at max? `kubectl -n hotel get hpa guest-api` and the pod CPU panels.
3. DB pool waiting > 0? Requests are queueing for a connection, see [db-connections.md](db-connections.md).
4. One hotel flooding? `guest_api_rate_limited_total`, see [noisy-tenant.md](noisy-tenant.md).

## Fix
- Release regression: roll back, then reproduce in kind with `make drill-03`.
- Capacity: raise `guestApi.hpa.maxReplicas` **only together with** a connection-budget
  check (the chart will refuse an unsafe combination).
